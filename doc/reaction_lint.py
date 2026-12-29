# -*- coding: utf-8 -*-
"""反應公式偵測（L1027，玩家 2026/11/30：「故事中所有人物不要都用套版公式在執行行為」）。

規則單一來源：00_rules〈最優先②〉7「反應從當下來、不套公式」＋ style〈立體〉反應類型表（＝本檔 TYPES）。
本檔只抓線索，判斷交給人：
  · check_draft.py 判斷型〔反應模式〕：①同一場、同一人、同一類公式標記 ≥2 ②「已查」的「反應：」行（核心的人缺行、類型重複、不在表裡）
  · check_draft.py〔看穿不講〕用本檔 KANCHUAN_RE（同一份詞表）
  · save.py 守門（save_gate）：反應：行缺／錯、或同場同人同類 ≥2 沒寫「反應略過：」→ 不准存
  · brief.py〈反應標記〉：在場人（沒給 --cast＝Idalie）最近兩次出場（正文標記＋「已查」反應：行的類型）＋近 20 回合偏食與詞表沒收的反覆短句（health_report）
  · 單獨跑＝掃設計檔（03 等）：同段同人同類＋預寫反應鏈（→ 連著好幾步都是台詞）
      python -X utf8 -I doc/reaction_lint.py doc/03_design.md --from 115 --to 1380 [--stats]
維護：
  · 同一類加說法 → 只改 MARKERS 那一行（test_engine 第 12 組有每類樣本＋doc/test_reaction_cases.txt 對抗案例守著）
  · 新增一類 → MARKERS 加一行＋test_engine samples 補一個樣本
  · 新角色 → 照常登記 gm.PERSON_ALIAS 或 check_draft 名單（ALL_SPEAKERS／GIRL_NAMES），這裡自動讀；動物進 _ANIMALS
  · 反應類型表改了 → 改 TYPES，同步 style〈立體〉（test_engine 會比對）
  · 誤判了 → 先在 test_reaction_cases.txt 加一個重現案例，再修
"""
import argparse
import os
import re
import sys
from collections import Counter, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

# ---------- 公式標記（類別 → 正規式；只放「被當成萬用反應」的固定說法） ----------
_QEND = r"[^」\n]*」"  # 對白開頭型標記吃到引號結尾（遮罩後是「對了…」）
MARKERS = OrderedDict([
    ("停頓", r"停一下|停了一下|頓了一下|頓一下|愣了一下|愣一下|愣住|停住|停了一拍|停一拍|頓了一拍|停很久|停了很久|僵住|僵了一下|"
             r"停在半空|停頓了"),
    ("沉默", r"不說話|沒說話|沒有說話|沒出聲|沒有出聲|不出聲|沒作聲|一聲不吭|沒接話|沒有接話|不接話|沒答話|沒有答話|沒回答|沒有回答|"
             r"不回答|沒講話|不講話|(?<!還)沒有開口|(?<!還)沒開口|安靜了一下|安靜一下|靜了一下|沉默"),
    ("單字應", r"「(?:……|…)?(?:嗯|喔|哦)[。，…]*」"),
    ("換話題", r"換話題|換了個話題|換個話題|岔開|轉移話題|轉開話題|把話題[^，。]{0,3}帶過|一句帶過|打哈哈|"
               r"「(?:……|…)?(?:對了|話說|先不說這個|不說這個)" + _QEND),
    ("收著", r"收著|沒講破|不講破|沒說破|不說破|沒點破|不點破|沒戳破|不戳破"),
    ("不追問", r"不追問|沒追問|不再問|沒再問|沒有再問|不多問|沒多問|什麼也沒問|什麼都沒問|半個字也沒問|沒再追|不再追|"
               r"(?<![要會還就])(?:不問|沒問)(?![題到完過了起清])"),
    ("站很久", r"站很久|站了很久|站了好一會|站了一會"),
    ("笑一下", r"笑了一下|笑了笑|笑一下|笑了一聲|笑出聲|笑出來|忍不住笑"),
    ("別開眼", r"看向窗外|看著窗外|別開臉|偏開臉|移開視線|轉開視線|收回視線|把眼睛轉開|眼睛移去看|頭也沒抬|頭都沒抬"),
    ("回招", r"回招|加碼|反將|不認輸|「(?:那你呢|那妳呢|你不是也|妳不是也|誰說我|我早就|你以為我|妳以為我|不然你以為)" + _QEND),
    ("壓低聲音", r"壓低聲音|壓低了聲音|壓低嗓子"),
    ("皺眉", r"皺眉|皺起眉|皺著眉|皺了皺眉"),
    ("嘆氣", r"嘆了口氣|嘆了一口氣|嘆氣|吐了一口氣|呼出一口氣"),
    ("抓頭", r"抓了抓後腦勺|抓抓頭|抓了抓頭|搔了搔頭|摸摸後腦勺"),
    ("點頭", r"點點頭|點了點頭|點了一下頭|點頭|應了一聲"),  # 體檢（health_report）抓到 #659–#678 有 7 回出現
])
_MARK_RE = re.compile("|".join("(?P<c%d>%s)" % (i, p) for i, p in enumerate(MARKERS.values())))
_CATS = list(MARKERS.keys())
_DESIGN_STRICT = {"收著", "不追問"}  # 設計檔裡沒寫主詞的「不點破／不追問」多半是寫作指示，要同一子句有人才算

# 「看穿不講」（L1001）：check_draft〔看穿不講〕共用這一份
KANCHUAN_RE = re.compile(
    r"(?:看得出|看出來|看出|看穿|看懂|猜到|猜得到|聽出來|聽得出)[^。！？\n」]{0,24}?"
    r"(?:沒有問|(?:沒問|不問)(?![題到完過了起清])|沒追問|不追問|沒說破|不說破|沒講破|不講破|沒戳破|不戳破|沒點破|不點破|"
    r"什麼都沒說|什麼都不說|什麼都沒問|一句都沒問)")

# 反應類型表（style〈立體〉同一份；「已查」反應：行用這些詞）
TYPES = ["直接答", "講具體的事", "用行動回答", "反問", "開玩笑", "轉移話題", "生氣", "講錯話", "示弱", "吐槽", "回招", "停頓", "不說話"]
_TYPE_ALIAS = {"具體事": "講具體的事", "具體的事": "講具體的事", "行動": "用行動回答", "玩笑": "開玩笑", "轉移": "轉移話題",
               "換話題": "轉移話題", "不耐煩": "生氣", "誤會": "講錯話", "承認": "示弱", "加碼": "回招", "沉默": "不說話",
               "直答": "直接答"}

# ---------- 人名 ----------
_STOP = {"The", "GM", "MD", "de", "女士", "L", "C", "A", "I", "OK"}
_ANIMALS = {"Brioche", "Cassis", "Madeleine", "Pudding", "Hedwig", "Crookshanks", "Scabbers", "Errol", "Fang", "Trevor",
            "Pigwidgeon", "Hermes", "Norbert", "Buckbeak", "Mrs. Norris"}
_GENERIC = ["學生", "小精靈", "家庭小精靈", "男人", "女人", "男孩", "女孩", "老人", "小孩", "人群", "大家", "全場", "全桌", "路人", "客人", "老闆",
            "店員", "服務生", "侍者", "同事", "下屬", "職員", "她們", "他們", "我們", "你們", "兩個人", "兩人", "大人們"]
_KIN = {"我媽": "媽", "我爸": "爸", "他媽": "@他媽", "他爸": "@他爸", "你媽": "?", "你爸": "?", "她爸": "@她爸", "她媽": "@她媽"}
_FEMALE_EXTRA = {"Idalie", "Ida", "媽", "Roz", "Tonks", "Yvonne", "Nolwenn", "真澄", "Cordelia", "Daphne", "Tracey", "Astoria"}
# 非人主詞（白霜、雨勢、鐘……）：標記前最後一個子句沒有人、卻有這些＝主詞不是人；只有地點（「家裡安靜了一下」）也是
_ENV_RE = re.compile(r"玻璃|白霜|霜|雨勢|雨聲|下雨|風|雪|聲音|鐘|茶壺|火車|潮水|音樂|歌聲|電話|鈴聲|空氣|燈光|陽光|月光|光線|天色|蠟燭|水壺")
# 只看子句開頭的主詞位置（可帶「外面的／玻璃上的」）；「握著電話停了一下」的電話是受詞，不算
_ENV_HEAD = re.compile(r"^\s*(?:[^，。「」]{0,4}的)?(?:" + _ENV_RE.pattern + r")")
_PLACES = {"家裡", "客廳", "屋裡", "店裡", "走廊", "大廳", "教室", "房間", "外面", "樓上", "樓下", "車廂", "餐桌", "全場"}
_GENERIC_F = {"女人", "女孩"}


def _load_names():
    names, female, surnames = set(), set(_FEMALE_EXTRA), set()
    for k, v in gm.PERSON_ALIAS.items():
        for x in (k, v):
            if "、" in x or "（" in x:
                continue
            names.add(x)
            if " " in x and re.match(r"[A-Z]", x):
                names.add(x.split(" ")[0])
                surnames.add(x.split(" ")[-1])
                surnames.add(" ".join(x.split(" ")[1:]))  # 「de Valombre」
    try:
        import check_draft as cd
        names |= set(cd.ALL_SPEAKERS) | set(cd.GIRL_NAMES) | set(cd.IDA_NAMES)
        female |= set(cd.GIRL_NAMES) | set(cd.IDA_NAMES)
    except Exception:
        pass
    try:  # 02 人物卡、路人名冊的拉丁字母名（中文粗體多半是欄位名，不收）
        reg = gm.read("02_registry.md")
        for m in re.finditer(r"^(?:- |\| )★*\*\*([A-ZÉÈÊÀÇ][A-Za-zéèêëïîôçàÉ'’\-]+)", reg, re.M):
            names.add(m.group(1))
    except Exception:
        pass
    names |= {"Ellery", "Eli", "Garnier", "Lupin", "Tonks", "Teddy", "Yvonne", "Nolwenn", "Kingsley", "Thibault",
              "Loïc", "Proudfoot", "Henri", "Pipeau"}
    names = {n for n in names if n and n not in _STOP and n not in _ANIMALS and n not in ("她", "他", "我")}
    return sorted(names, key=len, reverse=True), female, surnames


_NAMES, _FEMALE, _SURNAMES = _load_names()
_TOKEN_RE = re.compile(
    "|".join(map(re.escape, sorted(_KIN, key=len, reverse=True))) + "|" +
    "|".join(map(re.escape, sorted(_GENERIC, key=len, reverse=True))) + "|" +
    r"(?<![A-Za-z])(?:" + "|".join(map(re.escape, [n for n in _NAMES if re.match(r"[A-Za-zÉÈÊÀÇ]", n)])) + r")(?![A-Za-zéèêëïîôçà])|" +
    "|".join(map(re.escape, [n for n in _NAMES if not re.match(r"[A-Za-zÉÈÊÀÇ]", n)])) + "|她|他|我")
_TITLE_RE = re.compile(r"\s*(先生|太太|夫人|小姐)")
_PRON = ("她", "他")


def canon(tok):
    """人名正規化：照 PERSON_ALIAS，但合體別名（Fred、George）不合體。"""
    c = gm.canon_name(tok)
    return tok if "、" in c else c


# 標記前緊貼的否定、規則語；標記所在子句有寫作規則語 → 不算反應（「不准再用回招」「刪原……＝回招」「旁白不點破」「打破沉默」）
_META_BEFORE = re.compile(r"(?:不|別|禁|免|沒有|不准|不用|不寫|用過|不套|不再用|禁用|打破|陷入|[＝=])[「『]?$")
_META_CLAUSE = re.compile(r"不准|不寫|不套|禁|別再|刪|作廢|撤回|老梗|套版|公式|旁白|讀者|演時|GM")
_PHYS_KEEP = re.compile(r"把|放進|放回|放到|抽屜|口袋|信封|箱|收進")
# 切句：句號、驚嘆、問號（不在引號收尾前）、換行、｜之後；→ 之前（設計檔的反應鏈）
_SENT_SPLIT = re.compile(r"(?<=[。！？])(?![」』])|(?<=[\n｜])|(?=→)")
_CLAUSE_SPLIT = re.compile(r"[，、；：]")
_SINGLE_Q = re.compile(MARKERS["單字應"])
_QSTART = re.compile(r"「((?:……|…)?(?:對了|話說|先不說這個|不說這個|那你呢|那妳呢|你不是也|妳不是也|誰說我|我早就|你以為我|妳以為我|不然你以為))")
_SAY = r"(?:說|問|答|應|回|道|喊|小聲|低聲)"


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


_YICHA = re.compile(r"^\s*\**已查\**[：:]")


def prep(text):
    """只留正文：去標題、▶、> 書信行，切在 ▶待選／已查（含粗體 **已查**）之前；對白遮掉。"""
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        s = line.strip()
        if s.startswith("▶待選") or s.startswith("**▶待選") or _YICHA.match(s):
            break
        if s.startswith("#") or s.startswith("▶") or s.startswith(">") or (s.startswith("〔") and s.endswith("〕")):
            out.append("")
            continue
        out.append(line)
    return _mask_quotes("\n".join(out))


class _Ctx:
    """代名詞消歧：最近兩句內提到的同性別人優先（上一句的主詞最後記＝最優先）；沒有才往整場找、再用場景預設。
    路人也記（男／女），免得「有個老人……他停了一下」被整場回溯劫給早先出場的具名角色。"""

    def __init__(self, pov):
        self.pov = pov  # "Ellery"（第一人稱段）／"Idalie" 等（第三人稱段）／"design"／"?"
        self.mentions = []  # [(句序, 句中位置, 人)]；路人記成 "路人M"／"路人F"
        self.sent = 0
        self.qs = []  # 對白說話者（交替推算用；連續同一人只記一次）

    def note(self, person, generic_tok=None, pos=10 ** 9):
        if generic_tok:
            self.mentions.append((self.sent, pos, "路人F" if generic_tok in _GENERIC_F else "路人M"))
        elif person and person not in ("路人", "?"):
            self.mentions.append((self.sent, pos, person))

    def recent(self, female, exclude=(), window=2, limit=None):
        """limit：同一句只看這個位置之前提到的人（「他要我們……」的「他」不能指後面的「我們」）。"""
        for si, pos, p in reversed(self.mentions):
            if window is not None and self.sent - si > window:
                break
            if limit is not None and si == self.sent and pos >= limit:
                continue
            if p in exclude:
                continue
            if p.startswith("路人"):
                if (p == "路人F") == female:
                    return "路人"
                continue
            if (p in _FEMALE) == female:
                return p
        return None

    def resolve(self, tok, after="", limit=None):
        if tok in _GENERIC:
            return "路人"
        if tok in _KIN:
            v = _KIN[tok]
            if v.startswith("@"):
                base = self.resolve(v[1], limit=limit)
                if v == "@她爸":
                    return "Aurélien" if base == "Idalie" else "?"
                if v == "@她媽":
                    return "真澄" if base == "Idalie" else "?"
                if base == "Ellery":
                    return "爸" if v == "@他爸" else "媽"
                return "?"
            return v
        if tok == "我":
            return "Ellery" if self.pov == "Ellery" else "?"
        if tok == "她":
            r = self.recent(True, limit=limit)
            if r:
                return r
            if self.pov in ("Ellery", "Idalie", "design"):
                return "Idalie"
            return self.pov if self.pov in _FEMALE else "?"
        if tok == "他":
            ex = ("Ellery",) if self.pov == "Ellery" else ()
            r = self.recent(False, exclude=ex, limit=limit) or self.recent(False, exclude=ex, window=None, limit=limit)
            if r:
                return r
            if self.pov == "design":
                return "Ellery"
            return self.pov if (self.pov not in _FEMALE and self.pov not in ("Ellery", "Idalie", "?")) else "?"
        t = _TITLE_RE.match(after)
        if t and tok in _SURNAMES:
            return tok + " " + t.group(1)  # 「Greengrass 先生」「de Valombre 先生」不是 Daphne、Ida
        return canon(tok)


def _cands(clause):
    return [(m.start(), m.end(), m.group(0)) for m in _TOKEN_RE.finditer(clause)]


def _pick(clause, ctx, off=None):
    """off＝這個子句在句中的起點（給代名詞 limit 用）；None＝不限。"""
    cs = _cands(clause)
    for k, (st, en, tok) in enumerate(cs):
        if k + 1 < len(cs):
            between = clause[en:cs[k + 1][0]]
            if between.strip().endswith("的") and len(between) <= 10:
                continue  # 「Pansy 身旁的 Millicent」「坐在 Pansy 左邊靠窗的 Millicent」
        if re.search(r"[對跟向朝給替]\s*$", clause[max(0, st - 3):st]):
            continue  # 「轉頭對 Daphne 說」：Daphne 是聽的人
        if tok in ("媽", "爸") and clause[max(0, st - 1):st] == "的":
            return "路人"  # 「Nora 的媽媽」
        return ctx.resolve(tok, clause[en:en + 6], limit=None if off is None else off + st)
    return None


def _clauses(text):
    """[(起點, 子句)]，照 _CLAUSE_SPLIT 切。"""
    out, st = [], 0
    for m in _CLAUSE_SPLIT.finditer(text):
        out.append((st, text[st:m.start()]))
        st = m.end()
    out.append((st, text[st:]))
    return out


def _subject(before, ctx, last_who, strict=False):
    """標記前的主詞：從最後一個子句往前找第一個有人的子句。
    最後子句沒有人、卻是非人主詞（白霜、雨勢、鐘）或只有地點（家裡）＝?。strict（設計檔的收著／不追問）：同子句沒人就不算。"""
    clauses = _clauses(before)
    for idx in range(len(clauses) - 1, -1, -1):
        off, cl = clauses[idx]
        who = _pick(cl, ctx, off)
        if who:
            return who
        if strict:
            return None
        if idx == len(clauses) - 1:
            core = re.sub(r"[「」『』…\s]|[又也都才就還卻跟著]", "", cl)
            if _ENV_HEAD.match(cl) or core in _PLACES:
                return "?"
    return last_who


def _quote_speaker(seg, qs, qe, ctx, last_who):
    """一句對白的說話者：①前面「X（做什麼）：」②後面「X 說／問」③引號在句首、後面接的人不是我＝他（「嗯。」Idalie 把書翻過一頁）
    ④引號前同一句有人 ⑤交替（前前一句的人，連續同一人只算一次）⑥句首引號＝上一句的主詞（「Lupin 收好羊皮紙。「對了…」」）⑦?。"""
    before = seg[:qs].rstrip()
    if re.search(r"[：:]$", before):
        w = _subject(before.rstrip("：: "), ctx, None)
        if w and w != "?":
            return w
    after = seg[qe:qe + 20].lstrip()
    am = _TOKEN_RE.match(after)
    if am:
        rest = after[am.end():am.end() + 8]
        tok = am.group(0)
        if re.match(r"[^，。「」]{0,4}?" + _SAY, rest):
            return ctx.resolve(tok, rest)
        if not before.strip() and tok != "我":
            return ctx.resolve(tok, rest)
    if before.strip() and not re.search(r"[。！？」]$", before):
        w = _subject(before, ctx, None)
        if w and w != "?":
            return w
    if len(ctx.qs) >= 2:
        return ctx.qs[-2]
    if not before.strip() and last_who not in ("?", None, "Ellery" if ctx.pov == "Ellery" else ""):
        return last_who
    return "?"


def _analyze(text, pov):
    """單一分析器：回傳 (hits=[(人, 類別, 片段)], talk=Counter(說話者→對白句數), acts=Counter(子句主詞→次數))。
    scan、core_cast 共用。"""
    ctx = _Ctx(pov)
    hits, talk, acts = [], Counter(), Counter()
    last_who = "?"
    for seg in _SENT_SPLIT.split(text):
        if not seg.strip():
            continue
        ctx.sent += 1
        design_line = pov == "design" or seg.lstrip().startswith("｜")
        toks = [(m.start(), m.group(0)) for m in _TOKEN_RE.finditer(seg)]
        state = {"noted": 0}

        def note_until(pos):
            while state["noted"] < len(toks) and toks[state["noted"]][0] < pos:
                st, tok = toks[state["noted"]]
                if tok in _GENERIC:
                    ctx.note(None, generic_tok=tok, pos=st)
                elif tok not in _PRON:
                    ctx.note(ctx.resolve(tok, seg[st + len(tok):st + len(tok) + 6]), pos=st)
                state["noted"] += 1

        events = [(m.start(), 0, m) for m in re.finditer(r"「[^」\n]*」", seg)] + \
                 [(m.start(), 1, m) for m in _MARK_RE.finditer(seg)]
        qspk = {}
        for pos, kind, m in sorted(events, key=lambda e: (e[0], e[1])):
            note_until(pos)
            if kind == 0:
                sp = _quote_speaker(seg, m.start(), m.end(), ctx, last_who)
                qspk[m.start()] = sp
                talk[sp] += 1
                if not ctx.qs or ctx.qs[-1] != sp:
                    ctx.qs.append(sp)
                if sp not in ("?", "路人"):
                    ctx.note(sp, pos=m.start())
                continue
            cat = _CATS[int(m.lastgroup[1:])]
            before = seg[:m.start()]
            clause = _CLAUSE_SPLIT.split(before)[-1]
            if _META_BEFORE.search(before[-6:]) or _META_CLAUSE.search(clause):
                continue
            if cat == "收著" and (_PHYS_KEEP.search(clause) or seg[m.end():m.end() + 1] == "了"):
                continue
            if m.group(0).startswith("「"):
                who = qspk.get(m.start(), "?")
            else:
                who = _subject(before, ctx, last_who, strict=design_line and cat in _DESIGN_STRICT)
                if who is None:
                    continue
            s0 = max(0, m.start() - 18)
            hits.append((who, cat, seg[s0:m.end() + 8].strip()))
        note_until(len(seg))
        for off, cl in _clauses(_mask_quotes(seg)):
            w = _pick(cl, ctx, off)
            if w and w not in ("?", "路人"):
                acts[w] += 1
        sub = _pick(_CLAUSE_SPLIT.split(seg)[0], ctx) or _pick(seg, ctx)
        if sub and sub != "?":
            ctx.note(sub)  # 上一句的主詞最後記＝下一句「她／他」優先指它
            last_who = sub
    return hits, talk, acts


def scan(text, pov="design", prepped=False):
    """回傳 [(人, 類別, 片段)]。pov：Ellery（第一人稱段）、Idalie 等（第三人稱段）、design（設計檔）、?。
    「路人」「?」不列入同人重複。"""
    if not prepped:
        text = prep(text) if pov != "design" else _mask_quotes(text)
    return _analyze(text, pov)[0]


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
    if re.search(r"^\s*｜★?（L|\n\s*｜", "\n" + sc.get("body", "")):
        return "design"
    p = sc.get("pov") or ("Idalie" if sc.get("is_ida") else "Ellery")
    if p == "Ellery":  # 「── Tracey｜地點 ──」這類其他人的第三人稱段（gm 只認 Idalie／Daphne）
        mm = re.match(r"^([^｜\s]+)｜", sc.get("place", ""))
        if mm and mm.group(1) in _NAMES and mm.group(1) != "Ellery":
            return canon(mm.group(1))
    return canon(p)


def _scenes(text, cur_mode=None):
    try:
        return gm.parse_scenes(text, cur_mode)
    except Exception:
        return [{"place": "全文", "pov": "Ellery", "body": text}]


def _yicha_block(text):
    m = re.search(r"^\s*\**已查\**[：:](.*)$", text.replace("\r\n", "\n"), re.S | re.M)
    return m.group(1) if m else None


def reaction_lines(text):
    """「已查」的反應：行 → [(名字, [類型…], 原行)]。"""
    blk = _yicha_block(text)
    if blk is None:
        return []
    out = []
    for ln in re.findall(r"(?m)^\s*[-*•]?\s*反應[：:]\s*(.+)$", blk):
        parts = [p.strip() for p in ln.split("｜")]
        tags = [t.strip() for t in re.split(r"→|、|，|/|／", parts[-1]) if t.strip()] if len(parts) >= 3 else []
        out.append((canon(parts[0]) if parts else "?", [_TYPE_ALIAS.get(t, t) for t in tags], ln))
    return out


def check_reaction_lines(text, core=()):
    """「已查」的「反應：名字｜當下（剛遇到／手上／想要）｜類型→類型」：核心的人缺行、類型重複、不在表裡。"""
    if _yicha_block(text) is None:
        return []
    out = []
    rl = reaction_lines(text)
    have = {w for w, _, _ in rl}
    miss = [w for w in core if w not in have]
    if miss:
        out.append("[反應模式] 「已查」缺這些人的「反應：」行：" + "、".join(miss) +
                   "（格式「反應：名字｜當下（剛遇到什麼／手上在做什麼／這一刻想要什麼）｜類型→類型」；00_rules 最優先② 7、L1027）")
    for who, tags, ln in rl:
        if not tags:
            out.append(f"[反應模式] 「反應：{gm.clip(ln, 40)}」少欄位：要寫 名字｜當下（剛遇到／手上／想要）｜類型→類型")
            continue
        bad = [t for t in tags if t not in TYPES]
        if bad:
            out.append(f"[反應模式] {who} 的類型「{'、'.join(bad)}」不在反應類型表（style〈立體〉）")
        dup = [t for t, n in Counter(tags).items() if n >= 2 and t in TYPES]
        if dup:
            out.append(f"[反應模式] {who} 的「反應：」行類型重複：{'、'.join(dup)}（同場不重複同一類，換一類，L1027）")
    return out


def core_cast(text, cur_mode=None):
    """要寫「反應：」行的核心的人：Idalie（有她的視角段、或她講話、或她當主詞做事；只被提到不算）＋講了兩句以上對白的人，
    最多 3 個（說話者跟 scan 同一套分析器）。"""
    core = []
    talk, acts, ida_pov = Counter(), Counter(), False
    for sc in _scenes(text, cur_mode):
        pv = _scene_pov(sc)
        ida_pov = ida_pov or pv == "Idalie"
        _, t, a = _analyze(prep(sc["body"]), pv)
        talk.update(t)
        acts.update(a)
    if ida_pov or talk["Idalie"] or acts["Idalie"]:
        core.append("Idalie")
    for w, n in talk.most_common():
        if n >= 2 and w not in core and w not in ("Ellery", "?", "路人"):
            core.append(w)
    return core[:3]


def draft_report(text, cur_mode=None):
    """check_draft 判斷型〔反應模式〕：逐場掃同場同人同類 ≥2；再查「已查」的反應：行。"""
    out = []
    for sc in _scenes(text, cur_mode):
        hits = scan(prep(sc["body"]), _scene_pov(sc), prepped=True)
        for w, k, n, snips in repeats(hits):
            out.append(f"[反應模式] 同一場 {w}「{k}」×{n}（{gm.clip(sc.get('place', ''), 20)}）：同人同場不重複同一類反應；"
                       f"先答三件（剛遇到什麼／手上身體在做什麼／這一刻想要什麼）再換別類（00_rules 最優先② 7、L1027）")
            for s in snips[:3]:
                out.append(f"   · {s}")
    out += check_reaction_lines(text, core_cast(text, cur_mode))
    return out


_ROUND_CACHE = {}


def _scan_round(t):
    if t in _ROUND_CACHE:
        return _ROUND_CACHE[t]
    _ROUND_CACHE[t] = _scan_round_raw(t)
    return _ROUND_CACHE[t]


def _scan_round_raw(t):
    hits = []
    for sc in _scenes(t):
        hits += scan(prep(sc["body"]), _scene_pov(sc), prepped=True)
    for who, tags, _ in reaction_lines(t):  # 當回「已查」反應：行的類型也算（回招、開玩笑這種正文抓不到的）
        hits += [(who, "已查:" + tg, "") for tg in tags if tg in TYPES]
    return hits


def recent_by_cast(round_texts, cast, back=2):
    """--cast 在場人：往回找各自最近 back 次有標記的回合（不限前三回合）；名字照本檔 canon（雙胞胎不合體）。"""
    lines = []
    for who in dict.fromkeys(canon(c) for c in cast if c.strip()):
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


def health_report(round_texts, min_n=4, share=0.3, new_min=4, new_top=5):
    """brief 體檢（乙）：最近 N 回合每人最常用的那一類占他全部標記 ≥share 且 ≥min_n 次 → 標出；
    再找正文裡反覆出現、MARKERS 沒收的短句（≥4 回合都有）＝可能的新套版，給 GM 判斷要不要加進 MARKERS。"""
    per = {}
    for _, t in round_texts:
        for w, k, _ in _scan_round(t):
            if w not in ("?", "路人"):
                per.setdefault(w, Counter())[k] += 1
    out = []
    for w, c in per.items():
        k, n = c.most_common(1)[0]
        tot = sum(c.values())
        if n >= min_n and n / tot >= share:
            out.append("%s「%s」%d/%d（%d%%）" % (w, k, n, tot, round(100 * n / tot)))
    seen = Counter()
    for _, t in round_texts:
        body = _mask_quotes(prep(t))
        cls = set()
        for cl in re.split(r"[，。！？；、\n]", body):
            cl = _TOKEN_RE.sub("", cl).strip(" 　…「」")
            if 3 <= len(cl) <= 8 and re.fullmatch(r"[一-鿿]+", cl) and not _MARK_RE.search(cl):
                cls.add(cl)
        seen.update(cls)
    new = [f"「{c}」×{n}回" for c, n in seen.most_common(new_top) if n >= new_min]
    return out, new


SOFT_CATS = {"點頭", "笑一下"}  # ★2026/12/07 Claude×agy：誤報最多（同一個笑、咒語造成的笑），存檔只提示不擋；check_draft 照列


def _sentence_groups(body, cat):
    """這一場裡某一類標記分成幾句：兩次之間沒有句號、問號、驚嘆號、換行＝同一句（同一件事），只算一次。"""
    pat = re.compile(MARKERS[cat])
    groups, last_end = 0, None
    for m in pat.finditer(body):
        if last_end is None or re.search(r"[。！？\n]", body[last_end:m.start()]):
            groups += 1
        last_end = m.end()
    return groups


# ★L1194（玩家 2026/12/07）設計檔替 Ellery（玩家角色）寫死反應 → 提醒改成「玩家演時選＋2–3 個建議」
_ELLERY_VERB = re.compile(r"先悶著|悶著|悶到|故意不問|收起來|吞下去|忍著不講|留著不講|不跟她講|先不講")
_ELLERY_FREE = re.compile(r"玩家|演時|預設|建議|由他選|他選")
_OTHER_MALE = re.compile(r"Draco|Harry|Ron|Lupin|Snape|Michael|Terry|Anthony|Garrett|Julian|Aurélien|Edmund|Fred|George|Neville|Percy|Eddie|Stephen|爸")


def ellery_preset(text):
    """[(行號, 片段)]：同一句裡主詞是 Ellery（寫明 Ellery，或只有「他」、前面沒提到別的男生）的預寫吞忍反應，
    同一行沒有「玩家／演時／預設／建議」。只掛 cal.py add 與 brief 近期排程（不掃 875 KB 的 03 全檔）。"""
    out = []
    for i, l in enumerate(text.split("\n"), 1):
        if _ELLERY_FREE.search(l):
            continue
        for m in _ELLERY_VERB.finditer(l):
            sent = re.split(r"[。！？；｜]", l[:m.start()])[-1]
            subj = [(x.start(), x.group(0)) for x in re.finditer(r"Ellery|他", sent)]
            if not subj:
                continue
            if subj[-1][1] == "他" and _OTHER_MALE.search(sent[:subj[-1][0]]) and "Ellery" not in sent:
                continue
            out.append((i, l[max(0, m.start() - 10):m.end() + 6]))
    return out


def save_gate(text):
    """save.py 存檔守門（甲）：「反應：」行有錯（核心的人缺行、少欄位、類型重複或不在表）一律不准存；
    同場同人同類標記 ≥2 也不准存，除非「已查」寫「反應略過：名字「類別」：為什麼這次是對的」。"""
    core = core_cast(text)
    if _yicha_block(text) is None and core:
        return ["[反應模式] 沒有「已查」段：核心的人（%s）要在「已查」寫「反應：」行" % "、".join(core)]
    errs = [x for x in check_reaction_lines(text, core) if x.startswith("[反應模式]")]
    blk = _yicha_block(text) or ""
    skips = {(canon(m.group(1).strip()), m.group(2).strip())  # 名字照 canon（寫 Julian、Ida 也對得上 爸、Idalie）
             for m in re.finditer(r"(?m)^\s*[-*•]?\s*反應略過[：:]\s*([^「\n]+?)\s*「([^」\n]+)」", blk)}
    for sc in _scenes(text):
        for w, k, n, sn in repeats(scan(prep(sc["body"]), _scene_pov(sc), prepped=True)):
            if k in SOFT_CATS:
                continue
            n = min(n, _sentence_groups(prep(sc["body"]), k))
            if n >= 2 and (w, k) not in skips:
                errs.append(f"[反應模式] 同一場 {w}「{k}」×{n}：改成別類，或「已查」寫「反應略過：{w}「{k}」：為什麼這次是對的」")
    return errs


# ---------- 設計檔掃描 ----------
_SEC_RE = re.compile(r"^(?:#|\d+\.\s|〔|｜[①-⑳]?(?:★?（L\d+|\*\*))")


def design_sections(lines, lo, hi):
    """[(起始行號, 標題片段, 文字)]：標題、編號、〔〕、「｜★（L…」「｜**…」「｜②**…」行開新段，其餘接上一段。"""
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
