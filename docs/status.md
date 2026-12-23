# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build: next (phases 0-4 done). Last build: no edits yet, identical to the original disc (2026-12-24).
- **Done:**
  - Phase 0: repo wired (build, check, smoke, hooks), emulator self-check passes on the original disc.
  - Phase 1: file format, text, renderer and all 452 images documented in `docs/re/` (start at its README). Small game: 413
    story messages, 77 ELF strings, about 50 image files to redraw. English already draws in the story bubbles.
  - Phase 2: `tools/debug/warp.py` reaches every scene of `scenes.tsv` from a cold boot (all 48 story scripts, 4 endings,
    credits, battles, results, menus, how-to-play, wireless) and shows any string in its own box (`view`). How it works, the
    game struct and the save layout: `docs/re/scenes.md`.
  - Phase 3: `tools/build.py` has `unpack`, `pack`, `sign`, `repack`. `tests/test_identity.py`: all files unpacked and repacked
    with no edit give the original SHA-1, our packer round-trips all 500 `pp2` files, and an edited script and program land.
    A disc with all 500 files in our packing and a re-signed EBOOT boots to the title.
  - Phase 4: all 481 texts (400 story, 80 program, 1 XMB title) are in `script/*.json`, extracted by `tools/script.py`; the
    build puts each filled `en` back. `tests/test_script.py`: writing the Japanese back gives the original bytes, and no kana in
    the scripts or the program is left out. English in a script has not been booted through this path yet.
- **Next (phase 5):** the fixes below, then a marker build and every box measured (`boxes.py`). Entries have a `box` group but no
  `max` yet.
- **Phase 5 must fix (details in `docs/re/text.md`):** ASCII commas and double quotes empty or drop text, so `script.insert`
  refuses them in story lines; program strings longer than their Japanese slot are refused too and need new space; the
  typewriter reveal is 17 px per character and repeats the line past 256 px; menu words are 18 px glyph cells.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Press a key in the `tools/ppsspp/` window once: the GUI keyboard check was not run, it needs a person. Headless input is
    proven.
  - Subtitles for the 13 voiced opening lines, which have no text in the original? Default: yes, if phase 5 finds a cheap way to
    draw them.
