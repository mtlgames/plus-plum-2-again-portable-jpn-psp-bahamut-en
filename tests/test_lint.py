"""The width gate finds what doesn't fit, and script/ has nothing like that."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lint  # noqa: E402
import pgf  # noqa: E402

LIMITS = lint.widths()


def found(box, en, jp=""):
    return len(lint.problems([{"id": "x", "box": box, "jp": jp, "en": en}], LIMITS))


def test_script_fits():
    texts = lint.entries()
    assert len(texts) == 493  # 400 story, 80 program, 13 captions
    assert lint.problems(texts, LIMITS) == []


def test_width():
    line = "The quick brown fox jumps over"
    while pgf.width(line + "n") <= 254:
        line += "n"
    assert pgf.width(line) > lint.CURSOR
    assert found("story", line) == found("story", "\\n".join([line, line, "end"])) == 0
    assert found("story", line + "n") == 1
    assert found("story", "\\n".join([line] * 3)) == 1  # the cursor covers the end of the third line ..
    assert found("story", "\\n".join([line] * 3 + ["end"])) == 0  # .. and of the fourth if there is one


def test_narrow_paper():
    quit_game = {"id": "84dfc", "box": "warning", "jp": "", "en": "You will return to the title screen."}
    assert len(lint.problems([quit_game], LIMITS)) == 1  # it ran from edge to edge in the pause menu
    assert lint.problems([{**quit_game, "id": "816bc"}], LIMITS) == []
    assert lint.NARROW <= {e["id"] for e in lint.entries() if e["box"] == "warning"}


def test_lines_and_letters():
    assert found("warning", "a\\nb\\nc") == 1
    assert found("warning", "a\\nb\\nc", jp="あ\\nい\\nう") == 0
    assert found("story", 'Say, "hi" \\n(ok)...') == 0
    for bad in ("it’s", "back\\slash", "real\nbreak", "ああ"):
        assert found("story", bad) == 1, bad
