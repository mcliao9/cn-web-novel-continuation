#!/usr/bin/env python3
"""devices.py - find the props and plot devices the new text leans on far more than the original.

    python devices.py plan  --project DIR [ARC.md ...]
    python devices.py check --project DIR CHAPTER.txt [CHAPTER.txt ...] [--strict]
    python devices.py book  --project DIR [--range A-B] [--top 40]

plan   before writing: how many chapters of the beats in plan/arcs/ (and how many arcs in
       plan/outline.md) turn on each family of devices, against how often the original does
check  after a batch: each family's rate in these chapters, and in their closing lines, against what
       runs of the same length in the original reach
book   at the end of an arc and of the book: the same for everything written so far, stretch by
       stretch, how chapters end, and a search with no word list for expressions that turn up in many
       more chapters than in the original

A device is anything a scene can lean on: a ledger, a contract, a meal, a counted number, a small
gesture. Each use looks reasonable by itself; only counting shows that every third chapter ends on a
line in a notebook. The families below are the ones continuations are known to overuse. `book` is
there because the next book may overuse something else. Add families for one project in
plan/devices.json: {"family name": ["word", "word"]}; the same name replaces a built-in family, and
an empty list turns it off.

These are counts of words, not judgments. A word can be innocent or a figure of speech, and a device
the original itself loves is measured against that love. Nothing here is a list of forbidden words.

Standard library only.
"""
import argparse
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402

FAMILIES = {
    "文书记录": ["册子", "名册", "手册", "账本", "账册", "本子", "笔记", "档案", "清单", "名单", "日志", "表格",
             "记录", "登记", "记下", "备案", "存档", "归档", "写下", "抄写", "抄录", "抄了", "那一页", "这一页",
             "一栏", "纸上", "一行字", "那行字", "两行字"],
    "契约签字": ["合同", "契约", "协议", "条款", "字据", "欠条", "借条", "收据", "签字", "签了字", "签名", "盖章",
             "按手印", "落款", "画押"],
    "算账对账": ["算账", "对账", "记账", "报账", "结账", "账上", "账目", "旧账", "笔账", "欠账", "还账", "这账", "总账"],
    "精确数目": ["整整", "足足", "一共", "总共", "不多不少", "一个不少", "一个没少"],
    "饭桌茶酒": ["饭桌", "碗", "筷", "菜", "汤", "馒头", "面条", "茶", "酒"],
    "手上小动作": ["袖子", "手指", "指尖", "拍了拍", "摸了摸", "搓了搓", "挠", "蹲", "掂", "攥"],
    "旧物信物": ["旧物", "遗物", "信物", "那封信", "一封信", "旧刀", "旧衣", "照片", "钥匙"],
}
TAIL = 300                  # characters at the end of a chapter that count as its close
FLOOR = 1.5                 # per 10k chars: below this a family is too rare to matter in any book
HEAVY = 3                   # uses in one chapter that make the device part of the scene, not a mention
CJK_RUN_RE = re.compile(r"[一-鿿]{2,}")
# Grams that begin or end in one of these are fragments of a sentence, not an expression.
EDGE = set("的了是在不一他她它我你这那有就也都和与又便还却着过把被让给对从向到里上下中之而但很太更最再"
           "已曾将要会能可么吗呢吧啊个们些什为以于其此所只才说道得往")
NUMERAL = set("零一二两三四五六七八九十百千万亿第几半年月日号")


def load_families(project):
    fams = dict(FAMILIES)
    extra = wnlib.load_json(os.path.join(project, "plan", "devices.json"), {}) or {}
    if not isinstance(extra, dict) or not all(isinstance(v, list) for v in extra.values()):
        wnlib.die('plan/devices.json must look like {"family name": ["word", "word"]}')
    fams.update(extra)
    return {k: [w for w in v if w] for k, v in fams.items() if any(v)}


def count_words(text, words):
    return sum(text.count(w) for w in words)


def row_of(paras, fams):
    body = "\n".join(paras)
    tail = body[-TAIL:]
    last = paras[-1].rstrip() if paras else ""
    bare = last.rstrip("”」")
    return {"chars": wnlib.count_chars(body), "body": body,
            "hits": {f: count_words(body, ws) for f, ws in fams.items()},
            "tail": {f: any(w in tail for w in ws) for f, ws in fams.items()},
            "close": {"dialogue": last.endswith(("”", "」")), "short line": wnlib.count_chars(last) <= 15,
                      "……": bare.endswith("…"), "！": bare.endswith(("！", "!")), "？": bare.endswith(("？", "?"))}}


def source_rows(project, fams):
    rows = []
    for e in wnlib.story_entries(wnlib.load_index(project)):
        if e.get("suspect_foreign"):
            continue
        _, paras = wnlib.read_chapter(project, e["seq"])
        if paras:
            rows.append(row_of(paras, fams))
    if not rows:
        wnlib.die("no story chapters in source/")
    return rows


def new_rows(paths, fams):
    rows = []
    for p in paths:
        _, paras = wnlib.read_text_file(p)
        if not paras:
            print("%s: EMPTY" % p)
            continue
        r = row_of(paras, fams)
        r["name"] = os.path.basename(p)
        rows.append(r)
    return rows


def rate(rows, fam):
    chars = sum(r["chars"] for r in rows)
    return 10000.0 * sum(r["hits"][fam] for r in rows) / chars if chars else 0.0


def share(rows, fn):
    return sum(1 for r in rows if fn(r)) / float(len(rows)) if rows else 0.0


def usual_max(src, fam, k):
    """The rate the original's own runs of k chapters rarely exceed (95th percentile), never under
    FLOOR nor under twice the book's mean, so a family the original hardly uses is not flagged for a
    single mention."""
    k = max(1, min(k, len(src)))
    step = max(1, k // 2)
    runs = [rate(src[i:i + k], fam) for i in range(0, len(src) - k + 1, step)]
    return max(wnlib.percentile(runs, 95), 2 * rate(src, fam), FLOOR)


def top_words(rows, words, n=5):
    c = collections.Counter({w: sum(r["body"].count(w) for r in rows) for w in words})
    return " ".join("%s×%d" % (w, k) for w, k in c.most_common(n) if k)


def times(a, b):
    return "x%.1f" % (a / b) if b >= 0.05 else "the original hardly uses it"


def tail_limit(src, fam, k):
    """How many of k chapters may close on the family: the original's share (at least one in twenty)
    plus two standard deviations."""
    p = max(0.05, share(src, lambda r: r["tail"][fam]))
    return max(1, int(k * p + 2 * (k * p * (1 - p)) ** 0.5))


def report_families(rows, src, fams):
    """Print one line per finding; return (number of findings, families that run over)."""
    warn, over = 0, []
    k = len(rows)
    for fam, words in fams.items():
        got, base, top = rate(rows, fam), rate(src, fam), usual_max(src, fam, k)
        if got > top and sum(r["hits"][fam] for r in rows) >= HEAVY:
            warn += 1
            over.append(fam)
            heavy = share(rows, lambda r: r["hits"][fam] >= HEAVY)
            print("  - %s: %.1f per 10k chars; original %.1f (%s), its own runs of %d rarely pass %.1f. "
                  "Part of the scene in %.0f%% of chapters (original %.0f%%): %s"
                  % (fam, got, base, times(got, base), k, top, 100 * heavy,
                     100 * share(src, lambda r: r["hits"][fam] >= HEAVY), top_words(rows, words)))
        closes = sum(1 for r in rows if r["tail"][fam])
        if k >= 3 and closes > tail_limit(src, fam, k):
            warn += 1
            print("  - %s: %d of %d chapters close on it (original %.0f%%)"
                  % (fam, closes, k, 100 * share(src, lambda r: r["tail"][fam])))
    return warn, over


def cmd_check(args):
    fams = load_families(args.project)
    src, rows = source_rows(args.project, fams), new_rows(args.files, fams)
    if not rows:
        wnlib.die("nothing to check")
    print("devices in %d chapter(s), %s - %s:" % (len(rows), rows[0]["name"], rows[-1]["name"]))
    warn, fam_over = report_families(rows, src, fams)
    if not warn:
        print("  OK: no family runs above what the original does")
    else:
        for r in rows:
            over = ["%s %d" % (f, r["hits"][f]) for f in fam_over if r["hits"][f] >= HEAVY]
            if over:
                print("    %s: %s" % (r["name"], ", ".join(over)))
        print("  Rework the scene so that it does its job another way (writing.md, \"Recurring devices\"); "
              "swapping in a synonym or another prop is the same habit.")
    if args.strict and warn:
        sys.exit(1)


# --------------------------------------------------------------------------- plan

HEAD_RE = re.compile(r"^#{2,5}\s*(?:第\s*)?[nr]?0*(\d+)\s*(?:章|[（(·・:：|\-—\s]|$)")
ARC_LINE_RE = re.compile(r"^\s*(?:[-*]\s*|#{2,5}\s*)?(?:\*\*)?\s*V\d+A\d+")


def beat_sections(paths):
    """{chapter number: text of its beats} from arc files whose chapter headings carry a number."""
    out = {}
    for p in paths:
        cur = None
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                m = HEAD_RE.match(line)
                if m:
                    cur = int(m.group(1))
                elif re.match(r"^#{1,2}\s", line):
                    cur = None
                if cur is not None:
                    out[cur] = out.get(cur, "") + line
    return out


def outline_arcs(project):
    """Arc entries of plan/outline.md: from a line that starts with an arc ID to the next blank line,
    heading or arc."""
    path = os.path.join(project, "plan", "outline.md")
    out, cur = [], None
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if ARC_LINE_RE.match(line):
                cur = [line]
                out.append(cur)
            elif not line.strip() or line.startswith("#"):
                cur = None
            elif cur is not None:
                cur.append(line)
    return ["".join(c) for c in out]


def cmd_plan(args):
    fams = load_families(args.project)
    paths = args.files or sorted(glob.glob(os.path.join(args.project, "plan", "arcs", "*.md")))
    beats, arcs = beat_sections(paths), ([] if args.files else outline_arcs(args.project))
    if not beats and not arcs:
        wnlib.die("no chapter beats (headings like '## 第 29 章 · ……') in the arc files and no arcs in outline.md")
    src = source_rows(args.project, fams)
    print("beats of %d chapters%s" % (len(beats), ", %d arcs in outline.md" % len(arcs) if arcs else ""))
    print("%-8s %-24s %-22s %s" % ("family", "chapters planned on it", "original's chapters", "ceiling"))
    warn = 0
    for fam, words in fams.items():
        base = share(src, lambda r: r["hits"][fam] >= HEAVY)
        ceiling = max(0.05, min(1.0, 1.5 * base))
        hit = sorted(n for n, t in beats.items() if any(w in t for w in words))
        got = len(hit) / float(len(beats)) if beats else 0.0
        over = len(hit) > max(2, ceiling * len(beats))
        warn += over
        print("%s\t%d (%.0f%%)\t%.0f%%\t%.0f%%%s" % (fam, len(hit), 100 * got, 100 * base, 100 * ceiling,
                                                   "  <- over" if over else ""))
        if over:
            print("    chapters: %s%s" % (" ".join(map(str, hit[:30])), " ..." if len(hit) > 30 else ""))
        in_arcs = sum(1 for t in arcs if any(w in t for w in words))
        if arcs and in_arcs > max(1, ceiling * len(arcs)):
            warn += 1
            print("    %d of %d arcs in outline.md name it  <- over" % (in_arcs, len(arcs)))
    if warn:
        print("A family over its ceiling: decide which chapters really turn on it, and give the others another "
              "way to reach the same result (planning.md, \"One device, many arcs\"). Discount figures of speech.")
    if args.strict and warn:
        sys.exit(1)


# --------------------------------------------------------------------------- book

def grams(body):
    seen = set()
    for run in CJK_RUN_RE.findall(body):
        n = len(run)
        for size in (2, 3, 4):
            for i in range(n - size + 1):
                g = run[i:i + size]
                if g[0] not in EDGE and g[-1] not in EDGE and sum(ch in NUMERAL for ch in g) * 2 < size:
                    seen.add(g)
    return seen


def spread(rows, cap=500):
    """Share of (up to cap, evenly spaced) chapters each gram occurs in."""
    step = max(1, -(-len(rows) // cap))
    sample = rows[::step]
    df = collections.Counter()
    for r in sample:
        df.update(grams(r["body"]))
    return df, sample


def overlap(a, b):
    return a in b or b in a or a[-2:] == b[:2] or b[-2:] == a[:2]


def overused(rows, src, limit):
    new_df, new_s = spread(rows)
    src_df, src_s = spread(src)
    n, m = float(len(new_s)), float(len(src_s))
    third = max(1, len(new_s) // 3)
    found = []
    for g, c in new_df.items():
        a, b = c / n, src_df[g] / m
        if a >= 0.08 and a >= 4 * (b + 0.005):
            found.append((a, b, g))
    found.sort(key=lambda t: (-t[0] / (t[1] + 0.01), -len(t[2]), t[2]))
    kept = []
    for a, b, g in found:
        # keep one form of overlapping grams (清清楚楚 / 清清楚 / 得清清)
        if any(overlap(g, k) and min(a, x) >= 0.5 * max(a, x) for x, _, k in kept):
            continue
        # present in all three parts of the text: a habit. In one part only: that arc's subject.
        parts = [sum(1 for r in new_s[i:i + third] if g in r["body"]) for i in (0, third, 2 * third)]
        if min(parts) * 3 < 0.3 * sum(parts):
            continue
        kept.append((a, b, g))
        if len(kept) >= limit:
            break
    return kept


def cmd_book(args):
    fams = load_families(args.project)
    numbered = []
    for p in glob.glob(os.path.join(args.project, "chapters", "*.txt")):
        m = re.match(r"^(\d+)", os.path.basename(p))
        if m:
            numbered.append((int(m.group(1)), p))
    if not numbered:
        wnlib.die("no chapters written yet")
    numbered.sort()
    lo, hi = wnlib.parse_range(args.range, numbered[-1][0])
    paths = [p for n, p in numbered if lo <= n <= hi]
    src, rows = source_rows(args.project, fams), new_rows(paths, fams)
    if not rows:
        wnlib.die("no chapters in that range")
    print("devices in %d chapters (%s - %s) against %d of the original:"
          % (len(rows), rows[0]["name"], rows[-1]["name"], len(src)))
    warn, _ = report_families(rows, src, fams)
    if not warn:
        print("  OK: no family runs above what the original does")

    size = max(20, len(rows) // 10)
    if len(rows) >= 2 * size:
        print("\nper 10k chars, by stretch (last line: the original):")
        print("chapters\t" + "\t".join(fams))
        for i in range(0, len(rows), size):
            part = rows[i:i + size]
            print("%s-%s\t%s" % (part[0]["name"][:-4], part[-1]["name"][:-4],
                                 "\t".join("%.1f" % rate(part, f) for f in fams)))
        print("original\t" + "\t".join("%.1f" % rate(src, f) for f in fams))

    print("\nhow chapters end (new / original):")
    for key in ("dialogue", "short line", "……", "！", "？"):
        a, b = share(rows, lambda r: r["close"][key]), share(src, lambda r: r["close"][key])
        off = len(rows) >= 20 and abs(a - b) > 0.15 and (a > 1.5 * b or b > 1.5 * a)
        warn += off
        print("  %-10s %3.0f%% / %3.0f%%%s" % (key, 100 * a, 100 * b, "  <- differs" if off else ""))

    if len(rows) < 20:
        print("\nfewer than 20 chapters: the open search needs more text")
    else:
        print("\nexpressions spread through far more chapters than in the original (share of chapters, new / "
              "original).\nNames, new places and the subject of the plot belong here; props, gestures, stock "
              "phrases and catchwords are habits:")
        for a, b, g in overused(rows, src, args.top):
            print("  %s\t%.0f%% / %.1f%%" % (g, 100 * a, 100 * b))
    if args.strict and warn:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--project", required=True)
    p.add_argument("files", nargs="*", help="arc files; default: every plan/arcs/*.md, and outline.md")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("check")
    p.add_argument("--project", required=True)
    p.add_argument("files", nargs="+")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("book")
    p.add_argument("--project", required=True)
    p.add_argument("--range", default="all")
    p.add_argument("--top", type=int, default=40)
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_book)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
