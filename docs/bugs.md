# Bugs

Agent playtest of the first release candidate, 2026-12-24 (Teo, Kanan, Mana, Flora, menus). Ticked = fixed or ruled.

- [x] **Blocker on a real PSP** - every text drawn with a font, once the memory stick holds the PSP's system fonts - letters far
  apart and cut off. PPSSPP then runs the game's own `libfont.prx`, as a PSP does; it reads a letter's width from the font's
  tables, ours was in the letter's record. Fixed in `tools/pgf.py`; all debug tools and the release smoke test now run with
  the system fonts (`warp.seed_fonts`).
- [x] Quit Game question, matching-screen question, lost connection, challenge - first line filled the narrow paper from edge to
  edge. Rebroken; `tools/lint.py` now knows the narrow boxes.
- [x] Boot, No to "Create save data?" - "Cancel loading?" though nothing loads. Now "Continue without loading?", and "Skip
  loading?" in the error boxes.
- [x] Title menu - "Tournament Mode" lettered smaller than the rest. Now "Tournament".
- [x] Options, Story row - the help line asked about skipping, but On shows the story. Now "Choose whether to show the story".
- [x] Character cards - "pair color" used nowhere else. Now "other color", as in How to Play.
- [x] Talk before fight 6 and other lines - questions ending in "!!", "~." and "~......" - punctuation fixed.
- [x] Kanan, talk with Aria - "tell Flora-san on yaaa". Now "Gonna tell on ya to Flora-san~♪".
- [x] Ruled, stays: character cards say "their" for the rival. The cards are short, and "the opponent" is on the same screen.
- [x] Ruled, stays: a letter shows garbled for one frame while a message types. The original does the same.
- [x] Not the game: the emulator stopped answering in three sessions (`TimeoutError`), at the time Windows installed an update.
  Replays of the same presses went on past each place.
- [x] Second round, all four stories to the credits: nine more questions ended in "!" or "!!", and "~~Huhhh??" opened a line in
  Kanan's ending. Fixed after that build; each line was then seen on screen in the final one.
- [x] Same round: Kanan's "What do you want, Flora-san?" sounded curt, now "What would you wish for"; the Change Character
  question nearly filled its paper, now "You will return to / character select. Is that OK?".
- [x] Ruled, stays: the high-score banner says "Tournament Mode", the title menu only "Tournament" (five tiles, no room).
- [x] Ruled, stays: "I'd love to see that power~... Maybe?" (bb03:05) trails off as the Japanese does.
- [x] Not ours: the screen stays white for about 18 s after an ending talk. The original does the same, frame for frame.
- [x] Not a bug: How to Play step 7, "The color of the first stones..." seen only half typed. It finishes and stands complete; the
  messages of steps 1-8 keep the original's pace.
- [x] Not ours: character select sometimes ignores a press. Same screen, ten presses each: both discs missed one.
- [x] Ruled, stays: one see-through pixel in the four-line bubble, right of the text (`mana` step 0015). It is in the original's
  bubble picture (bb10_06, frame position 286, 48).
