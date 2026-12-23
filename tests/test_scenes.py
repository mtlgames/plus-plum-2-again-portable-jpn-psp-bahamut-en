"""The debug tool's scene list misses nothing: every story script has a scene, every in-game string a viewer box."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import elf  # noqa: E402
import warp  # noqa: E402


def test_every_script_and_mode_has_a_scene():
    names = {r["scene"] for r in warp.scenes()}
    assert {f"story_{c}{c}{n:02d}" for c in "abcd" for n in range(12)} <= names
    assert {f"ending_{c}{c}" for c in "abcd"} | {"credits", "gameover", "opening", "demo", "options"} <= names


def test_scene_rows_parse():
    for r in warp.scenes():
        assert re.fullmatch(r"-|boot(:G\+[0-9a-f]+=([0-9a-f]{2})+(,G\+[0-9a-f]+=([0-9a-f]{2})+)*)?|[0-9a-f]{4,5}", r["start"]), r["scene"]
        for poke in r["pokes"].split() + r["proof"].split():
            assert poke == "-" or poke.split("=")[0] in ("fn", "loads") or bytes.fromhex(poke.split("=")[1]), r["scene"]


@pytest.mark.skipif(not elf.ELF.is_file(), reason="disc not unpacked to work/disc")
def test_viewer_covers_every_game_string():
    e = elf.load()
    todo = [a for seg, a in list(e.refs) if seg == 0 and 0x81500 <= a < 0x87600
            and re.search("[ぁ-ん][ぁ-んァ-ヶ一-龠]|[ァ-ヶ一-龠]{2}[ぁ-ん]", e.string(0, a) or "")]
    assert len(todo) == 77  # as many as test_recon.py finds
    assert [hex(a) for a in todo if not any(lo <= a < hi for lo, hi, *_ in warp.BOXES)] == []
    for lo, hi, host, _, sites in warp.BOXES:
        assert warp.scenes([host]) and all(s in e.hi for s in sites)
