"""English graphics: redraws every image of docs/re/graphics.tsv from the original one, at build time.

    python -X utf8 tools/gfx.py [NAME ..]     -> work/gfx/NAME.png (the English), work/gfx/NAME.cmp.png (original | English)

redraw({name: gim bytes}) gives the new files; engine.py points the menu code at the new cells. No image is kept in the repo:
they hold the game's own art. The menus draw their words as rows of 18 px cells that move one by one, so a word is one long
plate here, cut between two letters at each cell edge (cells.py)."""
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

import cells
import credits
import pictures
import signs
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import gim  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DRAW = {**cells.SHEETS, **pictures.PICTURES, **credits.CREDITS, **signs.SIGNS}  # name -> function(RGBA image) -> RGBA image
PAIRS = {**pictures.PAIRS, **signs.SIGN_PAIRS}  # (left file, right file) -> function(joined image) -> joined image


def names():
    return set(DRAW) | {n for pair in PAIRS for n in pair}


def tim2(data):
    """The one TIM2 on the disc (staff03): 4 bits a pixel, row after row, 16 colours, PS2 alpha (0x80 = opaque)
    -> size, palette, where the pixels are"""
    clut, size, head = struct.unpack_from("<4xIIH", data, 16)
    if clut != 64 or data[16 + 19] != 4:
        raise ValueError("not the TIM2 we know")
    colours = data[16 + head + size:][:clut]
    palette = [(*colours[i:i + 3], min(colours[i + 3] * 2, 255)) for i in range(0, clut, 4)]
    return struct.unpack_from("<HH", data, 16 + 20), palette, slice(16 + head, 16 + head + size)


def read(data):
    if data[:4] == b"TIM2":
        size, palette, at = tim2(data)
        return None, Image.frombytes("RGBA", size, b"".join(bytes(palette[b & 15] + palette[b >> 4]) for b in data[at]))
    (img,) = gim.parse(data)
    w, h, rows = gim.to_rgba(data, img)
    return img, Image.frombytes("RGBA", (w, h), b"".join(rows))


def widen(data, width):
    """The same file with room for a wider picture (the game takes the size from the file)."""
    (img,) = gim.parse(data)
    pitch = (width * img.bpp // 8 + 15) // 16 * 16
    height = (img.h + 7) // 8 * 8 if img.swz else img.h
    old, new = img.pix_end - img.pix, pitch * height
    out = bytearray(data[:img.pix] + bytes(new) + data[img.pix_end:])
    head = img.block + struct.unpack_from("<I", data, img.block + 12)[0]
    struct.pack_into("<H", out, head + 8, width)
    struct.pack_into("<I", out, head + 0x20, struct.unpack_from("<I", data, head + 0x20)[0] + new - old)
    for block in (16, 32, img.block):  # file, picture, image: each holds the next
        for field in (4, 8):
            size, = struct.unpack_from("<I", data, block + field)
            if size > old:
                struct.pack_into("<I", out, block + field, size + new - old)
    return bytes(out)


def snap(image, palette):
    """Every pixel in a colour of the palette. Pixels nobody touched are there already; gim.encode's own search takes a
    second per picture for the rest."""
    known = {bytes(c): bytes(c) for c in palette}

    def nearest(px):
        def far(c):
            return (px[3] + c[3]) / 510 * sum((a - b) ** 2 for a, b in zip(px[:3], c[:3])) + 3 * (px[3] - c[3]) ** 2
        return bytes(min(palette, key=far))
    raw, out = image.tobytes(), bytearray()
    for i in range(0, len(raw), 4):
        px = raw[i:i + 4]
        if px not in known:
            # shortcut: 5 bits a channel, so blended edges ask for a few hundred colours, not thousands
            key = bytes(v & 0xF8 | v >> 5 for v in px)
            if key not in known:
                known[key] = nearest(key)
            known[px] = known[key]
        out += known[px]
    return Image.frombytes("RGBA", image.size, bytes(out))


def write(data, image):
    if data[:4] == b"TIM2":
        size, palette, at = tim2(data)
        raw = snap(image, palette).tobytes()
        index = [palette.index(tuple(raw[i:i + 4])) for i in range(0, len(raw), 4)]
        return data[:at.start] + bytes(a | b << 4 for a, b in zip(index[::2], index[1::2])) + data[at.stop:]
    (img,) = gim.parse(data)
    if image.width != img.w:
        data = widen(data, image.width)
        (img,) = gim.parse(data)
    if image.size != (img.w, img.h):
        raise ValueError(f"{image.size} is not the size of the original, {(img.w, img.h)}")
    raw = snap(image, gim.palette(data, img)).tobytes()
    return gim.encode(data, img, [raw[y:y + 4 * img.w] for y in range(0, len(raw), 4 * img.w)], False)


def one(job):
    """One picture, or the two halves of one -> [(name, new gim bytes)]"""
    key, datas = job
    pics = [read(d)[1] for d in datas]
    if len(pics) == 1:
        return [(key, write(datas[0], DRAW[key](pics[0])))]
    a, b = pics
    both = Image.new("RGBA", (a.width + b.width, a.height))
    both.paste(a, (0, 0))
    both.paste(b, (a.width, 0))
    both = PAIRS[key](both)
    halves = both.crop((0, 0, a.width, a.height)), both.crop((a.width, 0, both.width, a.height))
    return [(n, write(d, im)) for n, d, im in zip(key, datas, halves)]


def redraw(files):
    """{name: gim bytes} -> the same with English art."""
    jobs = [(n, [files[n]]) for n in DRAW if n in files] + [(p, [files[n] for n in p]) for p in PAIRS if p[0] in files]
    if len(jobs) < 4:
        return dict(pair for job in jobs for pair in one(job))
    with ProcessPoolExecutor(4) as pool:
        return dict(pair for done in pool.map(one, jobs) for pair in done)


def main(argv):
    raw, out = ROOT / "work/lsd", ROOT / "work/gfx"
    out.mkdir(parents=True, exist_ok=True)
    wanted = {n for n in names() if not argv or n in argv or any(n in p and set(p) & set(argv) for p in PAIRS)}
    files = {n: next(raw.glob(f"{n}.*")).read_bytes() for n in wanted}
    for n, data in redraw(files).items():
        old, new = read(files[n])[1], read(data)[1]
        new.save(out / f"{n}.png")
        page = Image.new("RGBA", (old.width + new.width + 8, old.height), (96, 110, 130, 255))
        page.alpha_composite(old, (0, 0))
        page.alpha_composite(new, (old.width + 8, 0))
        ImageDraw.Draw(page).rectangle((old.width, 0, old.width + 7, old.height), fill=(40, 0, 40, 255))
        page.save(out / f"{n}.cmp.png")


if __name__ == "__main__":
    main(sys.argv[1:])
