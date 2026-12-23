"""The one-command check (the pre-commit hook runs it): every file of tests/, the text lint and the width gate.

Four at a time, the slow ones first. Only a part that fails prints its output."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOW = ["test_build", "test_gfx", "test_identity"]


def run(args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    print(f"{'FAIL' if done.returncode else 'ok  '} {args[-1]}", flush=True)
    if done.returncode:
        print(done.stdout[-6000:], done.stderr[-2000:], flush=True)
    return done.returncode


def main():
    tests = sorted((ROOT / "tests").glob("test_*.py"), key=lambda p: (p.stem not in SLOW, p.stem))
    parts = [["-m", "pytest", "-q", "-p", "no:cacheprovider", f"tests/{p.name}"] for p in tests]
    parts += [["tools/batches.py", "lint"], ["tools/lint.py"], ["tools/romdiff.py", "--selftest"]]
    with ThreadPoolExecutor(4) as pool:
        failed = sum(map(bool, pool.map(run, parts)))
    print(f"{len(parts)} parts, {failed} failed")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
