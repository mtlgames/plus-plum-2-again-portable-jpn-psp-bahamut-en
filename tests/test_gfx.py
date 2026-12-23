"""Every picture of docs/re/graphics.tsv that holds Japanese is redrawn, and stays a file the game can load."""
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
import iso9660  # noqa: E402
import lsd  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
KEPT = {"title_logo00", "title_logo01", "demologo"}  # the Japanese logo stays: decision D5
CLEAN = {f"bgcg_{n}" for n in (*range(10, 16), 30, 31, *range(33, 38), 40, 41, *range(43, 48))}  # slices beside the signs


def test_every_japanese_picture_is_redrawn():
    with open(build.ROM, "rb") as f:
        files = {Path(p).stem: (lba, size) for p, lba, size, _ in iso9660.listing(f) if p.startswith(build.PICTURES)}
        rows = [r.split("\t") for r in (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]]
        wanted = {n for names, kind, *_ in rows if kind != "none" for pat in names.split() for n in files if fnmatchcase(n, pat)}
        assert wanted - KEPT - CLEAN == gfx.names()

        def read(name):
            lba, size = files[name]
            f.seek(lba * 2048)
            return lsd.decode(f.read(size))
        old = {n: read(n) for n in gfx.names()}
    new = gfx.redraw(old)
    assert set(new) == set(old)
    for name, data in new.items():
        before, after = gfx.read(old[name])[1], gfx.read(data)[1]
        assert after.height == before.height and after.width >= before.width, name
        assert after.tobytes() != before.tobytes(), name
