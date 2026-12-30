"""Edition-specific LibreTexts math, attribution and callout rules."""

FOOTER_AUTHORS = ("Douglas Cline",)


def finish_math(tex: str) -> str:
    return tex.strip()


def render_box(kind: str, title: str, body: str) -> str:
    # A nested list-table already uses four colons.
    fence = ":::::" if "::::{list-table}" in body else "::::"
    head = fence + (f"{{admonition}} {title}" if title else "{note}")
    lines = [head]
    if title:
        lines.append(f":class: {kind}")
    lines.append("")
    lines.append(body)
    lines.append(fence)
    return "\n".join(lines)
