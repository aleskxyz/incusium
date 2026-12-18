#!/usr/bin/env python3
"""Validate experiences, links and VERSION against CHANGELOG.md, rebuild experiences/INDEX.md.

usage: python3 tools/check.py            # validate + write INDEX.md
       python3 tools/check.py --check    # validate, fail if INDEX.md would change (CI)
Standard library only.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP_DIR = ROOT / "experiences"
GUIDE_DIR = ROOT / "guide"
INDEX = EXP_DIR / "INDEX.md"

REQUIRED = ["id", "title", "steps", "tags", "environment", "status", "confidence",
            "applies_if", "author", "date"]
STATUS = {"fixed", "workaround", "unresolved", "superseded", "info"}
CONFIDENCE = {"reproduced", "observed-once"}
SECTIONS = ["## Symptom", "## Cause", "## Fix / workaround", "## Evidence", "## Confirmations"]

errors, warnings = [], []


def parse_value(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [x.strip().strip('"\'') for x in inner.split(",") if x.strip()] if inner else []
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        errors.append(f"{path.name}: no front matter")
        return None, text
    meta = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            errors.append(f"{path.name}: bad front matter line: {line!r}")
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = parse_value(v)
    return meta, m.group(2)


def step_files():
    out = {}
    for p in GUIDE_DIR.glob("[0-9][0-9]-*.md"):
        out[p.name[:2]] = p
    return out


def check_links():
    for md in ROOT.rglob("*.md"):
        if ".git" in md.parts or "templates" in md.parts:
            continue
        text = md.read_text(encoding="utf-8")
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+://", target) or target.startswith("#") or target.startswith("mailto:"):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            if not (md.parent / path).resolve().exists():
                errors.append(f"{md.relative_to(ROOT)}: broken link -> {target}")


def check_version():
    vfile, cfile = ROOT / "VERSION", ROOT / "CHANGELOG.md"
    if not vfile.exists() or not cfile.exists():
        errors.append("VERSION and CHANGELOG.md must both exist")
        return
    version = vfile.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append(f"VERSION: not MAJOR.MINOR.PATCH: {version!r}")
    changelog = cfile.read_text(encoding="utf-8")
    if "## [Unreleased]" not in changelog:
        errors.append("CHANGELOG.md: no '## [Unreleased]' section")
    released = re.findall(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}$", changelog, re.M)
    if not released:
        errors.append("CHANGELOG.md: no released version ('## [X.Y.Z] - YYYY-MM-DD')")
    elif released[0] != version:
        errors.append(f"VERSION is {version}, newest release in CHANGELOG.md is {released[0]}")


def main():
    check_only = "--check" in sys.argv
    steps = step_files()
    exps = []
    ids = set()
    for p in sorted(EXP_DIR.glob("EXP-*.md")):
        meta, body = front_matter(p)
        if meta is None:
            continue
        name = p.name
        for k in REQUIRED:
            if k not in meta or meta[k] in ("", []):
                errors.append(f"{name}: missing or empty '{k}'")
        eid = meta.get("id", "")
        if not name.startswith(f"{eid}-"):
            errors.append(f"{name}: id {eid!r} does not match the file name")
        if eid in ids:
            errors.append(f"{name}: duplicate id {eid}")
        ids.add(eid)
        if meta.get("status") not in STATUS:
            errors.append(f"{name}: status {meta.get('status')!r} not in {sorted(STATUS)}")
        if meta.get("confidence") not in CONFIDENCE:
            errors.append(f"{name}: confidence {meta.get('confidence')!r} not in {sorted(CONFIDENCE)}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta.get("date", ""))):
            errors.append(f"{name}: date must be YYYY-MM-DD")
        st = meta.get("steps", [])
        if not isinstance(st, list):
            errors.append(f"{name}: steps must be a list like [04, 07]")
            st = []
        for s in st:
            if s not in steps:
                errors.append(f"{name}: step {s} has no guide/{s}-*.md")
            elif name not in steps[s].read_text(encoding="utf-8"):
                warnings.append(f"{name}: not listed under 'Known experiences' of {steps[s].name}")
        for sec in SECTIONS:
            if sec not in body:
                warnings.append(f"{name}: missing section '{sec}'")
        if meta.get("status") == "superseded" and not meta.get("superseded_by"):
            errors.append(f"{name}: status superseded needs superseded_by")
        exps.append((p, meta))

    for p, meta in exps:
        for field in ("contradicts", "superseded_by"):
            for ref in meta.get(field, []) or []:
                if ref not in ids:
                    errors.append(f"{p.name}: {field} refers to unknown {ref}")

    lines = [
        "# Experiences index",
        "",
        "Generated by `tools/check.py`; do not edit by hand. Search this page for your PCI/USB IDs,",
        "drivers, versions and error texts, then read the matching files and check their `applies_if`.",
        "",
        "| ID | Title | Steps | Status | Confidence | Tags |",
        "|---|---|---|---|---|---|",
    ]
    for p, meta in exps:
        title = str(meta.get("title", "")).replace("|", "\\|")
        tags = ", ".join(f"`{t}`" for t in meta.get("tags", []))
        steps_s = ", ".join(meta.get("steps", [])) if isinstance(meta.get("steps"), list) else ""
        lines.append(f"| [{meta.get('id')}]({p.name}) | {title} | {steps_s} | {meta.get('status')} | "
                     f"{meta.get('confidence')} | {tags} |")
    lines += ["", "## By step", ""]
    for s in sorted(steps):
        refs = [m.get("id") for _, m in exps if s in (m.get("steps") or [])]
        lines.append(f"- [{steps[s].stem}](../guide/{steps[s].name}): " + (", ".join(refs) if refs else "—"))
    new = "\n".join(lines) + "\n"
    old = INDEX.read_text(encoding="utf-8") if INDEX.exists() else ""

    if check_only:
        if new != old:
            errors.append("experiences/INDEX.md is out of date: run python3 tools/check.py")
    elif new != old:
        INDEX.write_text(new, encoding="utf-8")
        print("INDEX.md updated")

    check_links()
    check_version()

    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    print(f"{len(exps)} experiences, {len(steps)} steps, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
