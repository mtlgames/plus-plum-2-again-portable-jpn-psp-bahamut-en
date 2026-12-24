"""The finished disc: only what the build means to change is changed, every text is in it, and no Japanese is left."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import captions  # noqa: E402
import elf  # noqa: E402
import engine  # noqa: E402
import gfx  # noqa: E402
import iso9660  # noqa: E402
import romdiff  # noqa: E402
import script  # noqa: E402
import sfo  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
WIDE = re.compile("[ぁ-んァ-ヶ一-龠々ａ-ｚＡ-Ｚ０-９ｱ-ﾝ]")  # kanji too: a menu word may have no kana

# (segment, start, end) of the menu code and cell tables cells.py may write to. Written out, so a wrong address there fails.
MENUS = [(0, 0xCAAC, 0xCC4C), (0, 0x14834, 0x14840), (0, 0x15578, 0x15658), (0, 0x15D64, 0x15D74), (0, 0x40E7C, 0x413F0),
         (0, 0x4BB54, 0x4C350), (0, 0x82740, 0x8275A), (0, 0x84F4C, 0x84FB9), (0, 0x86738, 0x86740), (1, 0xBC, 0x161),
         (1, 0x17A4, 0x1897)]


@pytest.fixture(scope="module")
def iso(tmp_path_factory):
    out = tmp_path_factory.mktemp("disc") / "en.iso"
    build.build(out)
    yield out
    out.unlink()  # 150 MB, and pytest keeps the folders of its last runs


@pytest.fixture(scope="module")
def old():
    return build.read_disc()


@pytest.fixture(scope="module")
def new(iso):
    return build.read_disc(iso)


@pytest.fixture(scope="module")
def program(new, tmp_path_factory):
    """The new program, read back from the EBOOT.BIN the PSP runs."""
    import pyeboot
    tmp = tmp_path_factory.mktemp("eboot")
    (tmp / "EBOOT.BIN").write_bytes(new[build.EBOOT])
    pyeboot.decrypt(str(tmp / "EBOOT.BIN"), str(tmp / "plain.elf"))
    return (tmp / "plain.elf").read_bytes()


def raw_string(prog, seg, address):
    at = prog.file(seg, address)
    return b"" if at is None else prog.data[at:prog.data.index(b"\0", at)]


def in_program(entry):
    """The bytes an entry of program.json has in the game."""
    utf8 = entry["box"] == "save"
    return (script.centre(entry["en"]) if entry["box"] == "warning" else entry["en"]).encode("utf-8" if utf8 else "cp932")


def test_only_meant_files_change(old, new, iso):
    stories = {p for p in old if script.is_story(p)}
    meant = stories | {build.EBOOT, script.XMB, engine.JIS2UCS, *engine.FONTS} | {f"{build.PICTURES}{n}.LSD" for n in gfx.names()}
    assert len(stories) == 48 and list(new) == list(old)
    assert {p for p in old if new[p] != old[p]} == meant
    # the raw image too: outside those files, their directory entries and the volume size, no byte differs
    before, after = bytearray(build.ROM.read_bytes()), bytearray(iso.read_bytes())
    spans = [(16 * 2048 + 80, 8)]
    with open(build.ROM, "rb") as f:
        for path, lba, size, entry in iso9660.listing(f):
            if path in meant:
                spans += [(lba * 2048, -(-size // 2048) * 2048), (entry + 2, 16)]
    del after[len(before):]
    for at, size in spans:
        before[at:at + size] = after[at:at + size] = bytes(size)
    assert before == after


def test_program_writes(old, program):
    """Nothing in the program changes outside the patches, the text slots, the log strings and the moved strings' users."""
    plain, prog = old[build.BOOT], elf.Elf(old[build.BOOT])
    allowed = set()

    def allow(seg, address, size):
        at = prog.file(seg, address)
        allowed.update(range(at, at + size))
    for at, code, _ in engine.CODE:
        allow(0, at, 4 * len(code.split()))
    for at in [*engine.SET_X, *engine.SET_SQUEEZE]:
        allow(0, at, 2)
    for at in captions.CALLS:
        allow(0, at, 4)
    for seg, start, end in MENUS:
        allow(seg, start, end - start)
    for start, end in [*engine.SPARE, engine.CAPTION_ROOM]:
        allow(0, start, end - start)
    for entry, _, _, room, _ in script.texts(build.BOOT, plain):
        address = int(entry["id"], 16)
        allow(0, address, room)
        for typ, seg, at in prog.refs[0, address]:
            if typ == elf.R_LO16:
                allow(seg, at, 2)
    errors, _ = romdiff.check(plain, program[:len(plain)], allowed, [])
    assert errors == [] and not any(program[len(plain):])


def test_no_jump_into_a_patch(old):
    """No branch of the original lands inside a run of code that was replaced as a whole."""
    prog = elf.Elf(old[build.BOOT])
    targets = {a for (_, at), (seg, a) in prog.targets.items() if seg == 0 and a < script.RODATA.start}
    for at in range(0, 0x77000, 4):
        word = prog.word(0, at)
        op = word >> 26
        if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or word >> 24 == 0x45:
            targets.add(at + 4 + 4 * ((word & 0xFFFF ^ 0x8000) - 0x8000))
    assert len(targets) > 1000
    for at, code, _ in engine.CODE:
        assert not targets & set(range(at + 4, at + 4 * len(code.split()), 4)), hex(at)


def test_story_text(old, new):
    """Each script says what script/ says, and differs from the original in nothing but text and bubble size."""
    back = str.maketrans({code: char for char, code in engine.STAND_IN.items()})

    def rest(path, plain):
        out = bytearray(plain)
        for _, at, size, _, _ in reversed(script.texts(path, plain)):
            del out[at:at + size]
        return re.sub(rb"(?m)^(DrawMessage\(\d,)\d", rb"\1", bytes(out))
    count = 0
    for path in filter(script.is_story, old):
        plain = build.unpack(path, new[path])
        got = [t[0]["jp"].translate(back) for t in script.texts(path, plain)]
        assert got == [e["en"] for e in script.load(path)], path
        assert rest(path, plain) == rest(path, build.unpack(path, old[path])), path
        assert max(plain) < 0x80 or not WIDE.search(plain.decode("cp932").translate(back)), path
        count += len(got)
    assert count == 400


def test_program_text(old, program):
    """Whoever used a Japanese string now gets its English."""
    was, now = elf.Elf(old[build.BOOT]), elf.Elf(program)
    entries = script.load(build.BOOT)
    assert len(entries) == 80
    for e in entries:
        users = was.refs[0, int(e["id"], 16)]
        assert users, e["id"]
        for _, seg, at in users:
            assert raw_string(now, *now.targets[seg, at]) == in_program(e), e["id"]


def test_captions_text(old, program):
    """Every caption is in the table under the size of its voice."""
    prog = elf.Elf(program)
    room = [prog.word(0, a) for a in range(*engine.CAPTION_ROOM, 4)]
    table = set(zip(room, room[1:]))
    entries = script.load(script.CAPTIONS)
    assert len(entries) == 13
    for e in entries:
        path = captions.SOUND.format(e["id"].upper())
        text = script.centre(e["en"]).encode("cp932") + b"\0"
        first = prog.file(0, engine.CAPTION_ROOM[0])
        assert (len(build.unpack(path, old[path]) if build.is_packed(path) else captions.lsd.decode(old[path])),
                program.index(text, first) - first + engine.CAPTION_ROOM[0]) in table, e["id"]


def japanese(prog):
    """{address: text} of the Japanese strings the program points at"""
    left = {}
    for seg, address in list(prog.refs):
        if seg == 0 and address < 0x77000:
            continue  # code
        raw = raw_string(prog, seg, address)
        for encoding in ("utf-8", "cp932"):
            try:
                text = raw.decode(encoding)
            except UnicodeDecodeError:
                continue
            # floats and packed numbers decode as one kanji or as half-width kana; the game's texts are full-width
            if len(WIDE.findall(text)) >= 2 and script.PRINTABLE.fullmatch(text):
                left[f"{'d:' if seg else ''}{address:x}"] = text
            break
    return left


def test_no_japanese_left(old, new, program):
    """No string the program points at is Japanese. What stays in the file is an old slot nobody points at any more."""
    prog, texts = elf.Elf(program), script.texts(build.BOOT, old[build.BOOT])
    assert set(japanese(elf.Elf(old[build.BOOT]))) == {e["id"] for e, *_ in texts}  # the scan sees them all in the original
    assert japanese(prog) == {}
    slots = [range(int(e["id"], 16), int(e["id"], 16) + room) for e, _, _, room, _ in texts]
    kana = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81\x5b){3,}|(?:\xe3[\x81-\x83][\x80-\xbf]|\xef\xbd[\x81-\x9a]){3,}"
    base = prog.file(0, 0)
    for m in re.finditer(kana, program):
        assert any(m.start() - base in slot for slot in slots), (hex(m.start()), m[0])
    assert sfo.read(new[script.XMB])["TITLE"][-1] == script.load(script.XMB)[0]["en"]
    for name, value in sfo.read(new[script.XMB]).items():
        assert not WIDE.search(str(value[-1])), name


def test_no_japanese_in_other_files(new):
    """No file that isn't sound, picture, font, character table or the PSP's own update holds a Japanese sentence."""
    kana = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81\x5b){4,}|(?:\xe3[\x81-\x83][\x80-\xbf]){4,}")
    skip = ("/sound/", "/pp2/", "/UPDATE/", ".PGF", ".PNG", ".AT3", "BOOT.BIN", "jis2ucs.bin")
    rest = [p for p in new if not any(s in p for s in skip)]
    assert len(rest) == 4
    for path in rest:
        assert not kana.search(new[path]), path
