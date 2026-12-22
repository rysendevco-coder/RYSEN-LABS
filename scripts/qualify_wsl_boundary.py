"""Qualify an offline Bubblewrap and systemd adapter with synthetic fixtures."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid


WORKER = """
import os, pathlib, signal, sys, time
paths = sys.argv[1:]
if set(os.environ) != {"HOME", "PATH", "LC_ALL"}:
    sys.exit(30)
for path in paths:
    try:
        with open(path, "rb"):
            sys.exit(31)
    except (FileNotFoundError, PermissionError):
        pass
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


def probe(state, scenario, windows_fixture):
    # No credential, arbitrary worker, or model invocation is accepted here.
    if scenario not in {"timeout", "stop", "interrupt"}:
        raise ValueError("Unknown synthetic probe scenario.")
    unit = f"rysen-fixture-{uuid.uuid4().hex}.service"
    with tempfile.TemporaryDirectory(prefix="rysen-boundary-") as tmp:
        scratch = Path(tmp)
        work = scratch / "work"
        work.mkdir()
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
            "--ro-bind", "/usr", "/usr",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--proc", "/proc", "--dev", "/dev", "--dir", "/home/runner",
            "--bind", str(work), "/work", "--chdir", "/work", "--",
            "/usr/bin/env", "-i", "HOME=/home/runner", "PATH=/usr/bin", "LC_ALL=C.UTF-8",
            "/usr/bin/python3", "-I", "-c", WORKER, *map(str, paths),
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
                if scenario == "stop":
                    (work / "STOP").touch()
                if (work / "STOP").exists():
                    subprocess.run(["systemctl", "--user", "stop", unit], check=True,
                                   timeout=6, **QUIET)
                elif scenario == "interrupt":
                    raise KeyboardInterrupt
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
        events = Path("/sys/fs/cgroup") / group.lstrip("/") / "cgroup.events"
        try:
            if "populated 1" in events.read_text().splitlines():
                raise RuntimeError("Transient unit still has live descendants.")
        except FileNotFoundError:
            pass
    with (state / "qualification.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps({"scenario": scenario, "result": "passed",
                              "synthetic_paths_denied": 4}) + "\n")
        log.flush()
        os.fsync(log.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("--approve-fixture", action="store_true")
    args = parser.parse_args()
    if not args.approve_fixture:
        parser.error("Synthetic fixture approval is required.")
    if not str(args.state.resolve()).startswith("/mnt/c/"):
        parser.error("Use an isolated Windows-backed scratch directory for the fixture.")
    args.state.mkdir()
    fixture = args.state / "windows-credential-synthetic"
    fixture.write_text("synthetic", encoding="utf-8")
    for scenario in ("timeout", "stop", "interrupt"):
        probe(args.state, scenario, fixture)


if __name__ == "__main__":
    main()
