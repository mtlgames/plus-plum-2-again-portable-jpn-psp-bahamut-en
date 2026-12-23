"""The game's text: from the disc's files to script/*.json, and back into them.

    python -X utf8 tools/script.py dump     write the script/ files that are missing (never overwrites one)

One JSON list per file of the disc: script/story/aa00.json ..., script/program.json (BOOT.BIN), script/xmb.json (PARAM.SFO).
`id` is what `tools/debug/warp.py view` takes: aa00:03 = third message of a story script, 81728 = address in the program.
A line break in jp and en is the game's own two characters backslash and n."""
import json
import re
import sys
from pathlib import Path

import elf
import sfo

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BOOT = "/PSP_GAME/SYSDIR/BOOT.BIN"
XMB = "/PSP_GAME/PARAM.SFO"

# Character ids of Init(). 12 (the bonus character Oniku-chan) never speaks in a story.
CAST = ["テオ", "カナン", "マナ", "フローラ", "アート", "アリア", "エルモ", "ピクル", "キャノン坊主", "町長", "トンコッツ",
        "フェブラリー", "おにくちゃん", "司会者"]
INIT = re.compile(rb"^Init\(\d+,(\d+),(\d+)\);", re.M)
# The game splits at commas and ignores quotes: two lines of aa04 lack one. The 13 messages with no text don't match.
MESSAGE = re.compile(rb'^DrawMessage\((\d),(\d),\d,\d,"?([^",\n]+)"?,"?(voice_\w+)"?\);', re.M)

RODATA = range(0x7F5A0, 0x89200)
BOXES = [(0x86800, "howto"), (0x86500, "options"), (0x852E0, "warning"), (0x85180, "lobby"), (0x81500, "warning"), (0, "save")]
JAPANESE = re.compile("[ぁ-んァ-ヶーａ-ｚＡ-Ｚ]")
PRINTABLE = re.compile(r"[ -~　-〕ぁ-んァ-ヶー一-龠！-～…・¶−“”]+")


def is_story(path):
    return re.search(r"/data/pp2/(aa|bb|cc|dd)\d\d\.LSD$", path) is not None


def file_of(path):
    if is_story(path):
        return SCRIPT / "story" / f"{Path(path).stem}.json"
    return {BOOT: SCRIPT / "program.json", XMB: SCRIPT / "xmb.json"}.get(path)


def texts(path, plain):
    """[(entry, offset, size, room, encoding)] of an unpacked file; room: bytes up to the next thing, None if it can grow."""
    if is_story(path):
        cast = [CAST[int(i)] for i in INIT.search(plain).groups()]
        return [({"id": f"{Path(path).stem}:{n:02}", "speaker": cast[int(m[1])], "box": "story", "bubble": int(m[2]),
                  "voice": m[4].decode(), "jp": m[3].decode("cp932"), "en": ""}, m.start(3), len(m[3]), None, "cp932")
                for n, m in enumerate(MESSAGE.finditer(plain), 1)]
    if path == XMB:
        _, size, room, at, jp = sfo.read(plain)["TITLE"]
        return [({"id": "title", "box": "xmb", "jp": jp, "en": ""}, at, size - 1, room, "utf-8")]
    return list(program(plain))


def program(plain):
    prog = elf.Elf(plain)
    for addr in sorted(a for seg, a in prog.refs if seg == 0 and a in RODATA):
        at = prog.file(0, addr)
        raw = plain[at:plain.index(b"\0", at)]
        for encoding in ("utf-8", "cp932"):  # UTF-8 first: the save titles also decode as (wrong) Shift-JIS
            try:
                jp = raw.decode(encoding)
            except UnicodeDecodeError:
                continue
            if len(JAPANESE.findall(jp)) >= 3 and PRINTABLE.fullmatch(jp):
                box = next(name for first, name in BOXES if addr >= first)
                yield {"id": f"{addr:x}", "box": box, "jp": jp, "en": ""}, at, len(raw), len(raw) // 4 * 4 + 4, encoding
            break


def insert(path, plain, entries):
    """`plain` with the English of `entries`; an entry without any stays Japanese."""
    english = {e["id"]: e["en"] for e in entries if e["en"]}
    for entry, at, size, room, encoding in reversed(texts(path, plain)):  # backwards: offsets before a change stay true
        en = english.pop(entry["id"], None)
        if en is None:
            continue
        if path == XMB:
            return sfo.set_str(plain, "TITLE", en)
        new = en.encode(encoding)
        if room is None:
            if len(new) > 255 or re.search('[,"\r\n]', en):
                raise ValueError(f"{entry['id']}: over 255 bytes, or has a comma, double quote or real line break: {en}")
            plain = plain[:at] + new + plain[at + size:]
        else:
            if len(new) >= room:  # shortcut: English must fit the Japanese slot; phase 5 moves longer strings
                raise ValueError(f"{entry['id']}: {len(new)} bytes, the slot holds {room - 1}: {en}")
            new = new.ljust(size, b"\0") + b"\0"
            plain = plain[:at] + new + plain[at + len(new):]
    if english:
        raise ValueError(f"{path} has no text {sorted(english)}")
    return plain


def load(path):
    return json.loads(file_of(path).read_text(encoding="utf-8"))


def dump():
    import build
    disc = build.read_disc()
    for path in filter(file_of, disc):
        out = file_of(path)
        if out.exists():
            print("kept", out.relative_to(ROOT).as_posix())
            continue
        entries = [t[0] for t in texts(path, build.unpack(path, disc[path]))]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(len(entries), out.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    if sys.argv[1:] != ["dump"]:
        sys.exit(__doc__)
    dump()
