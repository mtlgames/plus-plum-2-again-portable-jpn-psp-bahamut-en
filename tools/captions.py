"""English captions for the 13 voiced lines of the opening, which show no text in the original.

The lines are in script/captions.json (jp = what the voice says, transcribed; one or two lines of English). Code, table and
texts go into the program's largest run of dead log strings. How it works: docs/re/text.md, "Captions"."""
import struct

import elf
import lsd
from engine import CAPTION_ROOM as ROOM
from script import centre

SOUND = "/PSP_GAME/USRDIR/data/sound/{}.LSD"

DATA = 0x89280  # the data segment, counted like the code addresses
VOICE = DATA + 0x1136B0  # sound object that plays the opening's voices: +4 = size of the sound file
TEXT = DATA + 0x11F1A8  # the warning boxes' text object: loaded since boot, and no box can open in the opening
PLAY, IS_PLAYING, SET_TEXT, DRAW_ALL, DRAW_SPRITE = 0x9678, 0x97C0, 0x7ED8, 0x67C, 0x71B0
CALLS = {0xF160: (PLAY, "play"), 0x929C: (PLAY, "play"), 0x7E4: (DRAW_ALL, "frame")}  # jal -> the routine it goes to now
X, Y = 112, 238
AROUND = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, 0)]  # black outline, then the text


def far(call):
    """Call into the game: the program is relocated at load and this code has no relocations, so $s0 holds its base."""
    return f"lui $t9, {call + 0x8000 >> 16}; addiu $t9, $t9, {(call & 0xFFFF ^ 0x8000) - 0x8000}; addu $t9, $t9, $s0; jalr $t9; nop"


def address(reg, where):
    return f"lui {reg}, {where + 0x8000 >> 16}; addiu {reg}, {reg}, {(where & 0xFFFF ^ 0x8000) - 0x8000}; addu {reg}, {reg}, $s0"


def enter(at):
    """Prologue at `at`; leaves the load base in $s0."""
    return ("addiu $sp, $sp, -32; sw $ra, 16($sp); sw $s0, 20($sp); sw $s1, 24($sp); sw $s2, 28($sp); move $s1, $a0; "
            f"bal base; nop; base: lui $s0, {at + 32 + 0x8000 >> 16}; "
            f"addiu $s0, $s0, {(at + 32 & 0xFFFF ^ 0x8000) - 0x8000}; subu $s0, $ra, $s0")


LEAVE = ("lw $ra, 16($sp); lw $s0, 20($sp); lw $s1, 24($sp); lw $s2, 28($sp); jr $ra; addiu $sp, $sp, 32")


def play(at, state, table):
    """Instead of PLAY(sound): play it, and if it is a voice with a caption, set the text."""
    return (f"{enter(at)}; {far(PLAY)}; {address('$s2', table)}; {address('$t2', state)}; sw $zero, 0($t2); lw $t0, 4($s1); "
            "next: lw $t1, 0($s2); beqz $t1, done; nop; beq $t1, $t0, found; nop; b next; addiu $s2, $s2, 8; "
            f"found: li $t3, 1; sw $t3, 0($t2); lw $a1, 4($s2); addu $a1, $a1, $s0; {address('$a0', TEXT)}; {far(SET_TEXT)}; "
            f"done: {LEAVE}")


def frame(at, state, sprite, around):
    """Instead of DRAW_ALL(0): draw all, then the caption on top. State: 0 none, 1 voice about to start, 2 heard."""
    return (f"{enter(at)}; move $a0, $zero; {far(DRAW_ALL)}; {address('$s1', state)}; lw $t0, 0($s1); beqz $t0, done; nop; "
            f"{address('$a0', VOICE)}; {far(IS_PLAYING)}; bnez $v0, show; nop; "
            "lw $t0, 0($s1); addiu $t0, $t0, -2; bnez $t0, done; nop; b done; sw $zero, 0($s1); "
            f"show: li $t0, 2; sw $t0, 0($s1); {address('$s1', sprite)}; {address('$s2', around)}; "
            f"{address('$t0', TEXT)}; sw $t0, 16($s1); "
            "each: lb $t0, 0($s2); lb $t1, 1($s2); lui $t2, 0xff00; "
            "or $t3, $t0, $t1; bnez $t3, place; nop; addiu $t2, $zero, -1; "
            f"place: addiu $t0, $t0, {X}; addiu $t1, $t1, {Y}; sh $t0, 44($s1); sh $t1, 46($s1); sw $t2, 40($s1); "
            f"move $a0, $s1; {far(DRAW_SPRITE)}; lb $t0, 0($s2); lb $t1, 1($s2); or $t0, $t0, $t1; bnez $t0, each; "
            f"addiu $s2, $s2, 2; done: {LEAVE}")


def sprite():
    """What 0x67B0 (new sprite) and 0x7864 (its text object) fill in, but not on the game's own list of sprites."""
    s = bytearray(0x48)
    for at, value in ((0, 1), (1, 1), (0x1E, 1), (0x1F, 1), (0x43, 1), (0x47, 1)):
        s[at] = value
    struct.pack_into("<HH", s, 0x1A, 256, 64)
    struct.pack_into("<ff", s, 0x20, 1, 1)
    struct.pack_into("<HH", s, 0x38, 256, 64)
    return bytes(s)


def assemble(code, at):
    import keystone
    out, _ = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32).asm(".set noreorder\n" + code.replace("; ", "\n"), at)
    return bytes(out)


def insert(plain, entries, disc):
    """The program with the captions of `entries` that have English; `disc` gives the voice files' sizes."""
    texts = {e["id"]: centre(e["en"]).encode("cp932") + b"\0" for e in entries if e["en"]}
    if not texts:
        return plain
    prog, out, at = elf.Elf(plain), bytearray(plain), ROOM[0]
    where = {}

    def put(name, data):
        nonlocal at
        where[name] = at
        if at + len(data) > ROOM[1]:
            raise ValueError(f"captions: no room for {name}")
        out[prog.file(0, at):prog.file(0, at) + len(data)] = data
        at += len(data) + -len(data) % 4

    put("state", bytes(4))
    put("sprite", sprite())
    put("around", struct.pack("18b", *(v for xy in AROUND for v in xy)))
    for name, text in texts.items():
        put(name, text)
    sizes = {name: len(lsd.decode(disc[SOUND.format(name.upper())])) for name in texts}
    put("table", b"".join(struct.pack("<II", sizes[n], where[n]) for n in texts) + bytes(4))
    put("play", assemble(play(at, where["state"], where["table"]), at))
    put("frame", assemble(frame(at, where["state"], where["sprite"], where["around"]), at))
    for call, (old, new) in CALLS.items():  # these jal words have a relocation already
        if prog.targets[0, call] != (0, old) or prog.word(0, call) >> 26 != 3:
            raise ValueError(f"{call:x}: not the original call")
        struct.pack_into("<I", out, prog.file(0, call), 3 << 26 | where[new] >> 2)
    return bytes(out)
