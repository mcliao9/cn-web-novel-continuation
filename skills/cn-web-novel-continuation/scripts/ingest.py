#!/usr/bin/env python3
"""ingest.py - turn one raw web-novel .txt into clean, numbered chapter files.

    python ingest.py NOVEL.txt --project DIR [--encoding ENC] [--force]

Writes under DIR/source/:
    chapters/00001.txt ...  one file per chapter: heading line, blank line, one paragraph per line
    index.json              one record per chapter (seq, vol, num, heading, title, chars, kind)
    toc.txt                 the same as a readable table
    meta.json               encoding, counts, volumes, heading style, numbering gaps, ending evidence, warnings
    front_matter.txt        whatever came before the first chapter (title, author, synopsis)
    afterword.txt           author afterword / text after the end marker (evidence of intent, not story)
    removed_lines.tsv       every line dropped as noise, with its chapter and the reason

`seq` is a running number over the whole file. It is the only safe way to name a
chapter, because many novels restart chapter numbers in every volume.

Standard library only.
"""
import argparse
import bisect
import collections
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wnlib  # noqa: E402

NUM = "[" + wnlib.NUM_CHARS + "]+"
VOL_UNITS = "卷篇部集季册"
CH_UNITS = "章回节话"
DECOR = "=#*~～-—_·•☆★◆◇■□▲△※+|<>"

_ZW_RE = re.compile("[​‌‍⁠﻿\xa0]")

_URLCH = r"[A-Za-z0-9\-._~/?#%&=:+@]"
URL_RE = re.compile(
    rf"(?:https?://|www\.){_URLCH}*"
    rf"|[A-Za-z0-9][A-Za-z0-9\-]{{1,30}}\.(?:com|net|org|cc|me|cn|tw|la|info|xyz|top|vip|zip|co|io|biz|tv|us|so)\b(?:/{_URLCH}*)?",
    re.I)
# Advertising glued onto a line of story text: cut the fragment out, keep the story.
AD_FRAG_RE = re.compile(
    r"レ[^レ]{0,80}レ"
    r"|[{｛][^}｝]{0,60}(?:www|首发|手.?打|小说|阅读)[^}｝]{0,60}[}｝]"
    r"|[（(]手机(?:访问|阅读)[^）)]{0,30}[）)]"
    r"|[（(]本章未完[^）)]{0,12}[）)]"
    r"|[，,]?如欲知后事如何.{0,60}?(?:正版阅读|支持正版)[！!]?"
    r"|丫丫电子书[，,]?\s*|更新超快[！!]?|最快更新\s*"
    r"|(?:BB)?netbsp;\s*|</?content>\s*|</?[a-z]{1,6}>|\*\*更新最快\*\*|3[Zz]中文网[ｗwＷW．.３3ｚzＺZｃcｎnｏoｍm]*")
# 〖x〗 brackets a site puts around a censored-and-restored character: keep the character
BRACKET_CHAR_RE = re.compile(r"〖(.{1,3}?)〗")
# Characters that pile up when UTF-8 text was mis-read as GBK somewhere upstream ("鍥犳灉" for "因果").
MOJIBAKE_RE = re.compile("[鍙鍚鍛鍦鍧鎴鎵鏄鏈浠浣涓涔浜銆锛鐨绗缁鑰鑳璇杩閭闂鍥犳灉濋櫌勭湡\ue000-\uf8ff]")
PAGE_CUT_RE = re.compile(r"[（(]本章未完[^）)]{0,12}[）)]\s*$")
# Lines an author uses to separate scenes. They are part of the voice, so they stay.
SCENE_BREAK_RE = re.compile(r"^(?:[*＊]{2,}|[.．。…]{3,}|—{2,}|[~～]{3,})$")
AD_WORDS_RE = re.compile(
    r"下载|访问|小说网|电子书|在线阅读|首发|最新章节|手机(?:用户|阅读|访问)|网友分享|整理制作|更多|精校|"
    r"txt|TXT|来自[:：]|本站|声明|版权|存储空间|书友群|一秒记住|加入书签|好文")
SEP_RE = re.compile(r"^[\-=*＊_~～#☆★·•.．—+|\s]+$|^[\-=*_~—]{3,}.{0,20}[\-=*_~—]{3,}$|分[割隔]线")
META_RE = re.compile(r"^『|作者|简介|状态[:：]|标签[:：]|打包时间|更新章节|书名|文案|内容介绍|声明|新书")

WEIXU_RE = re.compile(r"[（(【\[]\s*未完待续.*$|未完待续[。.]?\s*(?:如果您喜欢|欢迎您|请登陆|请到).*$"
                      r"|未完待续[。.…！!~～\s]*[）)】\]]?\s*$")
HTML_RE = re.compile(r"<!--.*?-->|&nbsp;|&amp;#?\w+;|&\w{2,6};")

PS_RE = re.compile(r"^[（(【\[]?\s*(?:ps|p\.s\.?|ｐｓ)\s*[\d一二三]?\s*[：:，,.、．\s]", re.I)
BEG_RE = re.compile(r"求(?:一下|一波|下|点|些|张|几张|个)?(?:月票|推荐票?|收藏|订阅|首订|打赏|票票|保底|红票|鲜花|点击|支持)")
UPDATE_RE = re.compile(
    r"第[一二三四五六七八九十两\d]+[章更]\s*(?:到|送到|奉上|送上|来了|更新|完毕)"
    r"|[一二三四五六七八九十两\d]+更(?:完毕|爆发|奉上|送上|求|保底)"
    r"|^[（(【]?\s*(?:今[天日晚]|明[天日]|后天)[^，。“”]{0,12}(?:[一二三四五六七八九十两\d]+[更章]|加更|更新|请假|停更)"
    r"|今天就?(?:只有|只能)?(?:更新)?[一二三四五六七八九十两\d]+[更章]了?[。！!~～）)]*$")
PROMO_RE = re.compile(r"新书《[^》]{1,20}》|本书首发|支持正版|请到起点|起点中文网|纵横中文网|创世中文网|17k")
ASIDE_RE = re.compile(
    r"^[（(【\[].{0,160}(?:月票|推荐票|订阅|加更|更新|上架|盟主|打赏|书友|读者|作者|本书|新书|起点|正版|"
    r"本章|这章|这一章|上一章|下一章|伏笔|码字).{0,160}[）)】\]]$")
SITE_RE = re.compile(r"网友请提示[:：]|这是华丽的分割线|长时间阅读请注意眼睛|追书app|追书神器|咪咪阅读|阅读app|听书app|换源|"
                     r"手机版(?:阅读)?网址|txt下载地址|请百度搜索|电子书免费下载|看最新章节内容|为您提供大神|顶点地址[:：]|"
                     r"看完记得收藏|请收藏本站|加入书签|ECHO处于关闭状态|^\(?ToBeContinued\)?$|^<?/?content>?$|^br$|"
                     r"关注公\s*众\s*号|现金红包|看书领红包|微信公众号|本章未完|点击下一页|手机用户请|请记住本书|天才一秒|最新网址|章节错误|举报本章|本章完$|^[（(]本章完[）)]$")

END_RE = re.compile(
    r"^[（(【\[\-=—\s<《『]*(?:全书完|全书终|全文完|全文终|本书完|全书完结|全剧终|大结局|完结|已完结|完|终|the\s*end)"
    r"[！!。.~～\s]*[）)】\]\-=—\s>》』]*$", re.I)

NOTE_TITLE_RE = re.compile(
    r"感言|请假|通知|公告|通告|说明|新书|上架|致歉|抱歉|道歉|月票|推荐票|求票|求订|订阅|作品相关|停更|断更|"
    r"单章|致读者|题外话|[一二三四五六七八九十两\d]更|爆发|卡文|晚更|加更|更新|开书|完本|完结|修改|活动|"
    r"获奖|名单|书友|群号|粉丝|打赏|盟主")
STORY_TITLE_RE = re.compile(r"^(?:楔子|序章|序幕|序言|序|引子|前言|开篇|尾声|终章|后记|大结局|最终章)")
EXTRA_TITLE_RE = re.compile(r"^(?:番外|外传|特别篇|后日谈)")
BARE_HEAD_RE = re.compile(
    r"^(?:(?:楔子|序章|序幕|引子|尾声|终章|后记|最终章)(?:[\s：:，,、.．]+[^。！？]{1,20})?"
    r"|完本感言|完结感言|上架感言|[^，。！？\s]{0,8}感言"
    r"|番外[^，。]{0,20}|外传[^，。]{0,20})$")

TITLE_NOISE_RE = re.compile(
    r"[（(【\[][^（(【\[）)】\]]*(?:第?[一二三四五六七八九十两\d]+更|加更|月票|推荐票|求收藏|求订阅|求票|求推荐|"
    r"求支持|求首订|求保底|打赏|盟主|上架|新书|还债|保底|爆发|万赏|感谢|[\d]+/[\d]+)[^（(【\[）)】\]]*[）)】\]]")

CH_HEAD_RE = re.compile(
    rf"^(?:正文\s*)?"
    rf"(?:第\s*(?P<vnum>{NUM})\s*(?P<vunit>[{VOL_UNITS}])(?P<vtitle>[^第\n]{{0,24}}?)\s*)?"
    # "地六章" is a common typo for "第六章" (same pinyin); accept it only at a word start
    rf"(?:第|(?<![一-鿿])地)\s*(?P<num>{NUM})\s*(?P<unit>[{CH_UNITS}])"
    rf"(?P<sep>[\s，,：:、．.\-—]*)(?P<title>.*)$")
# Second-chance headings: only accepted where they fill a hole in the numbering.
LOOSE_HEAD_RE = re.compile(
    rf"^(?:.{{0,12}}?[\s\]】])?(?:[第地]\s*)?(?P<num>{NUM})\s*(?:[{CH_UNITS}张]|[、.．，,])\s*(?P<title>[^。]{{0,30}})$")
VOL_HEAD_RE = re.compile(
    rf"^(?:正文\s*)?第\s*(?P<vnum>{NUM})\s*(?P<vunit>[{VOL_UNITS}])(?:[\s：:，,]+(?P<vtitle>.{{0,30}}))?$")
PLAIN_NUM_HEAD_RE = re.compile(r"^(?P<num>\d{1,4})\s*[、.．:：\s]\s*(?P<title>[^\s].{0,30})$")


def norm_line(line):
    return _ZW_RE.sub("", line).replace("　", " ").strip()


def strip_decor(line):
    core = line.strip(DECOR + " \t")
    return core, (line[:1] if line[:1] in DECOR else "")


def clean_title(title):
    title = URL_RE.sub("", title)
    prev = None
    while prev != title:
        prev = title
        title = TITLE_NOISE_RE.sub("", title)
    return title.strip(" \t-—_~～")


def title_ok(title, sep):
    if len(title) > 40:
        return False
    if "。" in title or title.endswith(("，", "、", "；", ",", "“")):
        return False
    if title.count("，") + title.count(",") >= 3:
        return False
    if re.match(r"^(?:到|送到|奉上|送上|来了|更新|完毕|的|里|中|时|后|之后|开始|结束|之前)(?:[！!，。~～\s]|$)", title):
        return False  # "第二章到！" is an author's update note; "第三章的时候" is prose
    if sep == "" and title:
        if len(title) > 20 or re.search(r"[，,“”]", title):
            return False
    return True


def parse_heading(line):
    """Return a dict describing a chapter heading, or None."""
    if not line or len(line) > 70:
        return None
    core, decor = strip_decor(line)
    if not core:
        return None
    m = CH_HEAD_RE.match(core)
    if not m:
        return None
    title = m.group("title").strip()
    if not title_ok(title, m.group("sep")):
        return None
    num = wnlib.parse_num(m.group("num"))
    if num is None:
        return None
    vnum = wnlib.parse_num(m.group("vnum")) if m.group("vnum") else None
    return {
        "type": "chapter", "decor": decor, "num": num, "unit": m.group("unit"),
        "vnum": vnum, "vunit": m.group("vunit"), "vtitle": (m.group("vtitle") or "").strip(" []【】"),
        "title": clean_title(title), "core": core, "nosep": m.group("sep") == "" and bool(title),
    }


def parse_volume(line):
    if not line or len(line) > 45:
        return None
    core, decor = strip_decor(line)
    m = VOL_HEAD_RE.match(core)
    if not m:
        return None
    vtitle = (m.group("vtitle") or "").strip()
    # a sentence that happens to start with 第N集 is not a heading; a short title may still hold a
    # comma ("第十二集 风起，云涌")
    if "。" in vtitle or "“" in vtitle or ("，" in vtitle and len(vtitle) > 16):
        return None
    # "第一集 少年游，完！" closes a volume; it does not open one
    if re.search(r"[，,\s]*(?:完|完结|结束|终|大结局)[！!。.~～]*$", vtitle) and "，" in vtitle:
        return None
    vnum = wnlib.parse_num(m.group("vnum"))
    if vnum is None:
        return None
    return {"type": "volume", "decor": decor, "vnum": vnum, "vunit": m.group("vunit"),
            "vtitle": clean_title(vtitle).strip("[]【】"), "core": core}


def heading_shape(core):
    """'第十二章 风起（上）' -> '第N章 T（T）': the pattern new chapter titles should follow."""
    marks = []

    def keep(m):
        marks.append("第N" + m.group(1))
        return "\0"
    s = re.sub(r"[第地]\s*" + NUM + r"\s*([" + VOL_UNITS + CH_UNITS + "])", keep, core)
    s = re.sub(r"[一-鿿A-Za-z0-9]+", "T", s)
    for mk in marks:
        s = s.replace("\0", mk, 1)
    return s


def strip_inline_ads(line):
    """Remove advertising fragments from a line. Returns (text, verdict):
    verdict is None (untouched), 'inline' (fragment cut, story kept) or 'drop'."""
    out = AD_FRAG_RE.sub("", line)
    if URL_RE.search(out):
        rest = URL_RE.sub("", out)
        hits = len(AD_WORDS_RE.findall(rest))
        if hits >= 2 or (hits == 1 and len(rest) <= 120) or not wnlib.CJK_RE.search(rest):
            return "", "drop"
        out = rest
    out = out.strip()
    if out == line:
        return line, None
    if not wnlib.CJK_RE.search(out):
        return "", "drop"
    return out, "inline"


RULES = {"keep": [], "drop": [], "drop_exact": {}, "rewrite": []}


def load_rules(path):
    """Per-novel rules (JSON) for what the general patterns get wrong in one file:
    {"rewrite": [{"re": "...", "to": "..."}],   applied to every raw line before anything else
     "drop_regex": [{"re": "...", "reason": "..."}], "drop_exact": {"line": "reason"},
     "keep_regex": ["..."]}                     lines the general rules must not remove"""
    with open(path, encoding="utf-8") as fh:
        r = json.load(fh)
    RULES["rewrite"] = [(re.compile(x["re"]), x.get("to", "")) for x in r.get("rewrite", [])]
    RULES["drop"] = [(re.compile(x["re"]), x.get("reason", "rule")) for x in r.get("drop_regex", [])]
    RULES["drop_exact"] = dict(r.get("drop_exact", {}))
    RULES["keep"] = [re.compile(x) for x in r.get("keep_regex", [])]


def classify_line(line):
    """Return a removal reason for a body line, or None to keep it."""
    if any(rx.search(line) for rx in RULES["keep"]):
        return None
    if line in RULES["drop_exact"]:
        return RULES["drop_exact"][line] or "rule"
    for rx, reason in RULES["drop"]:
        if rx.search(line):
            return reason
    if SCENE_BREAK_RE.match(line) or END_RE.match(line):
        return None
    if SEP_RE.match(line):
        return "separator"
    n = len(line)
    moji = len(MOJIBAKE_RE.findall(line))
    if moji >= 4 and moji / n >= 0.15:
        return "garbled"
    if SITE_RE.search(line) and n <= 60:
        return "site_ad"
    if PS_RE.match(line):
        return "author_note"
    if n <= 90 and (BEG_RE.search(line) or PROMO_RE.search(line)):
        return "author_note"
    if n <= 60 and UPDATE_RE.search(line) and "“" not in line:
        return "author_note"
    if ASIDE_RE.match(line):
        return "author_note"
    return None


def kind_of(head, chars, median_chars):
    """story | note | extra for a heading record."""
    title = head.get("title") or ""
    if head["type"] == "chapter":
        return "story"
    if EXTRA_TITLE_RE.match(title):
        return "extra"
    if NOTE_TITLE_RE.search(title):
        return "note"
    if STORY_TITLE_RE.match(title) or head.get("default_kind") == "story":
        return "story"
    # An unnumbered heading with no telling words: a full-length body is story, a stub is a notice.
    return "story" if chars >= 0.4 * median_chars else "note"


def find_foreign(blocks):
    """Scraped files sometimes carry a chapter of some other novel under a placeholder heading.
    Such a chapter is full of names that occur nowhere else in the book. Returns suspect blocks."""
    def grams(text, n):
        return [text[k:k + n] for k in range(len(text) - n + 1)]
    per_block, wanted = [], set()
    for b in blocks:
        text = "".join(wnlib.CJK_RE.findall("".join(b["lines"])))
        c = collections.Counter(grams(text, 2))
        own = {g for g, n in c.items() if n >= 6}
        c3 = collections.Counter(grams(text, 3))
        own |= {g for g, n in c3.items() if n >= 5}
        per_block.append((b, text, own))
        wanted |= own
    df = collections.Counter()
    for b, text, own in per_block:
        present = {g for g in set(grams(text, 2)) | set(grams(text, 3)) if g in wanted}
        df.update(present)
    suspects = []
    for b, text, own in per_block:
        if len(own) < 12:
            continue
        lonely = [g for g in own if df[g] <= 1]
        if len(lonely) >= 6 and len(lonely) / len(own) >= 0.35:
            suspects.append((b, len(lonely), len(own)))
    return suspects


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("novel", help="path to the raw .txt file")
    ap.add_argument("--project", required=True, help="project directory to create or update")
    ap.add_argument("--encoding", help="force an encoding instead of detecting it")
    ap.add_argument("--force", action="store_true", help="overwrite an existing source/ folder")
    ap.add_argument("--rules", help="JSON file of per-novel fixes (see load_rules); kept as source/rules.json")
    args = ap.parse_args()

    if not os.path.isfile(args.novel):
        wnlib.die("file not found: %s" % args.novel)
    src = wnlib.source_dir(args.project)
    if os.path.exists(os.path.join(src, "index.json")) and not args.force:
        wnlib.die("%s already holds an ingested novel; pass --force to replace it" % src)

    with open(args.novel, "rb") as fh:
        raw = fh.read()
    text, encoding, replaced = wnlib.decode_bytes(raw, args.encoding)
    if args.rules:
        load_rules(args.rules)
    lines = [norm_line(ln) for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    if RULES["rewrite"]:
        out = []
        for ln in lines:
            for rx, to in RULES["rewrite"]:
                ln = rx.sub(to, ln).strip()
            out.append(ln)
        lines = out
    lines = [ln for ln in lines if ln]
    warnings = []
    if replaced:
        warnings.append("%d undecodable characters were replaced with U+FFFD (encoding guessed as %s)"
                        % (replaced, encoding))

    # ---- pass 1: learn the file's heading conventions -------------------------------
    cands = [(i, parse_heading(ln)) for i, ln in enumerate(lines)]
    cands = [(i, h) for i, h in cands if h]
    unit_counts = collections.Counter(h["unit"] for _, h in cands)
    ch_unit = unit_counts.most_common(1)[0][0] if unit_counts else "章"
    cands = [(i, h) for i, h in cands if h["unit"] == ch_unit]
    decor_counts = collections.Counter(h["decor"] for _, h in cands)
    wrapped_only, wrap_char = False, ""
    if cands:
        top_decor, top_n = decor_counts.most_common(1)[0]
        if top_decor and top_n >= 0.8 * len(cands):
            wrapped_only, wrap_char = True, top_decor
    nosep_share = (sum(1 for _, h in cands if h["nosep"]) / len(cands)) if cands else 0

    plain_mode = False
    if len(cands) < max(5, wnlib.count_chars(text) / 100000):
        # Hardly any "第N章" headings: try bare "12、标题" / "12 标题" lines that count upwards.
        seq_hits, expect = [], None
        for i, ln in enumerate(lines):
            m = PLAIN_NUM_HEAD_RE.match(ln) if len(ln) <= 40 else None
            if not m or "。" in ln:
                continue
            n = int(m.group("num"))
            if expect is None or n in (expect, expect + 1) or n == 1:
                seq_hits.append((i, n, m.group("title").strip()))
                expect = n + 1
        if len(seq_hits) >= max(10, 3 * len(cands)):
            plain_mode = True
            cands = [(i, {"type": "chapter", "decor": "", "num": n, "unit": "", "vnum": None, "vunit": None,
                          "vtitle": "", "title": clean_title(t), "core": lines[i], "nosep": False})
                     for i, n, t in seq_hits]
            warnings.append("no 第N章 headings found; split on bare numbered lines instead - check toc.txt")

    head_at, doubtful = {}, {}
    for i, h in cands:
        if (wrapped_only and h["decor"] != wrap_char) or (h["nosep"] and nosep_share < 0.02 and not wrapped_only):
            # Off-style for this file: a lone "第三章里写道" in prose looks like this, but so does a
            # heading the uploader formatted differently. Decide below from the numbering.
            doubtful[i] = h
            continue
        head_at[i] = h
    if not plain_mode:
        for i, ln in enumerate(lines):
            if i in head_at or i in doubtful or len(ln) > 45:
                continue
            m = LOOSE_HEAD_RE.match(strip_decor(ln)[0])
            num = wnlib.parse_num(m.group("num")) if m else None
            if num is not None:
                title = clean_title(m.group("title").strip())
                doubtful[i] = {"type": "chapter", "decor": "", "num": num, "unit": ch_unit, "vnum": None,
                               "vunit": None, "vtitle": "", "title": title, "nosep": False,
                               "core": "第%d%s %s" % (num, ch_unit, title)}
        firm = sorted(head_at)
        rescued, running = 0, None
        for i in sorted(doubtful):
            pos = bisect.bisect_left(firm, i)
            before = head_at[firm[pos - 1]]["num"] if pos else None
            after = head_at[firm[pos]]["num"] if pos < len(firm) else None
            if before is None:
                continue
            if running is None or running[0] != pos:
                running = [pos, before]
            num = doubtful[i]["num"]
            inside_gap = after is not None and after > before and running[1] < num < after
            next_in_line = (after is None or after <= before) and num == running[1] + 1
            if inside_gap or next_in_line:
                head_at[i] = doubtful[i]
                running[1] = num
                rescued += 1
        if rescued:
            warnings.append("%d off-style headings were accepted because they fill holes in the chapter numbering" % rescued)

    # volume-only lines and unnumbered headings
    vol_unit_counts = collections.Counter()
    for i, ln in enumerate(lines):
        if i in head_at:
            if head_at[i]["vunit"]:
                vol_unit_counts[head_at[i]["vunit"]] += 1
            continue
        v = parse_volume(ln)
        if v:
            vol_unit_counts[v["vunit"]] += 1
    vol_unit = vol_unit_counts.most_common(1)[0][0] if vol_unit_counts else None
    for i, ln in enumerate(lines):
        if i in head_at:
            continue
        core, decor = strip_decor(ln)
        if wrapped_only:
            # in a wrapped file, every wrapped short line is a heading of some kind
            if decor == wrap_char and ln.endswith(wrap_char) and 0 < len(core) <= 60:
                v = parse_volume(ln)
                m = CH_HEAD_RE.match(core)
                num = wnlib.parse_num(m.group("num")) if m and m.group("unit") == ch_unit else None
                if v and v["vunit"] == vol_unit:
                    head_at[i] = v
                elif num is not None:
                    # numbered, but the title slot holds an author's remark: keep the number only
                    short = "第%s%s" % (m.group("num"), ch_unit)
                    head_at[i] = {"type": "chapter", "decor": decor, "num": num, "unit": ch_unit, "vnum": None,
                                  "vunit": None, "vtitle": "", "title": "", "core": short, "nosep": False}
                else:
                    head_at[i] = {"type": "bare", "decor": decor, "title": clean_title(core), "core": core}
            else:
                v = parse_volume(ln)
                if v and v["vunit"] == vol_unit and not v["decor"]:
                    head_at[i] = v
            continue
        v = parse_volume(ln)
        if v and v["vunit"] == vol_unit:
            head_at[i] = v
        elif len(core) <= 25 and BARE_HEAD_RE.match(core):
            head_at[i] = {"type": "bare", "decor": decor, "title": clean_title(core), "core": core}

    # ---- pass 2: cut the file into blocks ---------------------------------------------
    order = sorted(head_at)
    first_ch = next((i for i in order if head_at[i]["type"] != "volume"), None)
    if first_ch is None:
        wnlib.die("could not find any chapter headings in %s" % args.novel)
    first_any = order[0]
    front_lines = lines[:first_any]

    blocks = []        # dicts: head, lines
    cur_vol = {"idx": 0, "num": None, "title": "", "implicit": False}
    volumes = []
    vol_marker_since_last_ch = False
    prev_num = None
    vol_typos = 0
    for pos, i in enumerate(order):
        h = head_at[i]
        end = order[pos + 1] if pos + 1 < len(order) else len(lines)
        if h["type"] == "volume":
            if h["vnum"] != cur_vol["num"]:
                cur_vol = {"idx": len(volumes) + 1, "num": h["vnum"], "title": h["vtitle"],
                           "unit": h["vunit"], "implicit": False}
                volumes.append(cur_vol)
                vol_marker_since_last_ch = True
            elif h["vtitle"] and not cur_vol["title"]:
                cur_vol["title"] = h["vtitle"]
            # text under a volume line (before the next heading) belongs to the previous block
            stray = lines[i + 1:end]
            if stray and blocks:
                blocks[-1]["lines"].extend(stray)
            elif stray:
                front_lines.extend(stray)
            continue
        if h["type"] == "chapter":
            if h["vnum"] is not None and h["vnum"] != cur_vol["num"] and cur_vol["num"] is not None:
                # "第十四集 第四十五章" in the middle of 第十八集 is a typo if the label snaps straight back
                ahead = [head_at[j] for j in order[pos + 1:pos + 8] if head_at[j]["type"] == "chapter"][:3]
                continues = prev_num is not None and prev_num >= 2 and h["num"] == prev_num + 1
                if any(a["vnum"] == cur_vol["num"] for a in ahead) or \
                        (continues and h["vnum"] != cur_vol["num"] + 1 and not h["vtitle"]):
                    h["vnum"] = cur_vol["num"]
                    vol_typos += 1
            if h["vnum"] is not None:
                if h["vnum"] != cur_vol["num"]:
                    cur_vol = {"idx": len(volumes) + 1, "num": h["vnum"], "title": h["vtitle"],
                               "unit": h["vunit"], "implicit": False}
                    volumes.append(cur_vol)
                    vol_marker_since_last_ch = True
                elif h["vtitle"] and not cur_vol["title"]:
                    cur_vol["title"] = h["vtitle"]
            elif (prev_num is not None and h["num"] == 1 and prev_num >= 3
                  and not vol_marker_since_last_ch):
                cur_vol = {"idx": len(volumes) + 1, "num": None, "title": "", "unit": None, "implicit": True}
                volumes.append(cur_vol)
            if not volumes:
                cur_vol = {"idx": 1, "num": None, "title": "", "unit": None, "implicit": True}
                volumes.append(cur_vol)
            prev_num = h["num"]
            vol_marker_since_last_ch = False
        blocks.append({"head": h, "lines": lines[i + 1:end], "vol": cur_vol["idx"] or (1 if volumes else 0)})

    if vol_typos:
        warnings.append("%d headings carried a volume number that did not fit their neighbours (typos in the "
                        "source); they were kept in the surrounding volume" % vol_typos)

    # ---- front matter / unheaded opening ---------------------------------------------------
    removed = []       # (seq_or_0, reason, text)
    front_keep = []
    for ln in front_lines:
        reason = "separator" if SEP_RE.match(ln) else ("site_ad" if (URL_RE.search(ln) and AD_WORDS_RE.search(ln)) else None)
        if reason:
            removed.append((0, reason, ln))
        else:
            front_keep.append(ln)
    storyish = [ln for ln in front_keep if not META_RE.search(ln)]
    dialogue_lines = sum(1 for ln in storyish if "“" in ln)
    if wnlib.count_chars("".join(storyish)) >= 1000 and (dialogue_lines >= 3 or len(storyish) >= 25):
        # A prologue printed without a heading. Split metadata lines (top) from the story text.
        last_meta = max([k for k, ln in enumerate(front_keep) if META_RE.search(ln)] or [-1])
        opening = front_keep[last_meta + 1:]
        title, cut = "序", last_meta + 1
        for k, ln in enumerate(opening[:6]):
            # a short unpunctuated line near the top is the prologue's title; what precedes it is synopsis
            if len(ln) <= 20 and not re.search(r"[，。！？“”：:]", ln):
                title, cut = ln, last_meta + 1 + k
                opening = opening[k + 1:]
                break
        blocks.insert(0, {"head": {"type": "bare", "decor": "", "title": title, "core": title,
                                   "default_kind": "story", "unheaded": True},
                          "lines": opening, "vol": blocks[0]["vol"] if blocks else 1})
        front_keep = front_keep[:cut]
        warnings.append("the text before the first heading is long and reads like story, so it became chapter 1 "
                        "(%r) - open it and check it is a prologue, not leftover front matter" % title)

    # ---- clean bodies ----------------------------------------------------------------------
    for b in blocks:
        kept, weixu, join_next = [], 0, False
        for ln in b["lines"]:
            ln2, n = WEIXU_RE.subn("", ln)
            weixu += n
            ln2 = BRACKET_CHAR_RE.sub(r"\1", HTML_RE.sub("", ln2)).strip()
            if not ln2:
                if n:
                    removed.append((b, "weixu_marker", ln))
                continue
            page_cut = bool(PAGE_CUT_RE.search(ln2))
            ln2, verdict = strip_inline_ads(ln2)
            if verdict == "drop":
                removed.append((b, "site_ad", ln))
                continue
            if verdict == "inline":
                removed.append((b, "site_ad_inline", ln))
            reason = classify_line(ln2)
            if reason:
                removed.append((b, reason, ln))
                continue
            if join_next and kept:
                kept[-1] += ln2      # a paragraph the site split across two "pages"
            else:
                kept.append(ln2)
            join_next = page_cut
        while kept and (SCENE_BREAK_RE.match(kept[-1]) or re.match(r"^《[^》]{1,30}》$", kept[-1])):
            kept.pop()
        while kept and SCENE_BREAK_RE.match(kept[0]):
            kept.pop(0)
        b["lines"] = kept
        b["weixu"] = weixu
        b["chars"] = wnlib.count_chars("".join(kept))
    numbered = [b["chars"] for b in blocks if b["head"]["type"] == "chapter" and b["chars"]]
    med_numbered = wnlib.median(numbered) if numbered else 0
    for b in blocks:
        b["kind"] = kind_of(b["head"], b["chars"], med_numbered)

    # ---- drop tables of contents, empty chapters and exact repeats -------------------------
    cleaned, dropped_empty, dropped_dup = [], 0, 0
    for b in blocks:
        chars = b["chars"]
        if chars == 0:
            dropped_empty += 1
            continue
        if cleaned and cleaned[-1]["head"]["core"] == b["head"]["core"] and \
                "".join(cleaned[-1]["lines"])[:300] == "".join(b["lines"])[:300]:
            dropped_dup += 1
            continue
        cleaned.append(b)
    blocks = cleaned
    seen_bodies, repeats_far = {}, 0
    for b in blocks:
        if b["kind"] != "story" or b["chars"] < 500:
            continue
        key = "".join(b["lines"])[:400]
        if key in seen_bodies:
            b["kind"] = "repeat"            # same text as an earlier chapter: kept and numbered, not story
            b["repeat_of"] = seen_bodies[key]
            repeats_far += 1
        else:
            seen_bodies[key] = b
    if repeats_far:
        warnings.append("%d chapters repeat the text of an earlier chapter under another heading; they are kept "
                        "as kind 'repeat' and left out of the story (the real text of those chapters is "
                        "probably missing from this file)" % repeats_far)
    if dropped_empty:
        warnings.append("%d headings had no text under them (table of contents or stubs) and were skipped" % dropped_empty)
    if dropped_dup:
        warnings.append("%d chapters were exact repeats of the chapter before them and were skipped" % dropped_dup)
    if not blocks:
        wnlib.die("no chapter text found after cleaning")

    # ---- end marker and afterword -------------------------------------------------------------
    afterword = []
    end_marker = None
    story_blocks = [b for b in blocks if b["kind"] == "story"]
    if not story_blocks:
        wnlib.die("no story chapters found")
    last_story = story_blocks[-1]
    for b in story_blocks[-3:]:
        for k, ln in enumerate(b["lines"]):
            if END_RE.match(ln) and k >= len(b["lines"]) * 0.5:
                end_marker = ln
                tail = b["lines"][k + 1:]
                b["lines"] = b["lines"][:k]
                if tail:
                    afterword.append("【正文结束标记“%s”之后的文字，位于《%s》】" % (ln, b["head"]["core"]))
                    afterword.extend(tail)
                b["chars"] = wnlib.count_chars("".join(b["lines"]))
                break
    if end_marker is None and END_RE.match(last_story["head"].get("title") or ""):
        end_marker = last_story["head"]["core"]
    if end_marker is None:
        for b in story_blocks[-3:]:
            if re.search(r"大结局|全书完|全书终|最终章|终章|完结", b["head"]["core"]):
                end_marker = "heading: " + b["head"]["core"]
    seen_last = False
    for b in blocks:
        if b is last_story:
            seen_last = True
            continue
        if seen_last and b["kind"] == "note":
            afterword.append("【%s】" % b["head"]["core"])
            afterword.extend(b["lines"])
    tail_notes = [(blk, reason, ln) for blk, reason, ln in removed
                  if blk is last_story and reason == "author_note"]
    if tail_notes:
        afterword.append("【最后一章里被剔除的作者留言】")
        afterword.extend(ln for _, _, ln in tail_notes)

    # ---- chapters that look like they come from another book ------------------------------------
    foreign = find_foreign([b for b in blocks if b["kind"] == "story"])
    for b, _, _ in foreign:
        b["foreign"] = True

    # ---- number the chapters and write ------------------------------------------------------------
    chap_dir = os.path.join(src, "chapters")
    if os.path.isdir(chap_dir):
        shutil.rmtree(chap_dir)
    os.makedirs(chap_dir)
    index = []
    vol_info = {v["idx"]: v for v in volumes}
    for seq, b in enumerate(blocks, 1):
        b["seq"] = seq
        h = b["head"]
        vol = vol_info.get(b["vol"], {})
        heading = h["core"] if h["type"] != "chapter" else URL_RE.sub("", h["core"]).strip()
        heading = clean_title(heading) or heading
        entry = {
            "seq": seq, "vol": b["vol"], "vol_title": vol.get("title", ""),
            "num": h.get("num"), "heading": heading, "title": h.get("title", ""),
            "chars": b["chars"], "kind": b["kind"],
        }
        if h.get("unheaded"):
            entry["unheaded"] = True
        if b.get("foreign"):
            entry["suspect_foreign"] = True
        if b.get("repeat_of"):
            entry["repeat_of"] = b["repeat_of"].get("seq")
        index.append(entry)
        with open(os.path.join(chap_dir, "%05d.txt" % seq), "w", encoding="utf-8") as fh:
            fh.write(heading + "\n\n" + "\n".join(b["lines"]) + "\n")

    story = [e for e in index if e["kind"] == "story"]
    lens = [e["chars"] for e in story]
    med = wnlib.median(lens)

    # numbering report
    gaps, repeats, restarts = [], [], 0
    prev = None
    for e in story:
        if e["num"] is None:
            continue
        if prev is not None and e["vol"] == prev["vol"]:
            d = e["num"] - prev["num"]
            if d > 1:
                gaps.append({"after_seq": prev["seq"], "from": prev["num"], "to": e["num"]})
            elif d == 0:
                repeats.append(e["seq"])
        elif prev is not None and e["num"] < prev["num"]:
            restarts += 1
        prev = e
    if len(gaps) > max(5, len(story) * 0.02):
        warnings.append("%d jumps in chapter numbering - the author misnumbered, the file lacks chapters, or headings "
                        "were missed (see meta.json numbering.gaps)" % len(gaps))
    very_long = [e["seq"] for e in story if med and e["chars"] > 4 * med]
    very_short = [e["seq"] for e in story if med and e["chars"] < 0.2 * med]
    if very_long:
        warnings.append("%d chapters are over 4x the median length (a missed heading merges two chapters): seq %s"
                        % (len(very_long), ", ".join(map(str, very_long[:12])) + (" ..." if len(very_long) > 12 else "")))

    if foreign:
        warnings.append("%d chapters share almost no names with the rest of the book and may be text from another "
                        "novel pasted in by the source site: seq %s - read them before trusting them"
                        % (len(foreign), ", ".join(str(b["seq"]) for b, _, _ in foreign[:20])))
    unnumbered = [e["seq"] for e in story if e["num"] is None and not e.get("unheaded")]

    vol_table = []
    for v in volumes:
        es = [e for e in index if e["vol"] == v["idx"] and e["kind"] == "story"]
        if not es:
            continue
        vol_table.append({"vol": v["idx"], "title": v["title"], "implicit": v["implicit"],
                          "first_seq": es[0]["seq"], "last_seq": es[-1]["seq"],
                          "chapters": len(es), "chars": sum(e["chars"] for e in es)})

    shapes = collections.Counter(heading_shape(e["heading"]) for e in story)
    weixu_story = [b["weixu"] > 0 for b in blocks if b["kind"] == "story"]
    removed_counts = collections.Counter(reason for _, reason, _ in removed)

    meta = {
        "source_file": os.path.basename(args.novel),
        "encoding": encoding,
        "undecodable_chars": replaced,
        "chapters": {"total": len(index), "story": len(story),
                     "note": sum(1 for e in index if e["kind"] == "note"),
                     "repeat": sum(1 for e in index if e["kind"] == "repeat"),
                     "extra": sum(1 for e in index if e["kind"] == "extra")},
        "story_chars": sum(lens),
        "chapter_chars": {"median": med, "p10": wnlib.percentile(lens, 10), "p90": wnlib.percentile(lens, 90),
                          "min": min(lens), "max": max(lens)},
        "volumes": vol_table,
        "heading_styles": [{"shape": s, "count": n} for s, n in shapes.most_common(6)],
        "heading_wrapper": wrap_char if wrapped_only else "",
        "numbering": {"restarts": restarts, "gaps": gaps[:60], "gap_count": len(gaps),
                      "repeated_numbers": repeats[:60], "very_long": very_long[:60], "very_short": very_short[:60],
                      "unnumbered_story": unnumbered[:60],
                      "suspect_foreign": [b["seq"] for b, _, _ in foreign]},
        "ending": {
            "last_story_seq": story[-1]["seq"], "last_story_heading": story[-1]["heading"],
            "end_marker": end_marker,
            "weixu_marker_in_last_chapter": bool(weixu_story and weixu_story[-1]),
            "weixu_marker_share_of_chapters": round(sum(weixu_story) / len(weixu_story), 3) if weixu_story else 0,
            "afterword_chars": wnlib.count_chars("".join(afterword)),
            "trailing_notes": [e["heading"] for e in index if e["seq"] > story[-1]["seq"]],
        },
        "removed_lines": dict(removed_counts),
        "warnings": warnings,
    }

    wnlib.save_json(os.path.join(src, "index.json"), index)
    if args.rules:
        shutil.copy(args.rules, os.path.join(src, "rules.json"))
    wnlib.save_json(os.path.join(src, "meta.json"), meta)
    with open(os.path.join(src, "toc.txt"), "w", encoding="utf-8") as fh:
        fh.write("seq\tvol\tchars\tkind\theading\n")
        for e in index:
            fh.write("%d\t%d\t%d\t%s\t%s\n" % (e["seq"], e["vol"], e["chars"], e["kind"], e["heading"]))
    with open(os.path.join(src, "front_matter.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(front_keep) + "\n")
    with open(os.path.join(src, "afterword.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(afterword) + ("\n" if afterword else ""))
    with open(os.path.join(src, "removed_lines.tsv"), "w", encoding="utf-8") as fh:
        fh.write("seq\treason\ttext\n")
        for blk, reason, ln in removed:
            seq = blk.get("seq", 0) if isinstance(blk, dict) else 0
            fh.write("%d\t%s\t%s\n" % (seq, reason, ln.replace("\t", " ")))

    print("ingested: %s" % meta["source_file"])
    print("  encoding            %s%s" % (encoding, " (%d bad chars)" % replaced if replaced else ""))
    print("  chapters            %d story, %d author-note, %d extra" %
          (meta["chapters"]["story"], meta["chapters"]["note"], meta["chapters"]["extra"]))
    print("  story characters    %d  (chapter median %s, p10 %s, p90 %s)" %
          (meta["story_chars"], med, meta["chapter_chars"]["p10"], meta["chapter_chars"]["p90"]))
    print("  volumes             %d%s" % (len(vol_table), " (numbers restart %d times)" % restarts if restarts else ""))
    print("  heading style       %s" % ", ".join("%s x%d" % (s["shape"], s["count"]) for s in meta["heading_styles"][:3]))
    print("  last story chapter  seq %d  %s" % (story[-1]["seq"], story[-1]["heading"]))
    print("  end marker          %s" % (end_marker or "none"))
    print("  未完待续 in last ch.  %s (in %.0f%% of chapters)" %
          ("yes" if meta["ending"]["weixu_marker_in_last_chapter"] else "no",
           100 * meta["ending"]["weixu_marker_share_of_chapters"]))
    print("  afterword           %d chars -> source/afterword.txt" % meta["ending"]["afterword_chars"])
    print("  noise lines removed %s" % (", ".join("%s %d" % kv for kv in sorted(removed_counts.items())) or "none"))
    for w in warnings:
        print("  WARNING: " + w)
    print("wrote %s" % src)


if __name__ == "__main__":
    main()
