"""Marker build: every text replaced by its own id and filler as wide as its box, to measure boxes and find missed text.

    python -X utf8 tools/debug/marker.py [ID=TEXT ..]    -> build/marker.iso (ID=TEXT: this text instead, for one id)

Look at it with `warp.py view ID.. --rom build/marker.iso`. Not for players: it writes no script/ file."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build
import pgf
import script

FILL = "The quick brown fox, \"jumps\" over the lazy dog's back; it won't stop (1234567890) & runs? Yes! "
# box group -> (px per line, lines, font); story has 4 lines in bubbles 2 and 3, 3 in 0 and 1
BOXES = {"story": (254, 3, pgf.STORY), "howto": (254, 3, pgf.STORY), "warning": (254, 4, pgf.WARNING),
         "caption": (254, 2, pgf.WARNING), "lobby": (254, 1, pgf.STORY), "options": (510, 1, pgf.STORY)}


def marker(entry):
    if entry["box"] in ("save", "xmb"):
        return f"[{entry['id']}] Plus Plum"[:20]
    width, lines, font = BOXES[entry["box"]]
    lines += entry.get("bubble", 0) > 1
    if entry["box"] in ("warning", "howto"):  # not the most for all: the program has no room for that
        lines = entry["jp"].count("\\n") + 1
    text, out = f"[{entry['id']}] " + FILL * 4, []
    for _ in range(lines):
        n = 1
        while pgf.width(text[:n + 1], font) <= width:
            n += 1
        if out and entry["box"] in ("warning", "howto"):  # one full line shows the width; the program has no room for more
            out.append(f"line {len(out) + 1}")
            continue
        out.append(text[:n])
        text = text[n:]
    en = "\\n".join(out)
    if entry["id"] in script.MAX_BYTES:
        en = "%dKB " + "\\n".join(line[:30] for line in out)  # centring adds to it
    return en


def main():
    chars = "".join(map(chr, range(0x21, 0x7F))).replace("\\", "")  # every letter; \ and n would be a line break
    full = "\\n".join([marker({"id": "aa00:04", "box": "story"}), "The fourth line."])
    own = {"aa00:02": "\\n".join([chars[:32], chars[32:62], chars[62:]]), "aa00:04": full}
    own.update(a.split("=", 1) for a in sys.argv[1:])
    load = lambda path: [{**e, "en": own.get(e["id"]) or marker(e)} for e in script.load(path)]
    build.build(ROOT / "build/marker.iso", load)


if __name__ == "__main__":
    main()
