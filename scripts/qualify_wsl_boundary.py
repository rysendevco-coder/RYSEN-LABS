"""Qualify an offline Bubblewrap and systemd adapter with synthetic fixtures."""

import argparse
import json
import os
from pathlib import Path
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
import errno, pathlib, sys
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
    protected = subprocess.run(
        [cli, "-a", "never", "sandbox", "--", "/usr/bin/python3", "-I", "-c",
         native_probe, *paths, str(synthetic_auth)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2,
    )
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


def probe(state, scenario, windows_fixture, require_native_sandbox):
    # No credential, arbitrary worker, or model invocation is accepted here.
    if scenario not in {"timeout", "stop", "interrupt", "launcher-killed"}:
        raise ValueError("Unknown synthetic probe scenario.")
    binary = Path.home() / ".local/opt/codex/0.179.0/codex"
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise RuntimeError("Pinned native executable is unavailable.")
    unit = f"rysen-fixture-{uuid.uuid4().hex}.service"
    with tempfile.TemporaryDirectory(prefix="rysen-boundary-") as tmp:
        scratch = Path(tmp)
        work = scratch / "work"
        work.mkdir()
        (work / "codex-home").mkdir(mode=0o700)
        paths = [windows_fixture]
        for name in ("unrelated-wsl", "ssh", "product-write"):
            path = scratch / name / "synthetic"
            path.parent.mkdir()
            path.write_text("synthetic", encoding="utf-8")
            paths.append(path)
        # Verify every negative control exists before hiding it from the worker.
        if any(not path.is_file() or not os.access(path, os.R_OK) for path in paths):
            raise RuntimeError("Synthetic fixtures unavailable.")
        command = [
            "systemd-run", "--user", "--wait", "--quiet", f"--unit={unit}",
            "--property=RuntimeMaxSec=3s", "--property=TimeoutStopSec=1s",
            "--property=KillMode=control-group", "--property=NoNewPrivileges=yes",
            "--property=StandardOutput=null", "--property=StandardError=null",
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
        with subprocess.Popen(command, **QUIET) as launcher:
            try:
                deadline = time.monotonic() + 6
                while not (work / "ready").exists():
                    if launcher.poll() is not None or time.monotonic() >= deadline:
                        status = subprocess.check_output(
                            ["systemctl", "--user", "show", unit,
                             "--property=ExecMainStatus", "--value"], text=True, timeout=4
                        ).strip()
                        raise RuntimeError(f"Isolation preflight failed (worker status {int(status)}).")
                    time.sleep(0.02)
                group = subprocess.check_output(
                    ["systemctl", "--user", "show", unit,
                     "--property=ControlGroup", "--value"], text=True, timeout=4
                ).strip()
                if not group.startswith("/"):
                    raise RuntimeError("Expected a dedicated cgroup.")
                events = Path("/sys/fs/cgroup") / group.lstrip("/") / "cgroup.events"
                if scenario == "stop":
                    (work / "STOP").touch()
                if (work / "STOP").exists():
                    subprocess.run(["systemctl", "--user", "stop", unit], check=True,
                                   timeout=6, **QUIET)
                elif scenario == "interrupt":
                    raise KeyboardInterrupt
                elif scenario == "launcher-killed":
                    launcher.kill()
                    launcher.wait(timeout=3)
                    deadline = time.monotonic() + 8
                    while populated(events):
                        if time.monotonic() >= deadline:
                            raise RuntimeError("Detached launcher left a live cgroup.")
                        time.sleep(0.05)
                launcher.wait(timeout=8)
                result = subprocess.check_output(
                    ["systemctl", "--user", "show", unit, "--property=Result", "--value"],
                    text=True, timeout=4,
                ).strip()
                if scenario == "timeout" and result != "timeout":
                    raise RuntimeError("Transient unit did not report a timeout.")
            except KeyboardInterrupt:
                if scenario != "interrupt":
                    raise
            finally:
                cleanup = subprocess.run(["systemctl", "--user", "stop", unit],
                                         timeout=6, **QUIET)
                # systemd can unload a transient unit once it has stopped.
                if cleanup.returncode not in {0, 5}:
                    raise RuntimeError("Transient unit cleanup failed.")
                launcher.wait(timeout=6)
        active = subprocess.check_output(
            ["systemctl", "--user", "show", unit, "--property=ActiveState", "--value"],
            text=True, timeout=4,
        ).strip()
        if active not in {"inactive", "failed"}:
            raise RuntimeError("Transient unit did not stop.")
        if populated(events):
            raise RuntimeError("Transient unit still has live descendants.")
    with (state / "qualification.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps({"scenario": scenario, "result": "passed",
                              "synthetic_paths_denied": 5 if require_native_sandbox else 4,
                              "native_sandbox_required": require_native_sandbox}) + "\n")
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
    args = parser.parse_args()
    if not args.approve_fixture:
        parser.error("Synthetic fixture approval is required.")
    if not str(args.state.resolve()).startswith("/mnt/c/"):
        parser.error("Use an isolated Windows-backed scratch directory for the fixture.")
    try:
        args.state.mkdir()
    except FileExistsError:
        parser.error("The original task claim already exists. Review it before assigning a new ID.")
    fixture = args.state / "windows-credential-synthetic"
    fixture.write_text("synthetic", encoding="utf-8")
    for scenario in ("timeout", "stop", "interrupt", "launcher-killed"):
        probe(args.state, scenario, fixture, args.require_native_sandbox)


if __name__ == "__main__":
    main()
