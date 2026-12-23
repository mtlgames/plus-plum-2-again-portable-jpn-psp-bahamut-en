"""Break English into the lines of its box: run it on a file of id<TAB>English rows before `batches.py fix`.

    python -X utf8 tools/wrap.py FILE.tsv        -> FILE.wrapped.tsv

A backslash-n already in a text stays a break. The rest goes on as few lines as fit, about equally long."""
import sys
from functools import lru_cache
from pathlib import Path

import batches
import lint
import pgf


def split(words, limits, style):
    """The lines of `words` for these pixel limits with the least uneven right edge, or None if they don't fit."""
    @lru_cache(None)
    def best(start, line):
        if line == len(limits):
            return (0, ()) if start == len(words) else None
        found = None
        for end in range(start + 1, len(words) + 1):
            text = " ".join(words[start:end])
            room = limits[line] - pgf.width(text.replace("%d", "9999"), style)
            if room < 0:
                break
            rest = best(end, line + 1)
            if rest and (found is None or room ** 2 + rest[0] < found[0]):
                found = room ** 2 + rest[0], (text, *rest[1])
        return found
    result = best(0, 0)
    return result and result[1]


def wrap(entry, text):
    box = entry["box"]
    if box not in lint.STYLE:
        return text
    parts, limit, style = text.split("\\n"), lint.widths()[box], lint.STYLE[box]
    most = max(lint.LINES[box], len(parts), entry["jp"].count("\\n") + 1 if box == "warning" else 0)
    for total in range(len(parts), most + 1):
        limits = [lint.CURSOR if box == "story" and n == max(3, total) else limit for n in range(1, total + 1)]
        lines = []
        for n, part in enumerate(parts, 1):  # each part takes the fewest lines it fits in, the last one what is left
            free = total - len(lines)
            fits = (split(part.split(" "), limits[len(lines):len(lines) + k], style)
                    for k in ([free] if n == len(parts) else range(1, free + 1)))
            lines += next(filter(None, fits), ("",) * (total + 1))
        if len(lines) == total:
            return "\\n".join(lines)
    return text  # too long: batches.py says so


def main(path):
    entries = batches.index()
    rows = [(r[0], "\t".join(r[1:])) for r in batches.read_tsv(path)]
    out = path.with_suffix(".wrapped.tsv")
    out.write_text("".join(f"{i}\t{wrap(entries[i], en)}\n" for i, en in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} texts to {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
