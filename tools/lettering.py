"""Lettering for the redrawn pictures: the slanted, extruded cartoon headings and plain outlined text."""
import math

from PIL import Image, ImageChops, ImageDraw

from cells import BOLD, EXTRA, SS as FINE, font  # noqa: F401  (BOLD and EXTRA: for pictures.py)

SS = 4  # headings are drawn this much larger, then reduced
LILITA = "LilitaOne-Regular.ttf"
HOP = (0, 1, -1, 1, 0, -1, 1)  # letters dance a little, in % of their height x 4


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def shift(mask, dx, dy):
    out = Image.new("L", mask.size)
    out.paste(mask, (round(dx), round(dy)))
    return out


def grow(mask, r):
    out = mask
    for i in range(16):
        a = i * math.pi / 8
        out = ImageChops.lighter(out, shift(mask, r * math.cos(a), r * math.sin(a)))
    return out


def letters(size, text, box, lean=0.12, name=LILITA, hop=True):
    """Mask (SS times `size`) with `text` stretched to fill box = x0, y0, x1, y1."""
    f = font(name, 200)
    bottom, pen, page = 320, 60, Image.new("L", (int(f.getlength(text)) + 200, 460))
    for i, c in enumerate(text):
        dy = 4 * HOP[i % len(HOP)] if hop and c != " " else 0
        spot = Image.new("L", page.size)
        ImageDraw.Draw(spot).text((pen, bottom + dy), c, font=f, fill=255, anchor="ls")
        page = ImageChops.lighter(page, spot)
        pen += f.getlength(c)
    if lean:
        page = page.transform(page.size, Image.AFFINE, (1, lean, -lean * bottom, 0, 1, 0), Image.BICUBIC)
    page = page.crop(page.point(lambda v: 255 * (v > 128)).getbbox())
    x0, y0, x1, y1 = (round(v * SS) for v in box)
    out = Image.new("L", (size[0] * SS, size[1] * SS))
    out.paste(page.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    return out


def gradient(size, box, top, bottom):
    y0, y1 = box[1] * SS, box[3] * SS
    column = Image.new("RGB", (1, size[1] * SS))
    for y in range(column.height):
        k = min(max((y - y0) / (y1 - y0), 0), 1)
        column.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(top, bottom)))
    return column.resize((size[0] * SS, size[1] * SS), Image.NEAREST)


class Style:
    """face: top and bottom colour, side: the dark body, line: thin line round the face, depth: how far the body reaches up and
    to the left, rim: width of the body round the letters."""

    def __init__(self, top, bottom, side, line, depth=(6, 3), rim=1.6):
        self.top, self.bottom, self.side, self.line = map(rgb, (top, bottom, side, line))
        self.depth, self.rim = depth, rim

    def body(self, face):
        """The dark mass: the letters, drawn out to the upper left."""
        wide, out = grow(face, self.rim * SS), None
        steps = max(self.depth) * SS // 2
        for i in range(steps + 1):
            step = shift(wide, -self.depth[0] * SS * i / max(steps, 1), -self.depth[1] * SS * i / max(steps, 1))
            out = step if out is None else ImageChops.lighter(out, step)
        return out

    def face_box(self, box):
        """The letters' box when the whole heading, body and all, is to fill `box`."""
        x0, y0, x1, y1 = box
        return x0 + self.depth[0] + self.rim, y0 + self.depth[1] + self.rim, x1 - self.rim, y1 - self.rim

    def paint(self, page, face, body, box):
        page.paste(self.side, (0, 0), body)
        page.paste(self.line, (0, 0), grow(face, 0.7 * SS))
        page.paste(gradient((page.width // SS, page.height // SS), box, self.top, self.bottom), (0, 0), face)


def heading(old, text, box, style, lean=0.12):
    """`text` over the picture; the heading fills box."""
    left, top = max(int(box[0]) - 3, 0), max(int(box[1]) - 3, 0)
    size = min(int(box[2]) + 4, old.width) - left, min(int(box[3]) + 4, old.height) - top
    inner = style.face_box((box[0] - left, box[1] - top, box[2] - left, box[3] - top))
    face = letters(size, text, inner, lean)
    page = Image.new("RGBA", face.size)
    style.paint(page, face, style.body(face), inner)
    old.alpha_composite(page.reduce(SS), (left, top))
    return old


def sign(size, text, box, style, oval, paper, shade, glow, drop=3, lean=0.12):
    """A heading on an oval board, both in one outline with a thick lower edge."""
    inner = style.face_box(box)
    face = letters(size, text, inner, lean)
    body = style.body(face)
    page = Image.new("RGBA", face.size)
    board = Image.new("L", face.size)
    ImageDraw.Draw(board).ellipse([v * SS for v in oval], fill=255)
    board = ImageChops.lighter(board, grow(body, 2.2 * SS))
    edge = grow(board, 1.3 * SS)
    edge = ImageChops.lighter(edge, ImageChops.lighter(shift(edge, 0, drop * SS), shift(edge, 0, drop * SS / 2)))
    page.paste((*rgb(glow), 150), (0, 0), grow(edge, 1.8 * SS))
    page.paste(rgb(shade), (0, 0), edge)
    page.paste(rgb(paper), (0, 0), board)
    style.paint(page, face, body, inner)
    return page.reduce(SS)


def line(old, text, box, size, fill, name=EXTRA, align="c", rim=None, width=1.0, drop=None, squeeze=0.7, lean=0):
    """One line of plain text on the picture, squeezed when it is wider than box. rim: (px, colour), drop: (dx, dy, colour)."""
    x0, y0, x1, y1 = box
    f = font(name, round(size * FINE))
    long = f.getlength(text) / FINE
    room = x1 - x0 - 2 * (rim[0] if rim else 0)
    scale = min(1.0, room / long)
    if scale < squeeze:
        raise ValueError(f"{text!r}: {long:.0f} px of letters in {room:.0f}")
    top = f.getbbox("H", anchor="ls")[1]
    page = Image.new("L", (round(long * FINE) + 8 * FINE, (y1 - y0) * FINE))
    base = ((y1 - y0) * FINE - top) / 2
    ImageDraw.Draw(page).text((4 * FINE, base), text, font=f, fill=255, anchor="ls")
    if lean:
        page = page.transform(page.size, Image.AFFINE, (1, lean, -lean * base, 0, 1, 0), Image.BICUBIC)
    page = page.resize((round(page.width * scale), page.height), Image.LANCZOS)
    spare = x1 - x0 - long * scale
    x = x0 + {"l": rim[0] if rim else 0, "c": spare / 2, "r": spare - (rim[0] if rim else 0)}[align] - 4 * scale
    mask = Image.new("L", (old.width * FINE, (y1 - y0) * FINE))
    mask.paste(page, (round(x * FINE), 0))
    ink = Image.new("RGBA", mask.size)
    if drop:
        ink.paste(rgb(drop[2]), (0, 0), shift(mask, drop[0] * FINE, drop[1] * FINE))
    if rim:
        ink.paste(rgb(rim[1]), (0, 0), grow(mask, rim[0] * FINE))
    ink.paste(rgb(fill), (0, 0), mask)
    old.alpha_composite(ink.reduce(FINE), (0, y0))
    return old
