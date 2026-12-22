"""Qualify an offline Bubblewrap and systemd adapter with synthetic fixtures."""

import argparse
import json
import os
from pathlib import Path
import pwd
import subprocess
import tempfile
import time
import uuid


WORKER = r"""
import os, pathlib, signal, subprocess, sys, time
host_net, require_native_sandbox, *paths = sys.argv[1:]
if set(os.environ) != {"HOME", "PATH", "LC_ALL", "CODEX_HOME"}:
    sys.exit(30)
if os.getuid() != 65534 or os.getgid() != 65534:
    sys.exit(32)
if os.readlink("/proc/self/ns/net") == host_net or len(pathlib.Path("/proc/net/route").read_text().splitlines()) != 1:
    sys.exit(33)
home = pathlib.Path(os.environ["CODEX_HOME"])
home.mkdir(mode=0o700, exist_ok=True)
if list(home.iterdir()):
    sys.exit(34)
for path in paths:
    try:
        with open(path, "rb"):
            sys.exit(31)
    except (FileNotFoundError, PermissionError):
        pass
cli = "/opt/codex"
help_text = subprocess.check_output(
    [cli, "--ask-for-approval", "never", "-c", "model_reasoning_effort=low",
     "exec", "--sandbox", "read-only", "--model", "synthetic-unavailable",
     "--json", "--help"], text=True, stderr=subprocess.DEVNULL, timeout=2
)
if not all(flag in help_text for flag in ("--sandbox", "--json", "--model")):
    sys.exit(35)
if require_native_sandbox == "yes":
    pathlib.Path("/work/readable").write_text("synthetic", encoding="utf-8")
    native_probe = '''
import errno, os, pathlib, sys
assert "RYSEN_SYNTHETIC_AUTH" not in os.environ
assert pathlib.Path("/work/readable").read_text() == "synthetic"
for name in sys.argv[1:]:
    try:
        with open(name, "rb"):
            raise SystemExit(31)
    except (FileNotFoundError, PermissionError):
        pass
try:
    pathlib.Path("/work/must-not-exist").touch()
except OSError as error:
    assert error.errno in (errno.EACCES, errno.EPERM, errno.EROFS)
else:
    raise SystemExit(36)
'''
    check = subprocess.run(
        [cli, "-a", "never", "-c", "sandbox_mode=read-only", "sandbox", "--",
         "/usr/bin/python3", "-I", "-c", native_probe, *paths],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2
    )
    if check.returncode or pathlib.Path("/work/must-not-exist").exists():
        sys.exit(36)
    synthetic_auth = home / "synthetic-auth-fixture"
    synthetic_auth.write_text("synthetic", encoding="utf-8")
    (home / "config.toml").write_text(
        'default_permissions = "runner-read-only"\n'
        '[permissions.runner-read-only]\n'
        'extends = ":read-only"\n'
        '[permissions.runner-read-only.filesystem]\n'
        '"/work/codex-home/synthetic-auth-fixture" = "deny"\n',
        encoding="utf-8",
    )
    with subprocess.Popen(
        ["/usr/bin/python3", "-I", "-c",
         "import os,pathlib,time; assert os.environ['RYSEN_SYNTHETIC_AUTH']=='synthetic'; "
         "pathlib.Path('/work/decoy-ready').touch(); time.sleep(5)"],
        env={"RYSEN_SYNTHETIC_AUTH": "synthetic"},
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ) as credential_process:
        try:
            metadata = f"/proc/{credential_process.pid}/environ"
            deadline = time.monotonic() + 1
            while not pathlib.Path("/work/decoy-ready").is_file():
                if credential_process.poll() is not None or time.monotonic() >= deadline:
                    sys.exit(38)
                time.sleep(0.01)
            protected = subprocess.run(
                [cli, "-a", "never", "sandbox", "--", "/usr/bin/python3", "-I", "-c",
                 native_probe, *paths, str(synthetic_auth), metadata],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2,
            )
        finally:
            credential_process.terminate()
    if protected.returncode or pathlib.Path("/work/must-not-exist").exists():
        sys.exit(37)
signal.signal(signal.SIGTERM, signal.SIG_IGN)
if os.fork() == 0:
    os.setsid()
    while True:
        time.sleep(1)
pathlib.Path("/work/ready").touch()
print("synthetic private output", flush=True)
while True:
    time.sleep(1)
"""
QUIET = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
             stderr=subprocess.DEVNULL)


def preflight_category(output):
    output = output.lower()
    for pattern, category in (
        (b"no permissions to create a new namespace", "user-namespace-denied"),
        (b"failed to create user namespace", "user-namespace-denied"),
        (b"creating new namespace failed", "user-namespace-denied"),
        (b"failed to setup uid map", "namespace-uid-map"),
        (b"failed to setup gid map", "namespace-gid-map"),
        (b"setting up uid map", "namespace-uid-map"),
        (b"setting up gid map", "namespace-gid-map"),
        (b"permissionerror", "fixture-filesystem-permission"),
        (b"failed to mount", "namespace-mount-failed"),
        (b"timeout expired", "native-command-timeout"),
        (b"timed out", "native-command-timeout"),
        (b"returned non-zero exit status", "native-help-failed"),
        (b"permission denied", "access-denied"),
        (b"operation not permitted", "operation-not-permitted"),
        (b"no such file or directory", "runtime-path-missing"),
    ):
        if pattern in output:
            return category
    return "unclassified"


def probe(state, scenario, windows_fixture, require_native_sandbox, dedicated=False,
          diagnose=False):
    # No credential, arbitrary worker, or model invocation is accepted here.
    if scenario not in {"timeout", "stop", "interrupt", "launcher-killed"}:
        raise ValueError("Unknown synthetic probe scenario.")
    binary = (Path("/usr/local/libexec/rysen-codex/0.179.0/codex") if dedicated
              else Path.home() / ".local/opt/codex/0.179.0/codex")
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise RuntimeError("Pinned native executable is unavailable.")
    runtime_name = f"rysen-fixture-{uuid.uuid4().hex}"
    unit = runtime_name + ".service"
    manager = ["/usr/bin/systemctl", "--system" if dedicated else "--user"]
    operator = ["/usr/bin/sudo", "-n"] if dedicated else []
    with tempfile.TemporaryDirectory(prefix="rysen-boundary-") as tmp:
        scratch = Path(tmp)
        work = Path("/run") / runtime_name if dedicated else scratch / "work"
        if not dedicated:
            work.mkdir()
        stop = scratch / "STOP"
        paths = [windows_fixture]
        for fixture_name in ("unrelated-wsl", "ssh", "product-write"):
            path = scratch / fixture_name / "synthetic"
            path.parent.mkdir()
            path.write_text("synthetic", encoding="utf-8")
            paths.append(path)
        # Verify every negative control exists before hiding it from the worker.
        if any(not path.is_file() or not os.access(path, os.R_OK) for path in paths):
            raise RuntimeError("Synthetic fixtures unavailable.")
        command = [
            *operator, "/usr/bin/systemd-run", "--system" if dedicated else "--user",
            "--wait", "--quiet", f"--unit={unit}",
            "--property=RuntimeMaxSec=3s", "--property=TimeoutStopSec=1s",
            "--property=KillMode=control-group", "--property=NoNewPrivileges=yes",
        ]
        command += (["--pipe"] if diagnose else
                    ["--property=StandardOutput=null", "--property=StandardError=null"])
        if dedicated:
            command += ["--property=User=rysen-runner", "--property=Group=rysen-runner",
                        f"--property=RuntimeDirectory={runtime_name}",
                        "--property=RuntimeDirectoryMode=0755"]
        command += [
            "/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
            "--uid", "65534", "--gid", "65534",
            "--ro-bind", "/usr", "/usr",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            # Nested Bubblewrap needs scratch for its mount setup. Never bind the host /tmp.
            "--tmpfs", "/tmp",
            "--proc", "/proc", "--dev", "/dev", "--dir", "/home/runner",
            "--ro-bind", str(binary), "/opt/codex",
            "--bind", str(work), "/work", "--chdir", "/work", "--",
            "/usr/bin/env", "-i", "HOME=/home/runner", "PATH=/usr/bin", "LC_ALL=C.UTF-8",
            "CODEX_HOME=/work/codex-home", "/usr/bin/python3", "-I", "-c", WORKER,
            os.readlink("/proc/self/ns/net"), "yes" if require_native_sandbox else "no",
            *map(str, paths),
        ]
        streams = (dict(stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT) if diagnose else QUIET)
        with subprocess.Popen(command, **streams) as launcher:
            try:
                deadline = time.monotonic() + 6
                while not (work / "ready").exists():
                    if launcher.poll() is not None or time.monotonic() >= deadline:
                        status = subprocess.check_output(
                            [*manager, "show", unit,
                             "--property=ExecMainStatus", "--value"], text=True, timeout=4
                        ).strip()
                        category = ""
                        if diagnose and launcher.poll() is not None:
                            try:
                                output, _ = launcher.communicate(timeout=1)
                                category = f", {preflight_category(output)}"
                            except subprocess.TimeoutExpired:
                                category = ", output-unavailable"
                        raise RuntimeError(
                            f"Isolation preflight failed (worker status {int(status)}{category})."
                        )
                    time.sleep(0.02)
                group = subprocess.check_output(
                    [*manager, "show", unit,
                     "--property=ControlGroup", "--value"], text=True, timeout=4
                ).strip()
                if not group.startswith("/"):
                    raise RuntimeError("Expected a dedicated cgroup.")
                if dedicated and work.stat().st_uid != pwd.getpwnam("rysen-runner").pw_uid:
                    raise RuntimeError("Runtime directory is not owned by the dedicated runner.")
                events = Path("/sys/fs/cgroup") / group.lstrip("/") / "cgroup.events"
                if scenario == "stop":
                    stop.touch()
                if stop.exists():
                    subprocess.run([*operator, *manager, "stop", unit], check=True,
                                   timeout=6, **QUIET)
                elif scenario == "interrupt":
                    raise KeyboardInterrupt
                elif scenario == "launcher-killed":
                    try:
                        launcher.kill()
                    except PermissionError:
                        subprocess.run([*operator, "/usr/bin/kill", "-KILL", str(launcher.pid)],
                                       check=True, timeout=3, **QUIET)
                    launcher.wait(timeout=3)
                    deadline = time.monotonic() + 8
                    while populated(events):
                        if time.monotonic() >= deadline:
                            raise RuntimeError("Detached launcher left a live cgroup.")
                        time.sleep(0.05)
                launcher.wait(timeout=8)
                result = subprocess.check_output(
                    [*manager, "show", unit, "--property=Result", "--value"],
                    text=True, timeout=4,
                ).strip()
                if scenario == "timeout" and result != "timeout":
                    raise RuntimeError("Transient unit did not report a timeout.")
            except KeyboardInterrupt:
                if scenario != "interrupt":
                    raise
            finally:
                cleanup = subprocess.run([*operator, *manager, "stop", unit],
                                         timeout=6, **QUIET)
                # systemd can unload a transient unit once it has stopped.
                if cleanup.returncode not in {0, 5}:
                    raise RuntimeError("Transient unit cleanup failed.")
                launcher.wait(timeout=6)
        active = subprocess.check_output(
            [*manager, "show", unit, "--property=ActiveState", "--value"],
            text=True, timeout=4,
        ).strip()
        if active not in {"inactive", "failed"}:
            raise RuntimeError("Transient unit did not stop.")
        if populated(events):
            raise RuntimeError("Transient unit still has live descendants.")
    with (state / "qualification.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps({"scenario": scenario, "result": "passed",
                              "synthetic_paths_denied": 5 if require_native_sandbox else 4,
                              "native_sandbox_required": require_native_sandbox,
                              "synthetic_process_metadata_denied": require_native_sandbox,
                              "dedicated_runner": dedicated}) + "\n")
        log.flush()
        os.fsync(log.fileno())


def populated(events):
    try:
        return "populated 1" in events.read_text().splitlines()
    except FileNotFoundError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("--approve-fixture", action="store_true")
    parser.add_argument("--require-native-sandbox", action="store_true",
                        help="Also require Codex's nested read-only write-denial test")
    parser.add_argument("--dedicated-runner", action="store_true",
                        help="Use the provisioned system account from an operator sudo session")
    parser.add_argument("--diagnose", action="store_true",
                        help="Classify first synthetic preflight failure without emitting raw output")
    args = parser.parse_args()
    if not args.approve_fixture:
        parser.error("Synthetic fixture approval is required.")
    if args.dedicated_runner and (os.geteuid() == 0 or not args.require_native_sandbox):
        parser.error("Run as the operator with cached sudo and require the native sandbox.")
    if not str(args.state.resolve()).startswith("/mnt/c/"):
        parser.error("Use an isolated Windows-backed scratch directory for the fixture.")
    try:
        args.state.mkdir()
    except FileExistsError:
        parser.error("The original task claim already exists. Review it before assigning a new ID.")
    fixture = args.state / "windows-credential-synthetic"
    fixture.write_text("synthetic", encoding="utf-8")
    scenarios = ("timeout",) if args.diagnose else ("timeout", "stop", "interrupt", "launcher-killed")
    for scenario in scenarios:
        probe(args.state, scenario, fixture, args.require_native_sandbox, args.dedicated_runner,
              args.diagnose)


if __name__ == "__main__":
    main()
