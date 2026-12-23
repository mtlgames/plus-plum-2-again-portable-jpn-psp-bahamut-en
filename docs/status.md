# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate: next (phases 0-5 done). Last build: engine changes and English letters in, no English text yet (2026-12-24).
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
    the scripts or the program is left out.
  - Phase 5: `tools/engine.py` (commas, quotes, typewriter effect, centred warnings, room for long strings), `tools/pgf.py`
    (proportional English letters), `tools/captions.py` (captions for the 13 voiced opening lines, texts in
    `script/captions.json`). `tools/debug/marker.py` builds `build/marker.iso`; every one of its 400 story, 77 in-game program
    and 13 caption texts was seen in its box. Box sizes: `docs/boxes.tsv`; gate: `tools/lint.py`.
- **Next (phase 6):** translate all `en` fields, `captions.json` too, and redraw the graphics text. `tools/batches.py` does not
  exist yet. For the translators:
  - Write `,` `"` `'` `...` as normal ASCII; a line break is backslash and n; the build centres warnings, so no padding.
  - Story: 254 px a line (about 36 letters), 4 lines at most, the last line (3rd or 4th) 234 px. `python tools/lint.py` checks.
  - Warnings: 254 px, 2 lines (3-4 only where the Japanese has them). Captions: 2 lines, read in 2.0-6.6 s.
  - Moved program strings share 3,288 bytes plus their old slots; the build stops if that runs out.
- **For phase 8:** `warp.py view` on a story script can shoot a message still being typed when the game misses the first press
  (seen once, `aa06` message 6; the original disc misses presses too). Shoot again before calling such a line cut off.
- **Smoke test on a busy machine:** takes 11 s on a quiet one, but timed out (exit 124) three times on patched discs while another
  project ran emulators; the original disc took 60 s then. All discs passed right after. Load is the likely cause, not proven:
  if a smoke run times out, run the original disc beside it before looking for a bug.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Press a key in the `tools/ppsspp/` window once: the GUI keyboard check was not run, it needs a person. Headless input is
    proven.
  - The Japanese of the 13 opening captions was transcribed by a speech model. If you know Japanese, listen once and compare
    with `script/captions.json`.
