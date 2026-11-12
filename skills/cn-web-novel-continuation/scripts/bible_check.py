#!/usr/bin/env python3
"""bible_check.py - test the bible's quotations and citations against the source.

    python bible_check.py --project DIR [--files bible/characters.md plan/outline.md ...] [--slack 2] [--max 60]

For every line of the bible and plan files (bible/*.md and plan/*.md; digests and arc beats
excluded) it checks:

- citations: every [c123] / [c120-c131] points at a chapter that exists in source/index.json;
- quotations: every phrase of 6+ characters inside “…” or 「…」 on a line that carries a citation
  occurs verbatim in a cited chapter, or within --slack chapters of one. Phrases that occur nowhere
  in the cited neighbourhood are reported, with the chapter where they do occur if there is one;
- the afterword: every quotation, cited or not, that comes from source/afterword.txt is reported.
  The afterword is the author talking to readers. It is not canon and not an example of the voice.

A reported quotation is a paraphrase in quotation marks, a citation that is off, or both. Fix it by
quoting the source exactly, removing the quotation marks, or correcting the citation.

Standard library only.
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402

CITE_RE = re.compile(r"\[c(\d+)(?:\s*[-–~]\s*c?(\d+))?\]")
QUOTE_RE = re.compile(r"“([^”]{6,120})”|「([^」]{6,120})」")
_NONWORD = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]+")


def norm(s):
    """Compare text only: punctuation and spacing differ between copies of the same novel."""
    return _NONWORD.sub("", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--files", nargs="*", help="files to check, relative to the project (default: bible/*.md and plan/*.md)")
    ap.add_argument("--slack", type=int, default=2, help="chapters either side of a citation to search")
    ap.add_argument("--max", type=int, default=60, help="problems to print per kind")
    args = ap.parse_args()

    index = wnlib.load_index(args.project)
    max_seq = index[-1]["seq"]
    cache = {}

    def text(seq):
        if seq not in cache:
            if 1 <= seq <= max_seq and os.path.exists(wnlib.chapter_path(args.project, seq)):
                _, paras = wnlib.read_chapter(args.project, seq)
                cache[seq] = norm("".join(paras))
            else:
                cache[seq] = ""
        return cache[seq]

    if args.files:
        names = [n if os.sep in n or "/" in n else os.path.join("bible", n) for n in args.files]
    else:
        names = sorted(os.path.relpath(p, args.project) for sub in ("bible", "plan")
                       for p in glob.glob(os.path.join(args.project, sub, "*.md")))
    aw_path = os.path.join(wnlib.source_dir(args.project), "afterword.txt")
    afterword = ""
    if os.path.exists(aw_path):
        with open(aw_path, encoding="utf-8") as fh:
            afterword = norm(fh.read())
    bad_cites, bad_quotes, from_afterword, n_cites, n_quotes = [], [], [], 0, 0
    full = None
    for name in names:
        path = os.path.join(args.project, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                cites = []
                for m in CITE_RE.finditer(line):
                    a = int(m.group(1))
                    b = int(m.group(2)) if m.group(2) else a
                    n_cites += 1
                    if not (1 <= a <= max_seq and 1 <= b <= max_seq and a <= b):
                        bad_cites.append("%s:%d  %s  (the source has c1-c%d)" % (name, lineno, m.group(0), max_seq))
                    else:
                        cites.append((a, b))
                for m in QUOTE_RE.finditer(line):
                    q = norm(m.group(1) or m.group(2))
                    if len(q) < 5 or not wnlib.CJK_RE.search(q):
                        continue
                    near = set()
                    for a, b in cites:
                        for s in range(max(1, a - args.slack), min(max_seq, b + args.slack) + 1):
                            if b - a <= 60 or s in (a, b):
                                near.add(s)
                    if cites:
                        n_quotes += 1
                    if any(q in text(s) for s in near):
                        continue
                    if afterword and q in afterword:
                        from_afterword.append("%s:%d  “%s”" % (name, lineno, q[:40]))
                        continue
                    if not cites:
                        continue
                    if full is None:
                        full = [(e["seq"], text(e["seq"])) for e in index]
                    elsewhere = [s for s, t in full if q in t][:3]
                    where = ("found at %s" % ", ".join("c%d" % s for s in elsewhere)) if elsewhere else "not verbatim anywhere"
                    bad_quotes.append("%s:%d  “%s”  cited %s  -> %s" % (
                        name, lineno, q[:40], " ".join("c%d" % a if a == b else "c%d-c%d" % (a, b) for a, b in cites), where))
    print("checked %d citations and %d quotations in %d files" % (n_cites, n_quotes, len(names)))
    print("citations pointing outside the source: %d" % len(bad_cites))
    for x in bad_cites[:args.max]:
        print("  " + x)
    print("quotations not found at or near their citation: %d of %d" % (len(bad_quotes), n_quotes))
    for x in bad_quotes[:args.max]:
        print("  " + x)
    print("quotations taken from the afterword (not canon, not the voice): %d" % len(from_afterword))
    for x in from_afterword[:args.max]:
        print("  " + x)
    if max(len(bad_quotes), len(bad_cites), len(from_afterword)) > args.max:
        print("  (more not shown; raise --max)")
    sys.exit(1 if bad_cites or bad_quotes or from_afterword else 0)


if __name__ == "__main__":
    main()
