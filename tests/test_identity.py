"""Unpack everything, change nothing, repack: the original disc back, byte for byte. Keep this green forever."""
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import lsd  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


def unpack_pack(path, stored):
    """One file through the build with no edit, plus proof that an edited one would survive our packer."""
    plain = build.unpack(path, stored)
    if build.is_packed(path):
        assert lsd.decode(lsd.encode(plain)) == plain, path
    return build.pack(path, plain, stored)


@pytest.fixture(scope="module")
def disc():
    return build.read_disc()


def test_identity(disc, tmp_path):
    packed = sorted((p for p in disc if build.is_packed(p)), key=lambda p: -len(disc[p]))  # longest first: even workers
    assert len(packed) == 500
    files = {p: unpack_pack(p, disc[p]) for p in disc if not build.is_packed(p)}
    with ProcessPoolExecutor(8) as pool:
        files.update(zip(packed, pool.map(unpack_pack, packed, [disc[p] for p in packed])))
    out = tmp_path / "identity.iso"
    build.repack(out, files, disc)
    with open(out, "rb") as f:
        assert hashlib.file_digest(f, "sha1").hexdigest() in (ROOT / "rom.sha1").read_text(encoding="utf-8")


def test_edits_land(disc, tmp_path):
    """One edited script and one edited program byte read back from the new disc; every other file is untouched."""
    pyeboot = pytest.importorskip("pyeboot")
    script = "/PSP_GAME/USRDIR/data/pp2/aa00.LSD"
    text = build.unpack(script, disc[script]) + b"\r\n" * 3000  # outgrows its sectors, so it has to move
    prog = bytearray(disc[build.BOOT])
    prog[-1] ^= 1
    out = tmp_path / "edited.iso"
    build.repack(out, {script: build.pack(script, text, disc[script]), build.BOOT: bytes(prog)}, disc)
    new = build.read_disc(out)
    assert {p for p in disc if new[p] != disc[p]} == {script, build.EBOOT}
    assert build.unpack(script, new[script]) == text
    (tmp_path / "EBOOT.BIN").write_bytes(new[build.EBOOT])
    pyeboot.decrypt(str(tmp_path / "EBOOT.BIN"), str(tmp_path / "plain.elf"))
    assert (tmp_path / "plain.elf").read_bytes()[:len(prog)] == prog
