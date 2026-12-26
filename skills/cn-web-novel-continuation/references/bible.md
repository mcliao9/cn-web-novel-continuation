# Building the story bible

Contents: why it is built this way · step 1 batches · step 2 digests (template) · step 3 folding
into the bible files (templates) · step 4 voice.md · step 5 spot-check · "as of" a chapter ·
keeping the bible current while writing

## Why it is built this way

A web novel is ten to a hundred times larger than anything you can hold at once. So the bible is
built in two passes: read the book in batches and write a **digest** of each (map), then fold the
digests into the **bible files** (reduce). Digests are small, independent and saved one by one, so
the work can run in parallel, stop anywhere and resume, and a bible "as of" any chapter can be made
from the digests up to that point.

Citations are the point of the exercise. `[c812]` means source chapter with seq 812; `[c801-c818]`
a range. A fact with a citation can be checked and corrected. A fact without one is a rumour, and
rumours are how a continuation ends up contradicting its source.

Write the bible in Chinese: names, ranks and terms must appear exactly as in the text. Use quotation
marks only for words copied exactly from the source; everything else is paraphrase without quotation
marks. `scripts/bible_check.py` tests both the quotations and the citations.

The author's afterword and notes to readers (`source/afterword.txt`, `removed_lines.tsv`) are not
canon. Record what they say about plans in `issues.md` under 作者意图, never as facts about the
story.

## Step 1. Batches

```bash
python3 scripts/chapters.py batches --project <project> --chars 50000
```

writes `source/batches/b001.txt …` and `source/batches.json`. Each chapter in a batch file starts
with a line `#### [c123] 第…章 …`. Pick `--chars` so that one batch plus the digest template fits
comfortably in what you (or a subagent) can read in one go; 40,000 to 60,000 is typical. Do not
change the size once digests exist, because digests are named after batches.

`python3 scripts/progress.py status --project <project>` lists which digests are missing.

## Step 2. Digests

For each batch, read `source/batches/bNNN.txt` completely and write `bible/digests/bNNN.md`.

With subagents: give each one two to four consecutive batches, this template, and the path to write
to. Tell it the story so far in a few lines (or give it the previous digest) so it recognises who
is who. Digest work is extraction, so a faster, cheaper model is acceptable for it if your
environment offers one. Without subagents: one batch, one digest, then the next. Do not hold several
batches in mind and write the digests afterwards.

Read every chapter. Skimming is how foreshadowing gets lost: it is planted in passing by design.

Template (keep the headings; drop a section only if the batch truly has nothing for it):

```markdown
# b017 · c801–c818 · 第十九卷 卷名（第1–18章）

## 剧情
- [c801] 一句话写清一个事件：谁、做了什么、结果如何。
- [c802-c803] ……
（按顺序，5–12 条。只写发生了什么，不评价。）

## 人物
- 新出场：姓名（别名/称号）｜身份、所属｜实力｜与主角关系｜初登场 [c804]
- 变化：姓名｜境界 A→B [c810]｜关系变化／立场变化／生死／去向 [c812]
- 性格与说话方式的新证据：姓名｜特点 [c806]

## 力量体系
- 新出现的境界、规则、限制、代价：…… [c805]
- 功法／法宝／血脉／科技：名称｜作用｜持有者｜来源 [c807]
- 主角在本批结束时：境界、关键能力、关键物品 [c818]
- 战力参照：甲（境界）胜／败／平 乙（境界），原因 [c815]

## 势力与地点
- 势力：名称｜立场｜首脑｜与其他势力关系｜变化 [c809]
- 地点：名称｜位置与层级｜特点｜谁在此 [c802]

## 伏笔与悬念
- 埋下：……（原文是怎么暗示的）[c811]
- 回收：……[c816] ← 埋于 [c455]（知道才写）
- 承诺与约定：谁答应了谁什么、期限 [c813]
- 仍未解释的疑点：…… [c808]

## 时间与数字
- 故事内时间：本批跨度；出现的日期、年龄、年限 [c801][c817]
- 数量、价格、距离、人数等以后可能要对得上的数字 [c809]

## 弧线
- 本批属于：某某篇／某某事件（铺垫／升级／高潮／余波）
- 弧线边界：在 [c806] 结束上一段，在 [c807] 开始新一段

## 文风观察
- 2–3 条：这一批里作者的写法特点（战斗怎么写、信息怎么交代、章末怎么收）
- 可引用的短例，每条不超过 40 字，最多 2 条 [c814]

## 存疑
- 原文自相矛盾之处、疑似串入的他书章节、缺章、明显的错别字替换（如拼音、形近字）
```

A digest for a 50,000-character batch usually runs 1,500 to 3,000 characters. Shorter loses the
details an ending needs; longer stops being a digest.

Things digest writers get wrong, and why they matter:

- **Recording only the main plot.** Side characters, minor promises and odd unexplained details are
  what a satisfying ending pays off. Give "伏笔与悬念" real attention.
- **Vague power notes.** "主角变强了" is useless. Write the rank, the ability and the benchmark fight.
- **Missing citations.** Every bullet gets one.
- **Guessing ahead.** A digest records what this batch says. Predictions and memories of later
  chapters stay out, or an "as of" bible becomes impossible.
- **Scrape damage taken as style.** Pinyin in place of characters ("xìng", "1ang"), look-alike
  substitutions (入 for 人), site ads. Note them under 存疑; never imitate them.

## Step 3. Fold digests into the bible files

Every eight to twelve digests, or at a volume boundary, update the bible files from the new digests,
then record how far you got: `progress.py set --project <project> digests_folded=b024`. Read the
current bible files and the new digests, then rewrite the entries that changed. Never try to fold
the whole book in one step. Keep the bible small enough to load by section: major items in full,
minor ones in a line, finished business compressed.

### `overview.md`
```markdown
# 《书名》总览（截至 c818）
- 题材与基调：……
- 一句话故事：……
- 主角：姓名｜起点｜现状（境界、身份、所在）｜核心动机
- 故事目前停在：……（最后一批的状态，两三句）
## 分卷梗概
| 卷 | seq | 章数 | 梗概（一两句） | 主角境界变化 |
```

### `characters.md`
Three tiers. **主要人物** (full entry), **次要人物** (two or three lines), **其余** (one line each,
grouped by faction). Mark the dead and the departed; they are the easiest to get wrong.
```markdown
## 姓名（别名、称号）
- 身份与所属：……
- 实力：截至 [c818] 为某境界；标志性能力、法宝
- 性格：……（用行为证据，不用形容词堆砌）[c120][c455]
- 外貌：原文的描写（身形、相貌、衣着、变身后的形态）[c715]；没有描写就写“原文未描写”
- 说话方式：自称、口头禅、对不同人的称呼 [c233]
- 辈分与称呼：属于哪一辈（法号用字）、对谁称师兄／师叔／前辈 [c142][c242]
- 关系：与主角……；与某某…… [c301]
- 知情：此人亲眼见过或被告知的关键秘密，以及他不知道而读者知道的事 [c295]
- 经历要点：[c12] ……；[c230] ……；[c640] ……
- 现状：生／死／失踪；最后出场 [c815]，当时在……
- 未了之事：……（对应 threads.md 的 T07）
```

### `power-system.md`
```markdown
## 境界阶梯（由低到高）
| 序 | 境界 | 细分 | 标志能力 | 寿命／数量等硬指标 | 首次说明 |
## 规则与限制
- 突破的条件、代价、瓶颈：…… [c88]
- 越阶战斗在本书中何时成立：…… [c402]
## 主角进度表（规划篇幅时要用）
| 境界 | 达成于 | 该境界所用章数 | 方式（苦修／机缘／战斗） |
## 主角现有能力与物品清单
## 战力参照（谁胜谁，凭什么）
## 尚未展示但已提及的更高层次
```

### `factions.md`, `world.md`
Factions: stance, leader, strength, allies and enemies, current state, unfinished business. World:
geography and cosmology by layer, how one travels between layers, institutions, money, calendar, a
glossary of terms. Cite everything.

### `timeline.md`
```markdown
## 弧线表（规划篇幅的尺子）
| 弧线 | seq | 章数 | 类型（修炼／秘境／大比／战争／复仇／日常……） | 分量（小／中／大／卷高潮） | 结构（铺垫 N 章／升级 N／高潮 N／余波 N） |
## 大事年表
- 故事内时间｜事件｜[c…]
```
The arc table is what makes length planning honest. Fill it from the "弧线" sections of the digests.

### `threads.md`
The ledger an ending is built from.
```markdown
| ID | 类型 | 内容 | 埋于 | 最近提及 | 状态 | 分量 | 原文暗示的走向 |
|---|---|---|---|---|---|---|---|
| T01 | 主线 | …… | [c3] | [c812] | 未解决 | 主 | …… |
| T07 | 伏笔 | …… | [c455] | [c455] | 未回收 | 次 | …… |
| T12 | 承诺 | …… | [c640] | [c700] | 已兑现 [c702] | 次 | – |
```
Types: 主线, 支线, 伏笔, 悬念, 承诺, 仇怨, 感情, 身世, 物品, 地点. Status: 未解决, 进行中,
已解决 (with citation), 被搁置 (the author seems to have forgotten it: record it anyway). Weight:
主, 次, 细. Keep resolved threads in the table; they show how this author pays things off.

## Step 4. `voice.md`

Run `python3 scripts/style.py profile --project <project>` and read `bible/style_profile.json`.
Then read, in full, three consecutive chapters from the last arc and four or five more from the
late part of the book that differ in kind: a fight, a talk-heavy chapter, a quiet or daily-life
chapter, a transition, a chapter that ends an arc. The late part is the voice to match; authors
change over a million characters.

Write `voice.md` as instructions to yourself, concrete enough to act on:

```markdown
# 文风指南：《书名》（依据 c616–c769）
## 数字（来自 style_profile.json）
- 章长：中位 N 字，常见范围 A–B；段落均长 N 字；对话占比 约 N%；……
## 叙述
- 视角与距离：……；心理活动的写法（例：用引号加“暗道”，还是自由间接）
- 句子节奏：……；段落习惯：（一句一段的短段多用于何处）
- 交代设定的方式：……
## 对话
- 提示语习惯（说道／道／笑道……）、语气词、人物之间的称呼
## 战斗、修炼、日常各怎么写
## 章节结构
- 开头：……；结尾：……（悬念、反转、平收，各占多少）
- 一章通常几场戏；场景切换用什么标记
## 章名
- 格式：……；长度；常见类型（人名、事件、一句台词）
## 惯用词与口头禅（短语清单）
## 靠什么撑场面
- 这个作者用什么表现信任、悲痛、承诺、证据；冲突靠什么解决（打、骗、逃、突破、谈判……）；哪些道具和小动作常用，哪些几乎不用
## 这个作者不做的事
## 抄本瑕疵（不要模仿）
```

Write habits as what the author does and how often, never as a quota ("每章至少一处算账"). A quota in
`voice.md` turns a flavour into a tic, because every chapter obeys it.

Quote the original only in short phrases, enough to pin a habit down. `recurring_phrases` in the
profile lists strings that occur in many chapters; separate the verbal habits from the proper names.
Take every example from story chapters, never from the afterword or notes to readers: the author
writes those in another voice, and they are not narration.

When the bible names a volume, use the source's own label as it appears in the headings (第十二集,
卷三·风起), with the seq range; the project's own count of volumes can differ from the author's.

### `issues.md`
What a reader of the bible needs to know about the source itself, in four short sections:
- **原文矛盾**: places where the novel contradicts itself (two ages for one person, a rank stated two
  ways), each with both citations and which version the bible follows.
- **文件问题**: defects of this copy: missing or merged chapters, chapters from another novel, stretches
  where the scrape stripped punctuation or replaced characters with pinyin, so they are not mistaken
  for the author's style.
- **作者意图**: what the afterword and author notes say about plans and reasons, marked as outside the
  story.
- **待用户确认**: questions the bible cannot settle from the text, each with the choice you made for
  now.

## Step 5. Spot-check

Pick fifteen to twenty entries across characters, power system, threads and timeline; favour the
ones a continuation will lean on (current ranks, who is alive, what was promised). For each:

```bash
python3 scripts/chapters.py find --project <project> --grep "关键词" --max 10
python3 scripts/chapters.py term --project <project> 人名 境界名
```

Check that the cited chapter says what the entry says, and that `term` agrees on first and last
appearances. Fix errors, and when you find one, check its neighbours: errors cluster (a mis-ordered
rank ladder, two characters merged into one). Then run

```bash
python3 scripts/bible_check.py --project <project>
```

which checks every quotation in the bible and plan files against its cited chapters and every
citation against the index, flags quotations that come from the afterword, and lists what does not
hold. Fix those too: a quotation that is really a
paraphrase loses its quotation marks; a citation that is off gets the right chapter. Write what you
checked and what you corrected to `bible/verification.md`.

## "As of" a chapter

After `chapters.py cut`, the project holds only the text up to the cut, so a bible built there is
"as of" by construction. If digests of the whole book already exist in another project, those whose
batch ends at or before the cut can be copied and folded afresh; bible files cannot be copied,
because they have already absorbed the future.

## Keeping the bible current while writing

New chapters create canon: a new character, a rank gained, a death, a promise, a number. After each
chapter append one line per fact to `bible/updates.md`:

```markdown
- [n0012] 某某突破至某境界，代价是……
- [n0012] 新人物：姓名｜身份｜与主角关系
- [n0013] T07 回收：……
```

At the end of each arc, fold `updates.md` into the bible files (so later chapters see one consistent
bible), mark threads in `threads.md`, and empty `updates.md`. Source citations `[c…]` and new-chapter
citations `[n…]` stay distinguishable, so it is always clear what the original author wrote and what
the continuation added.
