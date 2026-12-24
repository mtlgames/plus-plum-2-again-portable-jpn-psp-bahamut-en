"""The changes to the game itself that English needs (why and how found: docs/re/text.md). script.py puts the text in.

Every patch names the bytes it replaces, so a wrong address or dump fails the build."""
import struct

import cells
import elf
import pgf

FONTS = {"/PSP_GAME/USRDIR/data/096.PGF": pgf.STORY, "/PSP_GAME/USRDIR/data/07.PGF": pgf.WARNING}
JIS2UCS = "/PSP_GAME/USRDIR/data/jis2ucs.bin"  # u16 per Shift-JIS code: what SetText turns a character into

# The story script reader splits at every comma and drops every double quote. So they are stored as two half-width
# Japanese codes no text uses, and the table turns those into the real characters on the way to the font.
STAND_IN = {",": "､", '"': "｢"}

# Log strings ("psp_font : SetText : ..."): they only ever go to 0xC86C, which returns without reading them. Room for
# long English; the largest run is for captions.py.
SPARE = [(0x7F608, 0x7F710), (0x7F73C, 0x7F894), (0x7FA50, 0x7FB50), (0x7FB90, 0x7FE08), (0x800EC, 0x802F0),
         (0x80FFC, 0x8130C), (0x81314, 0x81500)]
CAPTION_ROOM = (0x8074C, 0x80F84)

# (address, original code, new code)
CODE = [
    # SetText counts the characters of a line, and the typewriter effect shows count x 17 px: right for full-width text
    # only, and past 256 px the texture repeats. Store how many times 17 px the line really takes instead
    # (s3: pen x in 1/64 px; x * 241 >> 18 = x / 64 / 17, exact up to 4000 px). Nothing else reads the count.
    (0x8104, "92a50005", "addiu $a1, $zero, 241"),
    (0x811C, "30a300ff 240200ff 10620003 3097ffff 24a20001 a2a20005",
     "mult $s3, $a1; mflo $v1; srl $v1, $v1, 18; andi $s7, $a0, 0xffff; addiu $v1, $v1, 1; sb $v1, 5($s5)"),
    # At the NUL SetText looks at the byte after it and goes on with a new line if that is not 0: a text that fills its
    # slot to the last byte would run on into the next one. Leave instead (the jump at 0x81D0 enters one word later).
    (0x8144, "8e27000c", ".word 0x1000000a"),  # b 0x8170
    # x of the circle and the cross in a warning's yes/no row: "= No" is shorter than its Japanese (words: pictures.yes_no)
    (0x441DC, "240500a0", "addiu $a1, $zero, 168"),
    (0x441F4, "240500f6", "addiu $a1, $zero, 255"),
]

# Warning boxes: each call site has its own x, picked for its Japanese line, and pulls long lines together by up to 2 px a
# character. With one x and no squeeze, script.centre() can put any English line in the middle of the paper.
WARNING_X = 112  # the 256 px text area on the 48-432 px paper
SET_X = [0xD944, 0xDA50, 0xDCE0, 0xDE00, 0xDEAC, 0xDF30, 0xDF9C, 0xE058, 0xE0D8, 0xE1CC, 0xE42C, 0xE4CC, 0xE598, 0xE68C,
         0xE738, 0xE798, 0xE814, 0xE8F0, 0xE960, 0xE9C0, 0x395D4, 0x3969C, 0x397CC, 0x39924, 0x3EFE8, 0x3F108, 0x3F52C,
         0x3F6F4, 0x3FA24, 0x3FAEC, 0x44298]
SET_SQUEEZE = [0xE0B4, 0xE140, 0xE668, 0xE70C, 0xE890, 0xE8CC, 0xEA00, 0x397AC, 0x39978, 0x3F9F0, 0x3FAC0]


def asm(code, at):
    import keystone
    out, _ = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32).asm(".set noreorder\n" + code, at)
    if len(out) != 4 * len(code.split(";")):
        raise ValueError(f"not one instruction per part: {code}")
    return bytes(out)


def patch_program(plain):
    prog, out = elf.Elf(plain), bytearray(plain)
    for at, old, code in CODE + cells.code_changes(lambda a: prog.word(0, a)):
        pos, new = prog.file(0, at), asm(code, at)
        want = b"".join(int(w, 16).to_bytes(4, "little") for w in old.split())
        if out[pos:pos + len(want)] != want or len(new) != len(want):
            raise ValueError(f"{at:x}: not the original code, or the patch has another length")
        out[pos:pos + len(new)] = new
    for sites, legal, value in ((SET_X, range(110, 175), WARNING_X), (SET_SQUEEZE, range(-128, 0), 0)):
        for at in sites:
            pos, word = prog.file(0, at), prog.word(0, at)  # addiu reg, $zero, value
            if word >> 21 != 0x120 or (word & 0xFFFF ^ 0x8000) - 0x8000 not in legal:
                raise ValueError(f"{at:x}: not the original code")
            struct.pack_into("<H", out, pos, value)
    for seg, at, values in cells.tables():
        pos = prog.file(seg, at)
        out[pos:pos + len(values)] = bytes(values)
    return bytes(out)


def patch_font(path, font):
    return pgf.Pgf(font).with_letters(FONTS[path])


def patch_table(table):
    out = bytearray(table)
    for char, code in STAND_IN.items():
        struct.pack_into("<H", out, 2 * code.encode("cp932")[0], ord(char))
    return bytes(out)
