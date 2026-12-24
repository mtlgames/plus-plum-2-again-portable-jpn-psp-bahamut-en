"""English letters for the game's fonts (PGF, the PSP's font format), and how wide a text is with them.

    python -X utf8 tools/pgf.py "Some text" ..     pixels each line takes: story font, warning-box font

The game's own ASCII letters all take 8.5 px, have hardly any descenders, and a comma that reads as a period. The build
draws proportional ones from fonts/ instead; kana and kanji stay as they are."""
import struct
import sys
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import freetype

TTF = Path(__file__).resolve().parents[1] / "fonts/MPLUSRounded1c-Bold-ascii.ttf"


class Style(NamedTuple):
    size: int  # of the new letters, px
    up: int  # px above the game's baseline: that is the last row the story bubble shows of a line, so nothing fits below
    kana: int  # width of the game's full-width characters


STORY = Style(14, 4, 17)  # 096.PGF: story, how to play, help lines, lobby
WARNING = Style(11, 2, 12)  # 07.PGF: warning boxes


class Letter(NamedTuple):
    width: int
    height: int
    left: int
    top: int
    advance: int
    pixels: tuple  # 0-15, row by row


@lru_cache(None)
def letters(style):
    face = freetype.Face(str(TTF))
    face.set_char_size(style.size * 64)
    out = {}
    for code in range(0x20, 0x7F):
        face.load_char(chr(code), freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_LIGHT)
        glyph, bitmap = face.glyph, face.glyph.bitmap
        pixels = tuple((bitmap.buffer[y * bitmap.pitch + x] * 15 + 127) // 255
                       for y in range(bitmap.rows) for x in range(bitmap.width))
        left = max(glyph.bitmap_left, 0)  # a j at the start of a line would lose its hook
        advance = round(glyph.advance.x / 64) + left - glyph.bitmap_left  # whole pixels: the system blurs the rest
        out[chr(code)] = Letter(bitmap.width, bitmap.rows, left, glyph.bitmap_top + style.up, advance, pixels)
    return out


def width(text, style=STORY):
    return sum(letters(style)[c].advance if c in letters(style) else style.kana for c in text)


def record(letter, top_at, advance_at):
    """One glyph as the PGF stores it. The last two metrics are places in the file's tables, as in every original glyph: the
    game's own libfont.prx, which a PSP runs, reads a wrong advance from the record itself (PPSSPP's stand-in doesn't)."""
    fields = [(letter.width, 7), (letter.height, 7), (letter.left, 7), (letter.top & 127, 7),
              (0x31, 6),  # flags: pixels row by row, size and x offset here, y offset and advance in the tables
              (1, 2), (1, 2), (1, 3), (0, 9)]  # shadow: as in every original letter, the game draws none
    for x, y in ((letter.width, letter.height), (letter.left, 0)):
        fields += [(x * 64 & 0xFFFFFFFF, 32), (y * 64 & 0xFFFFFFFF, 32)]
    fields += [(top_at, 8), (advance_at, 8)]
    for i in range(0, len(letter.pixels), 8):  # up to 8 pixels as they are, 16 - count before them
        run = letter.pixels[i:i + 8]
        fields += [(16 - len(run), 4)] + [(p, 4) for p in run]
    size = (14 + sum(n for _, n in fields) + 7) // 8
    bits = at = 0
    for value, n in [(size, 14)] + fields:
        bits |= value << at
        at += n
    return bits.to_bytes(size, "little")


class Pgf:
    def __init__(self, data):
        self.data = data
        size, = struct.unpack_from("<H", data, 2)
        revision, _, maps, pointers, map_bits, pointer_bits = struct.unpack_from("<6i", data, 8)
        if data[4:8] != b"PGF0" or revision == 3:  # 3: compressed character map
            raise ValueError("not a PGF font this can read")
        self.first, = struct.unpack_from("<H", data, 0xB6)
        shadows, shadow_bits = struct.unpack_from("<2i", data, 0x16C)
        tables = data[0x102:0x106]  # sizes, x and y offsets, advances: how many (x, y) pairs
        table = lambda n, bits: (n * bits + 31) // 32 * 4
        self.tops_end, self.advances_end = size + 8 * sum(tables[:3]), size + 8 * sum(tables)
        self.advance_y, = struct.unpack_from("<i", data, self.tops_end + 4)  # of a half-width character
        self.map_at = size + 8 * sum(tables) + table(shadows, shadow_bits)
        self.maps, self.map_bits, self.pointers, self.pointer_bits = maps, map_bits, pointers, pointer_bits
        self.pointer_at = self.map_at + table(maps, map_bits)
        self.glyphs = self.pointer_at + table(pointers, pointer_bits)

    def bits(self, base, pos, n):
        p = base + pos // 8
        return int.from_bytes(self.data[p:p + 8], "little") >> pos % 8 & (1 << n) - 1

    def index(self, char):
        return self.bits(self.map_at, (ord(char) - self.first) * self.map_bits, self.map_bits)

    def stored(self, char):
        """The record of a character, bytes."""
        at = self.glyphs + 4 * self.bits(self.pointer_at, self.index(char) * self.pointer_bits, self.pointer_bits)
        return self.data[at:at + (int.from_bytes(self.data[at:at + 2], "little") & 0x3FFF)]

    def with_letters(self, style):
        """The font file with our letters: their metrics go to the end of the tables, their records to the end of the file."""
        tops = sorted({letter.top for letter in letters(style).values()})
        advances = sorted({letter.advance for letter in letters(style).values()})
        pairs = lambda rows: b"".join(struct.pack("<2i", *row) for row in rows)
        data = bytearray(self.data)
        first_top, first_advance = data[0x104], data[0x105]
        data[0x104] += len(tops)  # a byte: more than 255 stops the build here
        data[0x105] += len(advances)
        data[self.advances_end:self.advances_end] = pairs((64 * a, self.advance_y) for a in advances)
        data[self.tops_end:self.tops_end] = pairs((64 * t, 64 * t) for t in tops)
        return Pgf(bytes(data)).with_records(style, {
            char: record(letter, first_top + tops.index(letter.top), first_advance + advances.index(letter.advance))
            for char, letter in letters(style).items()})

    def with_records(self, style, records):
        out = bytearray(self.data)
        note = int.from_bytes(self.stored("♪"), "little")  # stands in English lines: up with the letters
        top = (note >> 35 & 127) + style.up  # after the size (14 bits), width, height and left edge (7 each)
        records["♪"] = (note & ~(127 << 35) | top << 35).to_bytes(len(self.stored("♪")), "little")
        for char, data in records.items():
            out += bytes(-(len(out) - self.glyphs) % 4)
            pointer, bit = (len(out) - self.glyphs) // 4, self.index(char) * self.pointer_bits
            if pointer >> self.pointer_bits:
                raise ValueError("font too large for its pointers")
            out += data
            p = self.pointer_at + bit // 8
            word = int.from_bytes(out[p:p + 4], "little") & ~((1 << self.pointer_bits) - 1 << bit % 8)
            out[p:p + 4] = (word | pointer << bit % 8).to_bytes(4, "little")
        return bytes(out) + bytes(256)  # without room after it the last letter, ~, is not drawn and takes no space


if __name__ == "__main__":
    for line in sys.argv[1:]:
        print(width(line), width(line, WARNING), line)
