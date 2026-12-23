# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: next (phases 0-7 done). Last build: all text and all graphics in English (2026-12-24).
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
  - Phase 6: all 494 texts translated (`tools/batches.py check`: 0 problems) and all six chapters `ok` in the story review
    (`work/qa/story`). Every Japanese picture redrawn by the build, painted signs and staff roll included; only the logo stays
    (D5). How: `docs/re/graphics.md`, "English graphics"; test: `tests/test_gfx.py`. All 101 scenes boot on the English disc
    (`work/qa/en`); six new scenes show the last pictures (`work/qa/en2`): all character cards, handicap select, chapter
    headings, Game Over, round calls, wireless rematch.
  - Phase 7: `docs/polish.md` is done (23 texts changed) and all six chapters are `ok` again on the new text. `tools/check.py`
    runs every test, the text lint and the width gate in parallel, about 30 s. `tests/test_build.py` builds the disc and
    proves: only the meant files and program bytes change (`romdiff.py`), all 494 texts read back from it, and no string
    the program points at is Japanese. It can't see pictures (`tests/test_gfx.py` does that) or how a text looks in its box.
    Its allowed ranges come from the build's own patch lists, so a wrong address added to those lists passes; only the
    original-bytes check in `engine.patch_program` guards that. Before the release, write the menu ranges as constants.
  - Push `main` at every phase end (D9). Phases 0-7 were first pushed after the phase 7 review; the harness may add commits on
    the remote (cover art), so `git fetch` and rebase first, never force.
- **Next (phase 8):** first boot the phase 7 build with `--smoke`: it has not been booted yet, other projects held all 8 emulator
  slots ("waiting for a free emulator slot"; leave `EMU_SLOTS` alone). Since the last booted disc only texts and the staff roll's title plate changed. Then tour the scenes with `warp.py` on the English disc, contact sheets, `qa_gate.py` verdicts through
  `vqa.py`, `inkbox.py`, stress saves, `textcover.py`. After any text change: `batches.py chapters`, review the changed
  chapters (`tools/review.py`), then `qa_gate.py init` and `verdict` again. Rules for text changes:
  - Write `,` `"` `'` `...` as normal ASCII; a line break is backslash and n; the build centres warnings, so no padding.
  - Story: 254 px a line (about 36 letters), 4 lines at most, the last line (3rd or 4th) 234 px. `python tools/lint.py` checks.
  - Warnings: 254 px, 2 lines (3-4 only where the Japanese has them). Captions: 2 lines, read in 2.0-6.6 s.
  - Moved program strings share 3,288 bytes plus their old slots; the build stops if that runs out.
- **For phase 8:** the graphics were looked at by the agent that drew them, not yet by an independent reviewer. `warp.py view` on a story script can shoot a message still being typed when the game misses the first press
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
  - Staff roll: only Tatsuya Ohashi and Satoshi Kuramochi were found in Latin letters in a source (MobyGames; the first as
    "Oohashi"). The other staff names, and the voice actors Tajitsu, Sasajima, Nagasako, Senoo and Sakuma, use the usual reading
    of their kanji and may be wrong. Correct them in `tools/credits.py`.
