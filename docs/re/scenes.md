# Scenes: how the game switches screens, and how the debug tool warps

All verified in the emulator (`tools/debug/warp.py`, 2026-12-24) unless marked guess. Code addresses are ELF offsets (RAM = 0x08804000
+ address), data addresses are offsets in the data segment (RAM = 0x0888D280 + address).

## Tasks
The game is a linked list of tasks, called once a frame (`0x2E8C`). Root task `d:0x96DC4`: +0 next, +4 previous, +8 paused, +0xC
handler, +0x10 previous handler. A screen *is* the root task's handler: `0x2F24(task, handler)` switches, `0x2EDC(task,
new, handler)` adds a child (message box `0x442FC`, quake and particle effects). So writing the handler is a warp.

| Handler | Screen | Handler | Screen |
|---|---|---|---|
| `0x17148` | boot: files, save prompts | `0x45BF4` | ending picture |
| `0x17730` | logos | `0x46130` | staff roll |
| `0xEB08` `0xF3DC` `0xF8C4` `0xFEC0` `0x10540` | opening | `0x3E11C` | game over |
| `0x111F0` / `0x11708` | title / title menu | `0x1455C` then `0x15148` | high scores, name entry |
| `0xCD40` then `0xCE38` | attract demo | `0x4ACA8` then `0x4BD74` | options |
| `0x12294` then `0x13A68` | character select | `0x4E948` then `0x4FA84` | how to play, intro |
| `0x47D1C` then `0x48510` | story scene | `0x4FC10` `0x500E8` `0x50B30` `0x512A8` | how to play, steps 1-4 |
| `0x45070` | story over, to the battle | `0x51B38` `0x5226C` `0x52AC8` `0x5349C` | steps 5-8 |
| `0xCC98` | battle (`G+f1f`: 1 load, 2 "ready", 3 play) | `0x3E5E4` then `0x3EED8` | wireless lobby |
| `0x3A4B0` then `0x3AF24` | round result, continue menu | `0x4082C` then `0x414CC` | wireless versus settings |
| `0x3DA44` | next: story, survival round or menu | `0x44AF8` | next tournament stage, picks the opponent |

## Game struct `G` = `d:0x1137A4`
| Offset | Meaning |
|---|---|
| +0xC54 / +0xC88 | who plays left / right: 0 = human, 1-8 = computer level (stride 0x34) |
| +0xC62 / +0xC96 | character left / right (ids in `text.md`) |
| +0xD9C, +0xDD4 | high score tables, tournament and survival |
| +0xE0C | score |
| +0xF1E | loser of the round: 2 left, 3 right |
| +0xF1F | step inside the battle |
| +0xF20 | mode: 0 tournament, 1 survival, 2 practice, 4 wireless, 5 demo, 6 how to play |
| +0xF21 | tournament stage 0-6, 7 = the ending |
| +0xF24 | result of a menu or box (4 = paused) |
| +0xF2A | story scenes on |
| +0xF2B | hidden character unlocked |

## Which story script plays
`0x47D1C` picks it from the player's character (file letter) and the opponent's id; stage 7 plays script 11.
Opponents in script order 00-10: the other three heroes, Elmo, Pickle, Tonkotsu, February, Aria, Art, Cannon monk, Mayor.
`d:0x11FE10` / `0x11FE14`: script buffer and length, `d:0x11FF60`: opcode it is on (3 = CheckKey, waiting for a button).

## How a warp works
1. Cold boot without a save, decline the save prompts, START through the opening until the handler is the title.
2. The title's idle exit frees its own sprites, then switches to the demo handler, loaded by `lui`/`addiu` at `0x1135C` / `0x11364`.
   Patch that pair to the wanted handler, write the game struct, set the idle flag `d:0x1156AF`. Setting the root handler
   directly also works, but leaves the title's sprites on screen.
3. A log breakpoint on `LoadFileLSD` (`0x1BE4`, a0 = name) lists every image, script and sound the scene loads: `work/states/<scene>.log`.

The "+n Attack" counter has no scene (too slow for `regen`): warp to `battle_tournament` with both players on computer level 8
(`G+c54=08 G+c88=08`); "+1" shows about 2,200 frames in, "+4" about 3,100 (seen in English 2026-12-24).

Traps: enter the battle at step 0 (`G+f1f=00`): step 1 skips `0x17DCC`, which allocates its sprites, and the game reads a null
pointer until the emulator stops answering. Enter the staff roll at `0x45F50`, which loads its pictures. A story scene
entered by a warp has no battle allocated behind it: stop there, do not play on. The wireless versus settings need a
battle in mode 4 behind them, and the receive loop at `0xB3D0` only ends on "would block": without a second PSP it spins
forever, so the warp makes its exit branch (`0xB3F8`) unconditional. The how-to-play intro goes on to step 1 by itself; the
viewer clears that branch (`0x4FAF0`). Never run two `regen` at once into one `--out`: they overwrite each other.

## Save data
One 0x100-byte block (`d:0x111E98`), packed at `0xE21C`, unpacked at `0xDB28` (read from the code):

| Offset | Field | Offset | Field |
|---|---|---|---|
| 0x00 | u16 difficulty (`G+f27`) | 0x0A | u16 hidden character (`G+f2b`) |
| 0x02 | u16 music volume (`d:0x10C498`) | 0x0C | tournament scores, 0x38 bytes (`G+d9c`) |
| 0x04 | u16 sound volume (`d:0x10C4A0`) | 0x44 | survival scores, 0x38 bytes (`G+dd4`) |
| 0x06 | u16 story scenes on (`G+f2a`) | 0x7C | 4 bytes button setup (`d:0x11440C`) |
| 0x08 | u16 auto save (`G+f2c`) | 0x80 | u8 checksum: sum of 0x00-0x7F, times 33 |

Score block: 5 x s32 score, +0x18 5 x 3 name cells, +0x2A 5 x character, +0x30 5 x chain or wins (guess: names only read,
not checked on screen). The PSP encrypts the file, so an edited save is made by poking RAM and letting the game save: a
`boot:POKE,..` start in `scenes.tsv` does that, then boots a second emulator with the result (`boot_save_loaded`).

## Strings
Every system string goes through `0x7ED8(text object, string)`; how-to-play bubbles through `0x4A2E0`. The viewer
(`warp.py view 816bc`) repoints the `lui`/`addiu` of a string that is drawn in the same kind of box.
