# Plus Plum 2 Again Portable English translation

Unofficial English fan translation of **Plus Plum 2 Again Portable** (ぷらすぷらむ2again, PSP, Takuyo, 2006): the source
text and tools that build the patch.

**Work in progress: there is no playable patch yet.** Progress is in [docs/status.md](docs/status.md). This repository
holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, system messages | Not started |
| Title screen, logos, graphics with text | Not started |

## What's here

| Path | What it is |
|---|---|
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain. |
| `tests/` | pytest suite (disc-dependent tests skip when the disc image is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ and your own dump of the Japanese game (ULJS-00066).

```sh
git clone https://github.com/mtlgames/plus-plum-2-again-portable-jpn-psp-bahamut-en
cd plus-plum-2-again-portable-jpn-psp-bahamut-en
# copy your dump to: rom/Plus_Plum_2_Again_Portable_JPN_PSP-BAHAMUT.iso
#   (146112512 bytes, SHA-1 6935dcc010f5e17a8d59a702629e54ada3ae1a8b; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/plusplum2_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text belongs to its publisher and is included only so the
translation can be checked against it. Plus Plum 2 Again Portable is (c) Takuyo; this project is not affiliated with
them. Do not share patched disc images.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
