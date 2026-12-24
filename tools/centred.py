"""Centred text in the QA tour's shots, measured line by line with the skill's inkbox.py: every warning and its yes/no row.

    python -X utf8 tools/centred.py        after `tour.py shoot`; exit 1 if a line is off its box's middle or missing
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import warp
from skill import SCRIPTS

VIEW = ROOT / "work/qa/shoot/en/view"
INK = "144,88,40"  # the brown of the letters; the paper behind them is textured
LINE, FIRST, STEP = (60, 360, 11), 125, 12  # x, width, height of a line; y of the first; px between lines
ROW = "60,152,360,24"  # the yes/no row, from the circle icon to "No"


def off(shot, rects, *more):
    cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/inkbox.py", str(VIEW / f"{shot}.png"), *rects, *more, "--tol", "4"]
    run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8")
    return run.returncode and f"{shot} {run.stdout.strip()} {run.stderr.strip()}"


def main():
    jobs = [("8170c", [ROW], "--bg", "252,240,205", "--diff", "90")]  # one line above it: nothing else in the rect
    for e in json.loads((ROOT / "script/program.json").read_text("utf8")):
        box = next((b for b in warp.BOXES if b[0] <= int(e["id"], 16) < b[1]), None)
        if not box or box[2] != "boot_save_none" or "%d" in e["en"]:  # %d: padded for 4 digits, the viewer shows fewer
            continue
        x, w, h = LINE
        # lines 3 and 4 lie under the viewer's own yes/no row, which the game does not show with them
        rects = [f"{x},{FIRST + STEP * n},{w},{h}" for n in range(min(2, e["en"].count("\\n") + 1))]
        jobs.append((e["id"], rects, "--ink", INK))
    with ThreadPoolExecutor(8) as pool:
        bad = [b for b in pool.map(lambda j: off(*j), jobs) if b]
    print(f"{sum(len(j[1]) for j in jobs)} lines measured, {len(bad)} texts off centre", *bad, sep="\n")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
