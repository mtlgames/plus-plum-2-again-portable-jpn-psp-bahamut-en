"""Width gate: every English line fits its box, and every box was measured in the game.

    python -X utf8 tools/lint.py     lists each problem and runs the skill's boxes.py; exit 0 = none

Widths: docs/boxes.tsv (line_max in px for the px groups). Lines and letters: here."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pgf
import script

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs/boxes.tsv"
TEXT = ROOT / "work/text.tsv"
STYLE = {"story": pgf.STORY, "howto": pgf.STORY, "lobby": pgf.STORY, "options": pgf.STORY, "warning": pgf.WARNING,
         "caption": pgf.WARNING}
LINES = {"story": 4, "howto": 3, "lobby": 1, "options": 1, "warning": 2, "caption": 2, "save": 1}
# Warnings the game shows on its narrow paper, 192 px wide (box types below 6 in G+f24, read from each call site; how:
# docs/re/text.md), and the most that leaves a margin. The two whose type is not known are kept as short.
NARROW = set("8161c 81654 8170c 817cc 81810 818c0 819b8 819e8 81a78 81aac 84dfc 84e34 84e70 84efc 84f20 852e4 8564c 85218 8526c".split())
NARROW_MAX = 184
CURSOR = 234 # the "next" cursor sits on the end of a story bubble's last line (3rd, or 4th if there is one)
LETTERS = re.compile(r"(?:[ -\[\]-~¶…♪×]|\\n)*")  # a backslash only as line break; the symbols are the game's own


def entries():
    """All texts a box of the game shows. The XMB title is not among them: the PSP's own menu draws it."""
    return [e for p in sorted(script.SCRIPT.rglob("*.json")) if p.stem != "xmb" for e in json.loads(p.read_text(encoding="utf-8"))]


def widths():
    rows = (line.split("\t") for line in BOXES.read_text(encoding="utf-8").splitlines() if line and line[0] != "#")
    return {r[0]: int(r[2]) for r in rows}


def problems(texts, limits):
    out = []
    for e in texts:
        box, lines = e["box"], e["en"].split("\\n")
        if not LETTERS.fullmatch(e["en"]):
            out.append(f"{e['id']}: a character the font or the reader can't take: {LETTERS.sub('', e['en'], count=1)[:9]!r}")
        # three Japanese warnings have 3-4 lines: no choice is drawn below those
        most = max(LINES[box], e["jp"].count("\\n") + 1) if box == "warning" else LINES[box]
        if len(lines) > most:
            out.append(f"{e['id']}: {len(lines)} lines, the box holds {most}")
        for n, line in enumerate(lines, 1):
            if box not in STYLE:  # boxes.py counts these
                continue
            limit = NARROW_MAX if e["id"] in NARROW else CURSOR if box == "story" and n == max(3, len(lines)) else limits[box]
            width = pgf.width(line.replace("%d", "9999"), STYLE[box])
            if width > limit:
                out.append(f"{e['id']}: line {n} is {width} px, {limit} fit: {line}")
    return out


def main():
    texts = entries()
    bad = problems(texts, widths())
    print("\n".join(bad))
    TEXT.parent.mkdir(exist_ok=True)
    TEXT.write_text("".join(f"{e['id']}\t{e['box']}\t{e['jp']}\t{e['en']}\n" for e in texts), encoding="utf-8")
    boxes = [sys.executable, "-X", "utf8", ROOT / "tools/run_skill.py", "boxes.py", TEXT, BOXES, "--root", ROOT]
    sys.exit(subprocess.run(boxes).returncode or bool(bad))


if __name__ == "__main__":
    main()
