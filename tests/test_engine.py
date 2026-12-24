"""The changes to the game's code, its character table and its fonts, and program strings that move."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import captions  # noqa: E402
import elf  # noqa: E402
import engine  # noqa: E402
import pgf  # noqa: E402
import script  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
AA00 = "/PSP_GAME/USRDIR/data/pp2/aa00.LSD"


@pytest.fixture(scope="module")
def disc():
    return build.read_disc()


def test_spare_room_is_log_text(disc):
    """Everything the program points at in there is a log message or a module-local tail of one, never game text."""
    prog = elf.Elf(disc[script.BOOT])
    for start, end in [*engine.SPARE, engine.CAPTION_ROOM]:
        used = [a for seg, a in prog.refs if seg == 0 and start <= a < end]
        assert start in used
        assert all(" : " in prog.string(0, a) for a in used), hex(start)
    body = [prog.word(0, engine_log + 4 * i) >> 26 for i in range(8) for engine_log in [0xC86C]]
    assert set(body) <= {0x09, 0x2B, 0x00}  # addiu, sw, jr: the log function never loads, so it never reads its text


def test_patches_apply_once(disc):
    plain = disc[script.BOOT]
    new = engine.patch_program(plain)
    changed = [i for i in range(0, len(plain), 4) if plain[i:i + 4] != new[i:i + 4]]
    assert len(new) == len(plain)
    prog = elf.Elf(plain)
    lines = {prog.file(0, a) for a in [0x8104, 0x811C, 0x8120, 0x8124, 0x812C, 0x8130, 0x8144, 0x441DC, 0x441F4,
                                       *engine.SET_X, *engine.SET_SQUEEZE] if a != 0xD944}  # 112 already
    menus = {prog.file(0, a + 4 * i) for a, old, _ in engine.cells.code_changes(lambda a: prog.word(0, a)) for i in range(len(old.split()))}
    menus |= {(prog.file(seg, at) + i) // 4 * 4 for seg, at, values in engine.cells.tables() for i in range(len(values))}
    assert lines <= set(changed) <= lines | menus and not lines & menus
    with pytest.raises(ValueError):
        engine.patch_program(new)


def test_captions(disc):
    """Only the caption room and the three calls change; no other sound has the size a captioned voice is known by."""
    plain, prog = disc[script.BOOT], elf.Elf(disc[script.BOOT])
    entries = [{**e, "en": "Two lines, both\\nlong enough to be real."} for e in script.load(script.CAPTIONS)]
    assert captions.insert(plain, [{**e, "en": ""} for e in entries], disc) == plain
    new = captions.insert(plain, entries, disc)
    first, last = (prog.file(0, a) for a in engine.CAPTION_ROOM)
    changed = {i // 4 * 4 for i in range(len(plain)) if plain[i] != new[i] and not first <= i < last}
    assert changed == {prog.file(0, a) for a in captions.CALLS} and len(new) == len(plain)
    sizes = {p: len(build.unpack(p, disc[p])) for p in disc if "/data/sound/" in p and p.endswith(".LSD")}
    for e in entries:
        assert list(sizes.values()).count(sizes[captions.SOUND.format(e["id"].upper())]) == 1


def test_comma_and_quote(disc):
    """The reader splits at 0x2C and drops 0x22, so neither may be in the text; the table brings them back."""
    plain = build.unpack(AA00, disc[AA00])
    new = script.insert(AA00, plain, [{"id": "aa00:01", "en": 'Say, "hi"'}])
    raw = re.search(rb'DrawMessage\(0,0,0,0,"([^\n]*?)","voice_aa000"\);', new)[1]
    assert b"," not in raw and b'"' not in raw
    table = engine.patch_table(disc[engine.JIS2UCS])
    assert "".join(chr(int.from_bytes(table[2 * b:2 * b + 2], "little")) for b in raw) == 'Say, "hi"'


def test_long_program_strings_move(disc):
    """A string longer than its slot goes to spare room, every user follows, nothing else changes."""
    plain = disc[script.BOOT]
    prog = elf.Elf(plain)
    long = "x" * 90
    new = script.insert(script.BOOT, plain, [{"id": "8564c", "en": long}, {"id": "85250", "en": long + "y"}])
    after = elf.Elf(new)
    for address, text in ((0x8564C, long), (0x85250, long + "y")):
        users = prog.refs[0, address]
        assert users and {after.string(*after.targets[seg, at]) for _, seg, at in users} == {text}
    moved = {at for a in (0x8564C, 0x85250) for _, _, at in prog.refs[0, a]}
    assert {k for k in prog.targets if prog.targets[k] != after.targets[k]} == {(0, at) for at in moved}
    with pytest.raises(ValueError):
        script.insert(script.BOOT, plain, [{"id": e["id"], "en": "x" * 250} for e in script.load(script.BOOT)])


@pytest.mark.parametrize("path", engine.FONTS)
def test_fonts(disc, path):
    old, new, style = pgf.Pgf(disc[path]), pgf.Pgf(engine.patch_font(path, disc[path])), engine.FONTS[path]
    for char, letter in pgf.letters(style).items():
        # libfont.prx takes y offset and advance from the tables only: no original glyph keeps them in its record
        assert all(int.from_bytes(f.stored(char)[:8], "little") >> 42 & 0x30 == 0x30 for f in (old, new)), char
        top_at, advance_at = new.stored(char)[24:26]
        tops = new.tops_end - 8 * new.data[0x104]
        assert struct.unpack_from("<2i", new.data, tops + 8 * top_at) == (64 * letter.top,) * 2, char
        assert struct.unpack_from("<2i", new.data, new.tops_end + 8 * advance_at) == (64 * letter.advance, old.advance_y), char
        if letter.height:  # inside its line: 17 px (12 in a warning) from the top, the baseline 0 is the row below
            assert letter.top <= style.kana and letter.top - letter.height + 1 >= 1 - (style is pgf.WARNING), char
    assert not any(new.data[-256:])  # a last record that ends with the file is not drawn: ~ was missing from 48 lines
    assert new.advance_y == {17: 1088, 12: 768}[style.kana]
    for char in map(chr, [*range(0x3041, 0x3094), *range(0x4E00, 0x4E40), 0xFF01, 0xFF5E]):
        assert new.stored(char) == old.stored(char)
