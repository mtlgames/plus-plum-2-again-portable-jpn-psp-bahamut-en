# Gotchas for the skill

One line each: reference file it belongs in, then the fact.

- `emulator-qa.md` (`--selfcheck`): a game that opens on a circle/cross save prompt ignores Start, so the default press reads as a failure; `--frames 400 --mash-key circle` passed.
- `platform-psp.md` (EBOOT.BIN): check `SYSDIR/BOOT.BIN` first; here it is the plain ELF, byte for byte what `pyeboot.decrypt` gives.
- `platform-psp.md` (relocations): r_offset and the stored addend count from the start of their segment, not from the ELF vaddr; `.data` (vaddr 0x89280) needs no base added when you work per segment.
- `platform-psp.md` (EBOOT.BIN): `pyeboot.decrypt` takes (infile, outfile) paths, not bytes.
- `pipeline.md` (text): a script reader can split on `,` and ignore quotes: test English punctuation in one real scene during recon, not in the marker build.
- `pipeline.md` (Extract): a string scan that tries Shift-JIS first hides UTF-8 text (save titles, "no data"): many UTF-8 strings also decode as Shift-JIS. Try UTF-8 first.
