# cn-web-novel-continuation

An agent skill for readers who want more of a Chinese web novel (网络小说) they have already read.
Give it the novel as a `.txt` and it writes new chapters in Chinese that follow the original's
canon, voice, pacing and chapter length.

> **⚠️ Copyright notice.** This skill is not meant to help anyone infringe copyright. The novels
> you run it on, and their characters and worlds, belong to their authors and publishers. You are
> responsible for complying with the copyright law of your country or region, including the DMCA
> where it applies. **Do not publish, post, share or sell any continuation this skill writes unless
> the original author (or rights holder) has given permission or your local law clearly allows it.**
> If you are not sure what is allowed, consult a copyright attorney before you act; do not decide on
> a guess. See [Copyright](#copyright) below.

It handles six jobs:

| Mode | What you get |
|---|---|
| Extend a complete novel | new chapters after the original ending: 番外, a new volume, a sequel |
| Fix a rushed ending (烂尾) | finds where the rush begins and carries the story to an ending that has room to breathe |
| Finish an abandoned novel (太监) | the rest of the story, to a real ending |
| Branch from a point | a different story from a chapter you name; nothing after that chapter leaks in |
| Story bible only | characters, power system, factions, world, open threads, foreshadowing, the author's voice, all with chapter citations |
| Rebuild from the bible | a new novel with the same world, cast and system on its own timeline |

Web novels are long, usually 2 to 7 million characters. The skill does not wrap a story up in ten
chapters. It estimates how much story is left from the book's own evidence, proposes a length and
an outline by volume and arc, and waits for you to approve it. The bible, the outline, the chapters
and the progress are kept in a project folder, so the work can continue over many sessions.

## Install

Requires an agent that supports skills (Claude Code and others) and Python 3.8 or later. The scripts
use the Python standard library only.

```bash
npx skills add mcliao9/cn-web-novel-continuation
```

`npx skills` is the [skills CLI](https://github.com/vercel-labs/skills) and needs Node.js 22.20 or
later. To see what would be installed without installing it:

```bash
npx skills add mcliao9/cn-web-novel-continuation --list
```

## Use

Put the novel's `.txt` somewhere the agent can read and ask in your own words:

```
《某某》太监了，文件在 novels/某某.txt。帮我续写到完结。
```

```
novels/某某.txt 的结局太仓促了。找出从哪里开始赶的，然后把结局重写完整。
```

```
从《某某》第三卷第20章开始写一条不同的故事线：主角拒绝了那个宗门。之后的原剧情都不要。
```

```
Build a story bible for novels/某某.txt: characters, cultivation system, factions, open plot threads.
```

What happens next:

1. The file is decoded, cleaned and split into chapters (`ingest.py`). Mixed encodings, odd heading
   styles, site banners and authors' update notes are handled here.
2. The ending is diagnosed as complete, rushed or abandoned, with evidence you can check.
3. The novel is read in batches and a story bible is built under `<书名>-project/bible/`. Every entry
   cites the chapters it comes from.
4. You get a proposal: how many chapters and characters the story needs and why, with a smaller and
   a larger alternative, and an outline by volume and arc. Nothing is written until you agree. If you
   tell it to go ahead without you, it marks the plan provisional and asks you to review it next
   time.
5. Chapters are written to `<书名>-project/chapters/`. Each is checked against the original's style
   numbers (length, paragraph and sentence rhythm, dialogue share, headings), its forms of address
   and its recurring props and plot devices against the source, and, after a branch cut, for anything
   from the sealed later text. When a session ends, the next one resumes from the files.

Reading a whole novel costs tokens in proportion to its size. A 3-million-character novel is roughly
60 reading batches before the first new chapter.

## Repository layout

```
skills/cn-web-novel-continuation/
  SKILL.md              the workflow
  references/           modes, ending diagnosis, bible, planning, writing
  scripts/              Python 3.8+, standard library only
    ingest.py           raw .txt -> clean numbered chapters, index, ending evidence
    chapters.py         find, locate, term, address, toc, batches, cut (seal the text after a branch point)
    style.py            the original's style profile, pacing, and checks of new chapters against it
    devices.py          props and plot devices the new text uses far more than the original
    bible_check.py      quotations and citations in the bible and plan, checked against the source
    leakcheck.py        strings in new text that exist only after a cut
    progress.py         project state, plan status, progress log, export
    wnlib.py            shared helpers
README.md, LICENSE
```

Only the skill and these files are tracked. Novels, test material and the project folders the skill
creates are kept out of the repository by `.gitignore`.

The scripts also work on their own:

```bash
python3 skills/cn-web-novel-continuation/scripts/ingest.py novel.txt --project novel-project
python3 skills/cn-web-novel-continuation/scripts/style.py pacing --project novel-project
```

## Planned features

These are not in the skill yet. I plan to add:

1. **Translation.** Translate a Chinese web novel into other languages while keeping its terms
   consistent: names, ranks, techniques and forms of address, taken from the story bible.
2. **Continuation in another language.** Continue a novel in a language other than Chinese, keeping
   the canon, pacing and chapter length the skill already tracks, with the voice carried over into
   the target language.
3. **Women-focused novels (女频).** The current workflow leans toward male-oriented web novels
   (男频): power ladders, a final antagonist, an ending at the summit. I plan to extend it to
   women-focused genres and themes, such as romance-led plots, palace and family intrigue (宫斗,
   宅斗) and female-led progression, with their own ending contracts, pacing and planning
   measures.

Translations and foreign-language continuations are derivative works too: the
[Copyright](#copyright) section applies to them in full.

## Copyright

**This skill is not intended to violate copyright, and must not be used to do so.**

- **The source novels are not yours.** The novels you run the skill on, and their characters,
  settings and plots, belong to their authors and publishers. Use only copies you are entitled to
  have, and do not redistribute them.
- **Continuations are derivative works.** A continuation, rewritten ending, branch or rebuild built
  on someone else's novel is a derivative work in most jurisdictions. Writing one for your own
  private reading is a different matter from publishing it.
- **Comply with your local law.** You are responsible for complying with the copyright law of your
  country or region, including the Digital Millennium Copyright Act (DMCA) in the United States and
  its equivalents elsewhere, and with the terms of the site you got the novel from.
- **Do not publish without permission.** Do not publish, post, upload, share or sell any text this
  skill writes (chapters, story bibles, outlines) unless the original author or rights holder has
  given permission, or your local law clearly allows it.
- **When in doubt, ask a copyright attorney first.** If you are not certain that something you
  plan to do with the source novel or the skill's output is allowed, do not decide it on your own
  and do not go ahead on a guess. Speak with a qualified copyright attorney in your jurisdiction
  before you share, publish or otherwise use the text.
- **No novel text here.** This repository contains no novel text, and the skill keeps the text you
  give it inside your own project folder.

The MIT licence below covers this repository's code and documentation only. It grants no rights in
any novel, nor in anything the skill writes from one. Nothing in this README is legal advice. For any
question about what your local law permits, consult a qualified copyright attorney.

## Licence

MIT. See `LICENSE`.
