# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/MPLUSRounded1c-Bold-ascii.ttf` | M PLUS Rounded 1c Bold, version 1.060, Google Fonts (`ofl/mplusrounded1c`) | OFL 1.1 (`fonts/OFL.txt`), no reserved font name | yes, as rendered glyphs | English letters in both of the game's PGF fonts (`tools/pgf.py`) | subset to ASCII |
| `fonts/MPLUSRounded1c-ExtraBold-ascii.ttf` | M PLUS Rounded 1c ExtraBold, version 1.060, Google Fonts (`ofl/mplusrounded1c`) | OFL 1.1 (`fonts/OFL.txt`), no reserved font name | yes, as pixels | redrawn graphics: small labels, special moves, chapter heads (`tools/lettering.py`) | subset to ASCII |
| `fonts/LilitaOne-Regular.ttf` | Lilita One, version 1.002, Google Fonts (`ofl/lilitaone`) | OFL 1.1 (`fonts/OFL-LilitaOne.txt`), reserved name "Lilita": never ship a changed copy of the file under it | yes, as pixels | redrawn graphics: headings, round calls, names, combos (`tools/lettering.py`) | none |
