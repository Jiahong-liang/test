#!/usr/bin/env python3
"""數字講大概：正文裡的精確數字太多就擋（玩家 2026/12/29「太會數數了 哪有那麼厲害的」）。

用法：python3 -X utf8 -I doc/num_check.py N [N2 …]   （讀 _pending/N.md；post.py、save.py 會自動呼叫）
  算：幾分鐘／幾天／幾年、幾次／幾遍、四個以上的東西。
  不算：〈〉『』裡的字（信、報紙、牌子）、年級、年份、鐘點、幾歲、扣分加分、兩三個、「二十多」「好幾次」、▶待選。
上限每千字 LIMIT 個：#300–#749 九成的回合都在這以下，#750 以後平均衝到 2。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 1.0
D = "[一二兩三四五六七八九十百千]"
TIME = "分鐘|秒鐘|秒|個鐘頭|個小時|小時|天|個晚上|個禮拜|個月|年(?!級)"
REP = "次|遍|回合|輪"
AMT = "公分|公尺|支|張|本|塊|步|階|顆|句|頁|行|條|封|盤|呎|吋|雙|下(?![午禮個課面來去樓雪雨])|種|個|隻|圈|排|盒|杯|件|份|題|段"
NUM_RE = re.compile("(?<![第零一二兩三四五六七八九十百千拜月/])(%s{1,5}|[0-9]{1,4})(多|幾)?(?:(%s|%s)|(%s))" % (D, TIME, REP, AMT))
VAL = {c: i for i, c in enumerate("零一二三四五六七八九")}
VAL["兩"] = 2


def value(s):
    if s.isdigit():
        return int(s)
    total = cur = 0
    for ch in s:
        if ch in VAL:
            cur = VAL[ch]
        else:
            total += (cur or 1) * {"十": 10, "百": 100, "千": 1000}[ch]
            cur = 0
    return total + cur


def body_of(text):
    text = re.split(r"(?m)^\*{0,2}(?:▶ ?待選|已查|待選（)", text)[0]
    return "\n".join(l for l in text.split("\n") if not l.startswith(("###", "▶", "- ", ">", "〔", "（", "──")))


def hits(text):
    """回傳 [(數字, 前後文)]。"""
    b = re.sub(r"〈[^〉]*〉|『[^』]*』", "", body_of(text))
    out = []
    for m in NUM_RE.finditer(b):
        n, about, unit, thing = m.groups()
        v = value(n)
        if about or v <= 1 or b[max(0, m.start() - 1):m.start()] in ("幾", "好"):
            continue
        if re.match("一[六七八九]", n) and len(n) >= 4:   # 一六九二年
            continue
        if (thing and v <= 3) or (unit and v <= 2 and unit in ("次", "遍", "天", "年", "輪")):
            continue
        out.append((m.group(0), b[max(0, m.start() - 9):m.end() + 6].replace("\n", " ")))
    return out


def report(text):
    """回傳 (有沒有超過, 要印的行)。"""
    size = max(len(body_of(text)), 1000)
    h = hits(text)
    rate = len(h) * 1000 / size
    over = rate > LIMIT
    if not over:
        return False, ["【數字】%d 個，每千字 %.1f（上限 %.1f）" % (len(h), rate, LIMIT)]
    keep = int(size * LIMIT / 1000)
    return True, ["【數字】★不能交稿：%d 個，每千字 %.1f（上限 %.1f）→ 留最多 %d 個，留給真的重要的那幾個；其他改「好久」「好幾次」「一堆」，或讓兩個人記得不一樣（02 〇之六）" % (len(h), rate, LIMIT, keep)] + [
        "  %s … %s" % x for x in h]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    bad = False
    for n in sys.argv[1:]:
        over, lines = report(open(os.path.join(HERE, "_pending", n + ".md"), encoding="utf-8").read())
        bad = bad or over
        print("#%s\n%s" % (n, "\n".join(lines)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
