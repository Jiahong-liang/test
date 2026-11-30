# -*- coding: utf-8 -*-
"""反應公式偵測（L1027，玩家 2026/11/30：「故事中所有人物不要都用套版公式在執行行為」）。

規則單一來源：00_rules〈最優先②〉7「反應從當下來、不套公式」＋ style〈立體〉反應類型表（＝本檔 TYPES）。
本檔只抓線索，判斷交給人：
  · check_draft.py 判斷型〔反應模式〕：①同一場、同一人、同一類公式標記 ≥2 ②「已查」的「反應：」行（缺、類型重複、類型不在表裡）
  · brief.py〈前三回合的反應標記〉＋ --cast 在場人最近兩次出場用過的類
  · 單獨跑＝掃設計檔（03 等）：同段同人同類＋預寫反應鏈（→ 連著好幾步都是台詞）
      python -X utf8 -I doc/reaction_lint.py doc/03_design.md --from 115 --to 1380 [--stats]
維護：
  · 同一類加說法 → 只改 MARKERS 那一行（test_engine 第 12 組有每類樣本＋agy 對抗案例守著）
  · 新增一類 → MARKERS 加一行＋test_engine samples 補一個樣本
  · 新角色 → 名字照常登記 gm.PERSON_ALIAS 或 check_draft 的名單（ALL_SPEAKERS／GIRL_NAMES），這裡自動讀
  · 反應類型表改了 → 改 TYPES，同步 style〈立體〉（test_engine 會比對）
"""
import argparse
import os
import re
import sys
from collections import Counter, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

# ---------- 公式標記（類別 → 正規式；只放「被當成萬用反應」的固定說法） ----------
MARKERS = OrderedDict([
    ("停頓", r"停一下|停了一下|頓了一下|頓一下|愣了一下|愣一下|愣住|停住|停了一拍|停一拍|頓了一拍|停很久|停了很久|僵住|僵了一下|停在半空"),
    ("沉默", r"不說話|沒說話|沒有說話|沒出聲|沒有出聲|不出聲|沒作聲|一聲不吭|沒接話|沒有接話|不接話|沒回答|沒有回答|不回答|"
             r"沒講話|不講話|沒有開口|沒開口|安靜了一下|安靜一下|靜了一下|沉默"),
    ("單字應", r"「(?:……|…)?(?:嗯|喔|哦)[。，…]*」"),
    ("換話題", r"換話題|換了個話題|換個話題|岔開|轉移話題|轉開話題|把話題帶過|一句帶過|打哈哈|"
               r"「(?:……|…)?(?:對了|話說|先不說這個|不說這個)"),
    ("收著", r"收著|沒講破|不講破|沒說破|不說破|沒點破|不點破|沒戳破|不戳破"),
    ("不追問", r"不追問|沒追問|不再問|沒再問|沒有再問|不多問|沒多問|什麼也沒問|什麼都沒問|半個字也沒問|沒再追|不再追|(?<![要會])不問(?!題)|沒問(?!題)"),
    ("站很久", r"站很久|站了很久|站了好一會|站了一會"),
    ("笑一下", r"笑了一下|笑了笑|笑一下|笑了一聲|笑出聲"),
    ("別開眼", r"看向窗外|看著窗外|別開臉|偏開臉|移開視線|轉開視線|收回視線|把眼睛轉開|頭也沒抬|頭都沒抬"),
    ("回招", r"回招|加碼|反將|不認輸|「(?:那你呢|那妳呢|你不是也|妳不是也|誰說我|我早就|你以為我|妳以為我|不然你以為)"),
    ("壓低聲音", r"壓低聲音|壓低了聲音|壓低嗓子"),
    ("皺眉", r"皺眉|皺起眉|皺著眉|皺了皺眉"),
    ("嘆氣", r"嘆了口氣|嘆了一口氣|嘆氣"),
    ("抓頭", r"抓了抓後腦勺|抓抓頭|抓了抓頭|搔了搔頭|摸摸後腦勺"),
])
_MARK_RE = re.compile("|".join("(?P<c%d>%s)" % (i, p) for i, p in enumerate(MARKERS.values())))
_CATS = list(MARKERS.keys())
_QUOTE_CATS = {"單字應"}  # 標記本身就是一句對白：說話者先看引號後面「她說」

# 反應類型表（style〈立體〉同一份；「已查」反應：行用這些詞）
TYPES = ["直接答", "講具體的事", "用行動回答", "反問", "開玩笑", "轉移話題", "生氣", "講錯話", "示弱", "吐槽", "回招", "停頓", "不說話"]
_TYPE_ALIAS = {"具體事": "講具體的事", "具體的事": "講具體的事", "行動": "用行動回答", "玩笑": "開玩笑", "轉移": "轉移話題",
               "換話題": "轉移話題", "不耐煩": "生氣", "誤會": "講錯話", "承認": "示弱", "加碼": "回招", "沉默": "不說話",
               "直答": "直接答"}

# ---------- 人名 ----------
_STOP = {"The", "GM", "MD", "de", "女士", "L", "C", "A", "I", "OK"}
_GENERIC = ["學生", "男人", "女人", "男孩", "女孩", "老人", "小孩", "人群", "大家", "全場", "全桌", "路人", "客人", "老闆",
            "店員", "服務生", "侍者", "同事", "下屬", "職員", "她們", "他們", "我們", "你們", "兩個人", "兩人", "大人們"]
_KIN = {"我媽": "媽", "我爸": "爸", "他媽": "媽", "他爸": "爸", "你媽": "媽", "你爸": "爸", "她爸": "@她爸", "她媽": "@她媽"}
_FEMALE_EXTRA = {"Idalie", "Ida", "媽", "Roz", "Tonks", "Yvonne", "Nolwenn", "真澄", "Cordelia", "Daphne", "Tracey", "Astoria"}


def _load_names():
    names, female = set(), set(_FEMALE_EXTRA)
    for k, v in gm.PERSON_ALIAS.items():
        for x in (k, v):
            if "、" in x or "（" in x:
                continue
            names.add(x)
            if " " in x and re.match(r"[A-Z]", x):
                names.add(x.split(" ")[0])
    try:
        import check_draft as cd
        names |= set(cd.ALL_SPEAKERS) | set(cd.GIRL_NAMES) | set(cd.IDA_NAMES)
        female |= set(cd.GIRL_NAMES) | set(cd.IDA_NAMES)
    except Exception:
        pass
    try:  # 02 人物卡、路人名冊的拉丁字母名（中文粗體多半是欄位名，不收）
        reg = gm.read("02_registry.md")
        for m in re.finditer(r"^(?:- |\| )★*\*\*([A-Z][A-Za-zéèêëïîôçàÉ'’\-]+)", reg, re.M):
            names.add(m.group(1))
    except Exception:
        pass
    names |= {"Ellery", "Eli", "Garnier", "Lupin", "Tonks", "Teddy", "Yvonne", "Nolwenn", "Kingsley", "Thibault",
              "Loïc", "Proudfoot", "Henri", "Pipeau", "Brioche"}
    names = {n for n in names if n and n not in _STOP and n not in ("她", "他", "我")}
    return sorted(names, key=len, reverse=True), female


_NAMES, _FEMALE = _load_names()
_TOKEN_RE = re.compile(
    "|".join(map(re.escape, sorted(_KIN, key=len, reverse=True))) + "|" +
    "|".join(map(re.escape, sorted(_GENERIC, key=len, reverse=True))) + "|" +
    r"(?<![A-Za-z])(?:" + "|".join(map(re.escape, [n for n in _NAMES if re.match(r"[A-Za-z]", n)])) + r")(?![A-Za-z])|" +
    "|".join(map(re.escape, [n for n in _NAMES if not re.match(r"[A-Za-z]", n)])) + "|她|他|我")
_TITLE_RE = re.compile(r"\s*(先生|太太|夫人|小姐)")
# 標記前緊貼的否定、規則語；標記所在子句有規則語 → 不算反應（「不准再用回招」「刪原……＝回招」「打破沉默」）
_META_BEFORE = re.compile(r"(?:不|別|禁|免|沒有|不准|不用|不寫|不要|用過|不套|不再用|禁用|打破|陷入|[＝=])[「『]?$")
_META_CLAUSE = re.compile(r"不准|不要|不寫|不套|不用|禁|別再|刪|作廢|撤回|避免|老梗|套版|公式")
_PHYS_KEEP = re.compile(r"把|放進|放回|放到|抽屜|口袋|信封|箱|收進")
_CARRY_START = re.compile(r"^\s*(?:又|也|還|才|就|卻|都|只|便|先|再|忽然|突然|稍微|輕輕|當場|跟著|手|手指|聲音|肩膀|眼睛|視線|筆|整個人)")
# 切句：句號、驚嘆、問號（不在引號收尾前）、換行、｜之後；→ 之前（設計檔的反應鏈）
_SENT_SPLIT = re.compile(r"(?<=[。！？])(?![」』])|(?<=[\n｜])|(?=→)")
_CLAUSE_SPLIT = re.compile(r"[，、；：]")
_SINGLE_Q = re.compile(MARKERS["單字應"])
_QSTART = re.compile(r"「((?:……|…)?(?:對了|話說|先不說這個|不說這個|那你呢|那妳呢|你不是也|妳不是也|誰說我|我早就|你以為我|妳以為我|不然你以為))")


def _mask_quotes(text):
    """對白內容不算旁白反應：單字應原樣留、換話題／回招開頭只留開頭，其餘整句換成「…」。"""
    def rep(m):
        q = m.group(0)
        if _SINGLE_Q.fullmatch(q):
            return q
        s = _QSTART.match(q)
        if s:
            return "「" + s.group(1) + "…」"
        return "「…」"
    return re.sub(r"「[^」\n]*」", rep, text)


def prep(text):
    """只留正文：去標題、▶、> 書信行，切在 ▶待選／已查 之前；對白遮掉。"""
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        s = line.strip()
        if s.startswith("▶待選") or s.startswith("**▶待選") or re.match(r"^已查[：:]", s):
            break
        if s.startswith("#") or s.startswith("▶") or s.startswith(">") or (s.startswith("〔") and s.endswith("〕")):
            out.append("")
            continue
        out.append(line)
    return _mask_quotes("\n".join(out))


class _Ctx:
    """代名詞消歧：最近兩句內提到的同性別名字優先；沒有才用場景預設。"""

    def __init__(self, pov):
        self.pov = pov  # "Ellery"（第一人稱）／"Idalie" 等（第三人稱段）／"design"／"?"
        self.mentions = []  # [(句序, 人)]
        self.sent = 0

    def note(self, person):
        if person and person not in ("路人", "?"):
            self.mentions.append((self.sent, person))

    def recent(self, female, exclude=()):
        for si, p in reversed(self.mentions):
            if self.sent - si > 2:
                break
            if p in exclude:
                continue
            if (p in _FEMALE) == female:
                return p
        return None

    def resolve(self, tok, after=""):
        if tok in _GENERIC:
            return "路人"
        if tok in _KIN:
            v = _KIN[tok]
            if v == "@她爸":
                return "Aurélien" if self.resolve("她") == "Idalie" else "?"
            if v == "@她媽":
                return "真澄" if self.resolve("她") == "Idalie" else "?"
            return v
        if tok == "我":
            return "Ellery" if self.pov == "Ellery" else "?"
        if tok == "她":
            r = self.recent(True)
            if r:
                return r
            return "Idalie" if self.pov in ("Ellery", "Idalie", "design") else (self.pov if self.pov in _FEMALE else "?")
        if tok == "他":
            r = self.recent(False, exclude=("Ellery",) if self.pov == "Ellery" else ())
            if r:
                return r
            return "Ellery" if self.pov == "design" else (self.pov if self.pov not in _FEMALE and self.pov not in ("Ellery", "Idalie", "?") else "?")
        t = _TITLE_RE.match(after)
        if t and re.match(r"[A-Z]", tok):
            return tok + " " + t.group(1)
        c = gm.canon_name(tok)
        return tok if "、" in c else c


def _cands(clause, ctx):
    return [(m.start(), m.end(), m.group(0)) for m in _TOKEN_RE.finditer(clause)]


def _pick(clause, ctx):
    cs = _cands(clause, ctx)
    for k, (st, en, tok) in enumerate(cs):
        if k + 1 < len(cs):
            between = clause[en:cs[k + 1][0]]
            if between.strip().endswith("的") and len(between) <= 10:
                continue  # 「Pansy 身旁的 Millicent」「坐在 Pansy 左邊靠窗的 Millicent」
        if tok in ("媽媽", "爸爸", "媽", "爸") and clause[max(0, st - 1):st] == "的":
            return "路人"  # 「Nora 的媽媽」
        return ctx.resolve(tok, clause[en:en + 6])
    return None


def _subject(before, ctx, last_who):
    """標記前的主詞：從最後一個子句往前找第一個有人的子句；最後子句有別的東西當主詞（白霜、雨）＝?。"""
    clauses = _CLAUSE_SPLIT.split(before)
    for idx in range(len(clauses) - 1, -1, -1):
        cl = clauses[idx]
        who = _pick(cl, ctx)
        if who:
            return who
        if idx == len(clauses) - 1:
            core = re.sub(r"[「」『』…\s]", "", cl)
            if len(core) >= 2 and not _CARRY_START.match(cl):
                return "?"
    return last_who


def _quote_speaker(seg, m, ctx, last_who):
    after = seg[m.end():m.end() + 12]
    am = re.match(r"\s*([^，。「」]{0,8}?)(?:說|問|答|應|回|小聲)", after)
    if am:
        w = _pick(am.group(1), ctx)
        if w:
            return w
    am = _TOKEN_RE.match(after.lstrip())
    if am and re.match(r"\s*" + re.escape(am.group(0)) + r"[^，。]{0,6}(?:說|問|答|應|回)", after):
        return ctx.resolve(am.group(0))
    before = seg[:m.start()]
    w = _pick(_CLAUSE_SPLIT.split(before)[-1], ctx) if before.strip() else None
    return w or "?"


def scan(text, pov="design", prepped=False):
    """回傳 [(人, 類別, 片段)]。pov：Ellery（第一人稱段）、Idalie 等（第三人稱段）、design（設計檔）、?。
    「路人」「?」不列入同人重複。"""
    if not prepped:
        text = prep(text) if pov != "design" else _mask_quotes(text)
    ctx = _Ctx(pov)
    hits = []
    last_who = "?"
    for seg in _SENT_SPLIT.split(text):
        if not seg.strip():
            continue
        ctx.sent += 1
        for m in _MARK_RE.finditer(seg):
            cat = _CATS[int(m.lastgroup[1:])]
            before = seg[:m.start()]
            clause = _CLAUSE_SPLIT.split(before)[-1]
            if _META_BEFORE.search(before[-6:]) or _META_CLAUSE.search(clause):
                continue
            if cat == "收著" and (_PHYS_KEEP.search(clause) or seg[m.end():m.end() + 1] == "了"):
                continue
            if cat not in _QUOTE_CATS and not m.group(0).startswith("「") and m.start() > 0 \
                    and seg[m.start() - 1] in "「『" and seg[m.end():m.end() + 1] in "」』":
                continue
            if cat in _QUOTE_CATS or m.group(0).startswith("「"):
                who = _quote_speaker(seg, m, ctx, last_who)
            else:
                who = _subject(before, ctx, last_who)
            s0 = max(0, m.start() - 18)
            hits.append((who, cat, seg[s0:m.end() + 8].strip()))
        sub = _pick(_CLAUSE_SPLIT.split(seg)[0], ctx) or _pick(seg, ctx)
        for mm in _TOKEN_RE.finditer(seg):
            ctx.note(ctx.resolve(mm.group(0), seg[mm.end():mm.end() + 6]) if mm.group(0) not in ("她", "他") else None)
        if sub and sub != "?":
            last_who = sub
    return hits


def repeats(hits, min_n=2):
    """同人同類 ≥ min_n 的組：[(人, 類別, 次數, [片段…])]（「?」「路人」不算）。"""
    c = Counter((w, k) for w, k, _ in hits if w not in ("?", "路人"))
    out = []
    for (w, k), n in c.items():
        if n >= min_n:
            out.append((w, k, n, [s for ww, kk, s in hits if ww == w and kk == k]))
    out.sort(key=lambda x: -x[2])
    return out


def _scene_pov(sc):
    if sc.get("is_elsewhere"):
        return "?"
    p = sc.get("pov") or ("Idalie" if sc.get("is_ida") else "Ellery")
    return gm.canon_name(p)


def check_reaction_lines(text, cast_hint=()):
    """「已查」的「反應：名字｜剛遇到什麼｜手上在做什麼｜想要什麼｜類型→類型」：缺、重複、不在表裡。"""
    out = []
    m = re.search(r"^已查[：:](.*)$", text.replace("\r\n", "\n"), re.S | re.M)
    if not m:
        return out
    lines = re.findall(r"反應[：:]\s*([^\n]+)", m.group(1))
    if cast_hint and not lines:
        out.append("[反應模式] 「已查」缺「反應：」行：有戲的人（至少 " + "、".join(cast_hint[:4]) +
                   "）各寫一行「反應：名字｜剛遇到什麼｜手上在做什麼｜這一刻想要什麼｜類型→類型」（00_rules 最優先② 7、L1027）")
    for ln in lines:
        parts = [p.strip() for p in ln.split("｜")]
        who = parts[0] if parts else "?"
        if len(parts) < 5:
            out.append(f"[反應模式] 「反應：{gm.clip(ln, 40)}」少欄位：要寫 名字｜剛遇到什麼｜手上在做什麼｜想要什麼｜類型")
            continue
        tags = [t.strip() for t in re.split(r"→|、|，|/|／", parts[-1]) if t.strip()]
        norm = [_TYPE_ALIAS.get(t, t) for t in tags]
        bad = [t for t in norm if t not in TYPES]
        if bad:
            out.append(f"[反應模式] {who} 的類型「{'、'.join(bad)}」不在反應類型表（style〈立體〉）")
        dup = [t for t, n in Counter(norm).items() if n >= 2 and t in TYPES]
        if dup:
            out.append(f"[反應模式] {who} 同一場同一類反應用了兩次以上：{'、'.join(dup)}（換一類，L1027）")
    return out


def draft_report(text, cur_mode=None):
    """check_draft 判斷型〔反應模式〕：逐場掃同場同人同類 ≥2；再查「已查」的反應：行。"""
    out = []
    try:
        scenes = gm.parse_scenes(text, cur_mode)
    except Exception:
        scenes = [{"place": "全文", "pov": "Ellery", "body": text}]
    present = Counter()
    for sc in scenes:
        hits = scan(prep(sc["body"]), _scene_pov(sc), prepped=True)
        for w, _, _ in hits:
            present[w] += 1
        for w, k, n, snips in repeats(hits):
            out.append(f"[反應模式] 同一場 {w}「{k}」×{n}（{gm.clip(sc.get('place', ''), 20)}）：同人同場不重複同一類反應；"
                       f"先答三件（剛遇到什麼／手上身體在做什麼／這一刻想要什麼）再換別類（00_rules 最優先② 7、L1027）")
            for s in snips[:3]:
                out.append(f"   · {s}")
    hint = []
    if re.search(r"Idalie|Ida(?![a-z])", text):
        hint.append("Idalie")
    hint += [w for w, _ in present.most_common(4) if w not in hint and w not in ("?", "路人", "Ellery")]
    out += check_reaction_lines(text, hint if re.search(r"^### #\d+", text, re.M) else ())
    return out


def recent_report(round_texts):
    """brief〈前三回合的反應標記〉：round_texts＝[(回合號, 正文)]；回傳一行行文字。"""
    seen = OrderedDict()
    for n, t in round_texts:
        for w, k, _ in _scan_round(t):
            if w in ("?", "路人"):
                continue
            seen.setdefault(w, OrderedDict()).setdefault(k, n)
    return ["%s：%s" % (w, "、".join("%s(#%d)" % (k, n) for k, n in ks.items())) for w, ks in seen.items()]


def recent_by_cast(round_texts, cast, back=2):
    """--cast 在場人：往回找各自最近 back 次有標記的回合（不限前三回合）。"""
    lines = []
    for who in cast:
        got = []
        for n, t in reversed(round_texts):
            ks = sorted({k for w, k, _ in _scan_round(t) if w == who})
            if ks:
                got.append("#%d %s" % (n, "、".join(ks)))
            if len(got) >= back:
                break
        if got:
            lines.append("%s：%s" % (who, "；".join(got)))
    return lines


def _scan_round(t):
    hits = []
    try:
        scenes = gm.parse_scenes(t)
    except Exception:
        scenes = [{"pov": "Ellery", "body": t}]
    for sc in scenes:
        hits += scan(prep(sc["body"]), _scene_pov(sc), prepped=True)
    return hits


# ---------- 設計檔掃描 ----------
_SEC_RE = re.compile(r"^(?:#|\d+\.\s|｜[①-⑳]?(?:★?（L\d+|\*\*(?:★?（L\d+|\d{1,2}/\d{1,2})))")


def design_sections(lines, lo, hi):
    """[(起始行號, 標題片段, 文字)]：標題、編號、「｜★（L…」「｜**M/D」「｜②**…」行開新段，其餘接上一段。"""
    secs = []
    cur = None
    for i in range(lo, hi + 1):
        if i - 1 >= len(lines):
            break
        s = lines[i - 1].rstrip("\r")
        if cur is None or _SEC_RE.match(s):
            cur = [i, s[:40], []]
            secs.append(cur)
        cur[2].append(s)
    return [(a, b, "\n".join(c)) for a, b, c in secs]


def chain_len(text):
    """預寫反應鏈：→ 連著幾步都含台詞（「…」）的最長長度。"""
    best = run = 0
    for part in text.split("→"):
        if "「" in part and len(part) < 160:
            run += 1
            best = max(best, run)
        else:
            run = 0
    return best


def main():
    ap = argparse.ArgumentParser(description="反應公式偵測（L1027）")
    ap.add_argument("file")
    ap.add_argument("--from", dest="lo", type=int, default=1)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 9)
    ap.add_argument("--min", type=int, default=2, help="同段同人同類幾次以上列出（預設 2）")
    ap.add_argument("--chain", type=int, default=5, help="反應鏈幾步以上列出（預設 5）")
    ap.add_argument("--stats", action="store_true", help="另印全範圍 人×類 次數")
    a = ap.parse_args()
    lines = open(a.file, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
    hi = min(a.hi, len(lines))
    total = Counter()
    nflag = nchain = 0
    for start, title, body in design_sections(lines, a.lo, hi):
        hits = scan(body, "design")
        total.update((w, k) for w, k, _ in hits)
        for w, k, n, snips in repeats(hits, a.min):
            nflag += 1
            print(f"{a.file}:{start}｜{title}…｜{w}「{k}」×{n}")
            for s in snips[:4]:
                print(f"   · {s}")
        cl = chain_len(body)
        if cl >= a.chain:
            nchain += 1
            print(f"{a.file}:{start}｜{title}…｜[反應鏈] 連續 {cl} 步預寫台詞（玩家有自由處只寫事實＋她要什麼＋不會做什麼＋候選，L1027④）")
    print(f"== 同段同人同類 ≥{a.min}：{nflag} 組｜反應鏈 ≥{a.chain} 步：{nchain} 段")
    if a.stats:
        print("== 全範圍 人×類（前 30）")
        for (w, k), n in total.most_common(30):
            print(f"   {w}「{k}」{n}")


if __name__ == "__main__":
    main()
