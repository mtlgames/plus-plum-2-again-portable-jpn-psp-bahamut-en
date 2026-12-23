# Disc layout and the LSD container

## Disc (verified: file list)
- `SYSDIR/EBOOT.BIN` is the encrypted (~PSP) game; `SYSDIR/BOOT.BIN` is the same program as a plain ELF (test:
  `test_boot_is_eboot`). Patch BOOT.BIN's bytes, sign with `pyeboot.sign(elf, out, "1")`, write to EBOOT.BIN: boots
  (verified in PPSSPP, probe of 2026-12-24).
- `USRDIR/data/pp2/*.LSD` (500): 451 GIM images, 1 TIM2 (`staff03`), 48 story scripts.
- `USRDIR/data/sound/*.LSD` (746 voices and effects), `*.at3` (27 BGM). No text.
- `USRDIR/data/07.PGF`, `096.PGF`: fonts. `jis2ucs.bin`, `ucs2jis.bin`: Shift-JIS to Unicode maps.
- `ICON0.PNG`, `PIC0.PNG`, `data/ICON2.PNG` (save icon): the logo again. `PIC1.PNG`: no Japanese.
- Files are opened by path (`disc0:/PSP_GAME/USRDIR/...`), so a file may grow and move (verified: larger replacements boot).

## LSD (verified: all 500 pp2 files decode to their header size; edited files boot)
Codec: `tools/lsd.py`. Game decoder: `0x54300` (stage 1 dispatch), `0x54D20` (stage 2).

| Offset | Size | Meaning |
|---|---|---|
| 0 | 4 | `LSD\x1A` |
| 4 | 1 | stage 2, undo delta: `N` none, `B` bytes, `W` 16-bit little-endian, `S` 16-bit big-endian |
| 5 | 1 | stage 1, entropy: `H` Huffman, `R` run length, `D` bit-packed 16-bit, `W` lossy audio (`D` with a shift) |
| 6 | 4 | unpacked size |
| 10 | 2 | 0 |
| 12 | | stream |

- Delta: each value = previous output - input, starting from 0.
- `R`: `00nnnnnn` n zeros, `01nnnnnn` n literals, `10nnnnnn b` n times b, `1100nnnn n` / `1101nnnn n` / `1110nnnn n` the same
  with a 12-bit count, `F0` end.
- `H`: shortest code length, unused byte, then per symbol 0-255 a length byte (0 = absent) and the code in 1 (length < 8),
  2 (< 16) or 3 bytes; bits are read LSB first. Lengths go up to 23.
- Any mode works for any file. We pack as `NH`; no need to match the original mode or bytes: unchanged files are copied.
