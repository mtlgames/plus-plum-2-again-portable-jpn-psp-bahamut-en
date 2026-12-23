# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build: next (phases 0-2 done). Last build: unmodified disc copy (2026-12-24).
- **Done:**
  - Phase 0: repo wired (build, check, smoke, hooks), emulator self-check passes on the original disc.
  - Phase 1: file format, text, renderer and all 452 images documented in `docs/re/` (start at its README). Small game: 413
    story messages, 77 ELF strings, about 50 image files to redraw. English already draws in the story bubbles.
  - Phase 2: `tools/debug/warp.py` reaches every scene of `scenes.tsv` from a cold boot (all 48 story scripts, 4 endings,
    credits, battles, results, menus, how-to-play, wireless) and shows any string in its own box (`view`). How it works, the
    game struct and the save layout: `docs/re/scenes.md`.
- **Next (phase 3):** identity build: unpack, repack every file unchanged, get the original disc back byte for byte.
- **Phase 5 must fix (details in `docs/re/text.md`):** ASCII commas empty the bubble; the typewriter reveal is 17 px per
  character and repeats the line past 256 px; menu words are 18 px glyph cells.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Press a key in the `tools/ppsspp/` window once: the GUI keyboard check was not run, it needs a person. Headless input is
    proven.
  - Subtitles for the 13 voiced opening lines, which have no text in the original? Default: yes, if phase 5 finds a cheap way to
    draw them.
