# Plus Plum 2 Again Portable (PSP, ULJS-00066) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: read its SKILL.md). `python tools/skill.py` prints the skill folder. Read it before ROM, text or QA work.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 tools/build.py`  -> build/plusplum2_en.iso (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/run_skill.py emu.py build/plusplum2_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke` (`run_skill.py` runs any skill script from any shell)
- Scenes:   `python -X utf8 tools/debug/warp.py regen 'story_aa*'` (any scene of `tools/debug/scenes.tsv` from a cold boot -> `work/states/`; no names = all; never ask the user for saves); `... warp.py view aa03 81728` shows any string in its own box -> `work/qa/view/`
- Play:     `python -X utf8 tools/debug/live.py serve SESSION` in the background, then `live.py SESSION circle ..` turn by turn (not the skill's `play.py`: states taken after a story scene don't load); `docs/playtester-brief.md`
- Tour:     `python -X utf8 tools/tour.py shoot [NAME-GLOB..]`, then `... tour.py sheets` -> `work/qa/tour/` (every scene, message and string, English | original); then `qa_gate.py init/todo/check` and `vqa.py` with `docs/visual-qa-brief.md`
- Release:  `python -X utf8 tools/release.py --version X.Y` (from phase 9: patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/*.iso` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Headless emulator: PPSSPPHeadless QA fork, one install per machine in `%LOCALAPPDATA%\translate-retro-game\ppsspp-headless\` (`fetch_emu.py ppsspp-headless`).
- GUI emulator: `tools/ppsspp/` (v2.0.2, https://github.com/hrydgard/ppsspp/releases/download/v2.0.2/PPSSPP-v2.0.2-Windows-x64.zip; gitignored). Patcher: `tools/xdelta3/` (v3.1.0, `fetch_emu.py xdelta3`).
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (English goes in `en`; format and codec: `tools/script.py`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- Independent reviews without subagents: `review_agent.py` with `claude:claude-opus-5-6:high`.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- PSP has no Lua in the emulator: hooks go through `psp.py`'s WebSocket client.
- Command output over ~4 KB comes back as a stub (context-mode): print less, or Read a line range.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
