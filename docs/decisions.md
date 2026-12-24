# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the owner's standing answers, given in the run prompt (D4: skill default).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-24 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-24 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-24 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-24 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work before shortening. |
| D5 | 2026-12-24 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-24 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-24 | Existing saves or savestates | - | None: build the debug tool. |
| D8 | 2026-12-24 | Review agent | agent:model:effort | `claude:claude-opus-5-6:high` through `review_agent.py`. |
| D9 | 2026-12-24 | Publishing | - | Commit and push to main at each phase end. Never `gh release create`, never change repo visibility; the run ends at a built, verified release zip. Lifted for v1.0 by D10. |
| D10 | 2026-12-25 | Publish v1.0 | - | Yes, after the user's own play session found no problems: repo public, GitHub release v1.0, then clean up. Later releases need a new go-ahead. |
