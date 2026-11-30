# -*- coding: utf-8 -*-
"""反應公式偵測（L1027，玩家 2026/11/30：「故事中所有人物不要都用套版公式在執行行為」）。

規則單一來源：00_rules〈最優先②〉7 之「反應從當下來、不套公式」＋ style〈立體〉反應類型表。
本檔只抓「公式標記」（停一下、不說話、「嗯。」、換話題……），判斷交給人：
  · check_draft.py 判斷型〔反應模式〕：同一場、同一人、同一類標記出現兩次以上 → 列出
  · brief.py〈前三回合的反應標記〉：最近三回合誰用過哪類 → 這回換別類
  · 單獨跑＝掃設計檔（03 等）：
      python -X utf8 -I doc/reaction_lint.py doc/03_design.md --from 115 --to 1360
      python -X utf8 -I doc/reaction_lint.py doc/03_design.md --from 115 --to 1360 --stats
維護：新的套版說法只加進下面 MARKERS 一處；test_engine.py 有正反樣本守著。
"""
import argparse
import os
import re
import sys
from collections import Counter, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

# 類別 → 正規式（只放「被當成萬用反應」的固定說法；要加就加這裡）
MARKERS = OrderedDict([
    ("停頓", r"停一下|停了一下|頓了一下|頓一下|愣了一下|愣一下|停住"),
    ("沉默", r"不說話|沒說話|沒有說話|沒出聲|不出聲|沒接話|不接話|安靜了一下|安靜一下|沉默"),
    ("單字應", r"「(?:……|…)?嗯[。…]*」"),
    ("換話題", r"換話題|換了個話題|換個話題|岔開|轉移話題|轉開話題"),
    ("收著", r"收著|沒講破|不講破|沒說破|不說破"),
    ("不追問", r"不追問|沒追問|不再問|沒再問|沒有再問"),
    ("站很久", r"站很久|站了很久|站了好一會|站了一會"),
    ("笑一下", r"笑了一下|笑了笑|笑一下"),
    ("別開眼", r"看向窗外|看著窗外|別開臉|移開視線|轉開視線"),
    ("回招", r"回招|加碼|反將|不認輸|蓋過他|蓋過她"),
])
_MARK_RE = re.compile("|".join("(?P<c%d>%s)" % (i, p) for i, p in enumerate(MARKERS.values())))
_CATS = list(MARKERS.keys())

# 人名：PERSON_ALIAS 的鍵與值＋02_registry 粗體人名（拉丁字母只認名單裡的，免得 Yesterday、MD 被當人）＋代名詞
def _known_names():
    names = set()
    for k, v in gm.PERSON_ALIAS.items():
        for x in (k, v):
            for t in re.split(r"[\s、（）()]+", x):
                if t and t != "她":
                    names.add(t)
    try:
        reg = gm.read("02_registry.md")
        for m in re.finditer(r"\*\*([A-Z][A-Za-zéèêëïîôçàÉ'’\-]+)", reg):
            names.add(m.group(1))
        for m in re.finditer(r"^(?:- |\| )★*\*\*([一-鿿]{2,4})\*\*", reg, re.M):
            names.add(m.group(1))
    except Exception:
        pass
    names |= {"Ellery", "Idalie", "Garnier", "Lupin", "Tonks", "Teddy", "Yvonne", "Nolwenn", "Eli"}
    return sorted(names, key=len, reverse=True)


_NAMES = _known_names()
_NAME_RE = re.compile(r"(?<![A-Za-z])(?:" + "|".join(map(re.escape, _NAMES)) + r")(?![A-Za-z])|她|他|我")
# 標記前面是否定、規則語（「不加碼」「不准再用回招」「不用『站很久』老梗」）→ 不算反應
_META_BEFORE = re.compile(r"(?:不|別|禁|免|沒有|不准|不用|不寫|不要|用過|不套|不再用|不准再用|禁用)[「『]?$")
# 切句：句號、驚嘆、問號、換行、｜之後；→ 之前（設計檔的反應鏈）
_SENT_SPLIT = re.compile(r"(?<=[。！？])(?![」』])|(?<=[」』\n｜])|(?=→)")


def _who(token, is_ida_scene=False):
    """我／他＝Ellery、她＝Idalie（style〈雙視角〉：Ellery 段「她」只留給 Ida；設計檔慣例同）。"""
    if token in ("我", "他", "Eli"):
        return "Ellery"
    if token == "她":
        return "Idalie"
    return gm.canon_name(token)


# 一般人當主詞（「鄰桌的學生……頓了一下」）＝路人，不算到任何角色頭上
_GENERIC_RE = re.compile(r"學生|男人|女人|男孩|女孩|老人|小孩|人群|大家|全場|全桌|鄰桌|路人|客人|老闆|店員|服務生|侍者|同事|下屬|職員|櫃台")


def _subject(before):
    """句中標記前的主詞：第一個人名／代名詞；「A 身旁的 B」「A 的 B」後面還有人時跳過 A；一般人在人名之前＝路人。"""
    cands = [(m.start(), m.end(), m.group(0)) for m in _NAME_RE.finditer(before)]
    g = _GENERIC_RE.search(before)
    for k, (st, en, tok) in enumerate(cands):
        if g and g.start() < st:
            return "路人"
        if "的" in before[en:en + 5] and k + 1 < len(cands):
            continue
        return _who(tok)
    return "路人" if g else None


def scan(text, is_ida_scene=False):
    """回傳 [(人, 類別, 片段)]。人＝標記前同一句（。！？換行｜→ 切）的主詞；同句沒有就沿用上一句的主詞，再沒有是「?」。
    「路人」「?」不列入同人重複。"""
    hits = []
    last_who = "?"
    for seg in _SENT_SPLIT.split(text):
        if not seg.strip():
            continue
        for m in _MARK_RE.finditer(seg):
            cat = _CATS[int(m.lastgroup[1:])]
            if _META_BEFORE.search(seg[max(0, m.start() - 5):m.start()]):
                continue
            if cat != "單字應" and m.start() > 0 and seg[m.start() - 1] in "「『" and seg[m.end():m.end() + 1] in "」』":
                continue
            who = _subject(seg[:m.start()]) or last_who
            s0 = max(0, m.start() - 18)
            hits.append((who, cat, seg[s0:m.end() + 8].strip()))
        sub = _subject(seg)
        if sub:
            last_who = sub
    return hits


def repeats(hits, min_n=2):
    """同人同類 ≥ min_n 的組：[(人, 類別, 次數, [片段…])]（「?」不算）。"""
    c = Counter((w, k) for w, k, _ in hits if w not in ("?", "路人"))
    out = []
    for (w, k), n in c.items():
        if n >= min_n:
            out.append((w, k, n, [s for ww, kk, s in hits if ww == w and kk == k]))
    out.sort(key=lambda x: -x[2])
    return out


def draft_report(text, cur_mode=None):
    """check_draft 判斷型〔反應模式〕：逐場掃，同場同人同類 ≥2 才列。"""
    out = []
    try:
        scenes = gm.parse_scenes(text, cur_mode)
    except Exception:
        scenes = [{"place": "全文", "is_ida": False, "body": text}]
    for sc in scenes:
        hits = scan(sc["body"], sc.get("is_ida", False))
        for w, k, n, snips in repeats(hits):
            out.append(f"[反應模式] 同一場 {w}「{k}」×{n}（{gm.clip(sc['place'], 20)}）：同人同場不重複同一類反應；"
                       f"先答三件（剛遇到什麼／手上身體在做什麼／這一刻想要什麼）再換別類（00_rules 最優先② 7、L1027）")
            for s in snips[:3]:
                out.append(f"   · {s}")
    return out


def recent_report(round_texts):
    """brief〈前三回合的反應標記〉：round_texts＝[(回合號, 正文)]；回傳一行行文字。"""
    seen = OrderedDict()
    for n, t in round_texts:
        for w, k, _ in scan(t):
            if w in ("?", "路人"):
                continue
            seen.setdefault(w, OrderedDict()).setdefault(k, n)
    lines = []
    for w, ks in seen.items():
        lines.append("%s：%s" % (w, "、".join("%s(#%d)" % (k, n) for k, n in ks.items())))
    return lines


# ---------- 設計檔掃描 ----------
_SEC_RE = re.compile(r"^｜(?:★?（L\d+[^）]*）|★（L)|^｜(?:★?（L\d+[^）]*）)?\*\*\d{1,2}/\d{1,2}（[一二三四五六日]）")


def design_sections(lines, lo, hi):
    """[(起始行號, 標題片段, 文字)]：每個「｜★（L…」或「｜**M/D（X）**」行開一段，其餘接在上一段。"""
    secs = []
    cur = None
    for i in range(lo, hi + 1):
        if i - 1 >= len(lines):
            break
        s = lines[i - 1]
        if cur is None or _SEC_RE.match(s):
            cur = [i, s[:40], []]
            secs.append(cur)
        cur[2].append(s)
    return [(a, b, "\n".join(c)) for a, b, c in secs]


def main():
    ap = argparse.ArgumentParser(description="反應公式偵測（L1027）")
    ap.add_argument("file")
    ap.add_argument("--from", dest="lo", type=int, default=1)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 9)
    ap.add_argument("--min", type=int, default=2, help="同段同人同類幾次以上列出（預設 2）")
    ap.add_argument("--stats", action="store_true", help="另印全範圍 人×類 次數")
    a = ap.parse_args()
    lines = open(a.file, encoding="utf-8").read().split("\n")
    hi = min(a.hi, len(lines))
    total = Counter()
    nflag = 0
    for start, title, body in design_sections(lines, a.lo, hi):
        hits = scan(body)
        total.update((w, k) for w, k, _ in hits)
        for w, k, n, snips in repeats(hits, a.min):
            nflag += 1
            print(f"{a.file}:{start}｜{title}…｜{w}「{k}」×{n}")
            for s in snips[:4]:
                print(f"   · {s}")
    print(f"== 同段同人同類 ≥{a.min}：{nflag} 組")
    if a.stats:
        print("== 全範圍 人×類（前 30）")
        for (w, k), n in total.most_common(30):
            print(f"   {w}「{k}」{n}")


if __name__ == "__main__":
    main()
