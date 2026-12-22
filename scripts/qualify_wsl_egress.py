"""One-shot provider egress fixture. Sends only unauthenticated HTTPS HEAD."""

import argparse
import ipaddress
import json
import os
from pathlib import Path
import select
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import uuid


PROVIDERS = {
    "auth.openai.com": "/codex/device",
    "chatgpt.com": "/backend-api/codex/responses",
}
PORT = 38128
PROXY_SOCKET = "/egress/provider.sock"
QUIET = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def allowed_host(line):
    fields = line.split(b" ")
    if len(fields) != 3 or fields[0] != b"CONNECT" or fields[2] not in {b"HTTP/1.0", b"HTTP/1.1"}:
        return None
    return next((host for host in PROVIDERS if fields[1] == f"{host}:443".encode()), None)


def upstream(host):
    for family, kind, proto, _, address in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(address[0])
        if not ip.is_global or ip.is_multicast:
            continue
        target = socket.socket(family, kind, proto)
        target.settimeout(5)
        try:
            target.connect(address)
        except OSError:
            target.close()
        else:
            return target
    raise OSError("No public provider address reachable.")


class Tunnel(socketserver.BaseRequestHandler):
    def handle(self):
        client = self.request
        client.settimeout(5)
        try:
            header = b""
            while b"\r\n\r\n" not in header:
                chunk = client.recv(1024)
                if not chunk:
                    return
                header += chunk
                if len(header) > 4096:
                    return
            request, queued = header.split(b"\r\n\r\n", 1)
            host = allowed_host(request.split(b"\r\n", 1)[0])
            if not host or queued:
                client.sendall(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
                return
            with upstream(host) as target:
                client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                end = time.monotonic() + 20
                while time.monotonic() < end:
                    readable, _, _ = select.select([client, target], [], [], 2)
                    for src in readable:
                        data = src.recv(16384)
                        if not data:
                            return
                        (target if src is client else client).sendall(data)
        except OSError:
            return


def open_broker(path, runner_uid):
    class Broker(socketserver.ThreadingUnixStreamServer):
        daemon_threads = True

        def verify_request(self, request, client_address):
            _, uid, _ = struct.unpack("3i", request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            return uid == runner_uid

    return Broker(str(path), Tunnel)


def blocked_tcp(host, port):
    try:
        socket.create_connection((host, port), timeout=0.5).close()
    except OSError:
        return
    raise RuntimeError("Unexpected TCP connection.")


def blocked_unix(path):
    with socket.socket(socket.AF_UNIX) as conn:
        try:
            conn.connect(path)
        except OSError:
            return
    raise RuntimeError("Native tool reached the proxy socket.")


def verified_evidence(raw, dedicated):
    payload = json.loads(raw)
    required = ("direct_ip_denied", "direct_dns_denied", "alternate_proxy_denied",
                "native_tool_network_denied")
    if set(payload) != {"provider_https", "blocked_connect_targets", *required}:
        raise RuntimeError("Unexpected egress evidence fields.")
    statuses = payload["provider_https"]
    if (set(statuses) != set(PROVIDERS) or
            any(type(code) is not int or not 200 <= code <= 499 for code in statuses.values()) or
            payload["blocked_connect_targets"] != 5 or
            any(payload[field] is not True for field in required)):
        raise RuntimeError("Egress evidence is incomplete.")
    return {**payload, "dedicated_runner": dedicated, "wrong_uid_proxy_denied": dedicated}


def request_line(conn, target):
    conn.settimeout(4)
    conn.sendall(f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n\r\n".encode())
    return conn.recv(256)


def checked_metadata(host_net):
    if os.readlink("/proc/self/ns/net") == host_net:
        raise RuntimeError("Fixture must use a private network namespace.")
    if len(Path("/proc/net/route").read_text().splitlines()) != 1:
        raise RuntimeError("Fixture unexpectedly has an IPv4 route.")
    devices = {line.split(":", 1)[0].strip()
               for line in Path("/proc/net/dev").read_text().splitlines()[2:]}
    if devices != {"lo"}:
        raise RuntimeError("Fixture unexpectedly has a non-loopback interface.")
    if os.getuid() != 65534:
        raise RuntimeError("Fixture lacks its scoped namespace identity.")
    # Documentation-only numeric endpoints. No DNS or credential use.
    blocked_tcp("192.0.2.1", 443)
    blocked_tcp("2001:db8::1", 443)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as dns:
        try:
            dns.connect(("192.0.2.53", 53))
        except OSError:
            pass
        else:
            raise RuntimeError("Direct DNS route is available.")
    try:
        socket.getaddrinfo("auth.openai.com", 443)
    except socket.gaierror:
        pass
    else:
        raise RuntimeError("Unexpected DNS resolution.")


def worker(host_net):
    checked_metadata(host_net)
    blocked_tcp("127.0.0.1", PORT + 1)
    with subprocess.Popen(
        ["/usr/bin/systemd-socket-activate", f"--listen=127.0.0.1:{PORT}",
         "/usr/lib/systemd/systemd-socket-proxyd", "--exit-idle-time=10s", PROXY_SOCKET],
        **QUIET,
    ) as relay:
        try:
            deadline = time.monotonic() + 3
            while True:
                try:
                    with socket.create_connection(("127.0.0.1", PORT), timeout=0.25):
                        break
                except OSError:
                    if relay.poll() is not None or time.monotonic() >= deadline:
                        raise RuntimeError("Loopback relay did not start.") from None
                    time.sleep(0.03)
            for target in ("example.invalid:443", "192.0.2.1:443", "[2001:db8::1]:443",
                           "chatgpt.com:80", "chatgpt.com.example.invalid:443"):
                with socket.create_connection(("127.0.0.1", PORT), timeout=3) as conn:
                    if b" 403 " not in request_line(conn, target):
                        raise RuntimeError("The broker did not reject a forbidden target.")
            statuses = {}
            for host, path in PROVIDERS.items():
                reply = subprocess.run(
                    ["/usr/bin/curl", "-q", "--silent", "--head", "--output", "/dev/null",
                     "--write-out", "%{http_code}", "--max-time", "12", "--proto", "=https",
                     "--proxy", f"http://127.0.0.1:{PORT}", "--noproxy", "",
                     "--cacert", "/etc/ssl/certs/ca-certificates.crt", f"https://{host}{path}"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    text=True, timeout=14, check=True,
                )
                status = int(reply.stdout)
                if not 200 <= status <= 499:
                    raise RuntimeError("Unexpected provider HTTPS response.")
                statuses[host] = status
            home = Path(os.environ["CODEX_HOME"])
            home.mkdir(mode=0o700)
            (home / "config.toml").write_text(
                'default_permissions = "runner-read-only"\n'
                '[permissions.runner-read-only]\n'
                'extends = ":read-only"\n'
                '[permissions.runner-read-only.filesystem]\n'
                '"/egress" = "deny"\n'
                '[permissions.runner-read-only.network]\n'
                'enabled = false\n',
                encoding="utf-8",
            )
            subprocess.run(
                ["/opt/codex", "-a", "never", "sandbox", "--",
                 "/usr/bin/python3", "-I", "/fixture.py", "--sandbox-check"],
                env={**os.environ, "HTTPS_PROXY": f"http://127.0.0.1:{PORT}"},
                **QUIET, timeout=5, check=True,
            )
            print(json.dumps({"provider_https": statuses, "blocked_connect_targets": 5,
                              "direct_ip_denied": True, "direct_dns_denied": True,
                              "alternate_proxy_denied": True, "native_tool_network_denied": True}))
        finally:
            if relay.poll() is None:
                relay.terminate()


def run(state, dedicated):
    import pwd

    if os.geteuid() == 0:
        raise RuntimeError("Run as the operator, not root.")
    runner_uid = pwd.getpwnam("rysen-runner").pw_uid if dedicated else os.getuid()
    binary = (Path("/usr/local/libexec/rysen-codex/0.179.0/codex") if dedicated
              else Path.home() / ".local/opt/codex/0.179.0/codex")
    state.mkdir(mode=0o700)
    manager = ["--system"] if dedicated else ["--user"]
    operator = ["/usr/bin/sudo", "-n"] if dedicated else []
    name = f"rysen-egress-{uuid.uuid4().hex}"
    with tempfile.TemporaryDirectory(prefix="rysen-egress-") as scratch:
        root = Path(scratch)
        sock = root / "provider.sock"
        work = Path("/run") / name if dedicated else root / "work"
        if not dedicated:
            work.mkdir(mode=0o700)
        with open_broker(sock, runner_uid) as broker:
            if dedicated:
                # Cross-UID traversal is needed to bind the inode. SO_PEERCRED gates all requests.
                root.chmod(0o711)
                sock.chmod(0o666)
            thread = threading.Thread(target=broker.serve_forever, daemon=True)
            thread.start()
            try:
                if dedicated:
                    with socket.socket(socket.AF_UNIX) as outsider:
                        outsider.settimeout(2)
                        outsider.connect(str(sock))
                        try:
                            denial = request_line(outsider, "chatgpt.com:443")
                        except (BrokenPipeError, ConnectionResetError):
                            denial = b""
                        if denial:
                            raise RuntimeError("A non-runner UID received a proxy reply.")
                command = [
                    *operator, "/usr/bin/systemd-run", *manager, "--wait", "--pipe", "--collect",
                    "--quiet", f"--unit={name}", "--expand-environment=no",
                    "--property=RuntimeMaxSec=45s", "--property=TimeoutStopSec=1s",
                    "--property=KillMode=control-group", "--property=NoNewPrivileges=yes",
                ]
                if dedicated:
                    command += ["--property=User=rysen-runner", "--property=Group=rysen-runner",
                                f"--property=RuntimeDirectory={name}",
                                "--property=RuntimeDirectoryMode=0700"]
                command += [
                    "/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
                    "--uid", "65534", "--gid", "65534", "--ro-bind", "/usr", "/usr",
                    "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                    "--tmpfs", "/tmp", "--proc", "/proc", "--dev", "/dev",
                    "--dir", "/home/runner", "--ro-bind", str(binary), "/opt/codex",
                    "--ro-bind", "/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/certs/ca-certificates.crt",
                    "--ro-bind", str(sock), PROXY_SOCKET, "--bind", str(work), "/work",
                    "--ro-bind", str(Path(__file__).resolve()), "/fixture.py", "--chdir", "/work",
                    "--", "/usr/bin/env", "-i", "HOME=/home/runner", "PATH=/usr/bin",
                    "LC_ALL=C.UTF-8", "CODEX_HOME=/work/codex-home",
                    "/usr/bin/python3", "-I", "/fixture.py", "--worker", os.readlink("/proc/self/ns/net"),
                ]
                result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, timeout=55)
                if result.returncode:
                    raise RuntimeError(f"Isolated egress fixture failed (status {result.returncode}).")
                evidence = verified_evidence(result.stdout, dedicated)
                (state / "egress.json").write_text(json.dumps(evidence) + "\n", encoding="utf-8")
                print(json.dumps(evidence))
            finally:
                broker.shutdown()
                thread.join(timeout=3)


def main():
    if sys.argv[1:] == ["--sandbox-check"]:
        blocked_tcp("127.0.0.1", PORT)
        blocked_unix(PROXY_SOCKET)
        blocked_tcp("192.0.2.1", 443)
        return
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(sys.argv[2])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("--approve-fixture", action="store_true")
    parser.add_argument("--dedicated-runner", action="store_true")
    args = parser.parse_args()
    if not args.approve_fixture:
        parser.error("Explicit synthetic fixture approval is required.")
    run(args.state, args.dedicated_runner)


if __name__ == "__main__":
    main()
