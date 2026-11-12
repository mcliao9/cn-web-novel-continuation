#!/usr/bin/env python3
"""leakcheck.py - after a cut, make sure nothing from the discarded part crept into new chapters.

    python leakcheck.py --project DIR CHAPTER.txt [CHAPTER.txt ...]
    python leakcheck.py --project DIR --truth FULL_PROJECT [--cut SEQ] CHAPTER.txt ...

A leak is a name, place, technique, rank or event that exists only after the cut. The script lists
every string in the new chapters that never occurs before the cut but occurs repeatedly after it.

The sealed text is read from DIR/source/after_cut.zip (made by `chapters.py cut`). With --truth it is
read from another project holding the whole novel, chapters after --cut (default: DIR's last chapter).

The output shows only strings that are already in the new chapters, so running it reveals nothing
about the sealed part. A hit is either a leak or a coincidence (the writer invented a name the author
also used later; an ordinary word that happened not to occur before the cut). Look at each one.

Standard library only.
"""
import argparse
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402

CJK_RUN_RE = re.compile(r"[一-鿿]+")
SIZES = (2, 3, 4, 5)
# A string that starts or ends on one of these is a fragment of ordinary prose ("若不是", "他们便",
# "头顶的"), not a name. Names, places, techniques and ranks rarely begin or end on a function word.
FUNCTION_CHARS = set("的了是在着地得也就都而又很把被让给向从对和与及或并且之其这那我你他她它们个些么吗呢吧啊呀哦"
                     "便却才还再已将要会能可不没有说道上下中里来去过到出起看一如今便知微")


def runs_of(text):
    return CJK_RUN_RE.findall(text)


def count_into(table, runs, slot):
    for run in runs:
        ln = len(run)
        for n in SIZES:
            for k in range(ln - n + 1):
                g = run[k:k + n]
                rec = table.get(g)
                if rec is not None:
                    rec[slot] += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--truth", help="project that holds the full novel (for backtests)")
    ap.add_argument("--cut", type=int, help="with --truth: last seq that counts as 'before'")
    ap.add_argument("--min-after", type=int, default=5, help="occurrences after the cut needed to report a string")
    ap.add_argument("--show", type=int, default=40, help="candidates to print")
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()

    index = wnlib.load_index(args.project)
    meta = wnlib.load_meta(args.project)
    cut = args.cut or (meta.get("cut") or {}).get("at_seq") or index[-1]["seq"]

    new_by_file = {}
    for f in args.files:
        heading, paras = wnlib.read_text_file(f)
        new_by_file[f] = runs_of(heading + "\n" + "\n".join(paras))
    table = {}
    for runs in new_by_file.values():
        for run in runs:
            for n in SIZES:
                for k in range(len(run) - n + 1):
                    table.setdefault(run[k:k + n], [0, 0, 0, None])   # new, before, after, first seq after
    count_into(table, [r for runs in new_by_file.values() for r in runs], 0)

    before_chars = 0
    for e in index:
        if e["seq"] > cut or e["kind"] == "note":
            continue
        _, paras = wnlib.read_chapter(args.project, e["seq"])
        text = "\n".join(paras)
        before_chars += len(text)
        count_into(table, runs_of(text), 1)

    after = []   # (seq, text)
    if args.truth:
        tindex = wnlib.load_index(args.truth)
        for e in tindex:
            if e["seq"] > cut and e["kind"] != "note":
                _, paras = wnlib.read_chapter(args.truth, e["seq"])
                after.append((e["seq"], "\n".join(paras)))
    else:
        zpath = os.path.join(wnlib.source_dir(args.project), "after_cut.zip")
        if not os.path.exists(zpath):
            wnlib.die("no source/after_cut.zip in this project and no --truth given: nothing to check against")
        with zipfile.ZipFile(zpath) as zf:
            for name in sorted(zf.namelist()):
                if name.startswith("chapters/"):
                    seq = int(os.path.basename(name).split(".")[0])
                    body = zf.read(name).decode("utf-8").split("\n", 1)
                    after.append((seq, body[1] if len(body) > 1 else ""))
    after_chars = 0
    for seq, text in after:
        after_chars += len(text)
        for run in runs_of(text):
            ln = len(run)
            for n in SIZES:
                for k in range(ln - n + 1):
                    rec = table.get(run[k:k + n])
                    if rec is not None:
                        rec[2] += 1
                        if rec[3] is None:
                            rec[3] = seq

    hits = []
    for g, (new, before, aft, first) in table.items():
        need = args.min_after if len(g) >= 3 else max(args.min_after, 8)
        if before or aft < need:
            continue
        if g[0] in FUNCTION_CHARS or g[-1] in FUNCTION_CHARS:
            continue
        if len(g) == 2 and new < 2:
            continue
        hits.append((g, new, aft, first))
    # keep the longest form of each hit
    hits.sort(key=lambda h: -len(h[0]))
    kept = []
    for h in hits:
        if any(h[0] in k[0] and h[1] <= k[1] for k in kept):
            continue
        kept.append(h)
    # strongest first: used repeatedly in the new text and heavily after the cut
    kept.sort(key=lambda h: (-(h[1] >= 2 and h[2] >= 10), -h[1] * h[2], h[0]))
    strong = [h for h in kept if h[1] >= 2 and h[2] >= 10]

    new_chars = sum(len(r) for runs in new_by_file.values() for r in runs)
    print("leak check: %d new file(s), %d chars; %d chars before the cut (c1-c%d); %d chars sealed after it"
          % (len(args.files), new_chars, before_chars, cut, after_chars))
    if not kept:
        print("clean: no string in the new chapters is exclusive to the part after the cut")
        return
    print("%d string(s) occur in the new text, never before the cut, and repeatedly after it; "
          "%d of them are strong candidates (used 2+ times here and 10+ times after the cut):" % (len(kept), len(strong)))
    print("string\tin new text\tafter the cut\tfirst used after the cut\tfiles")
    for g, new, aft, first in kept[:args.show]:
        files = [os.path.basename(f) for f, runs in new_by_file.items() if any(g in r for r in runs)]
        print("%s\t%d\t%d\tc%s (+%s chapters)\t%s" % (g, new, aft, first, first - cut if first else "?", ",".join(files[:6])))
    if len(kept) > args.show:
        print("(%d weaker candidates not shown; raise --show)" % (len(kept) - args.show))
    print("Each line is a leak or a coincidence. A name, place, technique or rank on this list has to go: "
          "rename it or rewrite the passage. An everyday word can stay.")
    sys.exit(1 if strong else 0)


if __name__ == "__main__":
    main()
