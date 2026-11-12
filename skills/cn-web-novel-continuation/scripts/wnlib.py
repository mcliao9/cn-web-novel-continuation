#!/usr/bin/env python3
"""Shared helpers for the cn-web-novel-continuation scripts.

Standard library only. Every script in this folder imports this module, so keep
the folder together when copying the skill.
"""
import json
import os
import re
import sys

# ----------------------------------------------------------------------------
# Decoding
# ----------------------------------------------------------------------------

# The most frequent characters of written Chinese (simplified + traditional).
# Used to pick between encodings that both decode without error.
_COMMON = set("的一是了我不人在他有这个上们来到时大地为子中你说生国年着就那和要她出也得里后自以会"
              "這個們來時為說國會後過還沒對開經")


def _score(text):
    sample = text[:200000]
    if not sample:
        return 0.0
    return sum(1 for ch in sample if ch in _COMMON) / len(sample)


def decode_bytes(raw, forced=None):
    """Return (text, encoding_name, replaced_count)."""
    if forced:
        text = raw.decode(forced, errors="replace")
        return text, forced, text.count("�")
    if raw[:3] == b"\xef\xbb\xbf":
        text = raw[3:].decode("utf-8", errors="replace")
        return text, "utf-8-sig", text.count("�")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", errors="replace")
        return text, "utf-16", text.count("�")
    try:
        return raw.decode("utf-8"), "utf-8", 0
    except UnicodeDecodeError:
        pass
    best = None
    for enc in ("gb18030", "big5hkscs"):
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        sc = _score(text)
        if best is None or sc > best[2]:
            best = (text, enc, sc)
    if best:
        return best[0], best[1], 0
    # Nothing decodes strictly: a few damaged bytes are common in scraped files.
    cands = []
    for enc in ("utf-8", "gb18030", "big5hkscs"):
        text = raw.decode(enc, errors="replace")
        cands.append((text.count("�"), -_score(text), enc, text))
    cands.sort()
    bad, _, enc, text = cands[0]
    return text, enc, bad


# ----------------------------------------------------------------------------
# Numerals
# ----------------------------------------------------------------------------

NUM_CHARS = "0-9０-９零〇○一二三四五六七八九十百千万两"
_DIGITS = {"零": 0, "〇": 0, "○": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
           "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000}


def parse_num(s):
    """Parse '12', '１２', '十二', '一百零五', '一零五', '一十八' -> int (None if not a number)."""
    s = s.strip()
    if not s:
        return None
    s = s.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    if s.isdigit():
        return int(s)
    if not any(ch in _UNITS for ch in s):
        # positional style: 一零五 -> 105
        out = 0
        for ch in s:
            if ch not in _DIGITS:
                return None
            out = out * 10 + _DIGITS[ch]
        return out
    total, section, digit = 0, 0, None
    for ch in s:
        if ch in _DIGITS:
            digit = _DIGITS[ch]
        elif ch in _UNITS:
            unit = _UNITS[ch]
            if unit == 10000:
                section = (section + (digit or 0)) * unit
                total += section
                section = 0
            else:
                section += (1 if digit is None else digit) * unit
            digit = None
        else:
            return None
    return total + section + (digit or 0)


# ----------------------------------------------------------------------------
# Text measures
# ----------------------------------------------------------------------------

CJK_RE = re.compile(r"[一-鿿]")
_WS_RE = re.compile(r"\s+")


def count_chars(text):
    """Characters as web-novel sites count them: everything except whitespace."""
    return len(_WS_RE.sub("", text))


# Phrases that jump over story time. Used for pacing diagnosis and for checking
# that newly written chapters do not slide into summary.
_Q = r"[一二三四五六七八九十百千万亿两数几半多\d]+"
TIMESKIP_RE = re.compile(
    rf"(?:{_Q}(?:多|余|来)?个?(?:年|载|月|纪元|世纪|万年|亿年)(?:后|之后|以后|过去|过后|时间过去|的时间)"
    rf"|(?:转眼|眨眼|一晃|弹指|不知不觉)(?:间|之间)?[，,]?[^。！？\n]{{0,12}}(?:年|载|月|过去)"
    rf"|(?:岁月|时光|光阴|时间)(?:流逝|飞逝|荏苒|如梭|如水|匆匆|悠悠|一天天过去|一年年过去|缓缓流逝)"
    rf"|(?:多年|许多年|很多年|若干年|数年|数月|数日|几年|几个月)(?:后|之后|以后|过去)"
    rf"|时间[，,]?(?:就这样|就这么)?(?:一天天|一年年|一点点|悄然)(?:的|地)?(?:过去|流逝))"
)

# Phrases typical of narrated summary rather than scene.
SUMMARY_RE = re.compile(
    r"(?:从此(?:以后|之后)?|自此(?:以后|之后)?|此后(?:的)?(?:日子|岁月|时间|数年|多年)?|"
    r"在(?:这|那)之后|接下来的(?:日子|时间|岁月|几年|几个月|数年|数月)|"
    r"后来[，,]|最终[，,]|就这样[，,]|总之[，,]|长话短说|不必细(?:说|表)|暂且不提|按下不表)"
)

_DIALOGUE_RE = re.compile(r"“[^”]{0,2000}”|「[^」]{0,2000}」|『[^』]{0,2000}』")
_SENT_END_RE = re.compile(r"[。！？!?…]+[”’」』]?")


def text_metrics(paragraphs):
    """Style measures for one chapter body given as a list of paragraphs."""
    body = "\n".join(paragraphs)
    chars = count_chars(body)
    if chars == 0:
        return {"chars": 0}
    plens = [count_chars(p) for p in paragraphs if p.strip()]
    dialogue = sum(count_chars(m.group(0)) for m in _DIALOGUE_RE.finditer(body))
    sentences = [s for s in _SENT_END_RE.split(body) if s and s.strip()]
    slens = [count_chars(s) for s in sentences] or [chars]
    k = chars / 1000.0
    return {
        "chars": chars,
        "paragraphs": len(plens),
        "para_len_mean": round(sum(plens) / len(plens), 1),
        "para_len_median": median(plens),
        "short_para_share": round(sum(1 for n in plens if n <= 12) / len(plens), 3),
        "long_para_share": round(sum(1 for n in plens if n >= 120) / len(plens), 3),
        "dialogue_share": round(dialogue / chars, 3),
        "sentence_len_mean": round(sum(slens) / len(slens), 1),
        "exclaim_per_k": round((body.count("！") + body.count("!")) / k, 2),
        "question_per_k": round((body.count("？") + body.count("?")) / k, 2),
        "ellipsis_per_k": round(body.count("…") / 2 / k, 2),
        "timeskip_per_10k": round(len(TIMESKIP_RE.findall(body)) / k * 10, 2),
        "summary_per_10k": round(len(SUMMARY_RE.findall(body)) / k * 10, 2),
    }


def median(values):
    vals = sorted(values)
    if not vals:
        return 0
    mid = len(vals) // 2
    if len(vals) % 2:
        return vals[mid]
    return round((vals[mid - 1] + vals[mid]) / 2, 3)


def percentile(values, pct):
    vals = sorted(values)
    if not vals:
        return 0
    idx = (len(vals) - 1) * pct / 100.0
    lo = int(idx)
    hi = min(lo + 1, len(vals) - 1)
    return round(vals[lo] + (vals[hi] - vals[lo]) * (idx - lo), 3)


# ----------------------------------------------------------------------------
# Project access
# ----------------------------------------------------------------------------

def die(msg, code=2):
    sys.stderr.write("error: " + msg + "\n")
    sys.exit(code)


def source_dir(project):
    return os.path.join(project, "source")


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)


def load_index(project):
    path = os.path.join(source_dir(project), "index.json")
    idx = load_json(path)
    if idx is None:
        die("no source/index.json under %s - run ingest.py first" % project)
    return idx


def load_meta(project):
    return load_json(os.path.join(source_dir(project), "meta.json"), {}) or {}


def chapter_path(project, seq):
    return os.path.join(source_dir(project), "chapters", "%05d.txt" % seq)


def read_chapter(project, seq):
    """Return (heading_line, [paragraphs]) of a source chapter."""
    with open(chapter_path(project, seq), "r", encoding="utf-8") as fh:
        lines = [ln.rstrip("\n") for ln in fh]
    heading = lines[0] if lines else ""
    return heading, [ln for ln in lines[1:] if ln.strip()]


def read_text_file(path):
    """Read a UTF-8 chapter file written by the agent: (first line, paragraphs)."""
    with open(path, "rb") as fh:
        text, _, _ = decode_bytes(fh.read())
    lines = [ln.strip() for ln in text.replace("\r\n", "\n").split("\n")]
    lines = [ln for ln in lines if ln]
    if not lines:
        return "", []
    return lines[0].lstrip("# ").strip(), lines[1:]


def parse_range(spec, max_seq):
    """'120-180' | '120-' | '-180' | '150' | 'all' -> (lo, hi) inclusive."""
    spec = (spec or "all").strip()
    if spec in ("all", ""):
        return 1, max_seq
    if "-" in spec:
        a, b = spec.split("-", 1)
        lo = int(a) if a.strip() else 1
        hi = int(b) if b.strip() else max_seq
    else:
        lo = hi = int(spec)
    return max(1, lo), min(max_seq, hi)


def story_entries(index, lo=None, hi=None):
    out = []
    for e in index:
        if e.get("kind") != "story":
            continue
        if lo is not None and e["seq"] < lo:
            continue
        if hi is not None and e["seq"] > hi:
            continue
        out.append(e)
    return out
