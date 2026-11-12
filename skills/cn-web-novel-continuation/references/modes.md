# The six modes

Contents: choosing a mode · 1 extend · 2 fix-ending · 3 finish · 4 branch · 5 bible · 6 rebuild ·
questions worth asking once

## Choosing a mode

Listen for what the reader is missing.

| The user says something like | Mode |
|---|---|
| 完结了但还想看、写个后传/番外/第二部、结局之后发生了什么 | `extend` |
| 烂尾、结局太仓促、后面崩了、重写结局、作者草草收尾 | `fix-ending` |
| 太监了、断更、没写完、未完待续、帮我写完 | `finish` |
| 从第N章开始改、如果当时……会怎样、IF线、我不喜欢后面的走向 | `branch` |
| 整理设定、人物关系、境界体系、伏笔清单、设定集 | `bible` |
| 同一个世界观重新写、重开、换个剧情重写整本 | `rebuild` |
| 接着写、续写 (nothing else) | unclear: diagnose, then ask |

When it is unclear, ask once, with the choices spelled out. For example: "这本书我可以 ①接着原结局
往后写新篇章 ②从结局开始仓促的地方重写出一个完整结局 ③从你指定的某一章开始写一条不同的故事线
④只整理设定集 ⑤用同样的设定从头重写。你想要哪一种？" If the answer depends on whether the novel is
complete, rushed or abandoned and the user has not said, run the diagnosis and bring the evidence
with the question.

A request can combine modes ("先整理设定集，再从第300章开始改写"). Do them in order in one project
when the canon is the same; use a second project folder when the canon differs (a cut changes the
canon).

## 1 Extend a complete novel (`extend`)

The story is finished and the reader wants to stay in the world.

- **Canon**: the whole novel, ending included. The ending stands. Do not undo it to create conflict
  (no "it was all a dream", no quietly resurrecting the final villain).
- **Diagnosis**: confirm it really is complete by the genre's contract (`diagnosis.md`): the
  protagonist at the summit, the final antagonist beaten. If he ends below the top the text names,
  tell the user and offer `fix-ending` instead, whatever the afterword says.
- **What to build on**: hooks the author left on purpose (a higher realm named in the last chapter, a
  sequel teaser, a character who walked away), loose threads in the ledger, regions of the world
  that were named and never visited, the next generation, the cost of the ending for those who
  survived it.
- **The ceiling problem**: the protagonist often ends at the top of the power system. Raise stakes
  the way this author raises them. Many web novels "换地图" (a wider world where the old top is the
  new bottom), and the original shows how its author does that, how often, and what carries over.
  A threat that ignores the established ladder cheapens the original.
- **Scale**: propose three sizes with a premise for each: a 番外 collection (ten to thirty
  chapters), one new volume at the original's typical volume length, a sequel-length story. Recommend
  the one the material supports. Never default to a short epilogue.
- **Numbering**: continue after the last chapter in the original's scheme, usually as a new volume.

## 2 Fix a rushed ending (`fix-ending`)

The author did end the book, but the ending is compressed (realms jumped, enemies dismissed in a
paragraph, threads closed in one line or forgotten), or it stops early, short of the summit the
genre promises.

- **Find the rush point** R (see `diagnosis.md`). Offer one to three candidate chapters with evidence
  and a recommendation. The user picks.
- **The destination** is the genre's contract by default: the protagonist reaches the top of the
  ladder the text names and defeats the final antagonist (`diagnosis.md`, "What a finished web novel
  owes its reader"). If the author stopped below that (the afterword says he will not write the last
  rank, say), the continuation goes on to it. Offer the author's own stopping point as the
  alternative, never as the default.
- **Ask what the rushed part is worth to them**, because readers differ:
  - *Use it as waypoints* (default). The outcomes in the rushed part become waypoints on the way to
    the destination. The new text reaches them at full length, in scenes, and may add what the rush
    skipped. Do not seal the rushed part. Digest it into `bible/rushed-part.md`: what happens, what
    was compressed and by how much, which threads were closed in a sentence, which were never
    closed.
  - *Only the story before the rush counts*. Then this is a `branch` at R: cut and seal.
- **Canon**: everything up to R is hard canon. Under "waypoints", the rushed part is intent, not
  text: the new chapters replace it, so they may reorder and expand it, but if they depart from one
  of its outcomes, say so in the outline and let the user approve. Statements in the afterword are
  never canon.
- **Length**: the complete remainder. What the author covered in the rushed stretch is usually worth
  several full volumes at the original's pace. Size it from the thread ledger and the power ladder
  (`planning.md`), not from the length of the rushed part.
- **Numbering**: continue from R; the new chapters stand in for the original ones after R.

## 3 Finish an abandoned novel (`finish`)

The file just stops.

- **Check the file first.** A novel that stops may be abandoned, or the user's copy may be
  incomplete (a scrape cut off, chapters withheld by the site). If the last chapter ends mid-arc
  with no author note and the book is known to be longer, say so and ask whether they have a fuller
  file.
- **Canon**: everything in the file. The last chapters of an abandoned novel are often where the
  author was losing interest (shorter chapters, a new sub-plot started on a whim). If the final
  stretch opens something that fits badly, say so and ask whether to carry it or close it quickly.
- **Author intent**: read `afterword.txt` and `removed_lines.tsv` for notes about plans ("下一卷是…",
  "本书大概还有…"). They are evidence for the outline, not canon.
- **Length**: the complete remainder to a real ending, which by default is the genre's contract
  (the summit and the final antagonist; `diagnosis.md`). An abandoned novel is usually far from its
  end; hundreds of chapters is normal. Size it from evidence (`planning.md`).
- **Numbering**: continue from the last chapter.

## 4 Branch from a point (`branch`)

The user names a point; the story after it is thrown away and a different one is written.

- **Pin the point to a seq.** The user may give a chapter number (ambiguous when numbers restart per
  volume), a title, or an event ("主角拜师之前", "某角色牺牲之前"). Use `chapters.py locate` with `--vol/--num/--title/
  --grep`: it searches from the start of the book forward and stops at the first match, so you do
  not read later chapters while looking. If the first match is not the right one, run it again with
  `--after <seq>`. Show the user the heading and closing lines of the last
  kept chapter and get a yes.
- **Seal the rest**: `chapters.py cut --at <seq>`. From then on the project contains only pre-cut
  text. Do not open `after_cut.zip` or the original file.
- **Build the bible from the cut project only.** If a full-novel bible already exists somewhere, do
  not copy its files: they describe the future. Digests of batches that end at or before the cut may
  be reused if the batch boundaries match; fold them afresh.
- **Your own memory is a leak source** for well-known novels. Later arcs, later names, who dies, the
  final villain's identity: if it is not in the cut bible, it does not exist. `leakcheck.py` catches
  names and terms; it cannot catch a plot you re-create in other words, so check the outline against
  this rule yourself. Run it on the plan as well as on chapters (`leakcheck.py --project <project>
  plan/outline.md plan/arcs/*.md`): a leak in the outline becomes a leak in every chapter.
- **Ask what changes.** Either the user states the divergence ("她没有死", "主角拒绝了那个宗门") or you
  propose three different premises, each with its first consequences. The branch should become its
  own story, not the original with one scene altered: follow the consequences honestly.
- **Scale**: propose it like any other story, from the threads open at the cut plus those the
  divergence creates. Size it from the cut text only: the ingest report and `cut` show how many
  chapters the whole book had, and that number belongs to the discarded story. It runs to the genre's ending (the summit the cut text names, the final
  antagonist beaten), not to a softer stop because the road is new.
- **Numbering**: continue from the cut chapter.

## 5 Story bible only (`bible`)

- Run stages 0 to 4. Ask whether the bible should cover the whole novel or be "as of" a chapter
  (useful for readers who are mid-book, and required before a later `branch`). For "as of", cut
  first.
- Include a short diagnosis (complete / rushed / abandoned with evidence), because the open-thread
  ledger and the diagnosis inform each other.
- Deliver: the files under `bible/`, a one-page summary in chat (premise, where the story stands,
  the power ladder in one line, the five to ten most important open threads, voice in three
  sentences), and what is uncertain.
- Offer nothing further unless asked; the user wanted the bible.

## 6 Rebuild from the bible (`rebuild`)

A new novel from chapter one that shares the setting and not the plot.

- **Canon is the setting**: the world and its rules, the power system, the factions as they stand at
  the chosen starting moment, the cast with their natures, histories before that moment, and
  relationships. The original's sequence of events is not canon. It is the thing to avoid retracing.
- **Decide the starting moment** with the user: the same opening situation (same day one, different
  choices), or a different entry point (another character's view, an earlier or later era).
- **Write `plan/rebuild-premise.md`**: what is kept, what is changed, and a table with two columns,
  the original's spine by volume and the new spine by volume, so the difference is visible.
  Departures should come from causes inside the world (a different choice, a meeting that happens
  earlier, an enemy who moves first), not from swapping names on the same beats. Add a second table
  of every character whose role changes (ally to enemy, dead to alive, minor to major), with the
  cause.
- **Ending**: the genre's contract, as in every mode: the top rank the text names and the final
  antagonist, even if the original author stopped below it.
- **Consistency test**: a reader of the original should recognise every rule and every character,
  and should not be able to predict the plot. This holds for every volume, not only the opening:
  later volumes are where a rebuild drifts back onto the original's rails (the same journey to the
  same places in the same order, once the new opening has played out). Go through the spine table
  volume by volume before presenting it; where a stretch of the new spine matches the original's
  events in order, redesign that stretch from the new causes the earlier volumes set up. Settings and
  set pieces count as events: the same ruins explored, the same campaign fought, the same
  breakthroughs in the same sequence are a retrace even under a new villain line. Record what each
  volume reuses in its `echoes` list in `plan.json` and let `progress.py status` check the order
  (`planning.md`, "check the plan against the original's order"). A self-check written as prose ("no
  volume retraces the original") is not a check.
- **Length**: a full novel, by default near the original's length. Outline every volume, detail the
  first, and write from 第一章 in the original's heading pattern.
- **Voice**: the original author's, as in every other mode.

## Questions worth asking once

Ask only what changes the work, in one message, after you have looked at the file:

- which mode (if unclear), and for `branch` the point and the change;
- for `fix-ending` and `finish`, where the story should end: the genre's summit (default) or the
  author's own stopping point, and whether the rushed part is kept as waypoints;
- anything the user wants to see or never see (a pairing, a character's fate, tone);
- how they want delivery: how many chapters per session, and whether to pause for review after the
  outline, after the first few chapters, or only at arc ends.

Size and outline are asked later, with the proposal in hand (stage 5).
