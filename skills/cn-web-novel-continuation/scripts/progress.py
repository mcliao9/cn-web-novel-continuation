#!/usr/bin/env python3
"""progress.py - the project's memory between sessions.

    python progress.py init   --project DIR --mode MODE [--title 书名]
    python progress.py status --project DIR
    python progress.py set    --project DIR key=value [key=value ...]
    python progress.py log    --project DIR "what was done" [--next "what to do first next time"]
    python progress.py export --project DIR [--out FILE] [--range 1-40]

init     create the working folders and state.json. MODE is one of
         extend | fix-ending | finish | branch | bible | rebuild
status   read everything on disk and report where the work stands: ingest, digests, bible files,
         the plan and its arcs, chapters written against the plan, the last log lines and the
         recorded next step. Run this first in every session.
set      store a fact in state.json (for example  mode=branch  scope_confirmed=true)
log      append a dated line to log.md; --next replaces the recorded next step
export   join the written chapters into one .txt for reading

Nothing here is kept in memory between runs: status is derived from the files, so it stays right
even if a session ended without saying goodbye.

Standard library only.
"""
import argparse
import datetime
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402

MODES = ("extend", "fix-ending", "finish", "branch", "bible", "rebuild")
BIBLE_FILES = ("overview.md", "characters.md", "power-system.md", "factions.md", "world.md",
               "timeline.md", "threads.md", "voice.md", "style_profile.json")


def state_path(project):
    return os.path.join(project, "state.json")


def load_state(project):
    return wnlib.load_json(state_path(project), {}) or {}


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def cmd_init(args):
    if args.mode not in MODES:
        wnlib.die("mode must be one of: " + ", ".join(MODES))
    for sub in ("bible/digests", "plan/arcs", "chapters"):
        os.makedirs(os.path.join(args.project, sub), exist_ok=True)
    state = load_state(args.project)
    state.setdefault("created", now())
    state["mode"] = args.mode
    if args.title:
        state["title"] = args.title
    state.setdefault("scope_confirmed", False)
    state.setdefault("next", "")
    wnlib.save_json(state_path(args.project), state)
    print("project ready at %s (mode: %s)" % (args.project, args.mode))


def written_chapters(project):
    out = []
    for path in sorted(glob.glob(os.path.join(project, "chapters", "*.txt"))):
        m = re.match(r"^(\d+)", os.path.basename(path))
        if not m:
            continue
        heading, paras = wnlib.read_text_file(path)
        out.append({"n": int(m.group(1)), "path": path, "heading": heading,
                    "chars": wnlib.count_chars("".join(paras))})
    return out


CLOSED_RE = re.compile(r"^(已解决|已兑现|已回收|已完成|已结束|已了结|已关闭|resolved|closed)")


def open_threads(project, weight):
    """(id, content) of threads in bible/threads.md with this weight whose status is not closed.

    Reads the ledger table: | ID | 类型 | 内容 | 埋于 | 最近提及 | 状态 | 分量 | ... Columns are found
    by their header names, so an extra or reordered column does not break it."""
    path = os.path.join(project, "bible", "threads.md")
    if not os.path.exists(path):
        return []
    out, cols = [], None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.lstrip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if "ID" in cells and "状态" in cells and "分量" in cells:
                cols = {name: k for k, name in enumerate(cells)}
                continue
            if not cols or not re.match(r"^T\d+", cells[0] if cells else ""):
                continue
            get = lambda name: cells[cols[name]] if cols.get(name, 99) < len(cells) else ""
            if get("分量") != weight or CLOSED_RE.match(get("状态")):
                continue
            out.append((re.match(r"^T\d+", cells[0]).group(0), get("内容")))
    return out


def echo_problems(volumes, min_run=3, max_step=2):
    """rebuild: find stretches of consecutive new volumes that walk through the original in order.

    Each volume lists in "echoes" the original volumes it reuses. A run is a chain of consecutive new
    volumes where each one echoes an original volume a little after (1 to max_step volumes) the one
    the previous volume echoed: the same sequence again, under whatever new names."""
    missing = [v.get("id", "?") for v in volumes if not isinstance(v.get("echoes"), list)]
    if missing:
        return ["rebuild: %d volume(s) have no 'echoes' list (original volumes each one reuses, [] if none): %s"
                % (len(missing), ", ".join(missing[:12]))]
    best = []          # per volume: {echo: (run length, start index, chain)}
    for i, v in enumerate(volumes):
        cur = {}
        for e in v["echoes"]:
            try:
                e = int(e)
            except (TypeError, ValueError):
                continue
            run = (1, i, [e])
            if i:
                for pe, (ln, st, chain) in best[i - 1].items():
                    if 0 < e - pe <= max_step and ln + 1 > run[0]:
                        run = (ln + 1, st, chain + [e])
            cur[e] = run
        best.append(cur)
    runs = {}
    for i, cur in enumerate(best):
        for ln, st, chain in cur.values():
            if ln >= min_run and (st not in runs or runs[st][0] < ln):
                runs[st] = (ln, i, chain)
    out = []
    for st, (ln, end, chain) in sorted(runs.items()):
        if any(s < st and e >= end for s, (l2, e, _c) in runs.items()):
            continue
        out.append("rebuild: volumes %s-%s retrace original volumes %s in order; redesign that stretch"
                   % (volumes[st].get("id", st + 1), volumes[end].get("id", end + 1), "->".join(map(str, chain))))
    return out


def cmd_status(args):
    project = args.project
    state = load_state(project)
    print("PROJECT  %s" % os.path.abspath(project))
    print("  title: %s   mode: %s   created: %s" % (state.get("title", "?"), state.get("mode", "not set"),
                                                   state.get("created", "?")))
    for k, v in sorted(state.items()):
        if k not in ("title", "mode", "created", "next"):
            print("  %s: %s" % (k, v))

    # --- source
    print("SOURCE")
    meta = wnlib.load_meta(project)
    if not meta:
        print("  not ingested yet -> run ingest.py")
    else:
        print("  %s: %d story chapters, %d chars, chapter median %s" %
              (meta.get("source_file"), meta["chapters"]["story"], meta["story_chars"], meta["chapter_chars"]["median"]))
        if meta.get("cut"):
            print("  CUT after c%d %s; %d later chapters are sealed and must stay unread" %
                  (meta["cut"]["at_seq"], meta["cut"]["heading"], meta["cut"]["sealed_chapters"]))

    # --- bible
    print("BIBLE")
    batches = wnlib.load_json(os.path.join(wnlib.source_dir(project), "batches.json"), [])
    ddir = os.path.join(project, "bible", "digests")
    if batches:
        missing = [b["id"] for b in batches if not os.path.exists(os.path.join(ddir, b["id"] + ".md"))]
        print("  digests: %d of %d batches done" % (len(batches) - len(missing), len(batches)))
        if missing:
            print("  missing: %s%s" % (" ".join(missing[:15]), " ..." if len(missing) > 15 else ""))
    else:
        print("  no batches yet -> chapters.py batches")
    have = []
    for name in BIBLE_FILES:
        p = os.path.join(project, "bible", name)
        if os.path.exists(p):
            have.append("%s (%d)" % (name, os.path.getsize(p)))
    lack = [n for n in BIBLE_FILES if not os.path.exists(os.path.join(project, "bible", n))]
    print("  files: %s" % (", ".join(have) or "none"))
    if lack:
        print("  not written yet: %s" % ", ".join(lack))
    folded = state.get("digests_folded")
    if folded:
        print("  digests folded into the bible up to: %s" % folded)
    upd = os.path.join(project, "bible", "updates.md")
    if os.path.exists(upd):
        with open(upd, "r", encoding="utf-8") as fh:
            pending = sum(1 for ln in fh if ln.lstrip().startswith("- "))
        print("  updates.md: %d entries from new chapters not yet folded into the bible files" % pending)

    # --- plan
    print("PLAN")
    for name in ("diagnosis.md", "scope.md", "outline.md"):
        p = os.path.join(project, "plan", name)
        print("  %s: %s" % (name, "present" if os.path.exists(p) else "-"))
    plan = wnlib.load_json(os.path.join(project, "plan", "plan.json"))
    chapters = written_chapters(project)
    by_n = {c["n"]: c for c in chapters}
    if plan:
        problems = []
        if not isinstance(plan.get("volumes"), list):
            problems.append("plan.json needs a 'volumes' list")
        c = plan.get("confirmed")
        if c is True:
            verdict = "yes"
        elif c == "provisional":
            verdict = ("PROVISIONAL - a working choice; the user has NOT reviewed it. Ask them to look at it "
                       "the next time they are present")
        else:
            verdict = "NO - do not write chapters yet"
        print("  approved by the user: %s" % verdict)
        if plan.get("confirmed_note"):
            print("  note: %s" % plan["confirmed_note"])
        n = 1
        total = 0
        print("  arc\tchapters\tplanned\twritten\tbeats\ttitle")
        current = None
        for vol in plan.get("volumes") or []:
            for arc in vol.get("arcs") or []:
                cnt = int(arc.get("chapters") or 0)
                first, last = n, n + cnt - 1
                done = sum(1 for k in range(first, last + 1) if k in by_n)
                beats = os.path.exists(os.path.join(project, "plan", "arcs", "%s.md" % arc.get("id")))
                print("  %s\t%d-%d\t%d\t%d\t%s\t%s / %s" % (arc.get("id"), first, last, cnt, done,
                                                           "yes" if beats else "-", vol.get("title", ""), arc.get("title", "")))
                if current is None and done < cnt:
                    current = (arc.get("id"), first + done, last, beats)
                n += cnt
                total += cnt
        tc = plan.get("target_chapters")
        if tc and tc != total:
            problems.append("target_chapters is %s but the arcs add up to %d" % (tc, total))
        carried = {t for vol in plan.get("volumes") or [] for arc in vol.get("arcs") or []
                   for t in arc.get("threads") or []}
        dropped = plan.get("dropped_threads") or {}
        unhoused = [t for t in open_threads(project, "主") if t[0] not in carried and t[0] not in dropped]
        if unhoused:
            problems.append("%d open 主 thread(s) in threads.md that no arc carries and dropped_threads does "
                            "not explain: %s" % (len(unhoused), "; ".join("%s %s" % (i, c[:24]) for i, c in unhoused[:12])))
        if state.get("mode") == "rebuild":
            problems.extend(echo_problems(plan.get("volumes") or []))
        print("  planned: %d chapters, about %s chars" % (total, plan.get("target_chars", "?")))
        if current:
            print("  current arc: %s, next chapter to write: %d (arc ends at %d)%s" %
                  (current[0], current[1], current[2], "" if current[3] else "  - beats for this arc are not written yet"))
        elif total:
            print("  every planned chapter is written")
        for p in problems:
            print("  PROBLEM: " + p)
    else:
        print("  plan.json: -")

    # --- chapters
    print("CHAPTERS WRITTEN")
    if chapters:
        nums = [c["n"] for c in chapters]
        holes = [k for k in range(1, max(nums) + 1) if k not in by_n]
        chars = sum(c["chars"] for c in chapters)
        print("  %d chapters, %d chars (mean %d); last: %04d %s" %
              (len(chapters), chars, chars // len(chapters), nums[-1], chapters[-1]["heading"]))
        if holes:
            print("  PROBLEM: missing chapter numbers: %s" % ", ".join(map(str, holes[:20])))
        if plan and plan.get("target_chapters"):
            print("  progress: %.1f%% of the planned %d chapters" %
                  (100.0 * len(chapters) / plan["target_chapters"], plan["target_chapters"]))
    else:
        print("  none")

    # --- log
    print("NEXT STEP RECORDED")
    print("  %s" % (state.get("next") or "(nothing recorded)"))
    logp = os.path.join(project, "log.md")
    if os.path.exists(logp):
        with open(logp, "r", encoding="utf-8") as fh:
            lines = [ln.rstrip() for ln in fh if ln.strip()]
        print("LAST LOG LINES")
        for ln in lines[-6:]:
            print("  " + ln)


def cmd_set(args):
    state = load_state(args.project)
    for pair in args.pairs:
        if "=" not in pair:
            wnlib.die("expected key=value, got %r" % pair)
        k, v = pair.split("=", 1)
        if v.lower() in ("true", "false"):
            v = v.lower() == "true"
        elif re.fullmatch(r"-?\d+", v):
            v = int(v)
        state[k] = v
    wnlib.save_json(state_path(args.project), state)
    print("state.json updated: " + ", ".join(args.pairs))


def cmd_log(args):
    os.makedirs(args.project, exist_ok=True)
    with open(os.path.join(args.project, "log.md"), "a", encoding="utf-8") as fh:
        fh.write("- %s  %s\n" % (now(), args.text.replace("\n", " ")))
    if args.next is not None:
        state = load_state(args.project)
        state["next"] = args.next
        wnlib.save_json(state_path(args.project), state)
    print("logged")


def cmd_export(args):
    chapters = written_chapters(args.project)
    if not chapters:
        wnlib.die("no chapters written yet")
    lo, hi = wnlib.parse_range(args.range, max(c["n"] for c in chapters))
    out = args.out or os.path.join(args.project, "export.txt")
    with open(out, "w", encoding="utf-8") as fh:
        for c in chapters:
            if lo <= c["n"] <= hi:
                heading, paras = wnlib.read_text_file(c["path"])
                fh.write(heading + "\n\n" + "\n\n".join(paras) + "\n\n\n")
    print("wrote %s" % out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--project", required=True)
    p.add_argument("--mode", required=True)
    p.add_argument("--title")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("status")
    p.add_argument("--project", required=True)
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("set")
    p.add_argument("--project", required=True)
    p.add_argument("pairs", nargs="+")
    p.set_defaults(fn=cmd_set)
    p = sub.add_parser("log")
    p.add_argument("--project", required=True)
    p.add_argument("text")
    p.add_argument("--next")
    p.set_defaults(fn=cmd_log)
    p = sub.add_parser("export")
    p.add_argument("--project", required=True)
    p.add_argument("--out")
    p.add_argument("--range", default="all")
    p.set_defaults(fn=cmd_export)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
