"""The game's plain ELF (SYSDIR/BOOT.BIN): segments, relocation-derived references, annotated disassembly.

    python -X utf8 tools/elf.py refs TEXTADDR|d:DATAADDR   who points at this address (d: = data segment)
    python -X utf8 tools/elf.py dis ADDR [COUNT]           disassembly with string/data targets resolved
    python -X utf8 tools/elf.py calls ADDR                 jal callers

Addresses count from the start of their segment, as the relocations do: segment 0 (.text + .rodata) starts at file
0xC0, segment 1 (.data, then .bss from 0x23A0 on) at file 0x89340. In RAM: load base + ELF vaddr (0 / 0x89280) + address.
"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

ELF = Path(__file__).resolve().parents[1] / "work/disc/PSP_GAME/SYSDIR/BOOT.BIN"
R_32, R_26, R_HI16, R_LO16 = 2, 4, 5, 6


class Elf:
    def __init__(self, data):
        self.data = data
        phoff, shoff = struct.unpack_from("<II", data, 28)
        phnum, _, shnum = struct.unpack_from("<HHH", data, 44)
        ph = [struct.unpack_from("<8I", data, phoff + 32 * i) for i in range(phnum)]
        self.segs = [(p[1], p[2], p[4]) for p in ph if p[0] == 1]  # file offset, vaddr, file size
        self.relocs = []  # (type, offset segment, offset, target segment)
        for i in range(shnum):
            sh = struct.unpack_from("<10I", data, shoff + 40 * i)
            if sh[1] == 0x700000A0:
                for p in range(sh[4], sh[4] + sh[5], 8):
                    off, info = struct.unpack_from("<II", data, p)
                    self.relocs.append((info & 0xFF, info >> 8 & 0xFF, off, info >> 16 & 0xFF))
        self.targets = {}  # (segment, offset) of a word or LO16 -> (target segment, address)
        self.refs = defaultdict(list)  # (segment, address) -> [(type, segment, offset)]
        self.hi = {}  # code offset of a LO16 -> offset of the lui it pairs with
        for typ, oseg, off, tseg in self.relocs:
            word = self.word(oseg, off)
            if typ == R_HI16:
                hi, hi_at = word & 0xFFFF, off  # every LO16 up to the next HI16 pairs with this one
            elif typ == R_LO16:
                if oseg == 0:
                    self.hi[off] = hi_at
                lo = (word & 0xFFFF) - (word & 0x8000) * 2
                self._add(typ, oseg, off, tseg, (hi << 16) + lo & 0xFFFFFFFF)
            elif typ == R_32:
                self._add(typ, oseg, off, tseg, word)
            elif typ == R_26:
                self._add(typ, oseg, off, tseg, (word & 0x3FFFFFF) << 2)

    def _add(self, typ, oseg, off, tseg, addr):
        self.targets[oseg, off] = tseg, addr
        self.refs[tseg, addr].append((typ, oseg, off))

    def file(self, seg, addr):
        off, _, size = self.segs[seg]
        return off + addr if 0 <= addr < size else None

    def word(self, seg, addr):
        return struct.unpack_from("<I", self.data, self.file(seg, addr))[0]

    def string(self, seg, addr):
        p = self.file(seg, addr)
        if p is None:
            return None
        raw = self.data[p:self.data.index(b"\0", p)]
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            return None
        return text if text and all(c >= " " or c == "\n" for c in text) else None


def load():
    return Elf(ELF.read_bytes())


def dis(elf, addr, count):
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    for a in range(addr, addr + 4 * count, 4):
        raw = struct.pack("<I", elf.word(0, a))
        ins = next(md.disasm(raw, a), None)
        note = ""
        if (0, a) in elf.targets:
            seg, t = elf.targets[0, a]
            s = elf.string(seg, t) if t >= 0x77000 or seg else None
            note = f"   ; {'d:' if seg else ''}{t:x}" + (f" {s[:50]!r}" if s else "")
        yield f"{a:x} {ins.mnemonic} {ins.op_str}{note}" if ins else f"{a:x} .word {raw[::-1].hex()}{note}"


def main(argv):
    elf, cmd, where = load(), argv[0], argv[1]
    seg = 1 if where.startswith("d:") else 0
    addr = int(where.removeprefix("d:"), 16)
    if cmd == "dis":
        print("\n".join(dis(elf, addr, int(argv[2]) if len(argv) > 2 else 40)))
    else:
        for typ, oseg, off in elf.refs[seg, addr]:
            if cmd == "refs" or typ == R_26:
                print({R_32: "word", R_26: "jal/j", R_LO16: "lo16"}[typ], ("d:" if oseg else "") + f"{off:x}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
