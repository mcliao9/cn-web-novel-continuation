# Writing the chapters

Contents: before a session · writing one chapter · what makes it read like the original · recurring
devices · pacing · checks · updating the bible · the end of an arc · ending a session · the last chapters of the story

## Before a session

1. `python3 scripts/progress.py status --project <project>`. It names the current arc and the next
   chapter number. Trust it over your memory.
2. Make sure the plan is confirmed (`plan.json` → `"confirmed": true`). If not, go back to stage 5.
3. Make sure the current arc has beats in `plan/arcs/<arc-id>.md`. If not, write them first.
4. Load only what the next chapters need:
   - `bible/voice.md`, whole;
   - the beats for the next few chapters;
   - bible entries for the characters, powers, places and threads in those beats;
   - `bible/updates.md` (canon the new chapters have added and not yet folded in);
   - the last two or three chapters in full. On the first session these are the original's final
     chapters before the continuation point (`source/chapters/`); afterwards, your own. Reading them
     is how the voice and the exact state of the scene get into your head. A summary does not do
     this.

## Writing one chapter

File `chapters/NNNN.txt`, numbered from 0001 in the order written. Plain UTF-8 text:

```
第三十集 第1章 章名

正文第一段。
正文第二段。
```

- **Heading** in the original's pattern, continuing its numbering (see `voice.md` and
  `plan.json` → `first_heading`). If numbers restart per volume in the original, they do here.
  No update notes, no "（未完待续）", no author's asides.
- **One paragraph per line**, as in `source/chapters/`. If the original marks scene breaks with a
  line such as `******`, use the same marker in the same way.
- **Length** at the original's median, inside its usual range. Aim at the median itself, not the
  edge of the range: continuations tend to come out 5–10% short of it, chapter after chapter, and a
  book of slightly thin chapters reads as a thinner book. Do not pad a thin chapter with description;
  give it another scene from the beats, or rethink the beats.
- **Cover this chapter's beats and stop.** If the scene wants more room than planned, let it run
  into the next chapter and move the beats down. Do not shorten the scene to stay on schedule, and
  do not borrow the next chapter's events to fill space.

Write the chapter in one piece, then read it once as the reader would before running the checks.

## What makes it read like the original

`voice.md` holds the specifics for this book. In general:

- **Stay inside the author's range.** Sentence length, paragraph length, how much is dialogue, how
  often a one-line paragraph lands a beat, which words carry emphasis. If the author is plain, be
  plain. Most web-novel prose is fast, concrete and unadorned, and literary polish is the commonest
  way a continuation gives itself away.
- **Use the author's furniture.** The same dialogue tags, the same way of rendering thought, the
  same sound effects, the same forms of address between the same people.
- **Characters speak as themselves.** Check `characters.md` for how each one talks and whom they
  call what. A character's voice drifting toward the narrator's is the second commonest giveaway.
- **Names follow the world's conventions.** New people, places, techniques and treasures should
  sound like the ones the author coined. Look at a dozen of the original's before inventing.
- **Keep the genre's pleasures.** If the book runs on 扮猪吃老虎, 打脸, 升级 and 奇遇, on careful
  resource arithmetic, or on comic banter, the continuation delivers those at the same rhythm. The
  reader came back for them.
- **Do not improve the author.** No added themes, no modern commentary, no fixing the author's
  tastes. Do not copy scrape damage either (pinyin substitutions, site ads).
- **Do not reuse the original's sentences.** Match the manner; do not transplant passages.

## Recurring devices

The commonest tic of a long continuation is not a phrase but a crutch: the same kind of object or
gesture doing the emotional or logical work in scene after scene. The usual one is the written record.
Someone notes it down, a name goes into a register, a debt is entered in a ledger, a line on a page
closes the chapter. Others are the meal or cup of wine that stands for friendship, the exact count
(整整, 足足, 一个不少), the hand gesture that stands for a feeling, the long silent look.

- **Let people carry it.** Trust shows in who turns his back to whom; grief in what someone does next;
  a promise in its being kept, at a price, on the page; proof in a witness, a slip of the tongue, a
  fight that only one person could have fought that way. Restraint means fewer words about the feeling.
  It does not mean moving the feeling into a notebook.
- **Your bookkeeping is not theirs.** You track promises, numbers and debts in the bible so the story
  agrees with itself. The characters have no such duty. They remember, forget, guess, and say "差不多".
  A number goes in when the scene turns on it.
- **Vary the close.** End on what this author ends on: danger, an arrival, a blow landing, a line of
  dialogue, a decision. Two neighbouring chapters do not end on the same kind of thing, and a chapter
  does not end on an inscription or an entry unless its content is the shock.
- **Once planted, spend it.** A record that matters appears when it is made and when it pays off, not in
  every chapter between.
- **What the original loves is allowed**, at the original's rate. A hero who haggles over every coin
  should go on haggling.

`devices.py` (see Checks) counts these against the source.

## Pacing

Compression rarely looks like a decision. It looks like one reasonable sentence: "三年后，他已是
……". Watch for it.

- **A scene has a place, people present, and something that changes.** If a paragraph covers weeks,
  several locations, or the outcome of a conflict, it is summary. The original uses summary for
  travel and routine training; follow its habits and its frequency (the profile reports time-skip
  phrases per 10,000 characters).
- **Earned outcomes.** A breakthrough, a victory, a reconciliation or a death needs build-up in
  earlier chapters and room in its own. Nothing the story has been promising happens off-page.
- **One major thread per climax.** Two long-running threads resolved in one chapter means one of
  them was cheated. The outline gives each its own arc; keep to it.
- **Aftermath is part of the arc.** Web novels spend chapters on consequences: rewards counted,
  news spreading, rivals reacting, a quiet moment with family. Skipping that is how an ending starts
  to feel rushed.
- **Advancement at the original's rate.** Compare with the progress table in `power-system.md`. A
  rank gained faster than any rank in the original needs a reason the original would accept.
- **New complications are allowed and needed.** Hundreds of chapters cannot be filled by paying off
  old threads alone. Open new ones the way the author does, record them in `threads.md`, and close
  them.
- **Keep the stakes the author set.** A blood feud, a vow of revenge, an enemy sect that wronged
  the hero: the reader is waiting for it to be paid in full. Do not soften it into a reconciliation,
  let the enemy die off-page, or forgive on the hero's behalf unless the source has prepared that
  turn. Defusing a set-up conflict is compression of another kind.

## Checks

After each chapter (or each small batch):

```bash
python3 scripts/style.py check --project <project> chapters/0012.txt chapters/0013.txt
python3 scripts/devices.py check --project <project> chapters/0010.txt … chapters/0013.txt
python3 scripts/leakcheck.py --project <project> chapters/0012.txt chapters/0013.txt   # after a cut
```

`style.py check` names measures outside the range the original itself keeps: length, paragraph and
sentence length, share of dialogue, exclamation habit, time-skip and summary phrases, heading
pattern, Markdown markup. One flag on one chapter can be fine (the original has outliers too; say a
chapter is one long duel). The same flag on several chapters in a row is drift: fix the chapters and
reread `voice.md`. The check also looks at a batch as a whole: chapters that each pass but all sit
below the original's usual range on the same measure (every chapter's sentences shorter than its
10th percentile, say), or that average under 95% of its median length, are drifting together, and it
says so.

If the check notes that the original's last chapters changed format (an author who starts merging
chapters near the end, so lengths triple), decide which format the new chapters follow. Chapters
that continue straight after them use `--reference recent`. Chapters that replace a rushed ending
keep the default, because the rushed chapters are not the model.

`devices.py check` takes the last three or four chapters together and names each family of props and
devices that runs above anything the original does over the same length, or that closes too many of
them. A flag on one batch is a question, not an error: about three in ten of an original's own batches
get one. The same family flagged in two batches running is a habit: rework those scenes ("Recurring
devices" above). `style.py` cannot see any of this. A book can pass every style measure while a third
of its chapters turn on a ledger.

`leakcheck.py` lists strings in the new chapters that never occur before the cut and occur
repeatedly after it. A name, place, technique or rank on that list must go. An everyday word that
happened not to appear earlier can stay.

The scripts measure surface. Then check substance yourself, against the bible, not from memory:

- Is everyone in the chapter alive, where they should be, at the rank they hold?
- Does every ability used exist, belong to the user, and cost what it costs?
- Do numbers agree with earlier ones (ages, years elapsed, distances, counts)?
- Does anyone know something they have not learned yet?
- Did the chapter contradict `updates.md` or an earlier new chapter?

### Canon check: search the text for every specific

The bible is a summary, and summaries drop details. Most errors readers catch in a continuation are
specifics the bible did not hold, filled in from plausibility: the name of the protagonist's
signature technique, what a named beast or deity looks like, what an existing character looks like,
how two sect members address each other, whether a character could know what he just said. Before a chapter is finished, list every
such specific in it and check each one in the source, unless the bible entry you used cites it:

```bash
python3 scripts/chapters.py find --project <project> --grep "<招式名>" --max 10
python3 scripts/chapters.py term --project <project> <人名> <地名> <外形关键词>
```

`find` lists the chapters where a string occurs, with the matching lines; `term` shows where each
term first and last occurs, which tells you whether it exists at all and what state it was last in.

- **Named things**: techniques, artefacts, places, ranks, titles. The name must exist and belong to
  whoever uses it in your chapter.
- **Rules of the power system**: when a chapter uses a mechanic (what a technique costs, how long
  its after-effects last, what a breakthrough requires, what can and cannot be done at a rank), find
  the passage that states it and follow the numbers. A rule half-remembered (a cost the source sets in
  days written as months, a side effect moved from the user to the target, a limit for one rank
  applied a rank early) is a canon error even when every name is right.
- **Appearances and forms**: before describing how a character, a beast or a transformed body looks,
  search for an existing description. If one exists, use it.
- **Forms of address and seniority** (称呼, 辈分): how these two people address each other in the
  source, which generation a name marks. Take the exact form from the speaker's own lines, character
  for character: a character of the name swapped for a homophone, or 叔 where the speaker always says 爷爷,
  reads as a different person.
  This holds in narration and inner thoughts as well as in dialogue. `chapters.py address --project
  <project> chapters/0012.txt` lists every named form of address in the chapter that the source never
  uses; each one for an existing character is a mistake until the source shows otherwise.
- **Knowledge**: when a character states a fact, find the scene where he witnessed it or was told
  it. Facts the narrator showed only to the reader, or only in another character's private thoughts,
  are not his to know.
- **"New" things**: before writing anything into `updates.md` as newly invented, search for it.
  Something you thought you were inventing may already exist with different details.

Fix what fails. When you used a fact the bible lacked, add it to the bible with its citation, so the
next chapter does not have to search again.

## Updating the bible

After each chapter, append its new canon to `bible/updates.md`, one line per fact, cited `[nNNNN]`:
new names, rank changes, deaths, injuries, items gained or lost, promises, revelations, elapsed
time, threads opened or closed. If the chapter added nothing, write nothing. Then:

```bash
python3 scripts/progress.py log --project <project> "wrote 0012-0013 (V1A2)" --next "0014: beats for 第31章; 某某 arrives"
```

## The end of an arc

1. Fold `updates.md` into the bible files and empty it. Update `threads.md`: closed threads get
   their citation, new threads get an ID.
2. Reread the arc's chapters in order, once, for contradictions, repeated phrasing, and drift from
   the voice. Compare the last chapters with `voice.md` as strictly as the first. Before changing a
   finished chapter, keep the old version (`chapters/.rev/0016.v1.txt`; the next one is `.v2`) and
   log what changed and why, so the user can see the revision and undo it.
3. Run `python3 scripts/devices.py book --project <project>` on everything written so far, not only the
   arc. A habit is invisible from inside one arc, and more so when different agents wrote different
   arcs. It shows each family stretch by stretch, how chapters end compared with the original, and a
   list of expressions far commoner than in the source, found without a word list. Read that list:
   names and places are expected, a gesture or stock phrase in a fifth of the chapters is not. Fix the
   worst chapters, lower the ceiling in the next arc's beats, and add any new habit as a family in
   `plan/devices.json` so that `check` watches it. Tell the user about a habit that runs through the
   book; do not leave it for them to find.
4. Compare chapters written with chapters planned for the arc (`progress.py status`). Far fewer
   means compression; find where scenes became summary.
5. Write beats for the next arc. If the story has shifted, adjust the outline (see `planning.md`,
   "Changing the plan later"). Then run `devices.py plan` on them.
6. Tell the user the arc is done and where the plan stands, if they asked to review at arc ends.

## Ending a session

Stop at a chapter boundary when context is running low, the agreed number of chapters is delivered,
or the arc is complete. Before stopping:

- every finished chapter is saved, checked, and reflected in `updates.md`;
- `progress.py log … --next …` records exactly where to resume, including anything half-decided
  ("第34章的对手名字还没定");
- the user gets a short report: chapters written this session and their numbers, total against the
  plan, anything the checks flagged that you kept, what comes next.

If the session cannot reach the point you hoped, the answer is always to stop earlier, never to
write faster. A half-written chapter is deleted or finished, not left as a file.

## The last chapters of the story

The ending is where the pull to compress is strongest, and where it does most harm.

- The ending is the genre's ending in every mode, `rebuild` and `branch` included: the protagonist
  at the top rank the text names, the final antagonist beaten on the page (`diagnosis.md`).
- The final arc is planned at least as large as the original's largest arcs, and written at the
  same pace as chapter one of the continuation.
- Each major thread is resolved in scenes, in its own space, before the last chapter. The last
  chapter is not a list of fates.
- The final confrontation gets its build-up, its reversals and its cost.
- Aftermath gets chapters: what the world looks like now, what became of the people the reader cares
  about, shown in scenes. If the original author closes books with an epilogue set years later or a
  quiet family scene, close this one in that manner.
- Open `threads.md` one last time. Every thread of weight 主 or 次 is closed with a citation, or
  left open on purpose with a reason you can state to the user.
