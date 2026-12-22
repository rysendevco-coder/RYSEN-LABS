"""Qualify provider egress and run explicitly approved capsule payloads."""

import argparse
import hashlib
import ipaddress
import json
import os
import re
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
RUN_SECONDS = {"device": 299, "smoke": 299, "metadata": 89}
PORT = 38128
PROXY_SOCKET = "/egress/provider.sock"
QUIET = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
SMOKE_CODEX = [
    "/opt/codex", "--enable", "respect_system_proxy", "-a", "never",
    "-c", 'log_dir="/tmp/codex-logs"', "-c", 'cli_auth_credentials_store="file"',
    "-c", 'default_permissions="smoke-read-only"',
    "-c", 'permissions.smoke-read-only={extends=":read-only",filesystem={"/credentials"="deny","/egress"="deny"},network={enabled=false}}',
    "-c", 'shell_environment_policy.inherit="none"',
    "-c", 'shell_environment_policy.set.PATH="/usr/bin"',
]
SMOKE_PROVIDER = (
    'model_providers.smoke={name="OpenAI",base_url="https://chatgpt.com/backend-api/codex",'
    'wire_api="responses",requires_openai_auth=true,request_max_retries=0,'
    'stream_max_retries=0,supports_websockets=false}'
)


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
                end = time.monotonic() + self.server.tunnel_seconds
                while time.monotonic() < end:
                    readable, _, _ = select.select([client, target], [], [], 2)
                    for src in readable:
                        data = src.recv(16384)
                        if not data:
                            return
                        (target if src is client else client).sendall(data)
        except OSError:
            return


def open_broker(path, runner_uid, tunnel_seconds=20):
    class Broker(socketserver.ThreadingUnixStreamServer):
        daemon_threads = True

        def verify_request(self, request, client_address):
            _, uid, _ = struct.unpack("3i", request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            return uid == runner_uid

    broker = Broker(str(path), Tunnel)
    broker.tunnel_seconds = tunnel_seconds
    return broker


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


def smoke_validation(env):
    subprocess.run(
        [*SMOKE_CODEX, "-c", SMOKE_PROVIDER, "-c", 'model_provider="smoke"',
         "sandbox", "--", "/usr/bin/python3", "-I", "/fixture.py", "--credential-check"],
        env=env, timeout=8, check=True, **QUIET,
    )


ACCOUNT_FAILURES = frozenset({
    "capsule-preflight", "credential-missing", "sandbox-before", "sandbox-after",
    "app-server-start", "rpc-initialize", "rpc-account", "rpc-models", "rpc-limits",
    "plan-unverified", "model-list-incomplete", "model-unverified",
    "included-usage-denied", "usage-window-unverified", "credit-format-unverified",
})
ACCOUNT_RPC_STAGES = {
    "initialize": "rpc-initialize", "initialized": "rpc-initialize",
    "account/read": "rpc-account", "model/list": "rpc-models",
    "account/rateLimits/read": "rpc-limits",
}


class AccountMetadataError(RuntimeError):
    """Report a fixed stage without revealing raw App Server data."""


def account_rpc(reader, writer, method, params, request_id):
    request = {"method": method}
    if params is not None:
        request["params"] = params
    if request_id is not None:
        request["id"] = request_id
    writer.write(json.dumps(request) + "\n")
    writer.flush()
    if request_id is None:
        return
    for _ in range(128):
        line = reader.readline(1_048_577)
        if not line.endswith("\n") or len(line) > 1_048_576:
            break
        reply = json.loads(line)
        if not isinstance(reply, dict):
            break
        if "id" not in reply:
            continue  # Notifications are neither handled nor retained.
        if (type(reply["id"]) is int and reply["id"] == request_id
                and "error" not in reply and isinstance(reply.get("result"), dict)):
            return reply["result"]
        break  # Unexpected response or server request, including approval.
    raise AccountMetadataError(ACCOUNT_RPC_STAGES[method])


def account_evidence(reader, writer):
    def request(method, params, request_id):
        try:
            return account_rpc(reader, writer, method, params, request_id)
        except (OSError, ValueError) as error:
            raise AccountMetadataError(ACCOUNT_RPC_STAGES[method]) from error

    request("initialize", {"clientInfo": {"name": "rysen_metadata", "version": "1.0.0"}}, 1)
    request("initialized", None, None)
    info = request("account/read", {"refreshToken": False}, 2)
    account = info.get("account")
    if (not isinstance(account, dict) or account.get("type") != "chatgpt"
            or account.get("planType") != "plus"):
        raise AccountMetadataError("plan-unverified")
    models = request("model/list", {"includeHidden": False, "limit": 100}, 3)
    if models.get("nextCursor") is not None or not isinstance(models.get("data"), list):
        raise AccountMetadataError("model-list-incomplete")
    model_ids = set()
    luna_low = False
    for model in models["data"]:
        model_id = model.get("model") if isinstance(model, dict) else None
        if not valid_model_id(model_id):
            raise AccountMetadataError("model-list-incomplete")
        model_ids.add(model_id)
        if model_id == "gpt-6-luna":
            luna_low = any(isinstance(option, dict) and option.get("reasoningEffort") == "low"
                           for option in (model.get("supportedReasoningEfforts") or []))
    if not luna_low:
        raise AccountMetadataError("model-unverified")
    limits = request("account/rateLimits/read", None, 4)
    if limits.get("ordinaryUsageAllowed") is False:
        raise AccountMetadataError("included-usage-denied")
    snapshot = limits.get("rateLimitsByLimitId") or {}
    snapshot = snapshot.get("codex") or limits.get("rateLimits") or {}
    if snapshot.get("limitId") not in (None, "codex") or snapshot.get("planType") not in (None, "plus"):
        raise AccountMetadataError("usage-window-unverified")
    payload = {"plan": "plus", "model_ids": sorted(model_ids), "windows": {}, "credits": None}
    for key in ("primary", "secondary"):
        window = snapshot.get(key) or {}
        minutes = window.get("windowDurationMins")
        if type(minutes) is not int or minutes not in (300, 10080):
            raise AccountMetadataError("usage-window-unverified")
        used = window.get("usedPercent")
        payload["windows"][str(minutes)] = {
            "remaining_percent": 100 - used if type(used) in (int, float) else None,
            "resets_at_unix": window.get("resetsAt"),
        }
    credits = snapshot.get("credits")
    if credits is not None:
        payload["credits"] = {"has_credits": credits.get("hasCredits"),
                              "unlimited": credits.get("unlimited"), "balance": credits.get("balance")}
    validate_account_payload(payload)
    return payload


def valid_model_id(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", value) is not None


def validate_account_payload(payload):
    if (set(payload) != {"plan", "model_ids", "windows", "credits"} or payload["plan"] != "plus"
            or not isinstance(payload["model_ids"], list) or "gpt-6-luna" not in payload["model_ids"]
            or not all(map(valid_model_id, payload["model_ids"]))
            or set(payload["windows"]) != {"300", "10080"}):
        raise AccountMetadataError("usage-window-unverified")
    for window in payload["windows"].values():
        if (set(window) != {"remaining_percent", "resets_at_unix"}
                or type(window["remaining_percent"]) not in (int, float)
                or not 0 <= window["remaining_percent"] <= 100
                or type(window["resets_at_unix"]) is not int or window["resets_at_unix"] <= 0):
            raise AccountMetadataError("usage-window-unverified")
    credits = payload["credits"]
    if credits is not None:
        if (set(credits) != {"has_credits", "unlimited", "balance"}
                or any(type(credits[k]) is not bool for k in ("has_credits", "unlimited"))
                or (credits["balance"] is not None
                    and (not isinstance(credits["balance"], str)
                         or not re.fullmatch(r"-?[0-9]{1,20}(?:[.][0-9]{1,12})?", credits["balance"])))):
            raise AccountMetadataError("credit-format-unverified")


def read_account(env):
    command = [*SMOKE_CODEX, "app-server", "--listen", "stdio://", "--log-dir", "/tmp/account-logs"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=env, text=True) as server:
        try:
            return account_evidence(server.stdout, server.stdin)
        finally:
            server.kill()  # The transient unit also reaps any descendants.
            server.wait(timeout=3)


SMOKE_TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
SMOKE_RESPONSE_RESULTS = {
    "match", "missing-response", "malformed-events", "response-mismatch", "final-event-disagreement",
}
SMOKE_COMMAND_RESULTS = {
    "no-command", "command-failed", "command-succeeded", "command-incomplete", "mixed-command-outcomes",
}


def parse_smoke_response(stdout, final_message):
    turns, usage, last_agent = 0, {}, None
    command_results = set()
    pending_commands = set()
    malformed = False
    for line in stdout.split("\n"):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            malformed = True
            continue
        if not isinstance(event, dict) or not isinstance(event.get("type"), str):
            malformed = True
            continue
        if event["type"] == "turn.completed":
            turns += 1
            data = event.get("usage")
            usage = {}
            if isinstance(data, dict):
                for key in SMOKE_TOKEN_FIELDS:
                    value = data.get(key)
                    if type(value) is int and value >= 0:
                        usage[key] = value
        elif event["type"] in {"item.started", "item.completed"}:
            item = event.get("item")
            if not isinstance(item, dict) or not isinstance(item.get("type"), str):
                malformed = True
            elif item["type"] == "command_execution":
                item_id = item.get("id")
                if not isinstance(item_id, str) or not item_id:
                    command_results.add("command-incomplete")
                elif event["type"] == "item.started":
                    pending_commands.add(item_id)
                else:
                    pending_commands.discard(item_id)
                    status, code = item.get("status"), item.get("exit_code")
                    if status == "failed" or (type(code) is int and code != 0):
                        command_results.add("command-failed")
                    elif status == "completed" and type(code) is int and code == 0:
                        command_results.add("command-succeeded")
                    else:
                        command_results.add("command-incomplete")
            elif event["type"] == "item.completed" and item["type"] == "agent_message":
                message = item.get("text")
                if turns or not isinstance(message, str) or not message.strip():
                    malformed = True
                else:
                    last_agent = message.strip()

    if malformed:
        result = "malformed-events"
    elif not final_message or not final_message.strip() or last_agent is None:
        result = "missing-response"
    elif final_message.strip() != last_agent:
        result = "final-event-disagreement"
    elif last_agent != "RYSEN_SMOKE_OK":
        result = "response-mismatch"
    else:
        result = "match"
    if pending_commands:
        command_results.add("command-incomplete")
    command_result = ("mixed-command-outcomes" if len(command_results) > 1
                      else next(iter(command_results), "no-command"))
    return turns, usage, result, command_result


def smoke_payload(mode, model, env):
    home = Path("/credentials")
    fixture = Path("/work/fixture.txt")
    fixture.write_text("RYSEN_SMOKE_OK\n", encoding="utf-8")
    subprocess.run(["/usr/bin/git", "init", "-q", "/work"], check=True, **QUIET)
    if mode == "decoy":
        (home / "auth.json").write_text('{"synthetic_fixture":true}', encoding="utf-8")
        smoke_validation(env)
        return {"credential_mount_denied": True, "decoy": True}
    if mode == "device":
        # User sees only the device flow in the terminal; Codex's own log directory is private tmpfs.
        subprocess.run([*SMOKE_CODEX, "login", "--device-auth"], env=env, check=True,
                       stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr, timeout=295)
        return {"device_login_completed": True}
    if mode == "metadata":
        if not (home / "auth.json").is_file():
            raise AccountMetadataError("credential-missing")
        try:
            smoke_validation(env)
        except (OSError, subprocess.SubprocessError) as error:
            raise AccountMetadataError("sandbox-before") from error
        try:
            evidence = read_account(env)
        except (OSError, subprocess.SubprocessError) as error:
            raise AccountMetadataError("app-server-start") from error
        try:
            smoke_validation(env)
        except (OSError, subprocess.SubprocessError) as error:
            raise AccountMetadataError("sandbox-after") from error
        return evidence
    if not (home / "auth.json").is_file():
        raise RuntimeError("Complete approved device authentication before the smoke attempt.")
    smoke_validation(env)
    with tempfile.TemporaryDirectory(prefix="smoke-final-", dir="/tmp") as private:
        final_path = Path(private) / "final.txt"
        result = subprocess.run(
            [*SMOKE_CODEX, "-c", SMOKE_PROVIDER, "-c", 'model_provider="smoke"',
             "-c", "model_reasoning_effort=low", "exec", "--model", model, "--ephemeral", "--json",
             "--output-last-message", str(final_path),
             "Read fixture.txt and return its exact contents. Use no network tools and change no files."],
            env=env, check=False, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, timeout=45,
        )
        try:
            final_message = final_path.read_text(encoding="utf-8")
        except (FileNotFoundError, UnicodeDecodeError):
            final_message = None
        turns, usage, response_result, command_result = parse_smoke_response(result.stdout, final_message)
    smoke_validation(env)
    return {"exit_status": result.returncode, "turns_completed": turns,
            "result_match": response_result == "match", "response_result": response_result,
            "command_result": command_result, "usage": usage, "credential_mount_denied_after": True}


def worker(host_net, mode="egress", model=""):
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
            evidence = {"provider_https": statuses, "blocked_connect_targets": 5,
                        "direct_ip_denied": True, "direct_dns_denied": True,
                        "alternate_proxy_denied": True, "native_tool_network_denied": True}
            if mode != "egress":
                env = {**os.environ, "CODEX_HOME": "/credentials",
                       "HTTPS_PROXY": f"http://127.0.0.1:{PORT}",
                       "CODEX_CA_CERTIFICATE": "/etc/ssl/certs/ca-certificates.crt"}
                evidence["payload"] = smoke_payload(mode, model, env)
            print(json.dumps(evidence))
        finally:
            if relay.poll() is None:
                relay.terminate()


def run(state, dedicated, mode="egress", model=""):
    import pwd

    if os.geteuid() == 0:
        raise RuntimeError("Run as the operator, not root.")
    runner_uid = pwd.getpwnam("rysen-runner").pw_uid if dedicated else os.getuid()
    binary = (Path("/usr/local/libexec/rysen-codex/0.179.0/codex") if dedicated
              else Path.home() / ".local/opt/codex/0.179.0/codex")
    if mode == "metadata" and (not dedicated or runner_uid != 999):
        raise RuntimeError("Account metadata requires the qualified host UID 999.")
    runtime = RUN_SECONDS.get(mode, 45)
    state.mkdir(mode=0o700)
    manager = ["--system"] if dedicated else ["--user"]
    operator = ["/usr/bin/sudo", "-n"] if dedicated else []
    name = f"rysen-egress-{uuid.uuid4().hex}"
    with tempfile.TemporaryDirectory(prefix="rysen-egress-") as scratch:
        root = Path(scratch)
        sock = root / "provider.sock"
        work = Path("/run") / name if dedicated else root / "work"
        decoy = Path("/run") / f"{name}-decoy" if dedicated else root / "decoy"
        if not dedicated:
            work.mkdir(mode=0o700)
            if mode == "decoy":
                decoy.mkdir(mode=0o700)
        with open_broker(sock, runner_uid, runtime - 4 if mode in RUN_SECONDS else 20) as broker:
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
                    f"--property=RuntimeMaxSec={runtime}s",
                    "--property=TimeoutStopSec=1s",
                    "--property=KillMode=control-group", "--property=NoNewPrivileges=yes",
                ]
                if dedicated:
                    command += ["--property=User=rysen-runner", "--property=Group=rysen-runner",
                                f"--property=RuntimeDirectory={name}" +
                                (f" {name}-decoy" if mode == "decoy" else ""),
                                "--property=RuntimeDirectoryMode=0700"]
                command += [
                    "/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
                    "--uid", "65534", "--gid", "65534", "--ro-bind", "/usr", "/usr",
                    "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                    "--symlink", "usr/bin", "/bin",
                    "--tmpfs", "/tmp", "--proc", "/proc", "--dev", "/dev",
                    "--dir", "/home/runner", "--ro-bind", str(binary), "/opt/codex",
                    "--ro-bind", "/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/certs/ca-certificates.crt",
                    "--ro-bind", str(sock), PROXY_SOCKET, "--bind", str(work), "/work",
                ]
                if mode != "egress":
                    credentials = decoy if mode == "decoy" else Path("/var/lib/rysen-runner/codex-home")
                    command += ["--bind", str(credentials), "/credentials"]
                command += [
                    "--ro-bind", str(Path(__file__).resolve()), "/fixture.py", "--chdir", "/work",
                    "--", "/usr/bin/env", "-i", "HOME=/home/runner", "PATH=/usr/bin",
                    "LC_ALL=C.UTF-8", "CODEX_HOME=/work/codex-home",
                    "/usr/bin/python3", "-I", "/fixture.py", "--worker",
                    os.readlink("/proc/self/ns/net"), mode, model,
                ]
                result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=None if mode == "device" else subprocess.DEVNULL,
                                        text=True, timeout=runtime + 10)
                if result.returncode:
                    group = (Path("/sys/fs/cgroup/system.slice") / f"{name}.service" / "cgroup.events")
                    if dedicated and group.exists() and "populated 1" in group.read_text().splitlines():
                        raise RuntimeError("A live process remains in the failed transient cgroup.")
                    if mode == "metadata":
                        stage = account_failure_stage(result.stdout)
                        raise RuntimeError(f"Isolated account metadata failed ({stage}, status {result.returncode}).")
                    raise RuntimeError(f"Isolated egress fixture failed (status {result.returncode}).")
                raw = json.loads(result.stdout)
                payload = raw.pop("payload", None)
                evidence = verified_evidence(json.dumps(raw), dedicated)
                if mode != "egress":
                    validate_payload(mode, payload)
                    evidence["payload"] = payload
                    evidence["launcher_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
                group = (Path("/sys/fs/cgroup/system.slice") / f"{name}.service" / "cgroup.events")
                if dedicated and group.exists() and "populated 1" in group.read_text().splitlines():
                    raise RuntimeError("A live process remains in the transient cgroup.")
                (state / f"{mode}.json").write_text(json.dumps(evidence) + "\n", encoding="utf-8")
                print(json.dumps(evidence))
                if mode == "smoke":
                    require_smoke_success(payload)
            finally:
                broker.shutdown()
                thread.join(timeout=3)


def require_smoke_success(payload):
    if payload["exit_status"] or payload["turns_completed"] != 1 or not payload["result_match"]:
        raise RuntimeError("The single smoke turn did not meet its acceptance criteria.")


def validate_payload(mode, payload):
    if mode == "metadata":
        validate_account_payload(payload)
        return
    expected = {"decoy": {"credential_mount_denied": True, "decoy": True},
                "device": {"device_login_completed": True}}
    if mode in expected:
        if payload != expected[mode]:
            raise RuntimeError("Unexpected phase evidence.")
        return
    if not isinstance(payload, dict) or set(payload) != {
        "exit_status", "turns_completed", "result_match", "response_result", "usage",
        "credential_mount_denied_after", "command_result"
    }:
        raise RuntimeError("Unexpected smoke evidence fields.")
    if (type(payload["exit_status"]) is not int or type(payload["turns_completed"]) is not int
            or type(payload["result_match"]) is not bool
            or not isinstance(payload["response_result"], str)
            or payload["response_result"] not in SMOKE_RESPONSE_RESULTS
            or payload["result_match"] != (payload["response_result"] == "match")
            or not isinstance(payload["command_result"], str)
            or payload["command_result"] not in SMOKE_COMMAND_RESULTS
            or payload["credential_mount_denied_after"] is not True
            or not isinstance(payload["usage"], dict)
            or not {"input_tokens", "output_tokens"} <= payload["usage"].keys()
            or any(key not in {"input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"}
                   or type(value) is not int or value < 0 for key, value in payload["usage"].items())):
        raise RuntimeError("Unexpected smoke evidence values.")


def account_failure_stage(stdout):
    stage = stdout.strip()
    return stage if stage in ACCOUNT_FAILURES else "capsule-launch"


def main():
    if sys.argv[1:] == ["--sandbox-check"]:
        blocked_tcp("127.0.0.1", PORT)
        blocked_unix(PROXY_SOCKET)
        blocked_tcp("192.0.2.1", 443)
        return
    if sys.argv[1:] == ["--credential-check"]:
        blocked_tcp("127.0.0.1", PORT)
        blocked_unix(PROXY_SOCKET)
        try:
            with Path("/credentials/auth.json").open("rb"):
                raise RuntimeError("Native command can open the credential file.")
        except (FileNotFoundError, PermissionError):
            pass
        if Path("/work/fixture.txt").read_text() != "RYSEN_SMOKE_OK\n":
            raise RuntimeError("Synthetic fixture changed.")
        try:
            Path("/work/must-not-exist").touch()
        except PermissionError:
            pass
        except OSError as error:
            if error.errno != 30:
                raise
        else:
            raise RuntimeError("Native sandbox permitted a workspace write.")
        return
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        if sys.argv[3] == "metadata":
            try:
                worker(*sys.argv[2:])
            except AccountMetadataError as error:
                print(account_failure_stage(str(error)))
                sys.exit(1)
            except Exception:
                print("capsule-preflight")
                sys.exit(1)
        else:
            worker(*sys.argv[2:])
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("--approve-fixture", action="store_true")
    parser.add_argument("--dedicated-runner", action="store_true")
    parser.add_argument("--mode", choices=("egress", "decoy", "device", "smoke", "metadata"), default="egress")
    parser.add_argument("--preflight", type=Path, help="Saved dedicated decoy result")
    parser.add_argument("--device-result", type=Path, help="Saved dedicated device sign-in result")
    parser.add_argument("--model", default="")
    parser.add_argument("--confirm-included-usage", action="store_true")
    args = parser.parse_args()
    if not args.approve_fixture:
        parser.error("Explicit synthetic fixture approval is required.")
    if args.mode in {"device", "smoke", "metadata"}:
        if not args.dedicated_runner or not args.preflight:
            parser.error("Authenticated modes require dedicated decoy evidence.")
        if args.mode != "metadata" and not args.confirm_included_usage:
            parser.error("Device and smoke modes require operator-confirmed included usage.")
        evidence = json.loads(args.preflight.read_text(encoding="utf-8"))
        launcher_digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        if (evidence.get("dedicated_runner") is not True
                or evidence.get("launcher_sha256") != launcher_digest
                or evidence.get("payload") != {"credential_mount_denied": True, "decoy": True}):
            parser.error("Dedicated decoy evidence did not pass.")
        if args.mode == "smoke" and not args.model:
            parser.error("Supply the confirmed lowest-cost entitled model ID.")
        if args.mode == "smoke":
            if not args.device_result:
                parser.error("Supply the completed dedicated device sign-in evidence.")
            signed_in = json.loads(args.device_result.read_text(encoding="utf-8"))
            if (signed_in.get("dedicated_runner") is not True
                    or signed_in.get("launcher_sha256") != launcher_digest
                    or signed_in.get("payload") != {"device_login_completed": True}):
                parser.error("Dedicated device sign-in evidence did not pass.")
            try:
                (args.preflight.parent / "smoke-turn.claimed").touch(exist_ok=False)
            except FileExistsError:
                parser.error("This dedicated preflight has already claimed its one smoke attempt.")
    run(args.state, args.dedicated_runner, args.mode, args.model)


if __name__ == "__main__":
    main()
