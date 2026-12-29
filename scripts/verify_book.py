"""Check the converted book against its outline.

``myst-tools structure`` checks references, footnotes, images and leftovers.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIRS = ("chapters", "front", "back")

def content_files() -> list[Path]:
    return [p for d in CONTENT_DIRS for p in sorted((ROOT / d).glob("*.md"))]


def check_structure(errors: list[str]) -> None:
    outline = json.loads((ROOT / "outline.json").read_text(encoding="utf-8"))

    for ch in outline["chapters"]:
        path = ROOT / "chapters" / f"{ch['slug']}.md"
        if not path.exists():
            errors.append(f"missing chapter file: {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        if len(text) < 200:
            errors.append(f"chapter too short: {path.name}")
        for sec in ch["sections"]:
            if f"## {sec['title']}" not in text:
                errors.append(f"{path.name}: missing section {sec['title']!r}")

    myst = ROOT / "myst.yml"
    if not myst.exists():
        errors.append("missing myst.yml")
    else:
        yml = myst.read_text(encoding="utf-8")
        for ch in outline["chapters"]:
            if ch["slug"] not in yml:
                errors.append(f"myst.yml missing toc entry for {ch['slug']}")
        if "equation: false" not in yml:
            errors.append(
                "myst.yml must disable equation auto-numbering; the book "
                "carries its own numbers as \\tag{}"
            )


def main() -> int:
    errors: list[str] = []
    check_structure(errors)

    if errors:
        print("VERIFY FAILED")
        for e in errors[:50]:
            print(" -", e)
        if len(errors) > 50:
            print(f" ... and {len(errors) - 50} more")
        return 1

    n_ch = len(json.loads((ROOT / "outline.json").read_text())["chapters"])
    n_img = len(list((ROOT / "images").glob("*")))
    n_eq = sum(
        len(re.findall(r"\\label\{", p.read_text(encoding="utf-8")))
        for p in content_files()
    )
    n_fig = sum(
        len(re.findall(r"^:label: fig-", p.read_text(encoding="utf-8"), re.M))
        for p in content_files()
    )
    print(
        f"OK: {n_ch} chapters, {n_eq} labelled equations, {n_fig} numbered "
        f"figures, {n_img} images, myst.yml present"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
