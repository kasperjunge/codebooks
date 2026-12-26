"""Presentation for interactive terminals. Pipes keep the plain command output."""

from __future__ import annotations

import os
import re
import sys
import textwrap
from shutil import get_terminal_size
from typing import TextIO

TEAL = "1;38;5;37"
GINGER = "1;38;5;208"


def styled(stream: TextIO) -> bool:
    return stream.isatty() and "NO_COLOR" not in os.environ and os.getenv("TERM") != "dumb"


def paint(text: str, color: str = TEAL) -> str:
    return f"\033[{color}m{text}\033[0m"


def message(text: str, mark: str = "+", *, error: bool = False, flush: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    if styled(stream):
        color = TEAL if mark == "+" else GINGER
        text = f"{paint(mark, color)} {text}"
    print(text, file=stream, flush=flush)


def help_page(body: str, name: str) -> str:
    if not styled(sys.stdout):
        return body
    lines = []
    if name == "codebooks":
        tagline = "Discover the categories that fit your unstructured text."
        if get_terminal_size().columns < 11 + len(tagline):
            tagline = ""
        lines = [
            paint("  /\\_/\\", GINGER),
            paint(" ( o.o )", GINGER) + "   " + paint(name),
            paint(r"  > | <") + ("    " + tagline if tagline else ""),
            "",
        ]
        body = body.replace("positional arguments:\n  command\n", "commands:\n")
    for line in body.splitlines():
        if line.startswith("usage:"):
            line = line.replace("usage:", paint("usage:"), 1)
        elif line.endswith(":") and not line.startswith(" "):
            line = paint(line)
        elif line.startswith("  -"):
            line = re.sub(r"(?<!\S)--?[\w-]+", lambda m: paint(m[0], GINGER), line)
        elif name == "codebooks" and re.match(r"^    \w", line):
            line = "  " + re.sub(r"^\w+", lambda m: paint(m[0], GINGER), line[4:])
        lines.append(line)
    return "\n".join(lines) + "\n"


def status_page(report: str) -> str:
    if not styled(sys.stdout):
        return report
    width = max(20, get_terminal_size().columns)
    lines = []
    for line in report.split("\n"):
        if line.startswith(("Purpose:", "Latest version:", "Texts:", "Stopping signal:")):
            key, _, value = line.partition(":")
            lines.append(paint(key + ":") + value)
        elif line.startswith("    - "):
            lines.append(
                textwrap.fill(
                    line,
                    width,
                    subsequent_indent="      ",
                    break_long_words=False,
                    break_on_hyphens=False,
                )
            )
        elif line.startswith("  ") and line.endswith(")"):
            title, _, count = line.rpartition(" (")
            lines.append("  " + paint(title.strip()) + " " + paint("(" + count, GINGER))
        elif line and not line.startswith(" "):
            lines.append(paint(line))
        else:
            lines.append(line)
    return "\n".join(lines)
