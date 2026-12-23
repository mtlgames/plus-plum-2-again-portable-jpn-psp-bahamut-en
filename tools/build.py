"""Build build/plusplum2_en.iso from the clean dump. Refuses any dump that isn't the one in rom.sha1.

    python -X utf8 tools/build.py

The English comes from script/ (tools/script.py).
unpack() gives a file as the game sees it, pack() stores an edited one, repack() writes the disc. A file whose unpacked
bytes did not change goes back exactly as it was stored, so a build with no edits is the original disc
(tests/test_identity.py)."""
import tempfile
from functools import lru_cache
from pathlib import Path

import captions
import check_rom
import engine
import gfx
import iso9660
import lsd
import script

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Plus_Plum_2_Again_Portable_JPN_PSP-BAHAMUT.iso"
OUT = ROOT / "build/plusplum2_en.iso"
BOOT = "/PSP_GAME/SYSDIR/BOOT.BIN"  # the plain program: edit this one
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"  # the same program encrypted: the PSP runs this one
PICTURES = "/PSP_GAME/USRDIR/data/pp2/"


def read_disc(iso=ROM):
    """{path: bytes as stored}"""
    files = {}
    with open(iso, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            f.seek(lba * 2048)
            files[path] = f.read(size)
    return files


def is_packed(path):
    """Images and story scripts. The sounds are LSD too, but nothing edits them."""
    return "/data/pp2/" in path and path.endswith(".LSD")


@lru_cache(maxsize=4)  # pack() asks again for the file its caller just unpacked; decoding is the slow part
def unpack(path, stored):
    return lsd.decode(stored) if is_packed(path) else stored


def pack(path, plain, stored):
    """`stored` is the original: returned as it is when `plain` has no change (we don't match its packer's bytes)."""
    if plain == unpack(path, stored):
        return stored
    return lsd.encode(plain) if is_packed(path) else plain


def sign(plain):
    """EBOOT.BIN from the plain program."""
    import pyeboot
    with tempfile.TemporaryDirectory() as tmp:
        elf, out = Path(tmp, "plain.elf"), Path(tmp, "EBOOT.BIN")
        elf.write_bytes(plain)
        pyeboot.sign(str(elf), str(out), "1")
        return out.read_bytes()


def repack(out, files, disc):
    """Write the disc `disc` (read_disc) to `out` with `files`, {path: stored bytes}. An edited BOOT.BIN goes in as EBOOT.BIN."""
    files = dict(files)
    if files.get(BOOT, disc[BOOT]) != disc[BOOT]:
        files[EBOOT] = sign(files.pop(BOOT))
    iso9660.patch(ROM, out, files)


def build(out=OUT, load=script.load):
    """load(path): the entries (id, en) to put into that file of the disc."""
    check_rom.check()
    out.parent.mkdir(exist_ok=True)
    disc = read_disc()
    files = {}
    for p in filter(script.file_of, disc):
        plain = script.insert(p, unpack(p, disc[p]), load(p))
        if p == BOOT:
            plain = captions.insert(plain, load(script.CAPTIONS), disc)
        files[p] = pack(p, engine.patch_program(plain) if p == BOOT else plain, disc[p])
    art = {n: f"{PICTURES}{n}.LSD" for n in gfx.names()}
    for n, plain in gfx.redraw({n: unpack(p, disc[p]) for n, p in art.items()}).items():
        files[art[n]] = pack(art[n], plain, disc[art[n]])
    files[engine.JIS2UCS] = engine.patch_table(disc[engine.JIS2UCS])
    files.update((p, engine.patch_font(p, disc[p])) for p in engine.FONTS)
    repack(out, files, disc)
    print(f"built {out.relative_to(ROOT).as_posix()} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
