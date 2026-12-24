"""Reach any scene from a cold boot, no save and no playthrough (how it works: docs/re/scenes.md).

    python -X utf8 tools/debug/warp.py regen [NAME-GLOB..] [--rom ISO] [--out DIR] [--jobs 4]   every row of scenes.tsv
    python -X utf8 tools/debug/warp.py list [NAME-GLOB..]
    python -X utf8 tools/debug/warp.py view ID.. [--rom ISO] [--out DIR]    any string in the game's own box: a script
                                    (aa03), one message of it (aa03:5, from 1), a system string's original address (816bc)

regen boots the ROM cold once, starts each scene from that title, checks its proof and writes OUT/<scene>.ppst (state),
.png (last frame) and .log (files it loaded); a miss writes no state, and any miss exits 1. More shots of one scene land
in OUT/_run/<scene>/.

scenes.tsv columns: scene, start (handler address the title exits to, - to stay on the title, boot to run the route from
power-on, boot:POKE,.. the same with a save the game itself wrote after those pokes), pokes (G+OFF=HEX, one or more bytes at the game
struct, ADDR=HEX in the data segment, C+ADDR=HEX in the code), route (emu.py syntax plus `!NAME` = shot, `@ADDR` = set the handler,
`?fn=ADDR` = wait for that handler, `=POKE`), proof (all must hold at the end: fn=ADDR,.. root handler; loads=NAME,..
files loaded in this scene; G+OFF=HEX), note.
"""
import argparse
import base64
import fnmatch
import re
import shutil
import struct
import sys
import threading
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import psp

SCENES = Path(__file__).with_name("scenes.tsv")
ROM = ROOT / "build/plusplum2_en.iso"
FONTS, NAND = ROOT / "work/flash0", "PSP/NAND/flash0"  # a memory stick with the system fonts, and where they are on it
FONTS_LOCK = threading.Lock()
COLS = ["scene", "start", "pokes", "route", "proof", "note"]

CODE = 0x08804000  # load base; ELF code addresses count from here
DATA = CODE + 0x89280  # data-segment addresses (tools/elf.py `d:`)
G = 0x1137A4  # game struct (docs/re/scenes.md)
TASK = 0x96DC4  # root task: +0 next, +8 paused, +0xC handler
TITLE = 0x111F0  # handler: "press START" title
TITLE_IDLE = 0x1156AF  # 1 = the title has idled long enough: fade out, free its sprites, go to the attract demo
TITLE_EXIT = 0x1135C  # lui a1 / addiu a1 at +8: the demo handler that exit goes to
LOAD_LSD = 0x1BE4  # LoadFileLSD(name, &data, &size)
STORY = 0x48510  # handler: story scene
STORY_OP = 0x11FF60  # opcode the script is on
STORY_POS = 0x1201BC  # how far the script is read, in bytes
CHECK_KEY = 3  # opcode: the message is up and waits for a button
BOOTING = (0x17148, 0x17194, 0x17730)  # handlers: load, save prompts, logos
# No save: cross = don't create one, circle = confirm.
NO_SAVE = "300 -;6 cross;120 -;6 circle"


class Miss(Exception):
    pass


def scenes(globs=()):
    rows = []
    for line in SCENES.read_text("utf8").splitlines():
        if line and line[0] != "#":
            cells = line.split("\t")
            if len(cells) != len(COLS):
                sys.exit(f"{SCENES.name}: {len(cells)} columns, want {len(COLS)}: {line[:60]}")
            rows.append(dict(zip(COLS, cells)))
    names = [r["scene"] for r in rows]
    assert len(set(names)) == len(names), "duplicate scene name"
    return [r for r in rows if not globs or any(fnmatch.fnmatch(r["scene"], g) for g in globs)]


def addr(s):
    if s.startswith("C+"):
        return int(s[2:], 16) - (DATA - CODE)
    return G + int(s[2:], 16) if s.startswith("G+") else int(s, 16)


def seed_fonts(memstick):
    """Give MEMSTICK the PSP's system fonts. With them the game runs its own libfont.prx, as on a PSP; without them the
    emulator uses a stand-in that forgave a font no PSP could read. The first boot of any disc installs them."""
    with FONTS_LOCK:
        if not (FONTS / NAND / "font").is_dir():
            run = psp.Run(psp.find_emu(None), str(ROM), str(FONTS / "_run"), memstick=str(FONTS))
            try:
                run.run_to(200)
            finally:
                run.close()
    shutil.copytree(FONTS / NAND, memstick / NAND, dirs_exist_ok=True)


class Game(psp.Run):
    """The game from power-on, with its file loads logged; `f` is the current frame."""

    def __init__(self, rom, work, sav=None):
        work = Path(work)
        shutil.rmtree(work / "memstick", ignore_errors=True)
        seed_fonts(work / "memstick")
        if sav:
            psp.seed_saves(str(work / "memstick"), str(sav))
        self.f, self.shots, self.log_from = 0, [], 0
        super().__init__(psp.find_emu(None), str(rom), str(work), extra=("--log",))  # --log: loads() reads it
        self.ws.call("cpu.breakpoint.add", address=CODE + LOAD_LSD, enabled=False, log=True, logFormat="LSD-LOAD {a0:s}")

    def restart(self, state, out):
        """Go on from STATE, with shots in OUT."""
        self.ws.call("game.state.load", path=str(state.resolve()), wait=True)
        self.base = self.ws.call("cpu.status")["us"]
        self.f, self.shots, self.keys, self.out = 0, [], None, str(out)
        self.press(set())
        self.log_from = Path(self.log.name).stat().st_size

    def close(self):
        super().close()
        Path(self.log.name).unlink(missing_ok=True)  # ~10 MB of --log per scene

    def loads(self):
        """Names of the data/pp2 and data/sound files loaded since the start or restart(), in order."""
        with open(self.log.name, "rb") as f:
            f.seek(self.log_from)
            return re.findall(r"LSD-LOAD \S*?([^/\s]+)\.LSD", f.read().decode("utf8", "replace"))

    def write(self, address, data):
        self.ws.call("memory.write", address=address, base64=base64.b64encode(data).decode())

    def poke(self, spec):
        where, val = spec.split("=")
        self.write(DATA + addr(where), bytes.fromhex(val))

    def word(self, address):
        return struct.unpack("<I", self.ws.mem(address, 4))[0]

    def handler(self):
        return self.word(DATA + TASK + 12) - CODE

    def step(self, n):
        self.f += n
        self.run_to(self.f)

    def until(self, test, limit, what):
        end = self.f + limit
        while not test():
            if self.f >= end:
                raise Miss(f"{what} not reached by frame {self.f} (handler {self.handler() & 0xFFFFFFFF:x})")
            self.step(5)

    def shoot(self, name):
        self.shots.append(self.shot(f"{len(self.shots):02d}_{name}.png"))

    def play(self, route):
        for step in filter(None, (s.strip() for s in route.split(";"))):
            if step[0] == "!":
                self.shoot(step[1:])
            elif step[0] == "@":
                self.write(DATA + TASK + 12, struct.pack("<I", CODE + int(step[1:], 16)))
            elif step[0] == "=":
                self.poke(step[1:])
            elif step.startswith("?fn="):
                want = int(step[4:], 16)
                self.until(lambda: self.handler() == want, 1500, step)
            else:
                (n, keys), = psp.parse_route(step)
                self.press(keys)
                self.step(n)
        self.press(set())

    def title(self):
        self.play(NO_SAVE)
        self.until(lambda: self.handler() not in BOOTING, 1500, "opening")
        for _ in range(20):  # START skips the opening; the title ignores it until it has faded in
            if self.handler() == TITLE:
                break
            self.play("6 start;34 -")
        self.until(lambda: self.handler() == TITLE, 300, "title")

    def warp(self, start, pokes):
        """Leave the title the way the attract demo does, but to START: the game frees the title itself."""
        at = CODE + start
        self.write(CODE + TITLE_EXIT, struct.pack("<I", 0x3C050000 | (at + 0x8000) >> 16))  # lui a1
        self.write(CODE + TITLE_EXIT + 8, struct.pack("<I", 0x24A50000 | at & 0xFFFF))  # addiu a1, a1
        for p in pokes.split():
            if p != "-":
                self.poke(p)
        self.write(DATA + TITLE_IDLE, b"\1")
        self.until(lambda: self.handler() != TITLE, 300, "title exit")

    def check(self, proof):
        """The proofs that do not hold."""
        bad, loads = [], self.loads()
        for p in proof.split():
            key, val = p.split("=")
            if key == "fn":
                ok = self.handler() in [int(v, 16) for v in val.split(",")]
            elif key == "loads":
                ok = all(v in loads for v in val.split(","))
            else:
                want = bytes.fromhex(val)
                ok = self.ws.mem(DATA + addr(key), len(want)) == want
            if not ok:
                bad.append(p)
        return bad


def make_save(rom, work, pokes):
    """Folder of a save the game writes at its first boot after POKES (the PSP encrypts saves: no editing on disk)."""
    g = Game(rom, work)
    try:
        g.play("300 -")
        for p in pokes:
            g.poke(p)
        g.play("6 circle;60 -;6 circle;120 -")  # the game's own prompt, then the PSP's save dialog
    finally:
        g.close()
    folder = work / "memstick/PSP/SAVEDATA"
    if not list(folder.glob("*/PARAM.SFO")):
        raise Miss("the game wrote no save")
    return folder


def run_all(items, rom, out, jobs):
    """Run each item (name, start, function(game)); returns {name: error or None}.

    JOBS emulators stay open and load the title state between items: machine-wide emulator slots are scarce, and a
    relaunch per item would queue for one each time. The state comes from this run's own cold boot of ROM and is never
    kept for another run, so it cannot carry an older build's code. Items that start at `boot` get their own emulator."""
    work = out / "_run"
    state = work / "_title.ppst"
    lock, done = threading.Lock(), {}
    boot = lambda item: item[1].split(":")[0] == "boot"
    todo = deque(sorted(items, key=boot))  # boot items last

    def attempt(item, g):
        name, start, fn = item
        where = work / name.replace(":", "_")
        where.mkdir(parents=True, exist_ok=True)
        for old in where.glob("*.png"):
            old.unlink()
        try:
            if g is None:
                pokes = start.partition(":")[2]
                g = Game(rom, where, pokes and make_save(rom, where / "_save", pokes.split(",")))
            else:
                g.restart(state, where)
            return fn(g), False
        except (Miss, ValueError) as e:
            return str(e), False
        except (OSError, EOFError, RuntimeError) as e:  # the emulator died or stopped answering
            return f"{type(e).__name__}: {e}", True
        finally:
            if boot(item) and g:
                g.close()

    def worker(n, g):
        try:
            while True:
                with lock:
                    if not todo:
                        return
                    cold = boot(todo[0])
                if cold and g:
                    g.close()
                    g = None
                elif not cold and not g:  # before taking an item: waiting for a slot must not hold one up
                    g = Game(rom, work / f"_emu{n}")
                with lock:
                    if not todo or boot(todo[0]) != cold:
                        continue
                    item = todo.popleft()
                err, dead = attempt(item, g)
                if dead:
                    if g:
                        g.close()
                        g = None
                    if item[0] not in done:  # once more in a new emulator
                        with lock:
                            done[item[0]] = err
                            (todo.append if cold else todo.appendleft)(item)
                        continue
                done[item[0]] = err
                if err:
                    print(f"FAIL {item[0]}: {err}", flush=True)
        finally:
            if g:
                g.close()

    first = None
    if any(not boot(i) for i in items):
        first = Game(rom, work / "_emu0")
        first.title()
        first.save_state(str(state))
    threads = [threading.Thread(target=worker, args=(n, None if n else first), daemon=True)
               for n in range(min(jobs, len(items)))]
    for t in threads:
        t.start()
    for t in threads:
        while t.is_alive():
            t.join(1)  # with a timeout, so Ctrl+C gets through
    for name, _, _ in items:
        done.setdefault(name, "not run: its worker died")
    return done


def regen(rows, rom, out, jobs):
    def scene(row):
        name = row["scene"]

        def run(g):
            if row["start"].partition(":")[0] not in ("boot", "-"):
                g.warp(int(row["start"], 16), row["pokes"])
            try:
                g.play(row["route"])
                g.shoot("end")
                bad = g.check(row["proof"])
            finally:
                (out / f"{name}.log").write_text("\n".join([f"frame {g.f}", *g.loads()]) + "\n", "utf8")
            if bad:
                return f"failed {' '.join(bad)} (handler {g.handler() & 0xFFFFFFFF:x})"
            if psp.blank(g.shots[-1]):
                return "last frame is blank"
            g.save_state(str(out / f"{name}.ppst"))
            shutil.copyfile(g.shots[-1], out / f"{name}.png")

        return name, row["start"], run

    out.mkdir(parents=True, exist_ok=True)
    for row in rows:
        for old in out.glob(f"{row['scene']}.*"):
            old.unlink()
    done = run_all([scene(r) for r in rows], rom, out, jobs)
    misses = [n for n, err in done.items() if err]
    print(f"{len(rows) - len(misses)}/{len(rows)} scenes reached; states and proof shots in {out}")
    return bool(misses)


# Where each group of ELF strings is drawn: (first, last address, host scene, frames after the host's route, addiu sites
# whose lui/addiu pair loads the host's own string). The viewer repoints those pairs, so the host shows the wanted string.
BOXES = [
    (0x81500, 0x81B00, "boot_save_none", 0, (0xDE9C, 0xDF20)),  # warning box: save, load
    (0x84D00, 0x85000, "boot_save_none", 0, (0xDE9C, 0xDF20)),  # warning box: quit, wireless
    (0x85640, 0x85680, "boot_save_none", 0, (0xDE9C, 0xDF20)),  # warning box: loading
    (0x852E0, 0x85340, "boot_save_none", 0, (0xDE9C, 0xDF20)),  # warning box: connection lost, WLAN off
    (0x851D8, 0x85240, "boot_save_none", 0, (0xDE9C, 0xDF20)),  # warning box: no answer, stopped, waiting
    (0x8526C, 0x85298, "boot_save_none", 0, (0xDE9C, 0xDF20)),  # warning box: challenged
    (0x85180, 0x852E0, "wireless_search", 0, (0x3E814, 0x3F810)),  # lobby line
    (0x86580, 0x866B0, "options", 0, (0x4E144, 0x4E434)),  # help line, scrolls
    (0x868A0, 0x87600, "howto_intro", 600, (0x4FA20,)),  # how-to-play bubble, types ~6 frames a character
]
BOX_TYPE = 0xDF04  # addiu v0, 6 of the "create save data?" box: 6 = yes/no on the wide paper, 3 = the same on the narrow one
INTRO_NEXT = 0x4FAF0  # branch the how-to-play intro takes to step 1 once its bubble has been up a while


def view_string(sid, out):
    """Item that shows the system string the original has at SID; follows a build that moved it (its code must stay)."""
    import elf
    import lint
    address, orig = int(sid, 16), elf.load()
    box = next((b for b in BOXES if b[0] <= address < b[1]), None)
    sites = [o for typ, seg, o in orig.refs[0, address] if typ == elf.R_LO16 and seg == 0]
    if not box or not sites:
        sys.exit(f"{sid} is not a system string drawn in a text box")
    row, = scenes([box[2]])

    def run(g):
        lo = g.word(CODE + sites[0]) & 0xFFFF
        text = ((g.word(CODE + orig.hi[sites[0]]) & 0xFFFF) << 16) + (lo ^ 0x8000) - 0x8000
        for at in box[4]:
            lui = CODE + orig.hi[at]
            g.write(lui, struct.pack("<I", g.word(lui) & 0xFFFF0000 | (text + 0x8000) >> 16 & 0xFFFF))
            g.write(CODE + at, struct.pack("<I", g.word(CODE + at) & 0xFFFF0000 | text & 0xFFFF))
        if sid in lint.NARROW:
            g.write(CODE + BOX_TYPE, b"\3")
        if box[2] == "howto_intro":
            g.write(CODE + INTRO_NEXT, bytes(4))
        if row["start"] != "boot":
            g.warp(int(row["start"], 16), row["pokes"])
        g.play(row["route"])
        g.step(box[3] or 1)
        g.shoot(sid)
        if box[2] == "options":  # the line scrolls: more shots show the rest
            for _ in range(3):
                g.step(100)
                g.shoot(sid)
        for n, s in enumerate(g.shots):
            shutil.copyfile(s, out / f"{sid}{f'_{n + 1}' if n else ''}.png")

    return sid, row["start"], run


def view_story(sid, out):
    """Item that pages through a script in its own scene, one shot per message, or stops at one message."""
    name, _, only = sid.partition(":")
    row, = scenes([f"story_{name}"])

    def run(g):
        g.warp(int(row["start"], 16), row["pokes"])
        g.play(f"?fn={STORY:x}")
        op = lambda: g.word(DATA + STORY_OP)
        over = lambda: g.handler() != STORY
        n = 0
        while True:
            g.until(lambda: op() == CHECK_KEY or over(), 900, f"message {n + 1}")
            if over():
                return f"the script has {n} messages" if only else None
            n += 1
            here = g.word(DATA + STORY_POS)  # not op(): it can be back on CHECK_KEY before the next look
            moved = lambda: g.word(DATA + STORY_POS) != here or over()
            g.step(8)
            shot = g.shot(f"{n:02d}.png")
            g.play("4 circle;12 -")  # shows the rest of a message still being typed
            gone = moved()  # a one-word message ("Yeah!") was whole already, so the press ended it: keep the first shot
            if not only or int(only) == n:
                shutil.copyfile(shot if gone else g.shot(f"{n:02d}.png"), out / f"{name}_{n:02d}.png")
                if only:
                    return None
            if gone:
                continue
            for _ in range(5):  # the game (the original too) misses a press now and then
                g.play("4 circle;20 -")
                if moved():
                    break
            g.until(moved, 300, f"end of message {n}")

    return sid, row["start"], run


def view(ids, rom, out, jobs):
    out.mkdir(parents=True, exist_ok=True)
    items = [(view_story if re.match(r"[a-d]{2}\d\d(:|$)", s) else view_string)(s, out) for s in ids]
    done = run_all(items, rom, out, jobs)
    print(f"{sum(not e for e in done.values())}/{len(done)} shown; shots in {out}")
    return any(done.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["regen", "list", "view"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--rom", type=Path, default=ROM)
    ap.add_argument("--out", type=Path, help="default: work/states (view: work/qa/view)")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_intermixed_args()
    if a.cmd == "view":
        sys.exit(view(a.names, a.rom, a.out or ROOT / "work/qa/view", a.jobs))
    rows = scenes(a.names)
    if not rows:
        sys.exit("no scene matches")
    if a.cmd == "list":
        for r in rows:
            print(f"{r['scene']:24} {r['note']}")
    else:
        sys.exit(regen(rows, a.rom, a.out or ROOT / "work/states", a.jobs))


if __name__ == "__main__":
    main()
