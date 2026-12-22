"""Exercise Linux process-group cleanup with a fixed, credential-free worker."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time


WORKER = """
import os, pathlib, signal, sys, time
assert set(os.environ) <= {"HOME", "PATH", "LANG", "LC_CTYPE"}
assert pathlib.Path.home() == pathlib.Path.cwd()
print("synthetic-private-output", flush=True)
print("synthetic-private-error", file=sys.stderr, flush=True)
signal.signal(signal.SIGTERM, signal.SIG_IGN)
child = os.fork()
if child:
    pathlib.Path("child.pid").write_text(str(child))
while True:
    time.sleep(1)
"""


def live(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def run_probe(trigger):
    with tempfile.TemporaryDirectory(prefix="rysen-wsl-probe-") as scratch:
        root = Path(scratch)
        with subprocess.Popen(
            [sys.executable, "-I", "-c", WORKER],
            cwd=root,
            env={"HOME": scratch, "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        ) as worker:
            try:
                deadline = time.monotonic() + 3
                pid_file = root / "child.pid"
                while not pid_file.exists() or not pid_file.stat().st_size:
                    if worker.poll() is not None or time.monotonic() >= deadline:
                        raise RuntimeError("Synthetic child did not start.")
                    time.sleep(0.01)
                child = int(pid_file.read_text())
                if os.getpgid(child) != worker.pid or not live(child):
                    raise RuntimeError("Synthetic child is outside the expected process group.")
                if trigger == "stop":
                    (root / "STOP").touch()
                deadline = time.monotonic() + 0.1
                while not (root / "STOP").exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                if trigger == "interrupt":
                    raise KeyboardInterrupt
            except KeyboardInterrupt:
                if trigger != "interrupt":
                    raise
            finally:
                try:
                    os.killpg(worker.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                worker.wait(timeout=3)
            deadline = time.monotonic() + 3
            while live(child):
                if time.monotonic() >= deadline:
                    raise RuntimeError("Synthetic descendant survived cleanup.")
                time.sleep(0.01)
        print(f"{trigger}: worker and descendant terminated; environment allowlist passed")


def run_cgroup_probe():
    with tempfile.TemporaryDirectory(prefix="rysen-cgroup-probe-") as scratch:
        child_path = Path(scratch) / "child.pid"
        worker = (
            "import os, pathlib, signal, sys, time\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "if os.fork() == 0:\n"
            "    os.setsid()\n"
            "    pathlib.Path(sys.argv[1]).write_text(str(os.getpid()))\n"
            "while True: time.sleep(1)\n"
        )
        result = subprocess.run(
            ["systemd-run", "--user", "--wait", "--collect", "--quiet",
             "--property=RuntimeMaxSec=2s", "--property=TimeoutStopSec=1s",
             "--property=KillMode=control-group", "/usr/bin/env", "-i",
             sys.executable, "-I", "-c", worker, str(child_path)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=10, check=False,
        )
        if result.returncode == 0 or not child_path.is_file():
            raise RuntimeError("Transient unit did not start and reach its runtime limit.")
        child = int(child_path.read_text())
        deadline = time.monotonic() + 3
        while live(child):
            if time.monotonic() >= deadline:
                raise RuntimeError("Detached synthetic descendant survived cgroup cleanup.")
            time.sleep(0.01)
        print("cgroup timeout: detached descendant terminated")


if __name__ == "__main__":
    if sys.platform != "linux":
        sys.exit("This probe requires Linux /proc and POSIX process groups.")
    for scenario in ("timeout", "stop", "interrupt"):
        run_probe(scenario)
    if "--cgroup" in sys.argv[1:]:
        run_cgroup_probe()
