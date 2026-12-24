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
import engine
import pgf
import sfo

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BOOT = "/PSP_GAME/SYSDIR/BOOT.BIN"
XMB = "/PSP_GAME/PARAM.SFO"
CAPTIONS = "captions"  # not a file of the disc: captions.py adds them to BOOT

# Character ids of Init(). 12 (the bonus character Oniku-chan) never speaks in a story.
CAST = ["テオ", "カナン", "マナ", "フローラ", "アート", "アリア", "エルモ", "ピクル", "キャノン坊主", "町長", "トンコッツ",
        "フェブラリー", "おにくちゃん", "司会者"]
INIT = re.compile(rb"^Init\(\d+,(\d+),(\d+)\);", re.M)
# The game splits at commas and ignores quotes: two lines of aa04 lack one. The 13 messages with no text don't match.
MESSAGE = re.compile(rb'^DrawMessage\((\d),(\d),\d,\d,"?([^",\n]+)"?,"?(voice_\w+)"?\);', re.M)

RODATA = range(0x7F5A0, 0x89200)
BOXES = [(0x86800, "howto"), (0x86500, "options"), (0x81500, "warning"), (0, "save")]
LOBBY = (0x851A4, 0x85250, 0x85298)  # the other wireless messages come in a warning box
MAX_BYTES = {"8192c": 140}  # sprintf target at sp+0x100, saved registers from sp+0x190 on; %d can grow by 3
JAPANESE = re.compile("[ぁ-んァ-ヶーａ-ｚＡ-Ｚ]")
PRINTABLE = re.compile(r"[ -~　-〕ぁ-んァ-ヶー一-龠！-～…・¶−“”]+")


def is_story(path):
    return re.search(r"/data/pp2/(aa|bb|cc|dd)\d\d\.LSD$", path) is not None


def file_of(path):
    if is_story(path):
        return SCRIPT / "story" / f"{Path(path).stem}.json"
    return {BOOT: SCRIPT / "program.json", XMB: SCRIPT / "xmb.json", CAPTIONS: SCRIPT / "captions.json"}.get(path)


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
                box = "lobby" if addr in LOBBY else next(name for first, name in BOXES if addr >= first)
                yield {"id": f"{addr:x}", "box": box, "jp": jp, "en": ""}, at, len(raw), len(raw) // 4 * 4 + 4, encoding
            break


def move(plain, prog, address, new, spare):
    """`plain` with the program string of `address` stored in spare room as `new`, and all its users pointed there."""
    size = len(new) // 4 * 4 + 4
    run = min((r for r in spare if r[1] - r[0] >= size), key=lambda r: r[1] - r[0], default=None)  # the tightest fit
    if run is None:
        raise ValueError(f"{address:x}: no spare room left for {new.decode('cp932')}")
    to, run[0] = run[0], run[0] + size
    out = bytearray(plain)
    out[prog.file(0, to):prog.file(0, to) + size] = new.ljust(size, b"\0")
    for typ, seg, at in prog.refs[0, address]:
        # spare room and strings share the upper half 0x0008, so only the lower one changes and the lui can stay shared
        if (typ, seg, prog.word(0, at) >> 26) != (elf.R_LO16, 0, 9) or prog.word(0, prog.hi[at]) & 0xFFFF != to + 0x8000 >> 16:
            raise ValueError(f"{address:x}: unexpected user at {at:x}")
        out[prog.file(0, at):prog.file(0, at) + 2] = (to & 0xFFFF).to_bytes(2, "little")
    return bytes(out)


def centre(text):
    """A warning's lines, each padded to the middle of the box: the text itself carries no spaces for that."""
    width = lambda s: pgf.width(s, pgf.WARNING)
    pad = lambda line: " " * round((256 - width(line.replace("%d", "9999"))) / 2 / width(" "))
    return "\\n".join(pad(line.strip()) + line.strip() for line in text.split("\\n"))


def insert(path, plain, entries):
    """`plain` with the English of `entries`; an entry without any stays Japanese."""
    english = {e["id"]: e["en"] for e in entries if e["en"]}
    prog = elf.Elf(plain) if path == BOOT else None
    spare = [list(run) for run in engine.SPARE]
    todo = list(reversed(texts(path, plain)))  # backwards: offsets before a change stay true
    if path == BOOT:  # nothing shifts there: longest first, while the spare room still has long runs
        todo.sort(key=lambda t: -len(english.get(t[0]["id"], "")))
    for entry, at, size, room, encoding in todo:
        en = english.pop(entry["id"], None)
        if en is None:
            continue
        if path == XMB:
            return sfo.set_str(plain, "TITLE", en)
        if re.search("[\r\n\0]", en):
            raise ValueError(f"{entry['id']}: a line break is backslash and n, not a real one: {en}")
        if room is None:
            new = en.translate(str.maketrans(engine.STAND_IN)).encode(encoding)
            if len(new) > 255:
                raise ValueError(f"{entry['id']}: {len(new)} bytes, the reader holds 255: {en}")
            plain = plain[:at] + new + plain[at + size:]
            if en.count("\\n") == 3 and entry["bubble"] < 2:  # bubbles 2 and 3 are 0 and 1 with room for a fourth line
                digit = plain.rindex(b"DrawMessage(", 0, at) + len("DrawMessage(0,")
                plain = plain[:digit] + b"%d" % (entry["bubble"] + 2) + plain[digit + 1:]
            continue
        new = (centre(en) if entry["box"] == "warning" and en != entry["jp"] else en).encode(encoding)
        if len(new) > MAX_BYTES.get(entry["id"], len(new)):
            raise ValueError(f"{entry['id']}: {len(new)} bytes, its buffer holds {MAX_BYTES[entry['id']]}: {en}")
        if len(new) >= room:
            if encoding == "utf-8":  # save data titles: the system copies them into fields of its own
                raise ValueError(f"{entry['id']}: {len(new)} bytes, the slot holds {room - 1}: {en}")
            address = int(entry["id"], 16)
            plain = move(plain, prog, address, new, spare)
            spare.append([address, address + room])
        else:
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
