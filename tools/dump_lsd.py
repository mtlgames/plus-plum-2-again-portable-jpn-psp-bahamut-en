"""Decode every data/pp2 LSD file on the original disc for reading: images to PNG, story scripts to UTF-8 text.

    python -X utf8 tools/dump_lsd.py            -> work/lsd/ (raw .gim/.tm2/.txt), work/png/, work/sheets/
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import lsd
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import gim  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PP2 = "PSP_GAME/USRDIR/data/pp2/"


def tim2(d):
    """The one TIM2 on the disc (staff03): 4bpp linear, 16 RGBA entries, PS2 alpha (0x80 = opaque)."""
    _, clut, size, head, _, _, _, clut_fmt, bpp, w, h = struct.unpack_from("<IIIHHBBBBHH", d, 16)
    assert (bpp, clut_fmt & 0x3F, clut) == (4, 3, 64)
    px = d[16 + head:16 + head + size]
    pal = d[16 + head + size:][:clut]
    pal = [pal[i:i + 3] + bytes([min(pal[i + 3] * 2, 255)]) for i in range(0, clut, 4)]
    return Image.frombytes("RGBA", (w, h), b"".join(pal[b & 15] + pal[b >> 4] for b in px))


def sheets(pngs, out, width=1440, height=1100):
    """Pack labelled images (over grey, so white and black text both show) into sheets."""
    out.mkdir(parents=True, exist_ok=True)
    page, x, y, row, n, names = None, 0, 0, 0, 0, []
    for p in pngs:
        im = Image.open(p)
        if x + im.width > width:
            x, y, row = 0, y + row, 0
        if page is None or y + im.height + 14 > height:
            if page:
                page.save(out / f"{n:02}.png")
                n += 1
            page, x, y, row = Image.new("RGB", (width, height), (90, 110, 130)), 0, 0, 0
        page.paste(im, (x, y + 12), im)
        ImageDraw.Draw(page).text((x, y), p.stem, (255, 255, 0))
        x, row = x + max(im.width, 90) + 6, max(row, im.height + 14)
        names.append((f"{n:02}", p.stem, im.width, im.height))
    page.save(out / f"{n:02}.png")
    (out / "index.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in names), encoding="utf-8")
    return n + 1


def main():
    raw, png = ROOT / "work/lsd", ROOT / "work/png"
    raw.mkdir(parents=True, exist_ok=True)
    png.mkdir(parents=True, exist_ok=True)
    disc = ROOT / "work/disc" / PP2
    if not disc.is_dir():
        sys.exit("unpack the disc first: python -X utf8 tools/run_skill.py iso9660.py x rom/<iso> work/disc")
    for f in sorted(disc.glob("*.LSD")):
        d = lsd.decode(f.read_bytes())
        if d[:4] == b"MIG.":
            (raw / f"{f.stem}.gim").write_bytes(d)
            (img,) = gim.parse(d)
            w, h, rows = gim.to_rgba(d, img)
            Image.frombytes("RGBA", (w, h), b"".join(rows)).save(png / f"{f.stem}.png")
        elif d[:4] == b"TIM2":
            (raw / f"{f.stem}.tm2").write_bytes(d)
            tim2(d).save(png / f"{f.stem}.png")
        else:
            (raw / f"{f.stem}.txt").write_text(d.decode("cp932"), encoding="utf-8", newline="")
    pages = sheets(sorted(png.glob("*.png")), ROOT / "work/sheets")
    print(len(list(png.glob("*.png"))), "images,", len(list(raw.glob("*.txt"))), "scripts,", pages, "sheets")


if __name__ == "__main__":
    main()
