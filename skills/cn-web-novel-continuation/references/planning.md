# Estimating length and outlining

Contents: why this stage exists · the estimate (five measures) · the scope proposal · outline
levels · one device, many arcs · plan.json · changing the plan later

## Why this stage exists

Left to instinct, a continuation comes out short. A model asked to "finish" a story reaches for the
ending, and a web novel that needed four more volumes gets forty chapters of summary. That is the
same failure the reader came to have fixed. So the size of the job is estimated from the book's own
evidence, written down, and approved by the user before any chapter is written. After that the plan
sets the pace, not the session.

Famous web novels run 2 to 7 million characters, some near 10 million. A remainder of several
hundred chapters is ordinary.

## The estimate

Use the bible. Work through all five measures; they check one another.

**1. Threads.** From `threads.md`, list every open thread of weight 主 and 次. For each, decide what
kind of arc resolves it (a confrontation, a journey, a revelation, a war) and find arcs of the same
kind and weight in the arc table of `timeline.md`. The chapters the original spent there are the
price. Threads that naturally resolve together share an arc; do not double-count them, and do not
merge unrelated threads just to save room.

**2. The power ladder.** From `power-system.md`: steps between the protagonist's current rank and
the top (including higher levels the text has mentioned but not shown), and chapters per step so
far. Look at the trend, not only the average: most authors spend more chapters per step as the
ladder climbs, some fewer. Remaining steps × the recent cost per step gives a second figure. The
top is the highest rank the text names, not where the author happened to stop: if the last chapter
leaves the protagonist one step below the final rank the text names (even a rank it names only in
passing), that last rank and the final antagonist who stands at or near it are still ahead, and they are usually the largest part
of the remainder, not a coda.

**The next map.** When the remaining ranks belong to a higher world (飞升 to a 仙界, a 宇宙 beyond the
home world, a 神界), plan it as this genre does: a new map with its own factions, its own early
ranks where the protagonist starts near the bottom again, and its own climb. That is several
volumes, not an epilogue. If the text says nothing about that world, its setting is yours to
invent within the rules the text did set; mark it as new and give it room anyway, because readers
expect it. Look at how this author handled his previous map change (the arc table shows how many
chapters each map got) and scale from that.

This applies with most force when the protagonist is already at or near the top of the home
world's ladder and the text names somewhere beyond it: a realm people 飞升 to, where a vanished
master went, the source of a power no one at home can explain. Then the ascension is a midpoint,
not the ending. Do not plan the story to end at the moment he leaves; in this genre the higher world
is often the larger part of the book. A plan whose last arc is "he ascends" has stopped at the door.

**3. Enemies and factions.** From `factions.md` and `characters.md`: every antagonist and hostile
power still standing, with how long the original took to bring down one of similar standing.

**4. Places and promises.** Worlds, realms, regions, tournaments, trials and reunions that the text
has announced and not delivered. In this genre a new "map" is usually a volume.

**5. Proportion.** Where is the story in its own shape? If the protagonist is halfway up the ladder
after 3 million characters, the whole is probably near 6 million. If the author's volumes run about
N chapters and the story plainly needs M more volumes, that is N × M.

Put the figures side by side. They will differ; say why, and settle on a **low / expected / high**
range. Then sanity-check the expected figure: is every major thread housed in an arc with room for
setup, escalation, climax and aftermath? Does the final arc get at least what the original gave its
largest arcs? Does any arc promise in ten chapters what the original took forty to do?

Mode notes:
- `finish`, `fix-ending`: the default is the whole remainder, to the genre's ending (the summit and
  the final antagonist; `diagnosis.md`). If the author's afterword names an earlier stopping point,
  price it as the compact option and say what it leaves out.
- `extend`: there may be few open threads, so measure 1 gives little. Size by what the premise
  needs: a 番外 collection (10–30 chapters), a new volume at the author's usual volume length, or a
  sequel-length story with its own ladder. Recommend a volume or more unless the user asked for
  something small.
- `branch`: threads open at the cut, plus what the divergence sets in motion. A branch early in the
  book has most of a novel ahead of it. It ends where every web novel of its kind ends: the summit
  and the final antagonist (`diagnosis.md`), reached by the new road.
- `rebuild`: a full novel. Default near the original's length; outline all of it by volume. Its
  ending also follows the genre's contract: the top rank the text names, not where the original
  author happened to stop.
- `extend`: a new volume or sequel needs its own summit and its own final antagonist inside its
  scope, even when the story as a whole already ended.

**Characters per chapter.** Chapters often grow longer as a book goes on. Estimate characters from
the recent trend (`style.py pacing`, the last few volumes), not the whole-book average, and use the
same figure for `chapter_chars` and for `target_chars`.

## The scope proposal: `plan/scope.md`

```markdown
# 篇幅与规模建议：《书名》（模式：续写完结）

## 结论
建议写 **约 N 章、约 M 万字**，分 K 卷。（原作平均每章 X 字；已有 A 章 B 万字。）

## 依据
| 衡量 | 证据 | 估算 |
|---|---|---|
| 未了主线与伏笔 | 主线 n 条、次要 m 条（见下表） | 约 … 章 |
| 境界阶梯 | 主角现为…，距顶点还有 … 阶；原作近几阶每阶约 … 章 [c…] | 约 … 章 |
| 敌对势力 | ……尚未解决；原作解决同级对手用 … 章 [c…] | 约 … 章 |
| 已预告未到达的地图与事件 | …… | 约 … 卷 |
| 整体比例 | …… | 全书约 … 万字，剩余约 … |
低 / 预期 / 高：… / … / … 章。

## 每条主要线索放在哪里
| 线索 | 现状 | 安排在 | 需要的篇幅 | 参照的原作弧线 |
|---|---|---|---|---|
| T01 …… | 未解决 | 第二卷 高潮 | 约 40 章 | 某某篇 [c401-c444]，44 章 |

## 三种规模
| 方案 | 章数／字数 | 能写到什么 | 代价 |
|---|---|---|---|
| 精简 | …… | …… | 哪些线索只能略写或合并 |
| **建议** | …… | 所有主要线索各有完整弧线 | 需要多次会话完成 |
| 展开 | …… | 另外展开…… | 更长 |

## 需要你决定
1. 采用哪种规模，或给出你想要的章数。
2. ……（模式相关的问题：是否保留作者原定结局走向、分支的改变点等）
```

**Before presenting, check the plan against itself.** The outline, `plan.json` and any arc files
must tell one story: the same chapter counts, the same order, no character who dies in one file and
acts in another, no thread closed in two places. Run `progress.py status`: it lists open 主 threads
from `threads.md` that no arc in `plan.json` carries. Each one is housed, or dropped on purpose with
a reason in `scope.md`. In `rebuild` and `branch`, list every character whose role changes from the
original (ally to enemy, dead to alive, minor to major) in the premise table; an undeclared change
looks like a mistake.

**Then check the plan against canon**, as strictly as a chapter. For every existing character the
outline puts on stage (meets, fights, marries, returns), look up their state in the source at the
start point: alive or dead, sealed, missing, where, at what rank (`chapters.py find --grep 名字`; read
the last mentions, not only the bible line). A dead parent who walks back in, a sealed elder who
fights, a rank that goes down: each one is a contradiction of the ending or of canon, unless the plan
declares it as a turn with a cause the source allows. The same for places that were destroyed and
items that were used up.

**In `rebuild`, check the plan against the original's order.** Give every volume in `plan.json` an
`echoes` list: the original volumes whose events, settings or set pieces it reuses (a site, a
campaign, a breakthrough scene, a villain's entrance), `[]` if none. Be literal: reusing the place and
the breakthrough in the same order counts even when the villain is new. `progress.py status` reports
any run of three or more volumes whose echoes climb through the original in order; redesign that
stretch from the causes the new story has set up. A reference arc cited only to size an arc
(`参照原作` in the arc table) is not an echo, but if those references themselves rise through the
original volume by volume, the sizes are steering the sequence: pick rulers from across the book.

Present this to the user with the outline. Recommend; do not hide the cost. If they choose the
compact option, that is their call: rebuild the outline to fit by cutting or merging whole threads
openly, not by keeping every thread and starving each.

## Outline levels

Four levels, detailed on a rolling basis.

1. **Whole story**, in `plan/outline.md`: the ending the story is heading to (the final state of the
   protagonist, the world and the central conflict), the spine in a paragraph, and the list of
   volumes. For `fix-ending`, mark which waypoints come from the rushed part, and which plans come
   from the afterword (intent, not canon).
2. **Volume**, in `plan/outline.md`: title in the original's naming style, premise, where it starts
   and ends (rank, place, situation), its arcs in order, which threads it opens and closes, its
   climax, chapter count.
3. **Arc**, in `plan/outline.md`: for every arc a short paragraph, type and weight, chapter count,
   threads carried, rank change if any, new characters, and the reference arc in the original that
   sets its scale. Give arcs the anatomy this author uses (see the arc table: chapters of setup,
   escalation, climax, aftermath).
4. **Chapter beats**, in `plan/arcs/<arc-id>.md`: written only for the arc about to be written and
   the next one. One entry per chapter: working title, two to four beats (what happens in which
   scene), where the chapter ends and on what note, facts from the bible it must respect. Beats are
   what stop a chapter from swallowing its neighbours.

```markdown
# V1A2 · 弧线名（第 29–62 章，34 章）
参照原作：某某篇 [c401-c444]。本弧承载：T03、T11。主角：某境界 → 某境界（第 55 章前后）。
## 第 29 章 · 暂定章名
- 场景一：……
- 场景二：……
- 收在：……（悬念／小高潮／平收）
- 必须对得上：某某此时在某地 [c780]；某物仍在某人手中 [c801]
## 第 30 章 · ……
```

Outline in the original's rhythm. If the author alternates fights with quiet chapters, runs
tournaments over twenty chapters, or lets the hero train off-page for a chapter and then act for
ten, plan that way. An outline of nothing but plot points produces chapters of nothing but plot.

## One device, many arcs

A plan is where a book picks up its tics. Left alone, a model planning a long story settles conflict
after conflict with the same few devices, and the favourite is paperwork: a ledger that proves the
debt, a contract that traps someone, a register of names, a list, a signature. Each arc looks clever
by itself. Across the book it reads as if everything has to be recorded, and in measured books the
chapters whose beats named such a device carried two to four times as much of it as the rest.

- **Name each arc's lever.** In the arc's paragraph, say in a few words what turns it: a fight won by a
  new move, a betrayal, a chase, a breakthrough, a bluff, a discovery on the spot, a sacrifice, a
  document. Then read the levers down the whole outline. Neighbouring arcs do not share one, and no
  lever other than those the original itself lives on carries more than about one arc in ten.
- **Take the mix from the original.** The arc table in `timeline.md` shows how this author resolves
  things. If his heroes win by force and nerve, a hero who wins by auditing is another book, however
  neat the plot.
- **Proof, debt and loyalty do not need paper.** Someone saw it; someone confesses; the thing itself is
  dug up; the enemy gives himself away; a man simply turns up when he said he would. Reach for a
  document when the source has one or the plot cannot turn without it.
- **No prop on a schedule.** Do not write "the ledger appears every few chapters" or "one accounting
  scene per chapter" into an outline, `voice.md` or a writer's brief unless the profile shows the
  original at that rate. When several agents write in parallel, each follows such a line without
  seeing the others, and it multiplies. Give a ceiling for the whole book instead, and say which
  chapters own the device.

Count it before showing the plan, and again whenever an arc's beats are written:

```bash
python3 scripts/devices.py plan --project <project>                      # outline and all beats
python3 scripts/devices.py plan --project <project> plan/arcs/<arc-id>.md
```

It counts the chapters planned on each family of devices (records, contracts, accounts, exact
numbers, meals and drink, small hand gestures, keepsakes) against how often the original builds a scene
on them. Over the ceiling, choose the few chapters where the device earns its place and redesign the
others. Trading one prop for another (the ledger becomes a photograph) does not count as a redesign.

## `plan/plan.json`

The same structure in a form `progress.py status` can read. Chapter numbers are positions in the
new text, counted from 1.

```json
{
  "confirmed": false,
  "confirmed_note": "",
  "target_chapters": 420,
  "target_chars": 1050000,
  "chapter_chars": 2500,
  "first_heading": "第三十集 第1章 ……",
  "dropped_threads": {"T09": "原作中已无意义，用户同意不写"},
  "volumes": [
    {"id": "V1", "title": "卷名", "echoes": [], "arcs": [
      {"id": "V1A1", "title": "弧线名", "chapters": 28, "threads": ["T03", "T11"]},
      {"id": "V1A2", "title": "弧线名", "chapters": 34, "threads": ["T05"]}
    ]}
  ]
}
```

`target_chapters` equals the sum of the arcs' `chapters`. Thread IDs in `threads` are the IDs in
`bible/threads.md`; a 主 thread that no arc carries belongs in `dropped_threads` with the reason.
`echoes` (rebuild only) lists original volume numbers as integers, in the source's own volume order.
`confirmed` has three values:

- `false`: proposed, waiting for the user. Write no chapters.
- `"provisional"`: the user told you to go ahead on your recommendation without reviewing it (for
  example "I can't answer, use your judgement"). Chapters may be written; `confirmed_note` says what
  was assumed. `progress.py status` keeps showing the plan as unapproved, and the next time the user
  is present, ask them to look at it before going further.
- `true`: the user has seen the proposal and said yes. `confirmed_note` records what they approved
  and when.

Never set `true` on the strength of a general instruction to proceed.

## Changing the plan later

Stories shift while being written. Small changes (moving a beat, splitting a chapter) need no
ceremony: update the arc file. If an arc turns out to need noticeably more or fewer chapters than
planned, change `plan.json` and say so in the log. If the total would move by more than about a
tenth, or a major thread would be dropped or merged, tell the user and get their agreement first.

Finishing an arc in far fewer chapters than planned is a warning sign, not a saving: reread it for
summary where there should be scenes.
