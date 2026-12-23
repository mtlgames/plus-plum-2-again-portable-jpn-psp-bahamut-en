# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise. `tests/test_recon.py` checks the facts later phases
build on. ELF addresses are written as `tools/elf.py` takes them: `0x4A500` = segment 0 (code, rodata; file + 0xC0),
`d:0x218` = segment 1 (data, bss; file + 0x89340).

| File | Covers | State |
|---|---|---|
| `lsd.md` | LSD container and its 4 x 4 compression modes, disc layout | verified |
| `text.md` | Where the text is, encoding, script format, renderer, limits, free space | verified; guesses marked |
| `scenes.md` | Screens (task handlers), game struct, story script choice, warps, save data | verified |
| `graphics.md`, `graphics.tsv` | Every image on the disc, which ones carry Japanese, how cell labels are built | verified |

Prior work: none found (web search 2026-12-24: no earlier patch, no official English release or character names).

## Tools
- `python -X utf8 tools/run_skill.py iso9660.py x rom/<iso> work/disc` then `python -X utf8 tools/dump_lsd.py`: every
  image as PNG, every script as UTF-8, contact sheets in `work/sheets/` (`index.tsv` says which sheet).
- `tools/elf.py dis|refs|calls`: annotated disassembly, who references a string or table.
