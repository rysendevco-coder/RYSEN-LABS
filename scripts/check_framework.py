"""Check tracked Markdown file links and Codex agent configuration offline."""

from pathlib import Path
import re
import subprocess
import sys
import tomllib
from urllib.parse import unquote, urlsplit

ROLES = ("backend-engineer", "deployment-engineer", "flutter-engineer",
         "orchestrator", "reviewer")
LINK = re.compile(r"\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")


def check(root, markdown_files):
    errors = []
    for role in ROLES:
        for name in (f"agents/{role}.md", f".codex/agents/{role}.toml"):
            if not (root / name).is_file():
                errors.append(f"{name}: required role file missing")
    for path in sorted((root / ".codex").glob("**/*.toml")):
        try:
            with path.open("rb") as config:
                tomllib.load(config)
        except (ValueError, OSError) as exc:
            errors.append(f"{path.relative_to(root)}: {exc}")
    for name in markdown_files:
        document = root / name
        if not document.is_file():
            errors.append(f"{name}: tracked Markdown file missing")
            continue
        fence = None
        for number, line in enumerate(document.read_text(encoding="utf-8-sig").splitlines(), 1):
            marker = re.match(r"^ {0,3}([~]{3,}|[\x60]{3,})(.*)$", line)
            if marker:
                run, suffix = marker.groups()
                if fence is None:
                    fence = run
                elif run.startswith(fence) and not suffix.strip():
                    fence = None
                continue
            if fence:
                continue
            for match in LINK.finditer(line):
                destination = match.group(1) or match.group(2)
                if destination.startswith(("#", "/", "//")) or re.match(r"^[a-zA-Z][\w+.-]*:", destination):
                    continue
                target = unquote(urlsplit(destination).path)
                if target and not (document.parent / target).exists():
                    errors.append(f"{name}:{number}: missing link target {destination}")
    return errors


def main():
    root = Path(__file__).resolve().parents[1]
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.md"], cwd=root
    ).decode("utf-8").split("\0")
    errors = check(root, filter(None, paths))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Framework checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
