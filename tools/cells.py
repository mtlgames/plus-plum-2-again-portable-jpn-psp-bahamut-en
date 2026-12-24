"""The menu words: sheets of square cells, and the tables and constants in the program that pick cells from them.

Each label below is one plate with an English word on it, cut into as many cells as the Japanese label has (the code draws
that many); a cell a short word leaves over is transparent. Tables and code: docs/re/graphics.md, "Cell labels"."""
import struct
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "fonts"
BOLD, EXTRA = "MPLUSRounded1c-Bold-ascii.ttf", "MPLUSRounded1c-ExtraBold-ascii.ttf"
WHITE = (255, 252, 246)
SS = 8  # letters are drawn this much larger, then reduced


@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def split(text, n, width, room, name=EXTRA, size=14):
    """Cut `text` into n parts whose letters fill cells of `width` px most evenly -> [(part, x scale)]."""
    f = font(name, size * SS)
    spare = [room if i in (0, n - 1) else 0 for i in range(n)]  # the plate's round ends
    if not isinstance(text, str):
        return [(part, (width - s) * SS / f.getlength(part)) for part, s in zip(text, spare, strict=True)]
    adv = [f.getlength(c) / SS for c in text]
    if n == 1:
        spare = [2 * room]
    even = (n * width - sum(spare)) / sum(adv)
    best = {(0, 0): (0, [])}
    for i in range(n):
        for a in range(len(text)):
            if (i, a) not in best:
                continue
            cost, parts = best[i, a]
            for b in range(a + 1, len(text) + 1):
                part = text[a:b]
                scale = (width - spare[i]) / sum(adv[a:b])
                c = cost + (scale / even - 1) ** 2 + (scale > even * 1.4)
                if (i + 1, b) not in best or c < best[i + 1, b][0]:
                    best[i + 1, b] = (c, parts + [(part, scale)])
    return best[n, len(text)][1]


def words(text, n, width=18, height=18, room=2, size=14, widest=1.15, light=False, parts=None):
    """The letters of a label as an alpha mask, n cells wide; no letter crosses a cell edge. parts: the letters per cell."""
    squeeze = (n * width - 2 * room) * SS / font(EXTRA, size * SS).getlength(text)
    name = BOLD if squeeze < 0.8 or light else EXTRA  # the heavy strokes run together when squeezed
    if squeeze < 0.8:
        size = max(11, round(size * squeeze / 0.85))  # smaller letters read better than narrower ones
    f = font(name, size * SS)
    mask = Image.new("L", (n * width * SS, height * SS))
    box = f.getbbox("H", anchor="ls")
    base = round((height * SS - box[1]) / 2) - SS  # room for descenders
    for i, (part, scale) in enumerate(split(parts or text, n, width, room, name, size)):
        x = (i * width + (room if i == 0 else 0)) * SS
        space = (width - (room if i == 0 else 0) - (room if i == n - 1 else 0)) * SS

        scale = min(scale, widest)
        gap = (space - f.getlength(part) * scale) / len(part)  # what is left over goes between the letters
        if gap > SS and n in (2, 3) and i in (0, n - 1):  # to the end of a short plate: "On", not "O n"
            x += (gap - SS) * len(part) if i == 0 else 0
            gap = SS
        for c in part:
            glyph = Image.new("L", (int(f.getlength(c)) + 2 * SS, height * SS))
            ImageDraw.Draw(glyph).text((SS, base), c, font=f, fill=255, anchor="ls")
            glyph = glyph.resize((max(1, round(glyph.width * scale)), glyph.height), Image.LANCZOS)
            mask.paste(255, (round(x + gap / 2 - SS * scale), 0), glyph)
            x += f.getlength(c) * scale + gap
    return mask.resize((n * width, height), Image.BOX)


def blank_tile(sheet, boxes):
    """A tile with no glyph: per pixel the commonest colour of many tiles, ink (the only colours with blue in them) aside."""
    tiles = [sheet.crop(b) for b in boxes]
    out = Image.new("RGBA", tiles[0].size)
    for y in range(out.height):
        for x in range(out.width):
            seen = Counter(t.getpixel((x, y)) for t in tiles)
            paper = Counter({c: n for c, n in seen.items() if c[2] < 90 or c[3] < 128})
            # ink on every tile: the least inky, or a speck of the glyph stays in the plate's edge
            out.putpixel((x, y), paper.most_common(1)[0][0] if paper else min(seen, key=lambda c: c[2]))
    return out


def plate(tile, n, plain=3):
    """An empty plate n cells wide: the tile's ends, and in between the least inky of the columns beside them."""
    w, h = tile.size
    out = Image.new("RGBA", (n * w, h))
    for y in range(h):
        colour = min((tile.getpixel((x, y)) for x in range(plain, plain + 4)), key=lambda c: c[2])
        out.paste(colour, (0, y, out.width, y + 1))
    out.paste(tile.crop((0, 0, plain, h)), (0, 0))
    out.paste(tile.crop((w - plain, 0, w, h)), (out.width - plain, 0))
    return out


def label(tile, text, n, **kw):
    out = plate(tile, n)
    out.paste(WHITE, (0, 0), words(text, n, *tile.size, **kw))
    return out


class Sheet:
    """Cells of `size` px every `pitch` px from `first`; labels: (text, cells the code draws, cells the word fills)."""
    size, pitch, first, columns, width = 18, 18, 0, 7, None
    dim = None  # rows from the normal cells to their dimmed copies
    looks = {}  # {label: what words() is told about it}

    def box(self, col, row):
        x, y = self.first + col * self.pitch, self.first + row * self.pitch
        return x, y, x + self.size, y + self.size

    def draw(self, old):
        new = Image.new("RGBA", (self.width or old.width, old.height))
        self.keep(old, new)
        for rows, tile in self.tiles(old):
            for text, spots in self.layout():
                art = label(tile, text, len(spots), **self.looks.get(text, {}))
                for i, (col, row) in enumerate(spots):
                    new.paste(art.crop((i * self.size, 0, (i + 1) * self.size, self.size)), self.box(col, row + rows)[:2])
        return new

    def keep(self, old, new):
        pass

    def tiles(self, old):
        for rows in (0, self.dim) if self.dim else (0,):
            yield rows, blank_tile(old, [self.box(c, r + rows) for r in range(self.dim or self.rows) for c in range(self.columns)])


class Strip(Sheet):
    """Sheets drawn in order with no table: the words lie cell after cell."""

    def __init__(self, rows, columns, texts, size=18):
        self.rows, self.columns, self.texts, self.size, self.pitch = rows, columns, texts, size, size

    def layout(self):
        at = 0
        for text, n in self.texts:
            yield text, [(i % self.columns, i // self.columns) for i in range(at, at + n)]
            at += n


class Table(Sheet):
    """Sheets whose cells the program looks up. labels: (text, cells drawn, cells the word fills, empty cells before it)."""
    across = None  # cells per row of the new sheet, when it is wider
    empty = None  # a cell with nothing in it
    labels = ()

    def layout(self):
        across = self.across or self.columns
        free = [(i % across, i // across) for i in range(across * self.dim)]
        if self.empty:
            free.remove(self.empty)
        for text, _, n, _ in self.labels:
            if len(free) < n:
                raise ValueError(f"no cells left for {text}")
            yield text, free[:n]
            del free[:n]

    def cells(self, *texts):
        """[(column, row)] of all cells the code draws for these labels."""
        spots, out = dict(self.layout()), []
        for text in texts:
            _, total, n, lead = next(x for x in self.labels if x[0] == text)
            out += [self.empty] * lead + spots[text] + [self.empty] * (total - n - lead)
        return out


class Title(Table):
    """title_btn: START line in rows 8-9, the copyright line below it stays."""
    dim = 4  # no empty cell: the labels fill all 28
    START = "Press the START button to begin"
    # "Tournament Mode" elsewhere: in these five cells its letters came out visibly smaller than the other labels'
    labels = [("Tournament", 5, 5, 0), ("Survival Battle", 7, 7, 0), ("Versus Mode", 5, 5, 0), ("Free Practice", 6, 6, 0),
              ("Options", 5, 5, 0)]
    looks = {"Options": dict(parts=(" O", "pt", "io", "ns", " "))}  # one letter in a cell leaves a hole after it
    # (label, dimmed, its u table, its v table); the first label's v table is a run of zeros
    WHERE = [(0, 0, 0xBC, None), (0, 1, 0xC4, 0xCC), (1, 0, 0xD4, 0xDC), (1, 1, 0xE4, 0xEC), (2, 0, 0xF4, 0xFC), (2, 1, 0x104, 0x10C),
             (2, 1, 0x114, 0x11C), (3, 0, 0x124, 0x12C), (3, 1, 0x134, 0x13C), (4, 0, 0x144, 0x14C), (4, 1, 0x154, 0x15C)]

    def draw(self, old):
        new = super().draw(old)
        art = label(next(self.tiles(old))[1], self.START, 13)
        for i in range(13):
            new.paste(art.crop((18 * i, 0, 18 * i + 18, 18)), self.box(i % 7, 8 + i // 7)[:2])
        new.paste(old.crop((0, 181, old.width, 216)), (0, 181))
        return new

    def tables(self):
        for i, dim, u, v in self.WHERE:
            spots = self.cells(self.labels[i][0])
            yield 1, u, [18 * c for c, _ in spots]
            rows = [18 * (r + self.dim * dim) for _, r in spots]
            if v:
                yield 1, v, rows
            elif any(rows):
                raise ValueError("the first title label has no row table: keep it in row 0")


class Pause(Table):
    """pauseword and netcontinue. The first label must stay in row 0, empty cell included: the code does not look its row up."""
    dim, empty = 3, (6, 0)

    def __init__(self, first, columns, rows):
        self.labels = [(first, 7, 4 if len(first) < 9 else 5, 0), ("Change Character", 11, 8, 0), ("Quit Game", 7, 5, 0)]
        self.at = columns, rows

    def tables(self):
        spots = self.cells(*(x[0] for x in self.labels))
        yield 0, self.at[0], [c for c, _ in spots]
        yield 0, self.at[1], [r for _, r in spots]


class Options(Table):
    pitch, first, columns, dim, width, across, empty = 19, 1, 6, 6, 240, 12, (11, 5)
    # Normal had 2 cells and Easy 4: LEVELS moves one over
    labels = [("Difficulty", 4, 4, 0), ("Easy", 3, 2, 0), ("Normal", 3, 3, 0), ("Hard", 3, 2, 1), ("BGM Volume", 5, 5, 0),
              ("SE Volume", 4, 4, 0), ("Story", 5, 3, 2), ("On", 2, 2, 0), ("Off", 2, 2, 0), ("Save/Load", 7, 4, 3),
              ("Button Setup", 5, 5, 0), ("How to Play", 5, 5, 0), ("Save", 3, 2, 0), ("Load", 3, 2, 0), ("Autosave", 5, 4, 0)]
    WHERE = [(0x17F8, 0x1808, ("Difficulty", "Easy", "Normal", "Hard")), (0x1818, 0x1820, ("BGM Volume",)), (0x1828, 0x182C, ("SE Volume",)),
             (0x1830, 0x183C, ("Story", "On", "Off")), (0x1848, 0x1850, ("Save/Load",)), (0x1858, 0x1860, ("Button Setup",)),
             (0x1868, 0x1870, ("How to Play",)), (0x1878, 0x1888, ("Save", "Load", "Autosave", "On", "Off"))]
    BUTTONS = ["Color\nChange", "Special\nMove"]  # 3 cells each: what a button does
    POPUP_X = 0x17DC, [208, 226, 244, 262, 280, 227, 245, 322, 340]  # the Japanese cells stood 19 px apart, not 18
    LEVEL_X = 0x17A4, [202, 220, 238, 289, 307, 325]  # Easy, Normal
    LEVELS = [  # (address, original code, new code): first cell and count, then first and end, of the lit level
        (0x4BB54, "24160004", "addiu $s6, $zero, 3"), (0x4BC24, "241e0008", "addiu $fp, $zero, 7"),
        (0x4BC2C, "24160002", "addiu $s6, $zero, 3"), (0x4C100, "24020008", "addiu $v0, $zero, 7"),
        (0x4C34C, "241e0008", "addiu $fp, $zero, 7")]

    def draw(self, old):
        new = super().draw(old)
        tile = next(self.tiles(old))[1]
        for i, text in enumerate(self.BUTTONS):
            art = plate(tile, 3)
            art.paste(WHITE, (0, 0), two_lines(text, 54, 18))
            for k in range(3):
                new.paste(art.crop((18 * k, 0, 18 * k + 18, 18)), self.box(3 * i + k, 12)[:2])
        return new

    def tables(self):
        for columns, rows, texts in self.WHERE:
            spots = self.cells(*texts)
            yield 1, columns, [c for c, _ in spots]
            yield 1, rows, [r for _, r in spots]
        for at, xs in (self.POPUP_X, self.LEVEL_X):
            yield 1, at, [b for x in xs for b in (x & 255, x >> 8)]


class Wireless(Table):
    """net_word. Each cell is drawn by its own call with constants; only the column can move freely, so every cell stays in
    the row its call names (ROWS) and the sheet is wider."""
    pitch, first, columns, dim, width = 19, 1, 6, 3, 256
    WORDS = [("Yes", 2, [(0, 1), (5, 6)]), ("No", 2, [(2, 3), (7, 8)]), ("First to 1", 4, [(10, 11, 12, 13)]),
             ("First to 2", 4, [(14, 15, 16, 17)]), ("First to 3", 4, [(18, 19, 20, 21)]), ("Small", 3, [(22, 23, 24)]),
             ("Normal", 2, [(25, 26)]), ("Large", 3, [(27, 28, 29)])]
    looks = {"Small": dict(size=11, light=True, parts=("S", "ma", "ll")), "Normal": dict(size=11, light=True),
             "Large": dict(size=11, light=True, parts=("L", "arg", "e"))}  # Normal has two cells: all three in its size
    ROWS = [0] * 11 + [1] * 3 + [0] + [1] * 3 + [0] + [1] * 5 + [0, 1, 2, 2, 2, 0]
    CALLS = [0x40E88, 0x40EB8, 0x40EE8, 0x40F18, 0x40F48, 0x40F78, 0x40FA8, 0x40FD8, 0x41008, 0x41038, 0x41070, 0x410A0, 0x410D0, 0x41100,
             0x41130, 0x41164, 0x41198, 0x411C8, 0x411F8, 0x4122C, 0x41260, 0x41294, 0x412CC, 0x412FC, 0x4132C, 0x41358, 0x41384, 0x413B0,
             0x413DC, 0x41408]

    def layout(self):
        used = Counter()
        for text, _, quads in self.WORDS:
            spots = []
            for q in quads[0]:
                row = self.ROWS[q]
                spots.append((used[row], row))
                used[row] += 1
            yield text, spots

    def columns_of(self):
        """{call: column}; a cell nothing was drawn for is the empty one behind the last."""
        out = dict.fromkeys(self.CALLS, 12)
        spots = dict(self.layout())
        for text, _, groups in self.WORDS:
            for quads in groups:
                for q, (col, _) in zip(quads, spots[text]):
                    out[self.CALLS[q]] = col
        return out


class Letters(Sheet):
    """ScoreBtn00/01: name entry letters and digits. A name holds cell numbers (14 per row). The kana cells become A-Z, a-z,
    0-9 and the signs, and the entry stops there; the score digits stay at 80, OK at 124."""
    columns = 14
    SIGNS = 116, 8  # + - # .. of the Japanese sheet
    LAST = (71, 72)  # the word for the last row

    def draw(self, old):
        new = Image.new("RGBA", old.size)
        for top in range(0, old.height, 162):
            spot = lambda i: (18 * (i % 14), top + 18 * (i // 14))  # noqa: E731
            tile = lambda i: (*spot(i), spot(i)[0] + 18, spot(i)[1] + 18)  # noqa: E731
            coin = blank_tile(old, [tile(i) for i in range(90, 116)])
            for i in range(26):
                art = coin.copy()
                art.paste(WHITE, (0, 0), words(chr(97 + i), 1, light=True))
                new.paste(art, spot(26 + i))
            for to, start, n in ((0, 90, 26), (52, 80, 10), (62, *self.SIGNS), (80, 80, 10), (124, 124, 1)):
                for i in range(n):
                    new.paste(old.crop(tile(start + i)), spot(to + i))
            art = label(blank_tile(old, [tile(i) for i in range(46)]), "Last", 2)
            new.paste(art, spot(self.LAST[0]))
        return new

    @staticmethod
    def code(name):
        """"Ma♪" -> cell numbers; 255 = no letter"""
        order = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-#♪♂♀※."
        return bytes(order.index(c) for c in name).ljust(3, b"\xff")


def two_lines(text, w, h):
    mask = Image.new("L", (w * SS, h * SS))
    f = font(BOLD, 9 * SS)
    for i, line in enumerate(text.split("\n")):
        ImageDraw.Draw(mask).text((w * SS / 2, (8 + 8 * i) * SS), line, font=f, fill=255, anchor="ms")
    return mask.resize((w, h), Image.BOX)


title, options, wireless = Title(), Options(), Wireless()
pause, again = Pause("Continue", 0x84F4C, 0x84F68), Pause("Play Again", 0x84F84, 0x84FA0)
SHEETS = {
    "title_btn": title.draw,
    "LoadingStr": Strip(1, 7, [("Loading", 7)]).draw,
    "demoword": Strip(4, 4, [("Demo  in Progress", 8), ("Press a Button", 8)]).draw,
    "warning00b": Strip(1, 6, [("NOTICE", 6)], 20).draw,
    "pauseword": pause.draw,
    "netcontinue": again.draw,
    "net_word": wireless.draw,
    "Option00": options.draw,
    "ScoreBtn00": Letters().draw,
    "ScoreBtn01": Letters().draw,
}

# The default high scores: three letters a name, tournament then survival, best to last. The code that fills them in is one
# `sb` per letter; the same slots now hold wider stores.
NAMES = {("a0", 0x18): ("Teo", "Kan", "Ma♪", "Flo", "ART", "Ari"), ("a1", 0x18): ("May", "Mnk", "Ton", "Feb", "Elm", "Pic")}
NAME_CODE = 0xCAAC, 0xCC60
LETTER_LIMITS = [  # (address, original code, new code): the last letter is 69 now, not 123
    (0x15578, "2c620078", "sltiu $v0, $v1, 65"), (0x15610, "2402007b", "addiu $v0, $zero, 69"),
    (0x15654, "2402007b", "addiu $v0, $zero, 69"),
    # "Last": both cells side by side in one row
    (0x14834, "26c50024", "addiu $a1, $s6, 90"), (0x1483C, "240200c6", "addiu $v0, $zero, 36"),
    # the same in the table after the attract demo
    (0x15D64, "24020024", "addiu $v0, $zero, 90"), (0x15D70, "240200c6", "addiu $v0, $zero, 36")]


def code_changes(word):
    """[(address, original code, new code)] of all menu changes in the program; word(address) reads the original."""
    out = LETTER_LIMITS + Options.LEVELS
    for call, column in wireless.columns_of().items():
        at = next(a for a in range(call, call - 48, -4) if word(a) >> 16 == 0x2408)  # addiu $t0, $zero, u
        out.append((at, f"{word(at):08x}", f"addiu $t0, $zero, {1 + 19 * column}"))
    for (base, first), names in NAMES.items():
        reg = {"a0": 4, "a1": 5}[base]
        slots = [a for a in range(*NAME_CODE, 4) if word(a) >> 26 == 0x28 and word(a) >> 21 & 31 == reg and first <= word(a) & 0xFFFF < first + 18]
        data = b"".join(map(Letters.code, names))
        code = []
        for i in range(0, 16, 4):
            value = int.from_bytes(data[i:i + 4], "little")
            code += [f"lui $at, {value >> 16}", f"ori $at, $at, {value & 0xFFFF}", f"sw $at, {first + i}(${base})"]
        code += [f"ori $at, $zero, {int.from_bytes(data[16:], 'little')}", f"sh $at, {first + 16}(${base})"]
        if len(slots) != 18:
            raise ValueError(f"{len(slots)} name stores, not 18")
        out += [(a, f"{word(a):08x}", c) for a, c in zip(slots, code + ["nop"] * (18 - len(code)))]
    return out


def tables():
    """(segment, address, values) of every cell table"""
    for sheet in (title, pause, again, options):
        yield from sheet.tables()
    yield 0, 0x82740, [79, 0] * 13  # character select: px of each name that show (13 x u16); all 80 bleed at the edge
    # options help line: top and bottom of the text on screen, 2 px lower (234, 252), for letters stand higher than kana
    yield 0, 0x86738, struct.pack("<2f", 236, 254)
