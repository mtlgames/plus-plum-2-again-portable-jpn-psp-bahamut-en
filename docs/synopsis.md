# Synopsis

From a read of the whole script (2026-12-24); no guide was found. The `scripts:` lines feed `tools/batches.py chapters`.

**Setting.** A town digs up a magic artifact from a bygone age that is said to grant any strong wish. Nobody knows how to use
it. The Mayor holds a Gravy Fight tournament: the winner may use the artifact for a month and keep whatever comes of it. Mana
tells this in the voiced opening. Four friends from a village enter; the player picks one. Each story is ten matches (00-10, some
with alternative opponents) with a short comic talk before each, and an ending (11) that breaks off as the artifact lights up.
Each route is its own version of the tournament: nothing carries over from one to the next.

**Who is who.** Teo (15, hothead), Kanan (15, polite and curious, calls himself 僕) and Mana (14, his little sister, cheeky,
always acting out something she just saw) are friends; Flora is a little older and trains in martial arts. Hidemaro is a genie in
the jar Kanan carries: he talks out of Kanan's bubble in old Edo slang (俺, ～だぜぃ), and only Kanan's story has him. Opponents:
Elmo (a spirit that says only "Kyui"), Pickle (a little devil who talks like a baby), Tonkotsu (Kakku, a vain talking
skeleton, with Hibuu, a pig that only grunts), February (the Great Fairy of Winter, a snowman with a harp and bad puns), Aria
(a gentle, devout, scatterbrained singer), Art (a cool treasure hunter who falls into a country dialect when he is upset),
the Cannon Monk (a greedy, jolly old monk with a cannon), and the Mayor (loud, loves a fight, last opponent in every route).

## Teo
scripts: story/aa*.json
He wants to win, nothing more. He takes Art for a thief, and the Mayor's "I am! The Mayor!" for a name.

## Kanan
scripts: story/bb*.json
He wants to study the artifact, and meets rare beings all the way: he asks the monsters for autographs, recognises the Great
Fairy, and blushes at Aria. Hidemaro teases him about Flora, whom he likes. In bb09 Hidemaro and the monk become friends at once.
Speaker of bb07:07, bb07:11, bb07:13, bb08:04, bb08:08, bb08:12, bb09:02, bb09:05 and bb09:07 is Hidemaro: their voice files
are `voice_zz...`, Kanan's own are `voice_bb...`.

## Mana
scripts: story/cc*.json
She wants the treasure for herself. She plays out a tragedy with her brother (cc01), talks to the player (cc02), and a samurai-drama
villain scene with the Mayor (cc10:12-16).

## Flora
scripts: story/dd*.json
Something weighs on her mind in every talk and she won't say what. The monk's "bigger is better" settles it (dd09): it must be
a large breed. dd10 names "Mag-chan", not yet born, and only the last line of dd11 tells what that is: a bear she will wish for.
So nothing before dd11:05 may give away that it is an animal beyond what the Japanese says (dd09: 大型種, large breed).

## System
scripts: program.json xmb.json
Save and wireless messages, option help, and the how-to-play lesson (addresses are not in play order).

## Opening
scripts: captions.json
Mana's voice over the opening pictures; the list is in play order.
