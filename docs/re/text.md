# Text

Everything is Shift-JIS (cp932) except the save-file strings and `PARAM.SFO` (UTF-8). A line break is the two characters `\n`
(backslash, n) in both the ELF and the scripts. No other control codes.

`tools/script.py` extracts all of it to `script/*.json` and writes the English back; `tests/test_script.py` proves the
roundtrip and the coverage.

## Where the text is (verified)
| What | Where | Amount |
|---|---|---|
| Story | 48 scripts, `data/pp2/{aa,bb,cc,dd}{00-11}.LSD` | 413 messages, 13 of them empty: 400 texts, ~10,300 characters |
| System messages, wireless, option help, how to play | ELF `.rodata` 0x7F5A0-0x89200 | 77 strings (`test_every_elf_string_is_relocated`) |
| Save title, detail, empty slot | ELF 0x805E8 `ぷらすぷらむ２ａｇａｉｎ`, 0x80610 `...のセーブデータです`, 0x806B8 `ｎｏ　ｄａｔａ`, UTF-8 | 3 |
| XMB title | `PARAM.SFO` TITLE, UTF-8, 128-byte slot | 1 |
| Everything else on screen | images, see `graphics.tsv` | |

- Already English, not extracted: 9 connection messages at 0x87E48-0x87F54 (`Now Connecting to Network ...`), rough grammar.
  They look like SDK sample code; whether the game ever shows them is not checked.
- No other file on the disc holds a run of 6 kana in Shift-JIS or 4 in UTF-8 (scanned 2026-12-24, unpacked), apart from the
  firmware updater's title, a font table and chance hits in two images.
- 84E70, 84EFC and 84F20 have a stray space after their terminator; nothing points at it.

- `メモリースティック¶`: the `¶` is drawn as ™ (guess: only the code was read; look at it in the marker build).
- **Pointers:** each ELF string is loaded by a relocated `lui`/`addiu` pair, no tables. A longer string goes to new space
  and its pair is repointed (`tools/elf.py refs ADDR` lists every user; 3 strings have 2-3 users).
- **Free space:** none proven. The longest zero run in the file-backed data is 707 bytes at file 0x8AFE5 and is probably
  live. Many slots have room for English; otherwise grow the ELF (`platform-psp.md`, "Growing it").

## Scripts (verified: opcode table at d:0x218, stride 0x144; edited scripts boot)
Plain text, LF line ends, most with a final NUL, one call per line. Opcodes: Init LoadSound PlaySound CheckKey Wait DrawMessage DrawMesWindow Exit
SetWindowPos StopSound Clear DeleteSound SetFace Jump ScrInit NextGame SetOffSet. Interpreter: `0x486E0`-`0x49600`.

`DrawMessage(side, bubble, ?, ?, "text", "voice_xxnnn");`
- side: 0 upper left speaker, 1 lower right speaker.
- bubble: 0 cloud 3 lines, 1 jagged 3 lines, 2 cloud 4 lines, 3 jagged 4 lines (`messwin00`-`07`). Free to change per line.
- `Init(stage, left, right)`: character ids 0 Teo, 1 Kanan, 2 Mana, 3 Flora, 4 Art, 5 Aria, 6 Elmo, 7 Pickle, 8 Cannon
  monk, 9 Mayor, 10 Tonkotsu, 11 February, 13 the announcer. File `aa` = Teo's story, `bb` Kanan, `cc` Mana, `dd` Flora;
  00-10 before each match, 11 the ending.
- **The argument reader (`0x48E38`) splits on every `,` and drops every `"`; quotes protect nothing.** An ASCII comma in the
  text leaves the bubble empty (verified). `(`, `)`, `'`, `.`, `?`, `-` are safe. The full-width `，` is a different code.
  Two original lines in `aa04` have a missing quote and still work, so an extractor must split on commas too.
- Each string argument has a 256-byte slot: 255 bytes of text at most.

**To do in phase 5:** commas and double quotes for English. Cheapest idea: write a spare byte in the script and turn it into
`,` or `"` where the reader stores the character (`0x48EC4`).

## Renderer (verified: `0x7EF4` SetText read, English drawn in-game)
- sceFont glyphs from a PGF, drawn into a 4-bit texture per text object, **proportional** (each glyph's own advance).
  `096.PGF` (story, system, help) and `07.PGF` (one use, `0x43DA0`) both have ASCII. No VWF work needed.
- No word wrap: lines break only at `\n`. Text past the texture edge is cut.
- Text object: +0x0C line height, +0x11C extra x advance, +0x11E extra line height, +0x120 / +0x122 texture width and
  height, +0x125 character count per line (10 lines).

| Text | Texture | Set at |
|---|---|---|
| Story message | 256 x 128, 4 lines, 17 px apart | `0x49ED0` |
| Option help (scrolls past, so length is free) | 512 x 32 | `0x4E110` |
| Wireless messages | 512 x 32 | `0x3E6F8` |

**To do in phase 5:** the typewriter effect reveals `count x 17` px per line (`0x4A500` upper bubble, `0x4A820` lower), right
for full-width kana only. An English line of more than 15 characters reveals past 256 px and the texture repeats: a second
copy of the line's start appears at its right (verified). Clamp the width to the texture.
- Original lines are at most 15 characters (about 240 px). English at that font runs about 8-9 px a character: ~28 per line.

## Voices without text
The opening plays 13 voiced lines with no text on screen (`VOICE_DD090`-`092`, `BB090`-`091`, `AA090`-`092`,
`CC091`-`095`; file names in play order in `.rodata` from 0x81B1B). Battle shouts are voice only too. Subtitling the opening is a
phase 5 question: it is drawn by the engine, not a movie.
