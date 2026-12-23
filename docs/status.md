# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: next (phases 0-1 done). Last build: unmodified disc copy (2026-12-24).
- **Done:**
  - Phase 0: repo wired (build, check, smoke, hooks), emulator self-check passes on the original disc.
  - Phase 1: file format, text, renderer and all 452 images documented in `docs/re/` (start at its README). Small game: 413
    story messages, 77 ELF strings, about 50 image files to redraw. English already draws in the story bubbles.
- **Next (phase 2):** warps to every scene. Leads:
  - No save: the prompt needs cross then circle (`tools/routes/boot.txt`). From the title, top menu entry, then circle x3
    reaches Teo's first story scene at about frame 2450.
  - A story scene is one script: putting another script under the `aa00.LSD` name in a scratch disc is a cheap warp to any of
    the 48 (`iso9660.patch` + `lsd.encode`). Not tried yet: whether `Init(...)` alone sets stage and characters.
  - Still to find: where the ELF picks the script, and the state behind character unlocks, endings, credits and high scores.
- **Phase 5 must fix (details in `docs/re/text.md`):** ASCII commas empty the bubble; the typewriter reveal is 17 px per
  character and repeats the line past 256 px; menu words are 18 px glyph cells.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Press a key in the `tools/ppsspp/` window once: the GUI keyboard check was not run, it needs a person. Headless input is
    proven.
  - Subtitles for the 13 voiced opening lines, which have no text in the original? Default: yes, if phase 5 finds a cheap way to
    draw them.
