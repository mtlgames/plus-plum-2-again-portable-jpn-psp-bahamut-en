"""LSD codec, Takuyo's wrapper round every file in data/pp2 and data/sound (format notes: docs/re/lsd.md).

    python -X utf8 tools/lsd.py DIR OUTDIR [--headers]   decode every .LSD (--headers: list modes, sizes and magics only)
"""
import heapq
import struct
import sys
from collections import Counter
from pathlib import Path

MAGIC = b"LSD\x1a"


def _bits(data, start):
    """The stream as one integer per 32-bit window: returns peek(bitpos) -> 32 bits, LSB first."""
    buf = data[start:] + bytes(8)
    return lambda pos: int.from_bytes(buf[pos >> 3:(pos >> 3) + 5], "little") >> (pos & 7)


def _huff_table(src):
    table, p = {}, 2  # src[0] = shortest code length, src[1] is not read by the game
    for sym in range(256):
        n = src[p]
        p += 1
        if n:
            size = 1 if n < 8 else 2 if n < 16 else 3
            table[n, int.from_bytes(src[p:p + size], "little")] = sym
            p += size
    return table, p


def _huff(src, size):
    table, p = _huff_table(src)
    lens = sorted({n for n, _ in table})
    fast = {}  # low 12 bits -> (length, symbol)
    for (n, code), sym in table.items():
        if n <= 12:
            for hi in range(1 << (12 - n)):
                fast[code | hi << n] = n, sym
    long = [(n, (1 << n) - 1) for n in lens if n > 12]
    peek, pos, out = _bits(src, p), 0, bytearray()
    for _ in range(size):
        v = peek(pos)
        hit = fast.get(v & 0xFFF)
        if hit is None:
            hit = next((n, table[n, v & m]) for n, m in long if (n, v & m) in table)
        pos += hit[0]
        out.append(hit[1])
    return out


def _rle(src, size):
    out, p = bytearray(), 0
    while True:
        c = src[p]
        op = c & 0xF0 if c >= 0xC0 else c & 0xC0
        if op == 0xF0:
            return out
        if op < 0xC0:
            n, p = c & 0x3F, p + 1
        else:
            n, p = (c & 15) << 8 | src[p + 1], p + 2
        if op in (0x00, 0xC0):
            out += bytes(n)
        elif op in (0x40, 0xD0):
            out += src[p:p + n]
            p += n
        else:  # 0x80, 0xE0
            out += src[p:p + 1] * n
            p += 1


def _diff(src, size):
    peek, pos, out = _bits(src, 0), 0, bytearray()
    for _ in range(size >> 1):
        v = peek(pos)
        k, neg = v & 15, v & 16
        n = max(k - 1, 0)
        x = (v >> 5 & (1 << n) - 1) + (1 << n if k else 0)
        out += struct.pack("<H", (~x if neg else x) & 0xFFFF)
        pos += 5 + n
    return out


def _wave(src, size):
    head, shift = src[0], src[1]
    out = bytearray(src[2:2 + (head & 0xFE)])
    peek, pos = _bits(src, 2 + head), 0
    for _ in range((size - head - 2) >> 1):
        v = peek(pos)
        k, neg = v & 15, v & 16
        n = k - 1 if k > 3 else 0
        x = ((v >> 5 & ((1 << n) - 1) >> shift) << shift) + (1 << k - 1 if k else 0)
        out += struct.pack("<H", (-x if neg else x) & 0xFFFF)
        pos += 5 + max(n - shift, 0)
    return out + bytes(size - len(out))  # the game leaves the last 2 bytes unset


def _undelta(kind, buf, start):
    if kind == "N":
        return buf
    if kind == "B":
        step, order = 1, "little"
    else:
        step, order = 2, "little" if kind == "W" else "big"
    mask, prev = (1 << 8 * step) - 1, 0
    for i in range(start, len(buf) - step + 1, step):
        prev = prev - int.from_bytes(buf[i:i + step], order) & mask
        buf[i:i + step] = prev.to_bytes(step, order)
    return buf


def decode(data):
    if data[:4] != MAGIC:
        raise ValueError("not an LSD file")
    delta, mode = chr(data[4]), chr(data[5])
    size = struct.unpack_from("<I", data, 6)[0]
    # The game passes header+4 to the decoder: 2 mode bytes, u32 size, 2 bytes pad, then the stream at 12.
    src = data[12:]
    out = {"H": _huff, "R": _rle, "D": _diff, "W": _wave}[mode](src, size)
    out = bytes(_undelta(delta, out, src[0] if mode == "W" else 0))
    if len(out) != size:
        raise ValueError(f"decoded {len(out)} bytes, header says {size}")
    return out


def encode(plain):
    """Pack as NH (no delta, Huffman): the mode most of the game's own files use."""
    freq = Counter(plain)
    for sym in (0, 1):  # a one-symbol file still needs a code
        freq.setdefault(sym, 1)
    heap = [(n, sym, (sym,)) for sym, n in freq.items()]
    heapq.heapify(heap)
    lens = Counter()
    while len(heap) > 1:
        a, b = heapq.heappop(heap), heapq.heappop(heap)
        for sym in a[2] + b[2]:
            lens[sym] += 1
        heapq.heappush(heap, (a[0] + b[0], a[1], a[2] + b[2]))
    if max(lens.values()) > 23:  # the game's tables stop at 23
        raise ValueError("Huffman code too long")
    codes, code, last = {}, 0, 0
    for n, sym in sorted((n, s) for s, n in lens.items()):
        code <<= n - last
        codes[sym] = n, int(f"{code:0{n}b}"[::-1], 2)
        code, last = code + 1, n
    head = bytearray([min(lens.values()), 0])
    for sym in range(256):
        n, c = codes.get(sym, (0, 0))
        head.append(n)
        if n:
            head += c.to_bytes(1 if n < 8 else 2 if n < 16 else 3, "little")
    text = {s: f"{c:0{n}b}"[::-1] for s, (n, c) in codes.items()}
    bits = "".join(map(text.__getitem__, plain))
    bits += "0" * (-len(bits) % 8)
    body = int(bits[::-1], 2).to_bytes(len(bits) // 8, "little") if bits else b""
    return MAGIC + b"NH" + struct.pack("<I", len(plain)) + b"\0\0" + bytes(head) + body


def main(argv):
    headers = "--headers" in argv
    src, out = [Path(a) for a in argv if a != "--headers"]
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.LSD")):
        data = f.read_bytes()
        if headers:
            print(f.name, data[4:6].decode(), *struct.unpack_from("<I", data, 6))
        else:
            (out / f"{f.stem}.bin").write_bytes(decode(data))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
