# Graphics text

`graphics.tsv` is the survey: every image in `data/pp2` has exactly one row (`test_graphics_survey_covers_every_image`).
Source: all 452 images were decoded and read (2026-12-24). Kinds: `text` = lettering to redraw, `cells` = sheet of
single glyphs the code picks from, `art` = Japanese inside a picture, `none` = no Japanese (GRAVY FIGHT, NEXT, Welcome and
other English signs included).

Outside `data/pp2`: `ICON0.PNG`, `PIC0.PNG` and `USRDIR/data/ICON2.PNG` show the logo (same ruling as `title_logo00`).

- GIM: one image per file, no duplicates between files. `gim.py encode` + `lsd.encode` + a disc patch shows up in-game
  (verified: recoloured `title_btn`).
- `staff03` is a TIM2: 480 x 448, 4-bit, linear, 16 colours, PS2 alpha (0x80 = opaque). `dump_lsd.py tim2()` reads it.
- Headings split over two files (`...00` left half, `...01` right half) meet at x = 240.

## Cell labels (verified: decoded option tables match the screen)
Menu words are rows of 18 x 18 cells; each cell bobs on its own. Per label the ELF holds three arrays in `.data`: screen x
(u16), source column, source row, and the drawing loop has the cell count as an immediate (`slti`).

| Screen | Sheet | Tables | Code |
|---|---|---|---|
| Options | `Option00` | x d:0x179C-0x17F0; column/row pairs d:0x17F8/0x1808 (難度設定 + 3 levels), 0x1818/0x1820 (BGM設定), 0x1828/0x182C (SE設定), 0x1830/0x183C (ストーリー, あり, なし), 0x1848/0x1850 (セーブ/ロード), 0x1858/0x1860 (ボタン設定), 0x1868/0x1870 (ゲーム説明), 0x1878/0x1888 (セーブ, ロード, 自動セーブ, あり, なし) | `0x4AD64` on |
| Title menu | `title_btn` | u/v in pixels, d:0x9C-0x15C | `0x10AD4`-`0x12130` |
| Pause, wireless rematch | `pauseword`, `netcontinue` | column and row bytes in the code segment (`Pause` in `tools/cells.py`) | loaded at `0x388E8`, `0x3891C` |
| Wireless settings | `net_word` | none: one draw call per cell with constants (`Wireless.CALLS`) | `0x40E88`-`0x41408` |
| Demo, loading, warning banner | `demoword`, `LoadingStr`, `warning00b` | none: cells drawn in sheet order | loaded at `0xD40C`, `0x43D58`, `0x43D44` |
| Name entry, high scores | `ScoreBtn00/01` | a name is a list of cell numbers, 14 cells per row | loaded at `0x14558`, `0x13FCC` |

## English graphics
`tools/build.py` calls `gfx.redraw`: the English is drawn on the game's own pictures at build time, so no picture is in the repo.
`python -X utf8 tools/gfx.py [NAME ..]` writes `work/gfx/NAME.png` and `NAME.cmp.png` (original | English).
`tests/test_gfx.py` checks that every Japanese row of `graphics.tsv` is redrawn; only the logo stays (D5).

- `cells.py`: menu words. The number of cells per label stays, except in the options' difficulty row, where Easy gave Normal
  one (`Options.LEVELS`, `LEVEL_X`). The title menu can't do that: its cell counts sit in about 20 loops. Each English word is cut between letters at the cell edges, and
  `engine.py` writes the new cell tables (`cells.tables`) and constants (`cells.code_changes`).
- `pictures.py` + `lettering.py`: headings, round calls, names, special moves. `credits.py`: staff roll (one strip over six pages).
- `signs.py`: signs inside the background art.
- Name entry: the kana cells became A-Z, a-z, 0-9 and signs. Names in a save made with the Japanese game show other letters.
