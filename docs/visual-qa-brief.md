# Visual-QA reviewer brief - Plus Plum 2 Again Portable

You review contact sheets from a translated PSP build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Judge
Each sheet has up to four rows. **Left column: the English build. Right column: the original Japanese game at the same
place.** Only the left column is judged; the right one shows what the game itself does. Sheets named `captions` have no
original: every frame is English (the original opening has voice only).

Read every English letter on the left, then compare the layout with the right. An `issue` is any of:
- Japanese still visible on the left (the logo is the exception, see below), painted signs in the background included;
- text overflowing a box or bubble, clipped by a frame, running off screen, or covered by a portrait, cursor or icon;
- text off-centre where the original centres it: an option in its selection box, a label, a heading;
- garbage, wrong or missing glyphs, stray pixels across or beside letters, Japanese pixels left beside English;
- broken line breaks: a word split mid-line, a one-word last line, a line far longer than the others for no reason;
- an empty box where the original has text, or a label that is missing;
- English that is misspelt, ungrammatical or does not fit the picture or menu it labels;
- an image that is blurry, cut, wrongly coloured or in a lettering style that clashes with the rest of the screen;
- a name or term that differs from the glossary.

A defect that repeats across rows or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`.

Not bugs, `ok`:
- the Japanese logo "ぷらすぷらむ2 again" (title, opening, demo, save icon): it stays, by ruling;
- the names of story speakers are never shown, in the original neither;
- the two columns showing different stones, scores, characters' poses, falling-piece positions, time, or a moment
  earlier or later: the game is random and the two runs drift a few frames;
- text still typing out in a how-to-play bubble, a box mid-fade, a cursor mid-blink, an options help line scrolling past
  (it enters and leaves at the screen edge by design);
- the PSP's own save dialog (Yes, No, Back, Enter, "Save completed") in English in both columns: it is the console's;
- in `text_*` sheets a debug tool puts each system string into a box of one kind, so the box may sit over a screen that
  has nothing to do with it, and a yes/no choice may show under a sentence that asks nothing;
- menu words lie on a row of square tiles that bob, spin or fly in one by one, as in the original: no letter may cross a tile
  edge, so letter gaps are a little uneven and a word may sit up to 3 px off centre in its plate; a tile caught in mid-spin;
- the title menu's first label is "Tournament" ("Mode" does not fit its five tiles), and "Options" sits a little left in its
  plate, for the same reason;
- the wireless "Small / Normal / Large" in smaller letters: they have few tiles;
- the button setup's "Special Move / Color Change" in small letters on two lines: three tiles each;
- the high-score table's "Rank" column: 1-5 and "Last" share their left edge (the original has a second character there);
- the options screen's orange plate "Press START to return" missing in one column: it blinks (it shows in `options`);
- a `%d` in a warning, and that line a little left of the middle: the game fills in a number of up to 4 digits;
- the sign "SEATS" in Flora's ending behind the cup and the yellow cursor: just as hidden in the original;
- a dark pixel at x = 286, y = 48 of a frame (upper bubble, first line): a hole in the original's bubble picture;
- "BEAR!!!" alone on its line: it is the punch line;
- the "JR" and "CITY TIMES" signs in the opening's town street, and English on signs that is the same in the original;
- lines spoken by Elmo ("Kyui"), dialect, stretched vowels and `~`: they are in the script;
- anything identical on the right.
