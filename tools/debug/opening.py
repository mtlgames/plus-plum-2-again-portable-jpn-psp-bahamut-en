"""Watch the opening's voice captions: one shot per caption, and how long each one stays.

    python -X utf8 tools/debug/opening.py ISO OUT    exit 0 = all 13 shown"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import warp
from engine import CAPTION_ROOM

STATE = warp.CODE + CAPTION_ROOM[0]  # captions.py: 0 none, 1 voice about to start, 2 heard


def main(rom, out):
    out.mkdir(parents=True, exist_ok=True)
    row, = warp.scenes(["opening"])
    seen = []

    def run(g):
        g.play(row["route"].split(";!a")[0].rpartition(";")[0])  # past the save prompts, up to the first picture
        start, end = None, g.f + 7000
        while g.f < end and not (len(seen) == 13 and start is None):
            g.step(5)
            on = g.word(STATE) == 2
            if on and start is None:
                start = g.f
                g.step(10)
                g.shot(f"{len(seen) + 1:02d}.png")
            elif not on and start is not None:
                seen.append((start, g.f - start))
                start = None

    failed = warp.run_all([("opening", row["start"], run)], rom, out, 1)
    for n, (at, frames) in enumerate(seen, 1):
        print(f"{n:2} at frame {at}, {frames / 60:.1f} s")
    return any(failed.values()) or len(seen) != 13


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
