"""Check that every Python and JSON code block in slides.md is copied exactly from the repo.

A block may skip lines: a line that is only "..." (at any indentation) splits it
into pieces, and each piece must appear, line for line and with the same
indentation, in one of the .py or .json files under v1/ to v9/. A first line such as
"# v4/helpdesk/specialists.py" names the file and is not checked.

    python slides/check_code.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLIDES = ROOT / "slides" / "slides.md"
LABEL = re.compile(r"^# v\d/\S+\.py$")


def code_blocks(text: str):
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if re.match(r"^```(python|json)\b", lines[i]):
            start = i + 1
            j = start
            while not lines[j].startswith("```"):
                j += 1
            yield start + 1, lines[start:j]
            i = j
        i += 1


def pieces(block: list[str]):
    if block and LABEL.match(block[0]):
        block = block[1:]
    piece: list[str] = []
    for line in block:
        if line.strip() == "...":
            if piece:
                yield piece
            piece = []
        else:
            piece.append(line.rstrip())
    if piece:
        yield piece


def found(piece: list[str], sources: dict[Path, list[str]]) -> bool:
    n = len(piece)
    for lines in sources.values():
        for k in range(len(lines) - n + 1):
            if lines[k : k + n] == piece:
                return True
    return False


def main() -> int:
    sources = {
        p: [l.rstrip() for l in p.read_text().splitlines()]
        for pattern in ("v[0-9]/**/*.py", "v[0-9]/**/*.json")
        for p in sorted(ROOT.glob(pattern))
    }
    failures = 0
    blocks = 0
    for line_no, block in code_blocks(SLIDES.read_text()):
        blocks += 1
        for piece in pieces(block):
            if not found(piece, sources):
                failures += 1
                print(f"slides.md:{line_no}: not found in v*/ code:")
                print("\n".join("    | " + l for l in piece))
    print(f"{blocks} code blocks checked, {failures} piece(s) not found.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
