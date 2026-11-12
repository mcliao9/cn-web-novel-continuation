#!/usr/bin/env python3
"""style.py - measure how the original is written, and hold new chapters against it.

    python style.py profile --project DIR [--range A-B]
    python style.py pacing  --project DIR [--window 20]
    python style.py check   --project DIR CHAPTER.txt [CHAPTER.txt ...] [--strict]

profile  numbers behind the author's voice: chapter length, paragraph and sentence length, share of
         dialogue, punctuation habits, heading pattern, scene-break marker, how chapters open and
         close, recurring phrases. Written to bible/style_profile.json. "late" covers the last fifth
         of the book, which is the voice a continuation has to match.
pacing   the same measures in windows along the book plus one row per volume, so a rushed ending
         shows up as a break from the book's own habits (time skips up, dialogue down, ...).
check    compares newly written chapters with the profile and names every measure that falls outside
         the range the original itself stays in.

These are measurements, not judgments. They catch drift and summary-style writing; they cannot
tell whether a chapter is good.

Standard library only.
"""
import argparse
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402
from ingest import heading_shape, SCENE_BREAK_RE  # noqa: E402

METRICS = ["chars", "paragraphs", "para_len_mean", "short_para_share", "long_para_share", "dialogue_share",
           "sentence_len_mean", "exclaim_per_k", "question_per_k", "ellipsis_per_k",
           "timeskip_per_10k", "summary_per_10k"]
LABELS = {
    "chars": "chapter length (chars)", "paragraphs": "paragraphs per chapter",
    "para_len_mean": "mean paragraph length", "short_para_share": "share of paragraphs <= 12 chars",
    "long_para_share": "share of paragraphs >= 120 chars", "dialogue_share": "share of text inside quotes",
    "sentence_len_mean": "mean sentence length", "exclaim_per_k": "！ per 1000 chars",
    "question_per_k": "？ per 1000 chars", "ellipsis_per_k": "…… per 1000 chars",
    "timeskip_per_10k": "time-skip phrases per 10k chars", "summary_per_10k": "summary phrases per 10k chars",
}
CJK_RUN_RE = re.compile(r"[一-鿿]{4,}")


def chapter_rows(project, entries):
    rows = []
    for e in entries:
        if e.get("suspect_foreign"):
            continue
        heading, paras = wnlib.read_chapter(project, e["seq"])
        breaks = sum(1 for p in paras if SCENE_BREAK_RE.match(p))
        prose = [p for p in paras if not SCENE_BREAK_RE.match(p)]
        if not prose:
            continue
        m = wnlib.text_metrics(prose)
        m.update(seq=e["seq"], vol=e["vol"], heading=heading, title=e.get("title", ""), scene_breaks=breaks,
                 first=prose[0], last=prose[-1],
                 break_marks=[p for p in paras if SCENE_BREAK_RE.match(p)])
        rows.append(m)
    return rows


def band(rows, key):
    vals = [r[key] for r in rows]
    return {"p5": wnlib.percentile(vals, 5), "p10": wnlib.percentile(vals, 10), "median": wnlib.median(vals),
            "p90": wnlib.percentile(vals, 90), "p95": wnlib.percentile(vals, 95)}


def summarize(rows):
    out = {"chapters": len(rows), "metrics": {k: band(rows, k) for k in METRICS}}
    n = len(rows) or 1
    shapes = collections.Counter(heading_shape(r["heading"]) for r in rows)
    tl = [wnlib.count_chars(r["title"]) for r in rows if r["title"]]
    out["headings"] = {
        "shapes": [{"shape": s, "share": round(c / n, 3)} for s, c in shapes.most_common(8)],
        "title_len": {"median": wnlib.median(tl), "p10": wnlib.percentile(tl, 10), "p90": wnlib.percentile(tl, 90)},
        "title_ends_exclaim": round(sum(1 for r in rows if r["title"].endswith(("！", "!"))) / n, 3),
        "title_ends_question": round(sum(1 for r in rows if r["title"].endswith(("？", "?"))) / n, 3),
        "title_has_part_marker": round(sum(1 for r in rows if re.search(r"[（(][上中下一二三四五六七八九十\d][）)]$", r["title"])) / n, 3),
    }
    marks = collections.Counter(mk for r in rows for mk in r["break_marks"])
    out["scene_breaks"] = {"per_chapter": round(sum(r["scene_breaks"] for r in rows) / n, 2),
                           "marker": marks.most_common(1)[0][0] if marks else ""}
    out["openings"] = {
        "dialogue": round(sum(1 for r in rows if r["first"].startswith(("“", "「"))) / n, 3),
        "short_line": round(sum(1 for r in rows if wnlib.count_chars(r["first"]) <= 12) / n, 3),
    }
    out["endings"] = {
        "dialogue": round(sum(1 for r in rows if r["last"].rstrip().endswith(("”", "」"))) / n, 3),
        "short_line": round(sum(1 for r in rows if wnlib.count_chars(r["last"]) <= 15) / n, 3),
        "ellipsis": round(sum(1 for r in rows if r["last"].rstrip("”」").endswith("…")) / n, 3),
        "exclaim": round(sum(1 for r in rows if r["last"].rstrip("”」").endswith(("！", "!"))) / n, 3),
        "question": round(sum(1 for r in rows if r["last"].rstrip("”」").endswith(("？", "?"))) / n, 3),
    }
    return out


def recurring_phrases(project, entries, limit=60):
    """Four-character strings that turn up in a large share of chapters: verbal habits (and names)."""
    step = max(1, len(entries) // 300)
    sample = entries[::step]
    df = collections.Counter()
    for e in sample:
        _, paras = wnlib.read_chapter(project, e["seq"])
        seen = set()
        for run in CJK_RUN_RE.findall("".join(paras)):
            for k in range(len(run) - 3):
                seen.add(run[k:k + 4])
        df.update(seen)
    n = len(sample) or 1
    out = []
    for gram, c in df.most_common(400):
        if c / n < 0.15:
            break
        out.append({"phrase": gram, "chapter_share": round(c / n, 2)})
        if len(out) >= limit:
            break
    return out


def recent_regime(rows, late_median):
    """The last chapters, if the author changed format near the end (for instance merging three
    chapters into one, so the length triples). Walk back from the last chapter while lengths stay
    within 30% of the last five chapters' median. Returns those rows when there are at least five
    and their median differs from the late part's by more than 30%, else None."""
    if len(rows) < 10:
        return None
    anchor = wnlib.median([r["chars"] for r in rows[-5:]])
    k = len(rows)
    while k > 0 and abs(rows[k - 1]["chars"] - anchor) <= 0.3 * anchor:
        k -= 1
    block = rows[k:]
    if len(block) >= 5 and len(block) < len(rows) // 2 and late_median and abs(anchor - late_median) > 0.3 * late_median:
        return block
    return None


def cmd_profile(args):
    index = wnlib.load_index(args.project)
    lo, hi = wnlib.parse_range(args.range, len(index))
    entries = wnlib.story_entries(index, lo, hi)
    if not entries:
        wnlib.die("no story chapters in that range")
    rows = chapter_rows(args.project, entries)
    late_n = max(20, len(rows) // 5)
    profile = {
        "range": {"first_seq": entries[0]["seq"], "last_seq": entries[-1]["seq"]},
        "whole": summarize(rows),
        "late": summarize(rows[-late_n:]),
        "late_range": {"first_seq": rows[-late_n:][0]["seq"], "last_seq": rows[-1]["seq"]},
        "early": summarize(rows[:late_n]),
        "early_range": {"first_seq": rows[0]["seq"], "last_seq": rows[:late_n][-1]["seq"]},
        "recurring_phrases": recurring_phrases(args.project, entries[-late_n * 2:]),
    }
    recent = recent_regime(rows, profile["late"]["metrics"]["chars"]["median"])
    if recent:
        profile["recent"] = summarize(recent)
        profile["recent_range"] = {"first_seq": recent[0]["seq"], "last_seq": recent[-1]["seq"]}
    out = os.path.join(args.project, "bible", "style_profile.json")
    wnlib.save_json(out, profile)
    w, l = profile["whole"], profile["late"]
    print("style profile of c%d-c%d (%d chapters); late = c%d-c%d" %
          (entries[0]["seq"], entries[-1]["seq"], len(rows), profile["late_range"]["first_seq"],
           profile["late_range"]["last_seq"]))
    print("%-34s %-26s %s" % ("measure", "whole book p10/median/p90", "late part p10/median/p90"))
    for k in METRICS:
        a, b = w["metrics"][k], l["metrics"][k]
        print("%-34s %-26s %s" % (LABELS[k], "%s / %s / %s" % (a["p10"], a["median"], a["p90"]),
                                  "%s / %s / %s" % (b["p10"], b["median"], b["p90"])))
    print("heading patterns (late): " + ", ".join("%s %.0f%%" % (s["shape"], 100 * s["share"]) for s in l["headings"]["shapes"][:4]))
    print("title length (late): median %s chars; ends with ！ %.0f%%, with ？ %.0f%%; （上/下） style %.0f%%" %
          (l["headings"]["title_len"]["median"], 100 * l["headings"]["title_ends_exclaim"],
           100 * l["headings"]["title_ends_question"], 100 * l["headings"]["title_has_part_marker"]))
    sb = l["scene_breaks"]
    print("scene breaks (late): %.2f per chapter%s" % (sb["per_chapter"], ", marker %r" % sb["marker"] if sb["marker"] else ""))
    print("chapters open with dialogue %.0f%%, with a short line %.0f%%" %
          (100 * l["openings"]["dialogue"], 100 * l["openings"]["short_line"]))
    print("chapters end with dialogue %.0f%%, a short line %.0f%%, …… %.0f%%, ！ %.0f%%, ？ %.0f%%" %
          (100 * l["endings"]["dialogue"], 100 * l["endings"]["short_line"], 100 * l["endings"]["ellipsis"],
           100 * l["endings"]["exclaim"], 100 * l["endings"]["question"]))
    print("recurring 4-char strings (share of chapters): " +
          " ".join("%s(%.0f%%)" % (p["phrase"], 100 * p["chapter_share"]) for p in profile["recurring_phrases"][:30]))
    print("wrote %s" % out)


def cmd_pacing(args):
    index = wnlib.load_index(args.project)
    meta = wnlib.load_meta(args.project)
    rows = chapter_rows(args.project, wnlib.story_entries(index))
    if len(rows) < args.window * 3:
        wnlib.die("too few chapters for windows of %d" % args.window)
    keys = ["chars", "dialogue_share", "para_len_mean", "long_para_share", "timeskip_per_10k", "summary_per_10k",
            "ellipsis_per_k"]
    windows = []
    for k in range(0, len(rows), args.window):
        chunk = rows[k:k + args.window]
        if len(chunk) < args.window / 2 and windows:
            chunk = rows[k - args.window:]      # fold a short tail into a full last window
            windows.pop()
        w = {"first": chunk[0]["seq"], "last": chunk[-1]["seq"]}
        for key in keys:
            w[key] = round(sum(r[key] for r in chunk) / len(chunk), 3)
        windows.append(w)
    base = {}
    for key in keys:
        vals = [w[key] for w in windows]
        med = wnlib.median(vals)
        mad = wnlib.median([abs(v - med) for v in vals]) or (abs(med) * 0.05) or 0.01
        base[key] = (med, mad)

    def mark(w, key):
        med, mad = base[key]
        z = (w[key] - med) / (1.4826 * mad)
        return "↑↑" if z > 4 else "↑" if z > 2.5 else "↓↓" if z < -4 else "↓" if z < -2.5 else ""

    print("windows of %d chapters; ↑/↓ = far from this book's own median (↑↑/↓↓ = very far)" % args.window)
    print("a run of windows with ……/k at 0.00 while the rest of the book uses it usually means the scrape "
          "stripped punctuation there: do not take that stretch as the author's style")
    print("%-13s %8s %10s %9s %10s %10s %10s %8s" % ("seq", "chars/ch", "dialogue", "para len", "long para", "skips/10k",
                                                    "summ/10k", "……/k"))
    for w in windows:
        cells = []
        for key, fmt in (("chars", "%.0f"), ("dialogue_share", "%.2f"), ("para_len_mean", "%.1f"),
                         ("long_para_share", "%.2f"), ("timeskip_per_10k", "%.2f"), ("summary_per_10k", "%.2f"),
                         ("ellipsis_per_k", "%.2f")):
            cells.append((fmt % w[key]) + mark(w, key))
        print("%-13s %8s %10s %9s %10s %10s %10s %8s" % (("c%d-c%d" % (w["first"], w["last"]),) + tuple(cells)))
    print()
    print("per volume (chapter counts are the yardstick for how much room an arc gets):")
    print("vol\tseq\tchapters\tchars\ttitle")
    for v in meta.get("volumes", []):
        print("%d\tc%d-c%d\t%d\t%d\t%s" % (v["vol"], v["first_seq"], v["last_seq"], v["chapters"], v["chars"], v["title"]))
    counts = [v["chapters"] for v in meta.get("volumes", [])]
    if len(counts) >= 4:
        body = counts[:-2]
        print("volume length: median %s chapters over the first %d volumes; last two volumes: %s"
              % (wnlib.median(body), len(body), ", ".join(map(str, counts[-2:]))))
    # how the ending compares with the body
    tail_n = max(args.window * 2, len(rows) // 12)
    body_rows, tail_rows = rows[:-tail_n], rows[-tail_n:]
    print()
    print("last %d chapters (c%d-c%d) against the rest of the book:" % (tail_n, tail_rows[0]["seq"], tail_rows[-1]["seq"]))
    for key in keys[:6]:
        a = sum(r[key] for r in body_rows) / len(body_rows)
        b = sum(r[key] for r in tail_rows) / len(tail_rows)
        ratio = (b / a) if a else 0
        note = "  <- differs" if (ratio > 1.5 or ratio < 0.67) and a else ""
        print("  %-34s body %.2f   ending %.2f   x%.2f%s" % (LABELS[key], a, b, ratio, note))


def cmd_check(args):
    path = os.path.join(args.project, "bible", "style_profile.json")
    profile = wnlib.load_json(path)
    if not profile:
        wnlib.die("no bible/style_profile.json - run: style.py profile --project %s" % args.project)
    ref = profile.get(args.reference) or profile["late"]
    ref_name = args.reference
    if args.reference == "recent" and "recent" not in profile:
        wnlib.die("the original shows no change of format in its last chapters; use --reference late")
    if args.reference == "late" and profile.get("recent"):
        rr = profile["recent_range"]
        print("note: the original's last chapters (c%s-c%s) differ from the rest of its late part (median length "
              "%s against %s). If the new chapters follow on from them in the same format, check with "
              "--reference recent. If the new chapters replace them (a rushed ending being rewritten), keep "
              "--reference late." % (rr["first_seq"], rr["last_seq"], profile["recent"]["metrics"]["chars"]["median"],
                                     profile["late"]["metrics"]["chars"]["median"]))
    if args.reference == "early" and "early" not in profile:
        wnlib.die("this style_profile.json has no 'early' block; run style.py profile again")
    print("reference: the original's %s part (c%s-c%s)" % (
        ref_name, (profile.get(ref_name + "_range") or profile["range"])["first_seq"],
        (profile.get(ref_name + "_range") or profile["range"])["last_seq"]))
    known_shapes = {s["shape"] for s in ref["headings"]["shapes"]} | {s["shape"] for s in profile["whole"]["headings"]["shapes"]}
    checked = ["chars", "para_len_mean", "short_para_share", "long_para_share", "dialogue_share",
               "sentence_len_mean", "exclaim_per_k", "timeskip_per_10k", "summary_per_10k"]
    total_warn = 0
    lengths = []
    per_file = []
    for f in args.files:
        heading, paras = wnlib.read_text_file(f)
        prose = [p for p in paras if not SCENE_BREAK_RE.match(p)]
        m = wnlib.text_metrics(prose)
        warns = []
        if m.get("chars"):
            lengths.append(m["chars"])
            per_file.append(m)
        if not m.get("chars"):
            print("%s: EMPTY" % f)
            total_warn += 1
            continue
        for key in checked:
            b = ref["metrics"][key]
            margin = 0.15 * (b["p95"] - b["p5"])      # one real chapter in ten sits outside p5-p95
            lo, hi = round(b["p5"] - margin, 3), round(b["p95"] + margin, 3)
            if key == "chars":
                # Length is the measure a continuation drifts on most quietly (short chapters are thin
                # chapters), so hold it to the original's usual range, p10-p90, but never narrower than
                # +-10% of the median: some authors keep their chapters within a hundred characters.
                lo = round(min(b["p10"], 0.9 * b["median"]))
                hi = round(max(b["p90"], 1.1 * b["median"]))
            if key in ("timeskip_per_10k", "summary_per_10k"):
                lo = 0                                   # fewer skips than the original is never a problem
                hi = max(hi, b["median"] * 2, 3.0 if key == "timeskip_per_10k" else 4.0)
            if m[key] < lo or m[key] > hi:
                warns.append("%s = %s (original stays within %s - %s, median %s)" % (LABELS[key], m[key], lo, hi, b["median"]))
        shape = heading_shape(heading)
        if shape not in known_shapes:
            warns.append("heading %r has pattern %r; the original uses %s" %
                         (heading, shape, ", ".join(s["shape"] for s in ref["headings"]["shapes"][:3])))
        if re.search(r"^#|\*\*|^\s*[-*] ", "\n".join(paras), re.M):
            warns.append("contains Markdown markup; the original is plain text")
        total_warn += len(warns)
        print("%s: %d chars, dialogue %.2f, para %.1f, skips %.1f/10k  ->  %s" %
              (os.path.basename(f), m["chars"], m["dialogue_share"], m["para_len_mean"], m["timeskip_per_10k"],
               "OK" if not warns else "%d to look at" % len(warns)))
        for w in warns:
            print("    - " + w)
    # A batch can drift together while every chapter stays inside the wide per-chapter band: all of
    # them below the original's 10th percentile on one measure is the author's rhythm lost, not chance.
    if len(per_file) >= 3:
        for key in ("para_len_mean", "sentence_len_mean", "dialogue_share", "short_para_share", "long_para_share"):
            b = ref["metrics"][key]
            vals = [m[key] for m in per_file]
            side = "below the 10th percentile" if all(v < b["p10"] for v in vals) else (
                "above the 90th percentile" if all(v > b["p90"] for v in vals) else "")
            if side:
                print("these %d chapters all sit %s of the original for %s (%s; original p10-p90 %s - %s, "
                      "median %s)  <- drift as a group: reread voice.md and the original's chapters"
                      % (len(vals), side, LABELS[key], ", ".join(str(round(v, 3)) for v in vals),
                         b["p10"], b["p90"], b["median"]))
                total_warn += 1
    if len(lengths) >= 3:
        med = ref["metrics"]["chars"]["median"]
        avg = sum(lengths) / len(lengths)
        note = ""
        if avg < 0.95 * med:
            note = ("  <- these chapters run short as a group. One batch in six of the original's own does too; "
                    "if every batch you write does, it is drift: add scenes from the beats, do not pad")
            total_warn += 1
        elif avg > 1.15 * med:
            note = "  <- these chapters run long as a group"
            total_warn += 1
        print("these %d chapters average %d chars; the original's median is %s%s" % (len(lengths), avg, med, note))
    if args.strict and total_warn:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("profile")
    p.add_argument("--project", required=True)
    p.add_argument("--range", default="all")
    p.set_defaults(fn=cmd_profile)
    p = sub.add_parser("pacing")
    p.add_argument("--project", required=True)
    p.add_argument("--window", type=int, default=20)
    p.set_defaults(fn=cmd_pacing)
    p = sub.add_parser("check")
    p.add_argument("--project", required=True)
    p.add_argument("files", nargs="+")
    p.add_argument("--reference", choices=("late", "early", "whole", "recent"), default="late",
                   help="which part of the original to compare with: late (continuations, default), "
                        "early (rebuilds that start from chapter one), whole, or recent (the last chapters, "
                        "when the profile reports that the author changed format there)")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_check)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
