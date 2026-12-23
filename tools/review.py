"""Independent review of whole chapters (accuracy and story pass in one read) by the review agent of docs/decisions.md.

    python -X utf8 tools/review.py 01_teo 02_kanan ..     work/qa/story/chapters/NAME.txt -> work/review/NAME.md

Run `batches.py chapters` first. Everything the reviewer needs goes into the prompt; it can't write files.
Then `qa_gate.py verdict work/review/NAME.md work/qa/story/verdicts/NAME.tsv --polish docs/polish.md`."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-opus-5-6:high"  # D8
DOCS = ("docs/story-reviewer-brief.md", "docs/reviewer-brief.md", "docs/synopsis.md", "docs/style-reference.md", "glossary.md")


def review(name):
    parts = [f"=== {d}\n{(ROOT / d).read_text(encoding='utf-8')}" for d in DOCS]
    chapter = (ROOT / f"work/qa/story/chapters/{name}.txt").read_text(encoding="utf-8")
    prompt = ("Review one chapter of a translation. Everything is in this message: don't open files. Follow the story "
              "reviewer brief for the report; judge single lines by the other brief as well (accuracy, voice, jokes), since "
              "no one reviewed them before. A backslash-n is a line break of the box: at most 4 lines of about 36 letters, "
              "so a suggested text must stay under 140 letters. Report real problems only; end with the Assessment.\n\n"
              + "\n\n".join(parts) + f"\n\n=== the chapter: {name}\n{chapter}")
    out = ROOT / f"work/review/{name}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    run = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/run_skill.py", "review_agent.py", AGENT, "--out", out],
                         input=prompt, text=True, encoding="utf-8", cwd=ROOT)
    print(f"{name}: exit {run.returncode}, {out.relative_to(ROOT).as_posix()}", flush=True)
    return run.returncode


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        sys.exit(max(pool.map(review, sys.argv[1:])))
