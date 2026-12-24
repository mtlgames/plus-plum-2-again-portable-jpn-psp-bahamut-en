# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: done, v1.0 published 2026-12-25 (phases 0-9 done). Last build: SHA-1 `7740171a...`
  (2026-12-24). All 230 sheets passed; after the full tour only changed talks, boxes and the title menu were shot again.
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
    original-bytes check in `engine.patch_program` guards that. The menu ranges are constants (`MENUS`), so those are guarded.
  - Push `main` at every phase end (D9). Phases 0-7 were first pushed after the phase 7 review; the harness may add commits on
    the remote (cover art), so `git fetch` and rebase first, never force.
  - Phase 8: `tools/tour.py` shoots every scene, message and system string beside the original (230 sheets, stress saves with
    the widest names and scores included); independent reviewers passed all of them on the last build. 490 of 494 texts were
    seen on screen; the other 4 only show in the PSP's own menus and save dialog (`docs/text_unshown.tsv`). Found and fixed on
    the way: a missing `~` glyph, broken - and + tiles, the off-centre yes/no row, the NOTICE banner and wording.
  - Phase 9: `tools/release.py --version 1.0` builds and checks `release/PlusPlum2AgainPortable_EN_v1.0.zip` (patch + README).
    Agents played all four stories to the credits on the release candidate (fights ended with `win`); every finding is fixed or
    ruled in `docs/bugs.md`. Text and the title menu's "Options" changed after that; those screens were reviewed again, not
    played.
    The big one: on a real PSP the English letters would have been drawn far apart. PPSSPP hides that until its memory stick
    holds the system fonts, so every tool here now starts with them (`warp.seed_fonts`): never test without.
  - Human QA, 2026-12-24: the user played v1.0 in the PPSSPP window, reported no problems and asked to publish. How far they
    played was not recorded. `humanqa.py` has no PSP support: seed `tools/ppsspp/memstick` with `warp.seed_fonts`, open the
    ISO in the GUI, and take reports in chat. Their save: `work/saves/humanqa/`.
- **Next:** player reports (GitHub issues), and a real PSP or PS Vita if the user has one. `tools/clean.py` removed the build,
  the emulators and most of `work/`: run `build.py` and `fetch_emu.py` before new work.
- **QA loop** (after any change to the disc): `build.py`, smoke, `check.py`; `tour.py shoot` (scenes, `view` names and `captions`
  may run side by side, they use separate folders; battle scenes time out on a loaded machine, so shoot the `FAIL` names once
  more at the end); `tour.py sheets`; `tools/centred.py`; then with `run_skill.py`: `qa_gate.py init work/qa/manifest.tsv
  work/qa/tour --glob "*.png" --build build/plusplum2_en.iso`, `todo --out-dir work/qa/chunks`, `vqa.py`, `check`;
  `textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv`. About 20 min; only changed sheets need review.
  After a text change also: `batches.py chapters`, review the changed chapters (`tools/review.py`), then `qa_gate.py init` and
  `verdict` on `work/qa/story`. Rules for text changes:
  - Write `,` `"` `'` `...` as normal ASCII; a line break is backslash and n; the build centres warnings, so no padding.
  - Story: 254 px a line (about 36 letters), 4 lines at most, the last line (3rd or 4th) 234 px. `python tools/lint.py` checks.
  - Warnings: 254 px, 2 lines (3-4 only where the Japanese has them). Captions: 2 lines, read in 2.0-6.6 s.
  - Moved program strings share 3,288 bytes plus their old slots; the build stops if that runs out.
- **Cut-off lines:** `warp.py view` on a story script can shoot a message still being typed when the game misses the first press
  (seen once, `aa06` message 6; the original disc misses presses too). Shoot again before calling such a line cut off.
- **Smoke test on a busy machine:** takes 11 s on a quiet one, but timed out (exit 124) three times on patched discs while another
  project ran emulators; the original disc took 60 s then. All discs passed right after. Load is the likely cause, not proven:
  if a smoke run times out, run the original disc beside it before looking for a bug.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Real PSP or PS Vita: never tested. If you have one, boot the patched ISO and look at the first talk's text.
  - The Japanese of the 13 opening captions was transcribed by a speech model. If you know Japanese, listen once and compare
    with `script/captions.json`.
  - Staff roll: only Tatsuya Ohashi and Satoshi Kuramochi were found in Latin letters in a source (MobyGames; the first as
    "Oohashi"). The other staff names, and the voice actors Tajitsu, Sasajima, Nagasako, Senoo and Sakuma, use the usual reading
    of their kanji and may be wrong. Correct them in `tools/credits.py`.
