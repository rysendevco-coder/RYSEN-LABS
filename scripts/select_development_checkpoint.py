"""Recommend a supervised checkpoint from the local framework roadmap."""

from dataclasses import dataclass
from graphlib import TopologicalSorter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- supervised-queue:start -->"
END = "<!-- supervised-queue:end -->"
HEADER = (
    "ID", "Project", "State", "Priority", "Depends on", "Hold",
    "Checkpoint and business value",
)
IDENTIFIER = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Checkpoint:
    id: str
    project: str
    state: str
    priority: int
    dependencies: tuple[str, ...]
    hold: str
    description: str


def columns(line):
    if not line.startswith("|") or not line.endswith("|"):
        raise ValueError("Expected a queue table row")
    return tuple(part.strip() for part in line[1:-1].split("|"))


def read_queue(roadmap):
    if roadmap.count(START) != 1 or roadmap.count(END) != 1:
        raise ValueError("Expected exactly one supervised queue")
    block, end, _ = roadmap.split(START)[1].partition(END)
    if not end:
        raise ValueError("Queue markers are out of order")
    lines = block.strip().splitlines()
    if len(lines) < 3 or columns(lines[0]) != HEADER:
        raise ValueError("Expected a queue table with checkpoint rows")
    if columns(lines[1]) != ("---",) * len(HEADER):
        raise ValueError("Invalid queue table separator")

    queue = {}
    for line in lines[2:]:
        task_id, project, state, priority, depends, hold, description = columns(line)
        if not IDENTIFIER.fullmatch(task_id) or not IDENTIFIER.fullmatch(project):
            raise ValueError("Invalid checkpoint or project identifier")
        if task_id in queue:
            raise ValueError(f"Duplicate checkpoint {task_id}")
        if state not in {"open", "done"} or not re.fullmatch(r"[1-9][0-9]*", priority):
            raise ValueError(f"Invalid state or priority for {task_id}")
        if not depends or not hold or not description or (state == "done" and hold != "-"):
            raise ValueError(f"Incomplete or contradictory fields for {task_id}")
        dependencies = () if depends == "-" else tuple(part.strip() for part in depends.split(","))
        queue[task_id] = Checkpoint(
            task_id, project, state, int(priority), dependencies,
            "" if hold == "-" else hold, description,
        )

    for task in queue.values():
        for dependency in task.dependencies:
            if dependency not in queue:
                raise ValueError(f"{task.id} has unknown dependency {dependency}")
            if task.state == "done" and queue[dependency].state != "done":
                raise ValueError(f"{task.id} is done with unfinished dependency {dependency}")
    tuple(TopologicalSorter({task.id: task.dependencies for task in queue.values()}).static_order())
    return queue


def classify(queue):
    eligible = []
    blocked = []
    for task in sorted(queue.values(), key=lambda task: (task.priority, task.id)):
        if task.state == "done":
            continue
        pending = [item for item in task.dependencies if queue[item].state != "done"]
        if pending or task.hold:
            blocked.append((task, pending))
        else:
            eligible.append(task)
    return eligible, blocked


def main():
    try:
        queue = read_queue((ROOT / "docs/FRAMEWORK_ROADMAP.md").read_text(encoding="utf-8"))
        eligible, blocked = classify(queue)
    except (OSError, ValueError) as exc:
        print(f"Queue invalid: {exc}", file=sys.stderr)
        return 1
    if eligible:
        first, *other = eligible
        print(f"Next supervised checkpoint: {first.id} ({first.project})")
        print(first.description)
        if other:
            print("Also eligible: " + ", ".join(task.id for task in other))
    else:
        print("No eligible supervised checkpoint.")
    for task, pending in blocked:
        reasons = ["waiting for " + ", ".join(pending)] if pending else []
        if task.hold:
            reasons.append(task.hold)
        print(f"Held {task.id}: " + " | ".join(reasons))
    return 0


if __name__ == "__main__":
    sys.exit(main())
