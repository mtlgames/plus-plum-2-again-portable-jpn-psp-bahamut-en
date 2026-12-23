# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: next (phase 0 done). Last build: unmodified disc copy (2026-12-24).
- **Done:** repo wired (build, check, smoke, hooks), emulator self-check passes on the original disc. Disc: ULJS-00066 v1.03, Takuyo, 1290 files.
- **Next:** recon. Leads:
  - `SYSDIR/BOOT.BIN` is beside `EBOOT.BIN` with nearly the same size: check whether it is the plain ELF.
  - Data is loose files, mostly `.LSD` (unknown format), under `USRDIR/data/pp2/` (menus, backgrounds) and `data/sound/` (`VOICE_*`). Fonts: `data/07.PGF`, `data/096.PGF`; `data/jis2ucs.bin`, `ucs2jis.bin` suggest Shift-JIS strings.
  - `python -X utf8 tools/run_skill.py iso9660.py x rom/<iso> work/disc` unpacks the disc.
  - With no save, a cold boot stops at a create-save prompt (circle yes, cross no); `tools/routes/boot.txt` goes past it to the title.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press a key in the `tools/ppsspp/` window once: the GUI keyboard check was not run, it needs a person. Headless input is proven.
