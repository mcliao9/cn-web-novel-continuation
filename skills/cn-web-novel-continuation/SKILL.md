---
name: cn-web-novel-continuation
description: 中文网文 txt 的续写、补完结局、改写和剧情分析。只要用户提到一本中文小说的 txt（给出路径或文件名，或说"全本/txt我有"），并想对它的剧情做任何事，都要先调用本技能，再打开文件。哪怕用户只说一句"接着写"，或者只要估算、不要正文，也一样。常见情况：作者断更或太监了，接着往下写；结局写得赶、草草收尾：先找出从哪一章开始赶，再从那里重写结局；完本后写番外、新篇或续集；"如果当年……"式的 IF 线，从某一章分出去；沿用原作的设定和人物，重新设计剧情；只做分析：判断是完本、烂尾还是断更，估算还剩多少剧情、要多少章多少字，列分卷大纲，整理设定集、人物、势力和伏笔。原因：这类 txt 动辄几百万字、上千章，常是 GBK 编码，直接打开读不完，估算和续写都会失真。本技能会切章、测量节奏，建立带章节出处的设定集，再按原作文风逐章写。你自认为熟悉的名作也要调用，原作细节以文件为准，不凭记忆。不适用于：从零原创的新书或开头、润色用户自己写的章节、翻译、格式转换、写作品简介。
---

# Continuing Chinese web novels

The user is a reader who wants more of a novel they already know well. They will notice a wrong
realm name, a dead character walking around, or a voice that is not the author's. They will also
notice a "continuation" that wraps up a three-million-character story in ten chapters. So the work
rests on four things:

1. **Canon comes from the text, not from memory.** Everything the new chapters rely on is first
   written into a story bible with chapter citations. This matters most for famous novels, where
   half-remembered plot from training data feels like knowledge and is often wrong or from the
   wrong point in the story.
2. **The story gets the length it needs.** Web novels run to millions of characters. How much is
   left is estimated from evidence, proposed to the user, and confirmed before any chapter is
   written. A plan is never compressed to fit a session.
3. **New chapters read like the original.** Voice, pacing, chapter length and title style are
   measured from the source and checked on every chapter.
4. **Everything lives on disk.** The work spans many sessions. Any session, or any other agent, can
   pick it up from the project folder alone.

All new chapters, the bible and the outlines are written in Chinese. Talk to the user in the
language they use.

Paths below are relative to this skill's folder. Scripts need only Python 3.8+ (`python3` or
`python`); run any of them with `-h` for details.

## The six modes

| Mode | Key | The user wants | Canon used |
|---|---|---|---|
| 1 Extend a complete novel | `extend` | new chapters after a real ending: 番外, a new volume, a sequel | the whole novel |
| 2 Fix a rushed ending | `fix-ending` | the story carried from where the rush begins to an ending that feels earned | everything before the rush; the rushed part only as a record of where the author was heading |
| 3 Finish an abandoned novel | `finish` | the rest of the story, to a real ending | the whole file |
| 4 Branch from a point | `branch` | a different story from a chapter the user names; everything after it is discarded | only the text up to that chapter |
| 5 Story bible only | `bible` | the bible, no new chapters | whole novel, or up to a chapter |
| 6 Rebuild from the bible | `rebuild` | a new novel from chapter one with the same world, cast and system but its own plot | the bible's setting, not its timeline |

If the request does not make the mode clear, ask one question that lists the options in the user's
own terms. Do not guess between `extend`, `fix-ending` and `finish`: when the user has not said
whether the novel is complete, rushed or abandoned, run the diagnosis (stage 3) and show them the
evidence. `branch` combines with any novel type. Read `references/modes.md` for what each mode asks
of the user and how it changes the stages.

## Stages

| Stage | extend | fix-ending | finish | branch | bible | rebuild |
|---|---|---|---|---|---|---|
| 0 Open or resume the project | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 1 Settle the mode | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 2 Ingest the file | ✓ | ✓ | ✓ | ✓ then cut | ✓ | ✓ |
| 3 Diagnose the ending | ✓ | ✓ find the rush | ✓ | optional | ✓ short | optional |
| 4 Build the bible | ✓ | ✓ | ✓ | ✓ as of the cut | ✓ ends here | ✓ |
| 5 Estimate length, outline, get approval | ✓ | ✓ | ✓ | ✓ | – | ✓ |
| 6 Write chapters | ✓ | ✓ | ✓ | ✓ | – | ✓ |

### Stage 0. Open or resume the project

One novel, one project folder. Default name `<书名>-project/` in the working directory, unless the
user names a place. Before anything else:

```bash
python3 scripts/progress.py status --project <project>
```

If the folder exists, this prints what is done (ingest, digests, bible files, plan, chapters
written), what is missing, the recorded next step and the last log lines. Continue from there. Do
not redo finished work, and read the files instead of trusting your own recollection of an earlier
session. If the folder is new:

```bash
python3 scripts/progress.py init --project <project> --mode <key> --title <书名>
```

Project layout:

```
<project>/
  state.json  log.md           mode, cut, approvals, next step; dated log
  source/                      ingest output: chapters/00001.txt…, index.json, toc.txt, meta.json,
                               front_matter.txt, afterword.txt, removed_lines.tsv, batches/
  bible/                       digests/bNNN.md, overview.md, characters.md, power-system.md,
                               factions.md, world.md, timeline.md, threads.md, voice.md,
                               style_profile.json, updates.md
  plan/                        diagnosis.md, scope.md, outline.md, plan.json, arcs/<arc-id>.md
  chapters/                    0001.txt, 0002.txt … the new chapters
```

### Stage 1. Settle the mode

See the table above and `references/modes.md`. Record it with `progress.py init` or
`progress.py set --project <project> mode=<key>`.

### Stage 2. Ingest

```bash
python3 scripts/ingest.py <novel.txt> --project <project>
```

The file is too large to read whole, and raw files are messy: mixed encodings (UTF-8, GBK/GB18030,
Big5), a dozen heading styles, chapter numbers that restart in every volume, download-site
banners, watermarks, authors' update notes and requests for votes. `ingest.py` decodes, splits and
cleans, and gives every chapter a running number **seq**. Refer to chapters by seq everywhere
(`c812`); a chapter number alone is ambiguous.

Read its report and `source/meta.json`, and act on the warnings before going on:

- chapter count and median length should look like a web novel (usually 2,000 to 4,000 characters
  per chapter; some authors write 6,000 or more);
- a chapter many times the median means a missed heading; many numbering gaps mean missing
  chapters. Open `source/toc.txt` around the place and tell the user what the file lacks;
- chapters flagged `suspect_foreign` may be text from another novel pasted in by the source site.
  Read them; if they share no names with their neighbours, ignore them and note it in the bible;
- chapters of kind `repeat` carry the text of an earlier chapter under another heading; the real
  text of those chapters is missing from the file. Tell the user;
- `source/afterword.txt` holds the author's afterword and stripped author notes. It is evidence of
  what the author intended. It is not story and not a sample of the narrative voice;
- if the file still carries noise the general rules miss (a site's own watermark, a heading typo
  that hides a chapter), write the fixes into a small JSON file and ingest again with
  `--rules <file>` (format in `ingest.py`'s `load_rules`). Do this before building the bible:
  re-ingesting later renumbers chapters and breaks every citation.

For `branch`, and for `bible` "as of" a chapter, locate the chapter and seal what follows:

```bash
python3 scripts/chapters.py locate --project <project> --vol 12 --num 30    # or --title / --grep
python3 scripts/chapters.py cut    --project <project> --at <seq>
```

`locate` searches forward and stops at the first match, so finding the point never shows you a
later chapter; `find` and `toc` list the whole book and are for after the cut. `cut` moves every
later chapter into `source/after_cut.zip`. Never open that archive, and do not
read the original .txt again after the cut. Only `leakcheck.py` touches it. Confirm the cut with
the user by showing the heading and closing lines of the last kept chapter.

### Stage 3. Diagnose the ending

Read `references/diagnosis.md`. Classify the novel as **complete**, **rushed** or **abandoned**,
with evidence from `meta.json`, `afterword.txt`, `style.py pacing` and the bible's thread ledger,
and for a rushed novel propose the chapter where the rush begins. Judge against the genre's
contract: a 男频 novel is complete when the protagonist has reached the top of the ladder the text
names and beaten the final antagonist, not when the author says it is. Afterwords and notes to
readers are outside the story; they explain why the author stopped, they do not decide the verdict.
Write `plan/diagnosis.md`, show the user the verdict and the evidence, and let them confirm or correct it. The verdict needs the
digests of at least the last quarter of the book, so stages 3 and 4 overlap: draft it early, settle
it once the thread ledger exists.

### Stage 4. Build the story bible

Read `references/bible.md` before starting. In short:

```bash
python3 scripts/chapters.py batches --project <project> --chars 50000
python3 scripts/style.py profile --project <project>
```

1. **Digest every batch.** Read `source/batches/bNNN.txt`, write `bible/digests/bNNN.md` from the
   template: events, character changes, power system, factions and places, foreshadowing planted
   and paid off, time and numbers, arc position, voice notes. Every item carries a citation.
   With subagents, hand each one a few batches and the template and let them run in parallel; the
   digests are independent. Without subagents, do one batch at a time and write each digest before
   reading the next batch. Either way the digests on disk are the memory, so the work can stop and
   resume at any batch.
2. **Fold digests into the bible files** every eight to twelve digests or at volume boundaries,
   so no step ever has to hold the whole novel.
3. **Write `voice.md`** from the style profile and from reading several full chapters of the late
   part of the book.
4. **Write `issues.md`**: contradictions inside the novel, defects of this copy (missing chapters,
   pasted-in text, stretches with stripped punctuation), what the author's notes say about his plans,
   and questions for the user with the choice made for now.
5. **Spot-check.** Pick fifteen to twenty entries across the bible files and verify each against
   the source with `chapters.py find --grep` or `chapters.py term`, then run
   `python3 scripts/bible_check.py --project <project>` for every quotation and citation. Fix what is
   wrong and look for the same kind of error nearby.

Skipping the middle of a long novel is tempting and wrong for these modes: foreshadowing planted in
chapter 300 and still unpaid at chapter 2,000 is exactly what an ending has to pick up. If the user
wants a cheaper pass, say what a partial read will miss and let them choose.

For `bible` mode, stop here and present the bible: where the files are, a one-page summary, the
open-thread ledger, and anything uncertain.

### Stage 5. Estimate the length, outline, get approval

Read `references/planning.md`. Before writing any chapter:

1. Estimate how much story remains from the evidence: open threads and unpaid foreshadowing, how far
   the protagonist is from the top of the power system and how many chapters the original spent per
   step, unresolved factions and enemies, places promised but not reached, and how many chapters the
   original gives an arc of each weight.
2. Write `plan/scope.md`: a recommended size in chapters and characters with the reasoning, plus
   one smaller and one larger alternative and what each would cost the story.
3. Write `plan/outline.md` (whole story by volume and arc, each arc with a chapter count and the
   threads it carries) and `plan/plan.json` (the same structure for `progress.py`).
4. Show the user the proposal and wait for their answer. Record it:
   `progress.py set --project <project> scope_confirmed=true` and `"confirmed": true` in plan.json.
   If the user has told you to go ahead without them, set `"confirmed": "provisional"` instead, write
   down what you assumed, and ask them to review the plan the next time they are present. A general
   instruction to proceed is never the user's approval of a plan they have not seen.

For a rushed or abandoned novel the default is the complete remainder of the story, to the genre's
ending (the summit and the final antagonist), often hundreds of chapters. If the author stopped
short of that, the remaining ranks are part of the remainder, usually the largest part. When the
protagonist already tops the home world and the text names a world beyond it, the ascension is a
midpoint: the higher world gets volumes. `branch` and `rebuild` end at the genre's ending too, and
`extend` gives its new story its own summit; propose a real scale (a volume, a sequel), not an
epilogue. An ending that closes every thread in a handful of chapters is a second rushed ending.

Before showing the plan, check it against itself: outline, `plan.json` and arc files agree; every
open 主 thread is carried by an arc or dropped with a reason (`progress.py status` lists the ones
that are not); in `rebuild` and `branch` every changed role is declared; arcs do not keep turning
on the same device (`devices.py plan`). Then check it against canon: every existing character the
outline brings on stage is looked up in the source (alive, dead, sealed, where). In `rebuild`, each volume lists the original volumes it `echoes`, and
`progress.py status` flags stretches that walk through the original in order.

Detail the plan on a rolling basis: every volume and arc is outlined up front, but chapter-by-chapter
beats (`plan/arcs/<arc-id>.md`) are written only for the arc about to be written and the one after.

### Stage 6. Write

Read `references/writing.md`. Each session:

1. `progress.py status`, then load what the next chapters need: `voice.md`, the current arc's beats,
   the bible sections for the characters, powers and places involved, `bible/updates.md`, and the
   last two or three chapters in full (the original's last chapters on the first session, your own
   after that) so the voice is in your ear.
2. Write one chapter at a time to `chapters/NNNN.txt`: heading line in the original's pattern, blank
   line, body. Plain text, no Markdown. One chapter covers its own beats and nothing from the next.
3. Check it, and fix what the checks find:
   ```bash
   python3 scripts/style.py check --project <project> chapters/NNNN.txt …  # --reference early for rebuilds
   python3 scripts/chapters.py address --project <project> chapters/NNNN.txt
   python3 scripts/devices.py check --project <project> chapters/NNNN.txt …   # last three or four together
   python3 scripts/leakcheck.py --project <project> chapters/NNNN.txt     # only after a cut
   ```
   Give `style.py check` the last three or four chapters together: besides each chapter it checks
   the batch as a whole (chapters that each pass but all run short, or all sit below the original's
   range on one measure, are drifting together). Aim chapter length at the original's median.
   Then the canon check (`references/writing.md`): search the source for every specific the chapter
   uses that the bible does not cite (names of techniques and artefacts, the rules and numbers of the
   power system, how someone looks, how two people address each other in their own words, how a
   character knows what he says). Summaries drop details, and
   these are the errors a reader of the original catches first.
4. Add the new canon this chapter created (names, ranks, deaths, promises, numbers) to
   `bible/updates.md` with `[nNNNN]` citations, and log progress:
   `progress.py log --project <project> "wrote 0012-0015" --next "0016: beats 3-4 of V1A2"`.
5. At the end of each arc: run `devices.py book` over everything written so far and fix the
   habits it finds, fold `updates.md` into the bible files, update the thread ledger, reread the arc
   for contradictions and drift (keep the old version of any chapter you revise in `chapters/.rev/`),
   write beats for the next arc.

**Stopping.** When the session cannot hold more (context filling up, the user's limit, a batch of
chapters delivered), stop at a chapter boundary, log the next step, and tell the user where things
stand: chapters written, share of the plan, what comes next. Never speed the plot up to reach an
ending in this session. The plan decides when the story ends.

## Rules that hold in every mode

- **Cite or do not claim.** Bible entries cite source chapters as `[c123]` or `[c120-c131]`, and new
  chapters as `[n0012]`. If you cannot find where a fact comes from, it does not go in the bible.
- **The author's notes are not the story.** Afterwords, 完本感言 and notes to readers are evidence of
  intent. They never make a book complete, never set where a continuation ends, and never count as
  canon.
- **The bible outranks memory.** If you "remember" something about a famous novel that the bible
  does not contain, verify it in the text (`chapters.py find --grep`) or leave it out. After a cut,
  treat your own memory of later events as sealed too.
- **Respect the power system.** Ranks, their order, what each can do and what things cost are fixed
  by the bible. The protagonist advances at the original's rate. New ranks or rules are allowed only
  where the original left room, and are added to the bible when introduced.
- **Scenes, not summary.** The original spends chapters on a fight, a negotiation, a breakthrough.
  So does the continuation. Time skips appear only where the original would use one, at about the
  original's frequency.
- **No crutch props.** Ledgers, registers, contracts, lists, exact counts, shared meals: a long
  continuation drifts into using the same few for every debt, proof and feeling. Use them at the
  original's rate and no more, show the rest through what people do, and count with `devices.py`
  (`references/writing.md`, "Recurring devices"). Never put a prop on a schedule in a brief.
- **Do not paste the source.** Outside the project folder (in chat, in summaries) quote the original
  only in short phrases. The novel is someone's copyrighted work and the user already has the file.
- **Tell the user what is uncertain.** Gaps in the file, contradictions inside the original, guesses
  about author intent, and anything the checks flagged that you chose to keep.

## Scripts

| Script | Use |
|---|---|
| `scripts/ingest.py` | raw .txt → clean chapters with seq numbers, index, ending evidence, warnings |
| `scripts/chapters.py` | `toc`, `find` (by number, title or text, with citations), `locate` (first match only, for branch points), `address` (forms of address the source never uses), `term` (first and last occurrence), `batches`, `cut` |
| `scripts/style.py` | `profile` (voice numbers), `pacing` (windows along the book, per-volume lengths), `check` (new chapters against the profile, one by one and as a batch; chapter length against the original's p10–p90; `--reference early` for rebuilds, `recent` when the author changed format at the end) |
| `scripts/devices.py` | props and plot devices used far more than in the original: `plan` (beats and outline, before writing), `check` (a batch of chapters), `book` (everything so far, chapter endings, and an open search for new habits) |
| `scripts/leakcheck.py` | after a cut: strings in new chapters that exist only in the sealed part, strongest first |
| `scripts/bible_check.py` | quotations in the bible and plan files that are not verbatim at their citation or come from the afterword; citations outside the source |
| `scripts/progress.py` | `init`, `status` (including open 主 threads no arc carries, and in `rebuild` volumes that retrace the original in order), `set`, `log`, `export` (join new chapters into one .txt) |

## Reference files

| File | Read it when |
|---|---|
| `references/modes.md` | settling the mode, and again when planning: what each mode asks, keeps and changes |
| `references/diagnosis.md` | judging complete / rushed / abandoned, and finding where a rush begins |
| `references/bible.md` | digesting batches, folding, writing voice.md, spot-checking; all templates |
| `references/planning.md` | estimating remaining length, the scope proposal, outline levels, plan.json |
| `references/writing.md` | writing and checking chapters, avoiding recurring devices, updating the bible, ending a session |
