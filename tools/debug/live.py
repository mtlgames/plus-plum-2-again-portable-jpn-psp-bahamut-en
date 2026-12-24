"""Turn-by-turn play in one emulator that stays open: play.py for this game, whose savestates stop loading after the first
story scene (PPSSPP "font counts in savestate don't match"; the original disc does it too).

    python -X utf8 tools/debug/live.py serve SESSION [--rom ISO]     start it (keep it running in the background)
    python -X utf8 tools/debug/live.py SESSION circle right*40 win [--gap 20] [--wait 60] [--every N]
    python -X utf8 tools/debug/live.py SESSION quit

The game stands still between calls. A press is BUTTONS[*FRAMES] as in play.py, `-*60` waits. `win` / `lose` end the fight on
screen with the game's own result screen, as the win_* scenes of scenes.tsv do. Every call prints the shot SESSION/NNNN.png
(x2); --every N also shoots every N frames onto sheets of 12. No undo. The memstick is SESSION/memstick, empty at first."""
import argparse
import base64
import struct
import sys
from multiprocessing.connection import Client, Listener
from pathlib import Path

import warp
from warp import CODE, DATA, G, TASK, psp

import play  # the skill's; warp put its folder on the path
import sheet

BATTLE, RESULT = 0xCC98, 0x3A4B0  # handlers (docs/re/scenes.md)
KEY = b"live"


class Session:
    def __init__(self, folder, rom):
        self.dir, self.f = folder, 0
        warp.seed_fonts(folder / "memstick")
        self.run = psp.Run(psp.find_emu(None), str(rom), str(folder / "_run"), memstick=str((folder / "memstick").resolve()))
        self.run.ws.s.settimeout(120)
        self.n = max((int(p.stem) for p in folder.glob("[0-9][0-9][0-9][0-9].png")), default=-1)

    def end_fight(self, loser):
        ws = self.run.ws
        handler, step = struct.unpack("<I", ws.mem(DATA + TASK + 12, 4))[0] - CODE, ws.mem(DATA + G + 0xF1F, 1)[0]
        if (handler, step) != (BATTLE, 3):
            raise ValueError(f"no fight is running (handler {handler:x}, step {step})")
        for at, data in (DATA + G + 0xF1E, loser), (DATA + TASK + 12, struct.pack("<I", CODE + RESULT)):
            ws.call("memory.write", address=at, base64=base64.b64encode(data).decode())

    def play(self, presses, gap, wait, every):
        shots, self.n = [], self.n + 1
        with open(self.dir / "log.tsv", "a", encoding="utf-8") as f:  # first: the presses that killed a game matter most
            f.write(f"{self.n:04d}\t{' '.join(presses) or 'wait'}\tgap {gap} wait {wait}\n")
        for i, press in enumerate(presses or ["-*1"]):
            if press in ("win", "lose"):
                self.end_fight(b"\3" if press == "win" else b"\2")
                press = "-*1"
            idle = gap if i + 1 < len(presses) else wait
            for frames, keys in psp.parse_route(play.route([press], 0, idle)):
                self.run.press(keys)
                end = self.f + frames
                while self.f < end:
                    self.f = min(end, self.f - self.f % (every or 300) + (every or 300))
                    self.run.run_to(self.f)  # at most 300 frames a call: a long wait on a busy machine hits its timeout
                    if every and self.f % every == 0:
                        shots.append(sheet.read_png(self.run.shot("shot.png")))
        self.run.press(set())
        out = []
        for i in range(0, len(shots), 12):
            out.append(self.dir / f"{self.n:04d}.sheet{i // 12 + 1}.png")
            sheet.sheet(shots[i:i + 12], 3, str(out[-1]))
        out.append(self.dir / f"{self.n:04d}.png")
        sheet.sheet([sheet.zoom(sheet.read_png(self.run.shot("shot.png")), 2)], 1, str(out[-1]))
        return "\n".join(p.as_posix() for p in out)


def serve(folder, rom):
    folder.mkdir(parents=True, exist_ok=True)
    session = Session(folder, rom)
    with Listener(("127.0.0.1", 0), authkey=KEY) as listener:
        (folder / "port.txt").write_text(str(listener.address[1]))
        print(session.play([], 0, 300, 0), flush=True)
        try:
            while True:
                with listener.accept() as conn:
                    args = conn.recv()
                    if args[0] == ["quit"]:
                        conn.send("closed")
                        return
                    try:
                        conn.send(session.play(*args))
                    except (ValueError, SystemExit) as e:  # a mistyped press (psp.py exits) or no fight; else the game is dead
                        conn.send(f"error: {e}")
        finally:
            session.run.close()
            (folder / "port.txt").unlink()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="+")
    ap.add_argument("--rom", type=Path, default=warp.ROM)
    ap.add_argument("--gap", type=int, default=20)
    ap.add_argument("--wait", type=int, default=60)
    ap.add_argument("--every", type=int, default=0)
    # argparse takes "-*300" (wait) for an option unless it starts with a space
    a = ap.parse_args([" " + w if w.startswith("-*") else w for w in sys.argv[1:]])
    a.words = [w.strip() for w in a.words]
    if a.words[0] == "serve":
        return serve(Path(a.words[1]), a.rom)
    port = Path(a.words[0]) / "port.txt"
    if not port.exists():
        sys.exit(f"no game is running for {a.words[0]}")
    with Client(("127.0.0.1", int(port.read_text())), authkey=KEY) as conn:
        conn.send((a.words[1:], a.gap, a.wait, a.every))
        answer = conn.recv()
    sys.exit(answer) if answer.startswith("error") else print(answer)


if __name__ == "__main__":
    main()
