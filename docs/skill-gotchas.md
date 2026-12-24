# Gotchas for the skill

One line each: reference file it belongs in, then the fact.

- `emulator-qa.md` (`--selfcheck`): a game that opens on a circle/cross save prompt ignores Start, so the default press reads as a failure; `--frames 400 --mash-key circle` passed.
- `platform-psp.md` (EBOOT.BIN): check `SYSDIR/BOOT.BIN` first; here it is the plain ELF, byte for byte what `pyeboot.decrypt` gives.
- `platform-psp.md` (relocations): r_offset and the stored addend count from the start of their segment, not from the ELF vaddr; `.data` (vaddr 0x89280) needs no base added when you work per segment.
- `platform-psp.md` (EBOOT.BIN): `pyeboot.decrypt` takes (infile, outfile) paths, not bytes.
- `pipeline.md` (text): a script reader can split on `,` and ignore quotes: test English punctuation in one real scene during recon, not in the marker build.
- `pipeline.md` (Extract): a string scan that tries Shift-JIS first hides UTF-8 text (save titles, "no data"): many UTF-8 strings also decode as Shift-JIS. Try UTF-8 first.
- `pipeline.md` (Leftover Japanese): with a relocated ELF, check the string at every relocation target, and run the same scan on the original as a control: it must find every extracted string. Floats decode as one kanji or half-width kana, so ask for 2+ full-width characters.
- `platform-psp.md` (PGF fonts): a glyph record that ends at the end of the file is neither drawn nor advanced (PPSSPP; hardware not tested). Append records, then pad the file; here `~` was missing from 48 lines and no lint saw it.
- `platform-psp.md` (PGF fonts, PPSSPP): on an empty memory stick PPSSPP uses its own font code, which accepts glyphs with y offset and advance inside the record; with `PSP/NAND/flash0/font` present (the first boot installs it) the game's own `libfont.prx` runs, and drew those letters far apart. Test every build with the fonts there (`emu.py --memstick`), and store both values in the file's tables.
- `emulator-qa.md` (string viewer): a one-word message is whole before the viewer's "finish typing" press, so the press skips it: shoot before the press, and compare the number of shots with the number of messages.
- `graphics.md` (Survey): check the survey against the scenes' file-load logs: a picture no scene loads is unused or a missing scene (here a second high-score screen with its own copy of the cell constants).
- `translation.md` (review): `qa_gate.py verdict` files "None worth a change." under Minor as an open polish item; only a bare "None" is skipped.
- `emulator-qa.md` (tour, PSP): 8 PPSSPP instances at once made battle scenes hit the 30 s WebSocket timeout (10 of 68), and all passed on a re-run with 2-3. Retry the failed names after the others finish; two runs must not share an output folder.
- `emulator-qa.md` (agent playtest, PSP): PPSSPP can refuse its own state ("FontLib: font counts in savestate don't match") once the game has closed a font, so `play.py` stops at the first fight; the original disc does it too. `tools/debug/live.py` keeps one emulator open per session instead, and has `win` / `lose` for fights an agent can't play.
- `pipeline.md` (Release): the template's `.gitignore` has `release/`, which also hides `docs/release/`: keep the zip's README in `docs/zip/`.
- `emulator-qa.md` (`qa_gate.py init`): with sheets not named `*sheet*`, `init` needs `--glob "*.png"`; without it the manifest comes out empty and `todo` says 0 of 0.
