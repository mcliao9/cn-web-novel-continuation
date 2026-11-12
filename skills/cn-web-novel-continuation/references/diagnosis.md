# Diagnosing the ending

Three verdicts: **complete**, **rushed** (烂尾: it ends, but in a hurry), **abandoned** (太监: it
stops). The verdict decides the mode and the size of the job, so it rests on evidence the user can
check, and the user has the last word. Readers disagree about endings; your job is to lay out what
the text shows, measured against what the genre promises.

## What a finished web novel owes its reader

Readers judge an ending by the genre's contract, not by the author's explanation. Know the contract
before weighing any evidence.

- **男频** (玄幻, 仙侠, 修真, 高武, 武侠, 都市异能, 系统, 游戏, 星际, most 科幻): the protagonist reaches the
  top of the power system the book has set up and defeats the final antagonist; the world's central
  conflict is settled; he ends unchallenged (无敌于世). "The top" is the highest rank the text names,
  including ranks that are only mentioned and never shown. A book that stops one or more ranks short
  of it, or leaves the final enemy standing, has not delivered the contract.
- **科技 / 文明 novels**: the same shape at the scale of a civilisation: the top tier of civilisation the
  book names, and the rival powers it set up dealt with.
- **都市 without a ladder** (商战, 重生, 职场): the goal the opening sets (wealth, a rival crushed, a
  family saved, a woman won) achieved and no longer contested.
- **女频**: the central relationship resolved (a happy ending unless the book has been plainly heading
  elsewhere), the main antagonist dealt with, the heroine's own goal achieved.

The contract is a default, not a law. Some books set a different promise early and keep it (a
protagonist who only wants to protect his hometown). If the text did that, say so with citations.
If the user's view differs from the contract, the user's view wins.

**The author's words are not part of the story.** Afterwords, 完本感言, notes at chapter ends and
promises in update notes ("最后一个境界就不写了", "这本书到这里最合适") sit outside the novel. They are
evidence of why the author stopped and what he had planned, and they can name destinations the
text never reached. They never make a book complete, and they never set the endpoint of a
continuation by default.

## Evidence, cheapest first

1. **`source/meta.json` → `ending`**
   - `end_marker`: "（全书完）", "大结局" in the last heading, and the like.
   - `weixu_marker_in_last_chapter` with `weixu_marker_share_of_chapters`: "未完待续" at the end of
     the last chapter means something only if most chapters do not carry it. Some sites append it
     to every chapter.
   - `trailing_notes`, `afterword_chars`.
2. **`source/afterword.txt` and the tail of `source/removed_lines.tsv`.** Authors often say why they
   stopped: tired, lost the thread, the story "feels complete", a new book is starting. Record what
   they say as author intent (see above). An author declaring the book finished says nothing about
   whether the contract was delivered; an apology for the ending, or a mention that readers found it
   short, is strong evidence of a rush. The last chapter itself sometimes ends with a farewell that
   ingest could not separate; read its final paragraphs.
3. **`python3 scripts/style.py pacing --project <project>`**
   - the closing block compares the last stretch with the rest of the book: chapter length, share
     of dialogue, paragraph length, time-skip phrases, summary phrases;
   - the per-volume table shows whether the last volumes are much shorter than the author's norm;
   - arrows mark windows that break from the book's own habits.
   These numbers hint, they do not decide. Some authors rush without changing their surface style.
4. **The text.** Read the last two or three batches in full, and their digests against the earlier
   ones. This is where the verdict is made:
   - **Progress per chapter.** How many chapters did each step of the power ladder take through the
     book, and how many at the end? A protagonist who needed 150 chapters per realm and then crosses
     three realms in 30 is the clearest sign of a rush.
   - **How threads close.** Open the thread ledger (`bible/threads.md`). For each major thread: was
     it resolved in scenes, in one paragraph of narration, or not at all? Count them.
   - **How enemies fall.** Antagonists built up over volumes who are beaten off-page or in a few
     lines.
   - **Time.** Large jumps ("八百年后") that replace events the book had been promising.
   - **New material that goes nowhere.** A new world, organisation or cast introduced in the final
     stretch and dropped: often the start of an arc the author then decided not to write.
   - **The last scene.** Does the final chapter end a story (aftermath, farewells, a closing image),
     or only stop?
   - **The contract.** Where does the protagonist end on the ladder in `bible/power-system.md`, and
     what does the text name above that? Who is the final antagonist, and is he defeated in scenes?

## Verdicts

**Complete.** The genre's contract is delivered in scenes: the protagonist at the top (or past
everything the text names), the final antagonist beaten on the page, the central conflict settled.
Major threads are closed, or left open on purpose as hooks for a sequel. The final arc has about the
room earlier arcs of the same weight had. There is an ending scene. Small loose ends do not make a
novel rushed; nearly every long serial has some.

**Rushed.** There is an ending, but the contract is delivered only in part or only in summary.
Several of these hold: the book ends one or more ranks below the top the text names, or with the
final antagonist untouched, however the author explains it; progress per chapter jumps in the final
stretch; major threads are closed in narration or dropped; long-built enemies are dismissed; time
skips stand in for promised events; the last volumes are much shorter than the norm; a new arc is
opened and abandoned; the author says the ending was cut short or readers are quoted as saying so.
A well-written last volume does not rescue a book that stops short of its summit: the ending can be
in good order and the book still rushed, because the story the genre promised was never told.

**Abandoned.** No ending. The text stops mid-arc or mid-scene, with major threads open and the
protagonist well short of where the story was heading. Often "未完待续" on the last chapter, or a
last author note about a break or a new book.

**Incomplete copy** (a fourth possibility to rule out before calling a book abandoned). The file
stops, but nothing suggests the author stopped: steady pacing to the last line, no farewell, a site
notice such as "章节被屏蔽" or "需要修改". Tell the user their file may be missing the rest.

Borderline cases are normal. Say which way you lean and why. A complete novel with a brisk last
volume, and a rushed novel whose author insists it is complete, are both common.

## Where the rush begins

For a rushed novel, find the chapter R after which the story stops being told at its own scale.
There are two kinds of rush, and a book can have both: **compression** (the last stretch tells at a
fraction of the book's pace what should have taken volumes) and **an early stop** (the book turns to
its ending while the summit and the final antagonist are still ahead). For an early stop, R is
where the turn to the ending begins, and the remainder includes everything still between the
protagonist and the top.

1. Walk backwards from the end, arc by arc, using digests and the per-volume table. For each arc ask:
   did it get the room this author normally gives an arc of this weight?
2. The last arc that did is the last normal arc. R is at its end, or at the last point inside the
   next arc before compression sets in.
3. Typical places for R: a volume boundary; right after a major climax, when the author decides the
   rest is aftermath; the first big time skip; the chapter where the protagonist starts gaining
   ranks faster than ever before; the chapter where a new setting appears that the book then barely
   uses.
4. Offer one to three candidates, each with its seq, its heading and the evidence, and recommend
   one. An earlier R discards more of the author's text and gives the new ending more room; a later
   R keeps more original text and inherits more of the damage. The user chooses.

## Output: `plan/diagnosis.md`

```markdown
# 结局诊断：《书名》

**结论**：完整 / 烂尾 / 太监（把握：高 / 中 / 低）

## 证据
- 类型契约：本书属于……；主角收在……境界，原文提到的更高层次有……[c…]；最终对手……（是否在正文中被击败）
- 结尾标记与作者留言：……（meta.json、afterword.txt 的要点；作者的话只作意图参考，不作结论）
- 节奏数据：……（style.py pacing 中与全书常态不同的几项，附数字）
- 主角进度：各境界所用章数 …… → 结尾处 ……
- 主线与伏笔：已在正文中解决 N 条；一笔带过 N 条（列出）；未解决 N 条（列出）
- 反派与势力的收场方式：……
- 时间跳跃：……
- 最后一幕：……

## 仓促起点（仅烂尾）
| 候选 | seq | 章节 | 理由 | 保留与舍弃 |
|---|---|---|---|---|
| A（推荐） | c412 | …… | …… | …… |
| B | c376 | …… | …… | …… |

## 不确定之处
- ……
```

Every claim cites chapters. Keep it to a page or two.
