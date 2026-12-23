"""QA tour: every scene, every story message and every system string, then contact sheets English | original.

    python -X utf8 tools/tour.py shoot [--rom ISO] [--out DIR] [NAME-GLOB..]   work/qa/shoot/en by default; the original
                                                          once: --rom rom/<iso> --out work/qa/shoot/jp
    python -X utf8 tools/tour.py sheets                    work/qa/shoot/{en,jp} -> work/qa/tour/<name>.png, 4 rows a sheet

Names: scenes.tsv scenes (story_* excepted: their messages come from the script names), script names (aa03), addresses of
system strings (816bc) and `captions`. Exit 1 if anything was not reached, or a frame has no original beside it.
"""
import argparse
import fnmatch
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import opening
import warp
from skill import SCRIPTS

SHOOT, SHEETS = ROOT / "work/qa/shoot", ROOT / "work/qa/tour"

UNUSED = {"gamestart", "Win", "WinLose"}  # leftovers: the program holds no string with these file names


def names():
    """(scenes, scripts, system strings)"""
    rows = [r["scene"] for r in warp.scenes()]
    ids = [e["id"] for e in json.loads((ROOT / "script/program.json").read_text("utf8"))]
    return ([n for n in rows if not n.startswith("story_")], [n[6:] for n in rows if n.startswith("story_")],
            [i for i in ids if any(b[0] <= int(i, 16) < b[1] for b in warp.BOXES)])


def shoot(rom, out, globs, jobs):
    pick = lambda n: not globs or any(fnmatch.fnmatch(n, g) for g in globs)
    scenes, scripts, strings = ([n for n in group if pick(n)] for group in names())
    bad = False
    if scenes:
        bad |= warp.regen(warp.scenes(scenes), rom, out / "scenes", jobs)
    if scripts or strings:
        for i in scripts + strings:
            for old in (out / "view").glob(f"{i}*.png"):
                old.unlink()
        bad |= warp.view(scripts + strings, rom, out / "view", jobs)
    if pick("captions") and rom == warp.ROM:  # the original has none
        bad |= opening.main(rom, out / "captions")
    return bad


def pictures_missed(logs):
    """Files of docs/re/graphics.tsv with Japanese in them that no scene loaded, by the scenes' own load logs."""
    loads = {name for log in logs for name in log.read_text("utf8").splitlines()[1:]}
    rows = [line.split("\t") for line in (ROOT / "docs/re/graphics.tsv").read_text("utf8").splitlines()[1:]]
    return [g for r in rows if r[1] != "none" for g in r[0].split()
            if not any(fnmatch.fnmatchcase(name, g) for name in loads)]


def coverage(en, scripts, strings):
    """What textcover.py reads: every text of script/ with a number as its address, and a TEXT line for each that has a shot.
    The three save-dialog texts need a look at `save_load` itself: docs/text_unshown.tsv."""
    ids = [e["id"] for f in sorted((ROOT / "script").rglob("*.json")) for e in json.loads(f.read_text("utf8"))]
    shot = {f"{n}:{p.stem[-2:]}" for n in scripts for p in (en / "view").glob(f"{n}_*.png")}
    shot |= {i for i in strings if (en / f"view/{i}.png").exists()}
    voices = [e["id"] for e in json.loads((ROOT / "script/captions.json").read_text("utf8"))]
    shot |= {v for n, v in enumerate(voices, 1) if (en / f"captions/_run/opening/{n:02d}.png").exists()}
    (ROOT / "build/strings.tsv").write_text("".join(f"{i}\t{n:x}\n" for n, i in enumerate(ids, 1)), "utf8")
    log = ROOT / "work/qa/cover/log.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("".join(f"TEXT {n:x}\n" for n, i in enumerate(ids, 1) if i in shot), "utf8")


def sheets():
    SHEETS.mkdir(parents=True, exist_ok=True)
    for old in SHEETS.glob("*.png"):
        old.unlink()
    scenes, scripts, strings = names()
    en, jp = SHOOT / "en", SHOOT / "jp"
    groups = {n: sorted((en / "scenes/_run" / n).glob("*.png")) for n in scenes}
    groups |= {f"story_{n}": sorted((en / "view").glob(f"{n}_*.png")) for n in scripts}
    groups |= {f"text_{i}": sorted((en / "view").glob(f"{i}*.png")) for i in strings}
    # one sheet per box, not per string
    for i in strings:
        shots = groups.pop(f"text_{i}")
        host = next(b[2] for b in warp.BOXES if b[0] <= int(i, 16) < b[1])
        groups.setdefault(f"text_{host}", []).extend(shots or [en / f"view/{i}.png"])
    groups["captions"] = sorted((en / "captions/_run/opening").glob("*.png"))
    bad, jobs = [], []
    for name, shots in groups.items():
        twins = [jp / s.relative_to(en) for s in shots]
        lost = [p for p in (shots if name == "captions" else shots + twins) if not p.exists()]
        if lost or not shots:
            bad.append(f"{name}: {len(shots)} shots, missing {' '.join(str(p.relative_to(SHOOT)) for p in lost[:4])}")
            continue
        cmd = [sys.executable, "-X", "utf8", f"{SCRIPTS}/sheet.py", *map(str, shots), "--div", "1", "--max", "4"]
        cmd += ["--cols", "2"] if name == "captions" else ["--cols", "1", "--compare", str(twins[0].parent)]
        jobs.append([*cmd, "--out", str(SHEETS / f"{name}.png")])
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda cmd: subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL), jobs))
    coverage(en, scripts, strings)
    said = {n: len(json.loads((ROOT / f"script/story/{n}.json").read_text("utf8"))) for n in scripts}
    bad += [f"story_{n}: {len(groups[f'story_{n}'])} shots of {said[n]} messages" for n in scripts
            if len(groups[f"story_{n}"]) != said[n]]
    bad += [f"{g}: no scene loads this picture" for g in pictures_missed((en / "scenes").glob("*.log")) if g not in UNUSED]
    print(f"{len(list(SHEETS.glob('*.png')))} sheets of {len(groups)} groups in {SHEETS}", *bad, sep="\n")
    return bool(bad)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["shoot", "sheets"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--rom", type=Path, default=warp.ROM)
    ap.add_argument("--out", type=Path, default=SHOOT / "en")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_intermixed_args()
    sys.exit(sheets() if a.cmd == "sheets" else shoot(a.rom, a.out, a.names, a.jobs))
