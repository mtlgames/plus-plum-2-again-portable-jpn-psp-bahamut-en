# Plus Plum 2 Again Portable - English translation patch v{VERSION}

Unofficial English fan translation of Plus Plum 2 Again Portable (ぷらすぷらむ2again, PSP, Takuyo, 2006,
ULJS-00066). This zip holds only the patch; you need your own dump of the Japanese game.

## Base image (must match exactly)

Plain ISO of the Japanese game (`Plus_Plum_2_Again_Portable_JPN_PSP-BAHAMUT.iso`):
{BASE}

A CSO, another dump or an already patched copy will not work: convert a CSO back to a plain ISO first.

## Applying the patch

The patch is an xdelta3 file.

- Windows: Delta Patcher or xdelta UI. Original file = your ISO, patch = `PlusPlum2AgainPortable_EN_v{VERSION}.xdelta`.
- Command line: `xdelta3 -d -s original.iso PlusPlum2AgainPortable_EN_v{VERSION}.xdelta plusplum2_en.iso`

The patched image should be:
{PATCHED}

## Playing

Tested in PPSSPP only, not yet on a real PSP or a PS Vita (Adrenaline): reports are welcome. Boot the patched ISO from the
start: savestates made with the Japanese game carry its old text and code.

Circle is yes / next, cross is no / back, as in the Japanese game.

## What is translated

- Story: all talks and endings of the four heroes. Captions for the voiced opening.
- Menus, how to play, options, save and wireless messages, the game's name in the PSP menu.
- Pictures with text: menus, character cards, round calls, painted signs, staff roll.
- Still Japanese: the logo on the title screen (it has no official English version) and the voices.

Known issues: many names in the staff roll use the usual reading of their kanji, because no source gives them in Latin letters.

Report bugs: https://github.com/mtlgames/plus-plum-2-again-portable-jpn-psp-bahamut-en/issues

## Credits

Translation and tools: the plus-plum-2-again-portable-jpn-psp-bahamut-en project, made with extensive AI assistance (Claude by
Anthropic). Fonts: M PLUS Rounded 1c and Lilita One (SIL Open Font License 1.1). The game is (c) Takuyo; this project is not
affiliated with them. Do not share patched disc images.
