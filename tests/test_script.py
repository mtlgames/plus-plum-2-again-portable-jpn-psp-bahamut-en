"""script/ against the original disc: it holds every text, and writing the Japanese back gives the original bytes."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import elf  # noqa: E402
import script  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
AA00 = "/PSP_GAME/USRDIR/data/pp2/aa00.LSD"


@pytest.fixture(scope="module")
def files():
    """{path: unpacked bytes} of the files that hold text"""
    disc = build.read_disc()
    return {p: build.unpack(p, disc[p]) for p in disc if script.file_of(p)}


def spans(path, plain):
    return [(at, at + size) for _, at, size, _, _ in script.texts(path, plain)]


def test_script_files_match_the_disc(files):
    """Same entries in the same order; only `en`, and fields a later phase adds, may differ."""
    assert len(files) == 50
    for path, plain in files.items():
        want = [{k: v for k, v in t[0].items() if k != "en"} for t in script.texts(path, plain)]
        have = [{k: e.get(k) for k in w} for e, w in zip(script.load(path), want, strict=True)]
        assert have == want, path
    on_disk = {p for p in script.SCRIPT.rglob("*.json")}
    assert on_disk == {script.file_of(p) for p in [*files, script.CAPTIONS]}


def test_roundtrip(files):
    for path, plain in files.items():
        entries = [{**e, "en": e["jp"]} for e in script.load(path)]
        assert script.insert(path, plain, entries) == plain, path


def test_story_is_covered(files):
    """No byte of a script outside the extracted texts is Japanese; only empty messages are left out."""
    messages = empty = 0
    for path, plain in files.items():
        if script.is_story(path):
            rest = bytearray(plain)
            for start, end in reversed(spans(path, plain)):
                del rest[start:end]
            assert max(rest) < 0x80, path
            messages += len(script.texts(path, plain))
            empty += rest.count(b'"",""')
            # one key press per text: that is how `warp.py view aa00:03` counts
            assert plain.count(b"CheckKey(") == len(script.texts(path, plain)), path
    assert (messages, empty) == (400, 13)


def test_program_is_covered(files):
    """Every kana run in the whole program lies in an extracted string, and no pointer lands inside one."""
    plain = files[script.BOOT]
    found = spans(script.BOOT, plain)
    covered = {i for start, end in found for i in range(start, end)}
    assert len(covered) == sum(end - start for start, end in found)  # no overlap
    shift_jis = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81\x5b){3,}"
    utf8 = rb"(?:\xe3[\x81-\x83][\x80-\xbf]|\xef\xbd[\x81-\x9a]){3,}"
    missed = [(hex(m.start()), m[0]) for m in re.finditer(shift_jis + b"|" + utf8, plain) if m.start() not in covered]
    assert missed == []
    prog = elf.Elf(plain)
    targets = {prog.file(seg, a) for seg, a in prog.refs}
    assert {start for start, _ in found} <= targets
    assert targets & covered == {start for start, _ in found}


def test_insert(files):
    line = {"id": "aa00:01", "en": "Huh... is that you Kanan?"}
    new = script.insert(AA00, files[AA00], [line])
    assert b'DrawMessage(0,0,0,0,"Huh... is that you Kanan?","voice_aa000");' in new
    assert [t[0]["jp"] for t in script.texts(AA00, new)][1:] == [t[0]["jp"] for t in script.texts(AA00, files[AA00])][1:]
    new = script.insert(AA00, files[AA00], [{"id": "aa00:01", "en": "one\\ntwo\\nthree\\nfour"}])
    assert b'DrawMessage(0,2,0,0,"one\\ntwo\\nthree\\nfour","voice_aa000");' in new  # a fourth line gets a 4-line bubble
    title = script.insert(script.XMB, files[script.XMB], [{"id": "title", "en": "Plus Plum 2 Again"}])
    assert script.texts(script.XMB, title)[0][0]["jp"] == "Plus Plum 2 Again"
    for path, bad in ((AA00, {"id": "aa00:01", "en": "a real\nbreak"}), (AA00, {"id": "aa00:99", "en": "x"}),
                      (AA00, {"id": "aa00:01", "en": "x" * 256}), (script.BOOT, {"id": "8192c", "en": "x" * 141}),
                      (script.BOOT, {"id": "806b8", "en": "x" * 24})):
        with pytest.raises(ValueError):
            script.insert(path, files[path], [bad])
