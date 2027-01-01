"""Assemble MyST Markdown from cached LibreTexts HTML."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import BUILD, ROOT
from libretexts_sections import (
    convert_section, download_images, front_matter, load_outline, quick_review, write_back, write_front,
)


def add_review_links(text, path):
    """Keep Cline's E and S sections and the appendix's local problem sets."""
    chapter = path.name.split("-")[1]
    links = []
    section = None
    lines = text.splitlines()
    for i, line in enumerate(lines):
        match = re.match(r"^## (\d+\.\d+):", line)
        if match:
            section = match[1]
        if re.match(r"^## \d+\.S:", line) or line == "## 16.9: Summary and Implications":
            title, key = "Summary", "summary"
        elif re.match(r"^## \d+\.E:", line):
            title, key = "Exercises", "exercises"
        elif line in ("### Problems", "### Exercises") and section:
            title, key = f"{line[4:]} {section}", section.replace(".", "-")
        else:
            continue
        target = f"review-{chapter}-{key}"
        lines[i] = f"({target})=\n{line}"
        links.append(f"[{title}](#{target})")
    if not links:
        return text
    return re.sub(r"^# .+$", lambda m: m[0] + "\n\n" + " · ".join(links),
                  "\n".join(lines) + "\n", count=1, flags=re.M)


def write_chapter(ch: dict, image_map: dict) -> list:
    num = ch["number"]
    title = f"{num}. {ch['title']}"
    label = ch["slug"]
    # A MyST target labels what *follows* it, so it has to precede the H1.
    parts = [
        front_matter(title, f"Chapter {title}", label),
        f"(ch-{num})=\n",
        f"# {title}\n",
    ]
    pending: list = []
    for sec in ch["sections"]:
        # Exercises / Summary as H2 like other sections
        text, pend = convert_section(
            sec, chapter_num=str(num), image_map=image_map, heading_level=2
        )
        parts.append(text)
        pending.extend(pend)
    out = Path(ROOT) / "chapters" / f"{label}.md"
    out.write_text(add_review_links("\n".join(parts).rstrip() + "\n", out), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(ch['sections'])} sections)")
    return pending


def write_index(outline: dict) -> None:
    book = outline["book"]
    text = f"""---
title: {book['title']}
---

# {book['title']}

*Third edition* by [Douglas Cline]({book['source_url']}) (University of Rochester).

This MyST edition is a web-native conversion of the open textbook hosted at the
University of Rochester River Campus Libraries, using the structured
[LibreTexts]({book['libretexts_url']}) edition for text and mathematics and the
author PDF for reference.

## Start reading

Read the [Preface](front/preface.md) and [Prologue](front/prologue.md), or begin with
[A Brief History of Classical Mechanics](chapters/ch-01-a-brief-history-of-classical-mechanics.md).
Use the chapter summaries to review the main results. Where an exercise
section is available, try deriving each result before consulting the text.

{quick_review(Path(ROOT, "index.md"))}## Downloadable editions

<!-- export-downloads:start -->
The published site lists the available PDF and Word editions here, with their
export dates and source revisions. The website may contain more recent changes.
<!-- export-downloads:end -->

## Source and license

© Douglas Cline (2017–2021), ISBN {book['isbn']}.
Licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

Suggested citation: Cline, D. (2021). *Variational Principles in Classical
Mechanics* (3rd ed.). University of Rochester River Campus Libraries.

## Table of contents

:::{{toc}}
:context: project
:::
"""
    Path(ROOT, "index.md").write_text(text, encoding="utf-8")


def write_myst_yml(outline: dict) -> None:
    book = outline["book"]
    lines = [
        "version: 1",
        "# Shared navigation, theme and link rules. Run npm ci first.",
        "extends: node_modules/@quadriviumpress/myst-tools/myst.base.yml",
        "project:",
        "  id: variational-principles",
        f"  title: {book['title']}",
        "  short_title: Variational Principles",
        "  subtitle: Third edition",
        "  description: >-",
        "    A web-native MyST edition of Douglas Cline's open textbook on",
        "    variational principles in classical mechanics.",
        "  authors:",
        "    - name: Douglas Cline",
        "      affiliations:",
        "        - institution: University of Rochester",
        "  date: 2021-08-19",
        "  license:",
        "    content: CC-BY-NC-SA-4.0",
        "  open_access: true",
        "  github: QuadriviumPress/variationalPrinciples",
        "  thumbnail: images/social-card.png",
        "  subject: Physics",
        "  # Bindery media configuration",
        "  plugins:",
        "    - node_modules/@quadriviumpress/myst-media/export.mjs",
        "  # End Bindery media configuration",
        "  keywords:",
        "    - classical mechanics",
        "    - Lagrangian mechanics",
        "    - Hamiltonian mechanics",
        "    - variational principles",
        "  numbering:",
        "    heading_2: false",
        "    heading_3: false",
        # The book numbers its own equations; those numbers are carried through
        # as \tag{}. Auto-numbering would renumber every display equation from
        # 1 per page — including the ones marked \notag.
        "    equation: false",
        "  error_rules:",
        "    - id: static-action-file-copied",
        "      severity: warn",
        "    - rule: link-resolves",
        "      severity: ignore",
        "      keys:",
        '        - "{http,https}://**"',
        "    - rule: doi-link-valid",
        "      severity: ignore",
        "  downloads:",
        "    - file: exports/variational-principles.pdf",
        "      title: Download the book (PDF)",
        "      static: true",
        "    - file: exports/variational-principles.docx",
        "      title: Download the book (Word)",
        "      static: true",
        "  exports:",
        "    - id: book",
        "      format: pdf+tex",
        "      template: ./templates/book",
        "      output: exports/variational-principles.pdf",
        "      articles:",
    ]
    front_dir = Path(ROOT) / "front"
    for name in ("preface", "prologue"):
        if (front_dir / f"{name}.md").exists():
            lines.append(f"        - file: front/{name}.md")
            lines.append("          level: 0")
    for ch in outline["chapters"]:
        lines.append(f"        - file: chapters/{ch['slug']}.md")
        lines.append("          level: 0")
    back_dir = Path(ROOT) / "back"
    if any((back_dir / f"{name}.md").exists() for name in ("epilogue", "glossary", "errata")):
        lines.append('        - title: "Closing"')
        lines.append("          level: -1")
    for name in ("epilogue", "glossary", "errata"):
        if (back_dir / f"{name}.md").exists():
            lines.append(f"        - file: back/{name}.md")
            lines.append("          level: 0")
    lines += [
        "  abbreviations:",
        "    FWHM: full width at half maximum",
        "    LIGO: Laser Interferometer Gravitational-Wave Observatory",
        "  toc:",
        "    - file: index.md",
    ]
    # front files that exist
    front_dir = Path(ROOT) / "front"
    for name in ("preface", "prologue"):
        if (front_dir / f"{name}.md").exists():
            lines.append(f"    - file: front/{name}.md")
    for ch in outline["chapters"]:
        lines.append(f"    - file: chapters/{ch['slug']}.md")
    back_dir = Path(ROOT) / "back"
    back_children = []
    for name in ("epilogue", "glossary", "errata"):
        if (back_dir / f"{name}.md").exists():
            back_children.append(f"        - file: back/{name}.md")
    if back_children:
        lines.append("    - title: Closing")
        lines.append("      children:")
        lines.extend(back_children)
    lines += [
        "    - file: SOURCES.md",
        "      searchable: false",
        "site:",
        f"  title: {book['title']}",
        "  options:",
        "    outline_maxdepth: 2",
        "    style: css/custom.css",
        "    favicon: images/favicon.svg",
        "    logo: images/logo.svg",
        "    logo_dark: images/logo-dark.svg",
        "    logo_alt: Extremal path between two fixed points",
        "    logo_text: Variational Principles",
        "  actions:",
        "    - title: Original textbook",
        f"      url: {book['source_url']}",
        "  nav:",
        "    - title: Book catalogue",
        "      url: https://quadriviumpress.github.io/",
        "    - title: Sources & Attribution",
        "      url: /sources",
        "    - title: Contribute",
        "      url: https://github.com/QuadriviumPress/variationalPrinciples/issues/new?labels=correction",
        "",
    ]
    Path(ROOT, "myst.yml").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    outline = load_outline()
    image_map: dict[str, str] = {}
    pending: list = []
    pending.extend(write_front(outline.get("front") or [], image_map))
    for ch in outline["chapters"]:
        pending.extend(write_chapter(ch, image_map))
    pending.extend(write_back(outline.get("back") or [], image_map))
    download_images(pending)
    write_index(outline)
    write_myst_yml(outline)
    # persist image map for reruns
    Path(BUILD).mkdir(parents=True, exist_ok=True)
    Path(BUILD, "image_map.json").write_text(
        json.dumps(image_map, indent=2), encoding="utf-8"
    )
    print(f"Done. {len(image_map)} images mapped.")


if __name__ == "__main__":
    main()
