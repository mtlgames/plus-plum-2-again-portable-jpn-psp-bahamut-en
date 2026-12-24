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
- **Free space (verified):** log strings (`psp_font : SetText : ...`) only go to `0xC86C`, which returns without reading them.
  `engine.SPARE` lists them: 3,288 bytes for program strings that outgrow their slot (`script.move`), and
  `engine.CAPTION_ROOM`, 2,104 bytes, for the captions. A slot a string moved out of joins the spare room. If that ever runs
  out: grow the ELF (`platform-psp.md`, "Growing it").
- 8192c goes through `sprintf` into a stack buffer: 140 bytes at most (`script.MAX_BYTES`).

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

**Fixed in the build:** `script.insert` stores `,` and `"` as the half-width codes `､` and `｢`, which no text uses, and the
character table `jis2ucs.bin` turns those into the real characters (`engine.STAND_IN`). A `;` in a text is safe (verified).
A story line with four lines gets the 4-line twin of its bubble by itself.

## Renderer (verified: `0x7EF4` SetText read, English drawn in-game)
- sceFont glyphs from a PGF, drawn into a 4-bit texture per text object, **proportional** (each glyph's own advance).
  `096.PGF` (story, help, lobby) and `07.PGF` (warning boxes, `0x43DA0`). Their own ASCII letters are all 8.5 px wide with no
  real descenders, so the build puts proportional ones in (`tools/pgf.py`, `docs/fonts.md`), about 7 px a letter.
  A glyph's y offset and advance must be indexes into the file's tables (flags 0x31), as in the original glyphs: the game's
  own `libfont.prx` reads a wrong advance from the record itself. PPSSPP runs that library, as a PSP does, only when the
  memory stick holds the system fonts (`PSP/NAND/flash0/font`); without them its stand-in reads both forms.
- No word wrap: lines break only at `\n`. Text past the texture edge is cut.
- Text object: +0x0C line height, +0x11C extra x advance, +0x11E extra line height, +0x120 / +0x122 texture width and
  height, +0x125 character count per line (10 lines).

| Text | Texture | Set at |
|---|---|---|
| Story message | 256 x 128, 4 lines, 17 px apart | `0x49ED0` |
| Option help (scrolls past, so length is free) | 512 x 32 | `0x4E110` |
| Wireless messages | 512 x 32 | `0x3E6F8` |

- **Typewriter effect:** it reveals `count x 17` px per line (`0x4A500` upper bubble, `0x4A820` lower), right for full-width
  kana only; past 256 px the texture repeats. The build stores the line's real width / 17 as the count (`engine.CODE`).
- **Warning boxes:** each call site has its own x and letter squeeze, made for its Japanese line. The build gives all of them
  one x and no squeeze, and `script.centre` pads each line to the middle, so the English in `script/` has no padding.
  The yes/no row: circle at x `0x441DC`, cross at `0x441F4`, the words are pictures (`warning01`, `warning02`) drawn at 144.
  "= No" is shorter than its Japanese, so the build moves both icons. `tools/centred.py` measures lines and row in the tour's shots.
- Box sizes in pixels: `docs/boxes.tsv`, checked by `tools/lint.py`.

## Captions: voices without text
The opening plays 13 voiced lines, all by Mana, with no text on screen (`VOICE_DD090`-`092`, `BB090`-`091`, `AA090`-`092`,
`CC091`-`095`; file names in play order in `.rodata` from 0x81B1B). `script/captions.json` holds what they say (transcribed with
faster-whisper large-v3 in two passes, which differ only in one word each of `bb090` and `cc094`; no person checked the wording) and `tools/captions.py` draws the English:
- The two `PLAY` calls (`0xF160`, `0x929C`) go to `play`, which knows a voice by the size of its sound file and sets the caption
  text in the warning boxes' text object. The frame's `DRAW_ALL` call (`0x7E4`) goes to `frame`, which draws the text 9 times
  (outline, then white) while the voice is heard.
- Each caption stays as long as its voice, 2.0 to 6.6 s: `python -X utf8 tools/debug/opening.py ISO OUT` lists and shoots them.
- Battle shouts are voice only too and have no captions.
