#!/usr/bin/env python3
"""chapters.py - look things up in an ingested novel, cut it into reading batches, and seal a cut.

    python chapters.py toc     --project DIR [--range 100-160] [--volumes]
    python chapters.py find    --project DIR [--num 12] [--vol 3] [--title 文字] [--grep 文字] [--max 40]
    python chapters.py locate  --project DIR [--num 12] [--vol 3] [--title 文字] [--grep 文字] [--after SEQ]
    python chapters.py term    --project DIR 词语 [词语 ...]
    python chapters.py address --project DIR NEW_CHAPTER.txt [...]
    python chapters.py batches --project DIR [--chars 50000] [--range A-B]
    python chapters.py cut     --project DIR --at SEQ

toc      table of contents (seq, volume, length, heading), or one line per volume with --volumes
find     locate a chapter by its number / volume / title, or list the lines that contain a string,
         each with the seq of its chapter (use this to cite and to verify bible entries)
locate   find a branch point without reading past it: searches forward from chapter 1 (or from
         --after SEQ) and stops at the FIRST chapter that matches, printing its heading, the matching
         line and the closing lines of the chapter before it (the last kept chapter for a "before X"
         branch); --show-ends adds the match's own closing lines. Nothing after the match is read. Run it again with
         --after <seq> if the first match is not the one you mean
address  forms of address in new chapters (X爷爷, X叔, X姐, X前辈, X师兄 ...) that never occur in the
         source. A form the author never wrote is usually a homophone or a guess (a homophone in
         the name, or 阿姨 where the speaker always says 老师): check who says it to whom in the source and use that exact form
term     for each term: how often it occurs, in how many chapters, first and last seq
batches  group chapters into reading batches of about --chars characters, written to
         source/batches/bNNN.txt, with a manifest in source/batches.json
cut      "as of" a point in the story: everything after SEQ is moved into source/after_cut.zip and
         removed from the index, so later tools and later reading cannot see it

Standard library only.
"""
import argparse
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402


def cmd_toc(args):
    index = wnlib.load_index(args.project)
    meta = wnlib.load_meta(args.project)
    if args.volumes:
        print("vol\tfirst\tlast\tchapters\tchars\ttitle")
        for v in meta.get("volumes", []):
            print("%d\t%d\t%d\t%d\t%d\t%s" % (v["vol"], v["first_seq"], v["last_seq"], v["chapters"],
                                              v["chars"], v["title"] or ("(untitled)" if v.get("implicit") else "")))
        return
    lo, hi = wnlib.parse_range(args.range, len(index))
    print("seq\tvol\tchars\tkind\theading")
    for e in index:
        if lo <= e["seq"] <= hi:
            flag = " [suspect: other novel?]" if e.get("suspect_foreign") else ""
            print("%d\t%d\t%d\t%s\t%s%s" % (e["seq"], e["vol"], e["chars"], e["kind"], e["heading"], flag))


def cmd_find(args):
    index = wnlib.load_index(args.project)
    hits = 0
    if args.grep:
        needle = args.grep
        for e in index:
            if args.vol and e["vol"] != args.vol:
                continue
            heading, paras = wnlib.read_chapter(args.project, e["seq"])
            for p in paras:
                pos = p.find(needle)
                if pos < 0:
                    continue
                a, b = max(0, pos - args.context), min(len(p), pos + len(needle) + args.context)
                print("[c%d] %s | %s%s%s" % (e["seq"], e["heading"], "…" if a else "", p[a:b], "…" if b < len(p) else ""))
                hits += 1
                if hits >= args.max:
                    print("(stopped at --max %d; narrow the search or raise --max)" % args.max)
                    return
        if not hits:
            print("no line contains %r" % needle)
        return
    for e in index:
        if args.num is not None and e["num"] != args.num:
            continue
        if args.vol and e["vol"] != args.vol:
            continue
        if args.title and args.title not in e["heading"]:
            continue
        print("%d\tvol %d\t%d chars\t%s\t%s" % (e["seq"], e["vol"], e["chars"], e["kind"], e["heading"]))
        hits += 1
    if not hits:
        print("no chapter matches")


def cmd_locate(args):
    if args.num is None and not args.vol and not args.title and not args.grep:
        wnlib.die("give at least one of --num, --vol, --title, --grep")
    index = wnlib.load_index(args.project)
    for e in index:
        if e["seq"] <= args.after or e["kind"] == "note":
            continue
        if args.num is not None and e["num"] != args.num:
            continue
        if args.vol and e["vol"] != args.vol:
            continue
        if args.title and args.title not in e["heading"]:
            continue
        heading, paras = wnlib.read_chapter(args.project, e["seq"])
        line = None
        if args.grep:
            line = next((p for p in paras if args.grep in p), None)
            if line is None:
                continue
        print("first match: c%d  vol %d  %d chars  %s" % (e["seq"], e["vol"], e["chars"], e["heading"]))
        if line is not None:
            pos = line.find(args.grep)
            print("  line: …%s…" % line[max(0, pos - 40):pos + len(args.grep) + 40])
        prev = [x for x in index if x["seq"] < e["seq"] and x["kind"] != "note"]
        if prev:
            _, pparas = wnlib.read_chapter(args.project, prev[-1]["seq"])
            print("if the story should branch BEFORE this chapter, the last kept chapter is c%d %s, which ends:"
                  % (prev[-1]["seq"], prev[-1]["heading"]))
            for p in pparas[-2:]:
                print("  " + p[:100])
        if args.show_ends:
            print("if the story should branch AFTER this chapter, c%d ends:" % e["seq"])
            for p in paras[-2:]:
                print("  " + p[:100])
        else:
            print("(to branch after this chapter instead, rerun with --show-ends to see how it ends)")
        print("(search stopped here; nothing after c%d was read. If this is not the point, run again "
              "with --after %d)" % (e["seq"], e["seq"]))
        return
    print("no chapter after c%d matches" % args.after)


ADDRESS_SUFFIX_RE = re.compile(r"爷爷|奶奶|叔叔|阿姨|伯伯|伯父|伯母|婶婶|大哥|大姐|哥哥|姐姐|弟弟|妹妹|师兄|师姐|师弟|"
                               r"师妹|师父|师傅|师尊|师叔|师伯|师祖|前辈|老祖|爷|叔|姨|伯|婶|哥|姐")
# a character before the suffix that makes it a bare address ("叫叔叔", "对前辈", "的哥哥"), not a name
ADDRESS_STOP = set("的了是在着地得也就都而又把被让给向从对和与及或并且之其这那我你他她它们个位名声些么吗呢吧啊呀哦"
                   "便却才还再已将要会能可不没有说道叫喊望应找问帮救见谢请跟过到出起看想如今知微大二三四五六七八九十一"
                   "众各诸两某每为背解等替抱随陪扶拉护陪")


def cmd_address(args):
    index = wnlib.load_index(args.project)
    source = "".join("".join(wnlib.read_chapter(args.project, e["seq"])[1]) for e in index if e["kind"] != "note")
    unseen, total = {}, 0
    for f in args.files:
        _, paras = wnlib.read_text_file(f)
        for p in paras:
            for m in ADDRESS_SUFFIX_RE.finditer(p):
                i, suf = m.start(), m.group(0)
                if i == 0 or not wnlib.CJK_RE.match(p[i - 1]) or p[i - 1] in ADDRESS_STOP:
                    continue
                total += 1
                one, two = p[i - 1] + suf, p[max(0, i - 2):i] + suf
                if one in source or (len(two) > len(one) and two in source):
                    continue
                unseen.setdefault(one, set()).add(os.path.basename(f))
    print("%d named forms of address in the new chapters; %d never occur in the source:" % (total, len(unseen)))
    for k in sorted(unseen):
        near = sorted({m.group(0) for m in re.finditer(re.escape(k[0]) + "(?:" + ADDRESS_SUFFIX_RE.pattern + ")", source)})
        print("  %s\t%s\tthe source has: %s" % (k, ",".join(sorted(unseen[k])), ", ".join(near[:6]) or "-"))
    if unseen:
        print("A form for an existing character must be the one the source uses: find who says it to whom "
              "(chapters.py find --grep) and copy it. A new character's form is fine.")


def cmd_term(args):
    index = wnlib.load_index(args.project)
    stats = {t: {"count": 0, "chapters": 0, "first": None, "last": None} for t in args.terms}
    for e in index:
        if e["kind"] == "note":
            continue
        _, paras = wnlib.read_chapter(args.project, e["seq"])
        body = "\n".join(paras)
        for t, st in stats.items():
            n = body.count(t)
            if n:
                st["count"] += n
                st["chapters"] += 1
                st["first"] = st["first"] or e["seq"]
                st["last"] = e["seq"]
    print("term\toccurrences\tchapters\tfirst\tlast")
    for t in args.terms:
        st = stats[t]
        print("%s\t%d\t%d\t%s\t%s" % (t, st["count"], st["chapters"],
                                      "c%d" % st["first"] if st["first"] else "-",
                                      "c%d" % st["last"] if st["last"] else "-"))


def cmd_batches(args):
    index = wnlib.load_index(args.project)
    lo, hi = wnlib.parse_range(args.range, len(index))
    src = wnlib.source_dir(args.project)
    bdir = os.path.join(src, "batches")
    manifest_path = os.path.join(src, "batches.json")
    old = wnlib.load_json(manifest_path, [])
    if old and not args.force:
        same = old and old[0].get("target_chars") == args.chars and old[0]["first_seq"] == lo and old[-1]["last_seq"] == hi
        if not same:
            wnlib.die("batches already exist with a different size or range. Digests are named after batch ids, "
                      "so re-cutting would orphan them. Pass --force only if no digests have been written yet.")
    if os.path.isdir(bdir):
        shutil.rmtree(bdir)
    os.makedirs(bdir)
    batches, cur, cur_chars = [], [], 0
    entries = [e for e in index if lo <= e["seq"] <= hi and e["kind"] != "note"]
    for k, e in enumerate(entries):
        new_vol = cur and e["vol"] != cur[-1]["vol"]
        # close a batch when full; prefer to close at a volume boundary once it is at least 60% full
        if cur and (cur_chars + e["chars"] > args.chars * 1.15 or (new_vol and cur_chars >= args.chars * 0.6)):
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(e)
        cur_chars += e["chars"]
    if cur:
        batches.append(cur)
    manifest = []
    for n, group in enumerate(batches, 1):
        bid = "b%03d" % n
        path = os.path.join(bdir, bid + ".txt")
        with open(path, "w", encoding="utf-8") as fh:
            for e in group:
                heading, paras = wnlib.read_chapter(args.project, e["seq"])
                note = "  (unverified: may be text from another novel)" if e.get("suspect_foreign") else ""
                fh.write("#### [c%d] %s%s\n" % (e["seq"], heading, note))
                fh.write("\n".join(paras) + "\n\n")
        manifest.append({"id": bid, "first_seq": group[0]["seq"], "last_seq": group[-1]["seq"],
                         "chapters": len(group), "chars": sum(e["chars"] for e in group),
                         "vols": sorted({e["vol"] for e in group}), "target_chars": args.chars})
    wnlib.save_json(manifest_path, manifest)
    ddir = os.path.join(args.project, "bible", "digests")
    print("batch\tseq\tchapters\tchars\tdigest")
    for b in manifest:
        done = os.path.exists(os.path.join(ddir, b["id"] + ".md"))
        print("%s\tc%d-c%d\t%d\t%d\t%s" % (b["id"], b["first_seq"], b["last_seq"], b["chapters"], b["chars"],
                                           "done" if done else "-"))
    print("%d batches under %s" % (len(manifest), bdir))


def cmd_cut(args):
    index = wnlib.load_index(args.project)
    meta = wnlib.load_meta(args.project)
    src = wnlib.source_dir(args.project)
    if meta.get("cut"):
        wnlib.die("this project is already cut at seq %d. To cut elsewhere, ingest the novel again into a new "
                  "project folder." % meta["cut"]["at_seq"])
    at = args.at
    if not (1 <= at < len(index)):
        wnlib.die("--at must be between 1 and %d" % (len(index) - 1))
    keep = [e for e in index if e["seq"] <= at]
    drop = [e for e in index if e["seq"] > at]
    zpath = os.path.join(src, "after_cut.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for e in drop:
            p = wnlib.chapter_path(args.project, e["seq"])
            zf.write(p, "chapters/%05d.txt" % e["seq"])
        zf.writestr("index_after_cut.json", __import__("json").dumps(drop, ensure_ascii=False))
        for name in ("afterword.txt", "toc.txt", "removed_lines.tsv", "meta.json"):
            p = os.path.join(src, name)
            if os.path.exists(p):
                zf.write(p, "full_" + name)
    for e in drop:
        os.remove(wnlib.chapter_path(args.project, e["seq"]))
    # the afterword and the removed author notes speak about the part that is now sealed
    open(os.path.join(src, "afterword.txt"), "w", encoding="utf-8").close()
    rl = os.path.join(src, "removed_lines.tsv")
    if os.path.exists(rl):
        with open(rl, "r", encoding="utf-8") as fh:
            rows = fh.read().split("\n")
        kept_rows = [rows[0]] + [r for r in rows[1:] if r and r.split("\t", 1)[0].isdigit()
                                 and int(r.split("\t", 1)[0]) <= at]
        with open(rl, "w", encoding="utf-8") as fh:
            fh.write("\n".join(kept_rows) + "\n")
    for stale in ("batches", ):
        p = os.path.join(src, stale)
        if os.path.isdir(p):
            shutil.rmtree(p)
    if os.path.exists(os.path.join(src, "batches.json")):
        os.remove(os.path.join(src, "batches.json"))

    story = [e for e in keep if e["kind"] == "story"]
    lens = [e["chars"] for e in story]
    vols = []
    for v in meta.get("volumes", []):
        es = [e for e in story if e["vol"] == v["vol"]]
        if es:
            vols.append(dict(v, first_seq=es[0]["seq"], last_seq=es[-1]["seq"], chapters=len(es),
                             chars=sum(e["chars"] for e in es)))
    new_meta = {
        "source_file": meta.get("source_file"), "encoding": meta.get("encoding"),
        "chapters": {"total": len(keep), "story": len(story),
                     "note": sum(1 for e in keep if e["kind"] == "note"),
                     "extra": sum(1 for e in keep if e["kind"] == "extra")},
        "story_chars": sum(lens),
        "chapter_chars": {"median": wnlib.median(lens), "p10": wnlib.percentile(lens, 10),
                          "p90": wnlib.percentile(lens, 90), "min": min(lens), "max": max(lens)},
        "volumes": vols,
        "heading_styles": meta.get("heading_styles", []),
        "heading_wrapper": meta.get("heading_wrapper", ""),
        "cut": {"at_seq": at, "heading": keep[-1]["heading"], "sealed_chapters": len(drop),
                "note": "Everything after this chapter is sealed in source/after_cut.zip. Do not open it. "
                        "Only leakcheck.py reads it."},
        "warnings": [w for w in meta.get("warnings", []) if "seq" not in w],
    }
    wnlib.save_json(os.path.join(src, "index.json"), keep)
    wnlib.save_json(os.path.join(src, "meta.json"), new_meta)
    with open(os.path.join(src, "toc.txt"), "w", encoding="utf-8") as fh:
        fh.write("seq\tvol\tchars\tkind\theading\n")
        for e in keep:
            fh.write("%d\t%d\t%d\t%s\t%s\n" % (e["seq"], e["vol"], e["chars"], e["kind"], e["heading"]))
    print("cut after seq %d  %s" % (at, keep[-1]["heading"]))
    print("  kept   %d chapters, %d story characters" % (len(keep), new_meta["story_chars"]))
    print("  sealed %d chapters in %s (do not open; leakcheck.py uses it)" % (len(drop), zpath))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("toc")
    p.add_argument("--project", required=True)
    p.add_argument("--range", default="all")
    p.add_argument("--volumes", action="store_true")
    p.set_defaults(fn=cmd_toc)

    p = sub.add_parser("find")
    p.add_argument("--project", required=True)
    p.add_argument("--num", type=int)
    p.add_argument("--vol", type=int)
    p.add_argument("--title")
    p.add_argument("--grep")
    p.add_argument("--context", type=int, default=40)
    p.add_argument("--max", type=int, default=40)
    p.set_defaults(fn=cmd_find)

    p = sub.add_parser("locate")
    p.add_argument("--project", required=True)
    p.add_argument("--num", type=int)
    p.add_argument("--vol", type=int)
    p.add_argument("--title")
    p.add_argument("--grep")
    p.add_argument("--after", type=int, default=0, help="start searching after this seq")
    p.add_argument("--show-ends", action="store_true", help="also print the closing lines of the matched chapter")
    p.set_defaults(fn=cmd_locate)
    p = sub.add_parser("address")
    p.add_argument("--project", required=True)
    p.add_argument("files", nargs="+")
    p.set_defaults(fn=cmd_address)
    p = sub.add_parser("term")
    p.add_argument("--project", required=True)
    p.add_argument("terms", nargs="+")
    p.set_defaults(fn=cmd_term)

    p = sub.add_parser("batches")
    p.add_argument("--project", required=True)
    p.add_argument("--chars", type=int, default=50000)
    p.add_argument("--range", default="all")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_batches)

    p = sub.add_parser("cut")
    p.add_argument("--project", required=True)
    p.add_argument("--at", type=int, required=True)
    p.set_defaults(fn=cmd_cut)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
