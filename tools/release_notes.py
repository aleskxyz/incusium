#!/usr/bin/env python3
"""Print the CHANGELOG.md section of one version, for the GitHub release page.

usage: python3 tools/release_notes.py X.Y.Z
Fails if the version has no '## [X.Y.Z] - YYYY-MM-DD' section or the section is empty.
Standard library only.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    version = sys.argv[1]
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    head = re.search(rf"^## \[{re.escape(version)}\] - \d{{4}}-\d{{2}}-\d{{2}}$", text, re.M)
    if not head:
        print(f"CHANGELOG.md has no section '## [{version}] - YYYY-MM-DD'", file=sys.stderr)
        return 1
    rest = text[head.end():]
    end = re.search(r"^## |^\[[^\]]+\]: ", rest, re.M)
    notes = (rest[: end.start()] if end else rest).strip()
    if not notes:
        print(f"CHANGELOG.md section {version} is empty", file=sys.stderr)
        return 1
    print(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
