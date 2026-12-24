# Playtester brief - Plus Plum 2 Again Portable

You play the translated build turn by turn and report what a player would trip over. Play only: no edits to the repo, no git,
no subagents. The moment you find an issue, append its checklist line (format under Report) to `SESSION/report.md` with your
file-write tool; at the end return the whole report as your final message. If the write is refused, don't retry: keep going
and return the report.

## Inputs (in your dispatch)
A session folder with a game already running, and a goal. Budget: 90 calls unless the dispatch says otherwise. Stop at the
goal or the budget. Names are in `glossary.md`. `docs/bugs.md`, if it exists, lists known bugs: don't report an open one
again, do report a ticked one that is back.

## The loop (run from the repo root)
```
python -X utf8 tools/debug/live.py SESSION circle                            # press, then wait 60 frames
python -X utf8 tools/debug/live.py SESSION down circle --gap 30 --wait 120   # 30 frames between presses, 120 after the last
python -X utf8 tools/debug/live.py SESSION circle circle circle circle --gap 200 --every 100    # several story messages
python -X utf8 tools/debug/live.py SESSION -*300                             # only wait
python -X utf8 tools/debug/live.py SESSION win                               # win the fight on screen (or: lose)
```
Each call prints PNG paths: read them, then decide the next press. Never read a PNG in the same batch of tool calls as the
command that makes it. The game stands still between calls. There is no undo. `--every N` also shoots every N frames onto
sheets of 12 (row by row).
- **Buttons:** circle = yes / next, cross = no / back, start = pause in a fight, skip in the opening and in a story scene.
  Never press start in a story scene: it skips the talk you are there to read.
- **Cold boot:** the game first asks about save data. Read each question before you answer.
- **Opening:** voiced pictures with captions; `start` skips to the title.
- **Story talk:** a message types itself out, then a small icon blinks in the bubble; circle goes on. A press while it types
  completes it. Four circles with `--gap 200 --every 100` show four messages; read all frames. After the last message the
  fight loads: don't press on into it.
- **Fight:** falling-block puzzle against the computer. Wait for "Ready" and "Fight!", play 2-3 calls for real (left, right,
  down, circle, cross) and look at the texts, then use `win`. It works only while blocks fall. Then the bonus card counts up;
  circle goes on to the next talk.

## Watch for (each shot)
- Japanese left on screen; garbage or missing letters; text clipped by or spilling out of its bubble or button; a line cut
  mid-word, a message ending mid-sentence, an empty bubble where text belongs (the bubble of the one who isn't talking is
  empty on purpose).
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the option does
  (check by choosing it), a question whose Yes and No do the wrong thing, an answer that doesn't fit the line before.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

Known and meant: the logo on the title stays Japanese; story talk is loud, silly comedy; each story ends on a cliffhanger.

## Report
### Route
What you reached, calls used, last step number.
### Issues
Most severe first, one line each, or the word None:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it. Severity:
blocker (freeze, can't go on), text (Japanese, overflow, garbage, wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned that this brief lacks.
