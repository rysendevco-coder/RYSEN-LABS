"""Run an offline scheduling fixture. No model calls or product writes."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


def record(log, event, **fields):
    with log.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"time": time.time(), "event": event, **fields}) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def run(root, task, *, approved=False, checkpoints=2, seconds=60, fixture_delay=0):
    if not approved or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", task):
        raise ValueError("Explicit fixture approval and a valid task ID are required.")
    if not 1 <= checkpoints <= 2 or not 0 < seconds <= 3600:
        raise ValueError("Use one or two checkpoints and a timeout of up to 3600 seconds.")
    root.mkdir(parents=True, exist_ok=True)
    stop = root / "STOP"
    lock = root / "active"
    if stop.exists():
        return "stopped"
    try:
        lock.mkdir()
    except FileExistsError:
        return "locked"
    release = False
    try:
        runs = root / "runs"
        runs.mkdir(exist_ok=True)
        claim = runs / task
        try:
            claim.mkdir()
        except FileExistsError:
            release = True
            return "duplicate"
        log = claim / "events.jsonl"
        workspace = claim / "workspace"
        workspace.mkdir()
        record(log, "started", task=task, pid=os.getpid(), checkpoints=checkpoints)
        deadline = time.monotonic() + seconds
        outcome = "completed"
        for index in range(1, checkpoints + 1):
            if stop.exists() or time.monotonic() >= deadline:
                outcome = "stopped" if stop.exists() else "timed_out"
                break
            # Fixed leaf process. Live runners need verified process-tree containment.
            with (claim / f"checkpoint-{index}.txt").open("wb") as output:
                with subprocess.Popen(
                    [sys.executable, "-I", "-c",
                     "import sys,time; time.sleep(float(sys.argv[1])); print('fixture-ok')",
                     str(fixture_delay)],
                    cwd=workspace, stdin=subprocess.DEVNULL,
                    stdout=output, stderr=subprocess.STDOUT,
                ) as child:
                    try:
                        record(log, "worker_started", worker_pid=child.pid, checkpoint=index)
                        while child.poll() is None:
                            if stop.exists() or time.monotonic() >= deadline:
                                outcome = "stopped" if stop.exists() else "timed_out"
                                break
                            time.sleep(0.02)
                    finally:
                        if child.poll() is None:
                            child.kill()
                            child.wait()
                output.flush()
                os.fsync(output.fileno())
            if outcome != "completed":
                break
            if stop.exists() or time.monotonic() >= deadline:
                outcome = "stopped" if stop.exists() else "timed_out"
                break
            if child.returncode:
                outcome = "failed"
                break
            record(log, "checkpoint", number=index)
        record(log, outcome)
        release = True
        return outcome
    finally:
        if release:
            lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state_dir", type=Path, help="Dedicated local rehearsal state directory")
    parser.add_argument("task")
    parser.add_argument("--approve-fixture", action="store_true")
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--checkpoints", type=int, default=2)
    args = parser.parse_args()
    try:
        outcome = run(args.state_dir, args.task, approved=args.approve_fixture,
                      seconds=args.seconds, checkpoints=args.checkpoints)
    except ValueError as exc:
        parser.error(str(exc))
    print(outcome)
    return 0 if outcome == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
