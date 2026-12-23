"""The facts in docs/re/ that later phases build on, checked against the disc itself."""
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import elf  # noqa: E402
import iso9660  # noqa: E402
import lsd  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
DATA = "/PSP_GAME/USRDIR/data/"


@pytest.fixture(scope="module")
def disc():
    with open(build.ROM, "rb") as f:
        files = {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}

        def read(path):
            lba, size = files[path]
            f.seek(lba * 2048)
            return f.read(size)
        yield files, read


def test_lsd_modes(disc):
    """One file of every mode decodes to its header size and a known magic; our encoder round-trips."""
    files, read = disc
    seen = {}
    for path, (_, size) in sorted(files.items(), key=lambda x: x[1][1]):
        if path.startswith(DATA + "pp2/") and path.endswith(".LSD"):
            raw = read(path)
            seen.setdefault(raw[4:6], raw)
    assert set(seen) == {b"NH", b"BH", b"NR", b"BR", b"ND", b"BD", b"WD", b"WR", b"SR"}
    for raw in seen.values():
        plain = lsd.decode(raw)
        assert plain.startswith((b"MIG.00.1PSP", b"TIM2", b":LABEL_INIT"))
        assert lsd.decode(lsd.encode(plain)) == plain


def test_boot_is_eboot(disc, tmp_path):
    """BOOT.BIN is the plain ELF of EBOOT.BIN, so the build can patch it and re-sign."""
    pyeboot = pytest.importorskip("pyeboot")
    _, read = disc
    eboot = tmp_path / "EBOOT.BIN"
    eboot.write_bytes(read("/PSP_GAME/SYSDIR/EBOOT.BIN"))
    plain = read("/PSP_GAME/SYSDIR/BOOT.BIN")
    pyeboot.decrypt(str(eboot), str(tmp_path / "plain.elf"))
    assert (tmp_path / "plain.elf").read_bytes()[:len(plain)] == plain


def test_every_elf_string_is_relocated(disc):
    """Each Shift-JIS sentence in .rodata has a relocated reference, so all of them can move."""
    _, read = disc
    e = elf.Elf(read("/PSP_GAME/SYSDIR/BOOT.BIN"))
    rodata = e.data[e.file(0, 0x7F5A0):e.file(0, 0x89200)]
    found = 0
    for m in re.finditer(rb"[^\0]+", rodata):
        text = e.string(0, 0x7F5A0 + m.start())
        if text and re.search("[ぁ-ん][ぁ-んァ-ヶ一-龠]|[ァ-ヶ一-龠]{2}[ぁ-ん]", text):
            assert e.refs[0, 0x7F5A0 + m.start()], text
            found += 1
    assert found == 77


def test_graphics_survey_covers_every_image(disc):
    files, _ = disc
    rows = [r.split("\t") for r in (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    assert all(len(r) == 5 and r[1] in ("text", "cells", "art", "none") and (r[1] == "none") == (r[3] == "-") for r in rows)
    globs = [g for r in rows for g in r[0].split()]
    names = [p[len(DATA) + 4:-4] for p in files if p.startswith(DATA + "pp2/")]
    images = [n for n in names if not re.fullmatch(r"(aa|bb|cc|dd)\d\d", n)]  # those 48 are the story scripts
    assert len(names) - len(images) == 48
    assert [n for n in images if sum(fnmatchcase(n, g) for g in globs) != 1] == []
    assert [g for g in globs if not any(fnmatchcase(n, g) for n in images)] == []
