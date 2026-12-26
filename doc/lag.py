#!/usr/bin/env python3
"""落後檢查（玩家 2026/12/20：「你這樣以後還是會忘」）——不靠 GM 記得，靠程式每回對帳。

用法：python -X utf8 -I doc/lag.py          列出【落後】清單
      post.py 每回自動印（交稿照抄給玩家）；save.py --pending 有沒處理的就不准存。

五種落後（都用現有檔案算，不另外記帳）：
  A 長區間停住：10_calendar 進行中、跨 7 天以上的排程，20 回沒有進度（[註 #N]、_pending delta 提到它），
    底下也沒有任何今天以後的日子（定了日子就算排了）
  B 快到了還沒定日子：21 天內開始、跨 3 天以上的排程，底下沒有任何一個落在區間裡的日子
  C 原作事件沒排：cold/canon_timeline.md 裡前 3 天到後 30 天的事件，關鍵字不在 10_calendar／07_pools
  D 有人在等、很久沒動：11_now 的人，最後一件事是「在等／還沒／寄了」而且已經 21 天前，
    往後 21 天的排程也沒提到他

  E 該分場還沒分（L2069，玩家 2026/12/26「演到那一年之前我也會忘記要提醒阿」）：排程兩檔裡有子行 [註 待分場] 的條目，
    45 天內開始就印；14 天內、已經開始、跳過去了、或日期看不懂＝擋存檔。
    只有一種解除法：跟玩家定日子、照天分好、刪掉那行 [註 待分場]。delta 的 lag: 對 E 沒有用。

處理 A–D（任一）：
  - cal.py note C### "…M/D（週）…" 或 cal.py add 排一個日子 → 下次自動消失
  - 真的決定先不管：任一回 delta 寫 `lag:` ＋ `- 代號 | 為什麼、什麼時候再看`（代號照清單，如 C239、原作:吼叫信、人:媽）
"""
import datetime as dt
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gm  # noqa: E402

STALE_ROUNDS = 20
SOON = 21
CANON_BACK, CANON_AHEAD = 3, 30
WAIT_DAYS = 21
SPLIT_TAG = "註 待分場"
SPLIT_SHOW, SPLIT_BLOCK = 45, 14
WAIT_RE = re.compile(r"等[^。｜]{0,10}(?:信|回|消息|結果)|還沒(?:回|來|寄|收到|消息)|寄了|寄出|兩封都寄")
MD_RE = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])")


FULL_RE = re.compile(r"(?<!\d)(\d{4})/(\d{1,2})/(\d{1,2})(?![\d/])")


def _date(mo, da, ref=None):
    """沒寫年份 → 離 ref 最近的那一年（L2069：舊寫法跟著 log 檔的學年走，跨九月、一次跳幾個月會算錯年）。"""
    ref = ref or gm.game_date() or dt.date(gm.YEAR_START, 9, 1)
    c = []
    for y in (ref.year - 1, ref.year, ref.year + 1):
        try:
            c.append(dt.date(y, int(mo), int(da)))
        except ValueError:
            pass
    return min(c, key=lambda d: abs((d - ref).days)) if c else None


def _dates(text, ref=None):
    out = [d for d in (_date(a, b, ref) for a, b in MD_RE.findall(text)) if d]
    for y, mo, da in FULL_RE.findall(text):
        try:
            out.append(dt.date(int(y), int(mo), int(da)))
        except ValueError:
            pass
    return out


def _forward(mo, da, ref):
    """回合標題的 M/D → 不早於 ref 前 45 天的第一個（時間只往前走，一次跳十個月也對）。"""
    for y in (ref.year - 1, ref.year, ref.year + 1):
        try:
            d = dt.date(y, int(mo), int(da))
        except ValueError:
            continue
        if d >= ref - dt.timedelta(days=45):
            return d
    return None


def now_point():
    """(今天, 最後回合號)：連 _pending 一起算。年份先看那一回 delta 的「遊戲時間：YYYY/M/D」，沒有才從標題往前推。"""
    _, rs = gm.rounds(pending=True)
    n, today = rs[-1][0], gm.game_date()
    if today is None:
        today = max(gm.header_dates().values())
    saved = gm.last_saved()
    for num, head in [(r[0], r[1]) for r in rs]:
        if num <= saved:
            continue
        p = os.path.join(HERE, "_pending", "%d.delta.md" % num)
        got = None
        if os.path.exists(p):
            m = re.search(r"遊戲時間：(\d{4})/(\d{1,2})/(\d{1,2})", open(p, encoding="utf-8").read())
            if m:
                got = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if got is None:
            part = head.split("｜")[1] if "｜" in head else head
            ds = [d for d in (_forward(a, b, today) for a, b in MD_RE.findall(part)) if d]
            got = max(ds) if ds else None
        if got:
            today = max(today, got)
    return today, n


def split_due(today):
    """E：[(編號, 擋不擋, 說明, 建議日)]。連未來檔一起讀（搬回活檔要等存檔）。"""
    out = []
    for c in gm.calendar(include_future=True):
        note = [b for t, b in c["notes"] if t == SPLIT_TAG]
        if not note:
            continue
        a = c["span"][0] if c["span"] else None
        if a and (a - today).days > SPLIT_SHOW:
            continue
        if a is None:
            why, block = "日期看不懂", True
        elif a <= today:
            why, block = "★%s 就開始了，還沒分場 → 先不要交稿，查這回有沒有跳過它" % c["when"], True
        else:
            left = (a - today).days
            why, block = "還有 %d 天，要先跟玩家定日子、照天分場" % left, left <= SPLIT_BLOCK
        out.append((c["id"], block, why, "%s｜建議：%s" % (gm.clip(re.sub(r"〔[^〕]*〕", "", c["text"]), 36), gm.clip(note[0], 150))))
    return out


def _pending_mentions():
    """{C號: 最後提到它的 _pending 回合}"""
    out = {}
    for f in glob.glob(os.path.join(HERE, "_pending", "*.delta.md")):
        m = re.match(r"(\d+)\.delta\.md$", os.path.basename(f))
        if not m:
            continue
        for cid in re.findall(r"C\d{3,4}", open(f, encoding="utf-8").read()):
            out[cid] = max(out.get(cid, 0), int(m.group(1)))
    return out


def acked():
    """所有 _pending delta 的 lag: 代號"""
    got = set()
    for f in glob.glob(os.path.join(HERE, "_pending", "*.delta.md")):
        key = None
        for line in open(f, encoding="utf-8").read().split("\n"):
            m = re.match(r"^([a-z_]+[+\-]?):\s*(.*)$", line)
            if m:
                key = m.group(1)
                rest = m.group(2)
            elif key == "lag":
                rest = line
            else:
                continue
            if key == "lag" and rest.strip():
                got.add(re.sub(r"^\s*-\s*", "", rest).split("|")[0].strip())
    return got


def report():
    today, last = now_point()
    items = gm._cal_file_items(gm.CAL_ACTIVE, "active")
    cal_text = gm.read(gm.CAL_ACTIVE)
    pool_text = gm.read("07_pools.md")
    pend = _pending_mentions()
    out = []
    for c in items:
        sp = c["span"]
        if not sp:
            continue
        a, b = sp[0], sp[1]
        kids = "\n".join(c["children"])
        kid_dates = _dates(kids, a)
        # A
        if a <= today <= b and (b - a).days >= 7:
            prog = [int(x) for t, _ in c["notes"] for x in re.findall(r"#(\d+)", t)]
            if c["id"] in pend:
                prog.append(pend[c["id"]])
            pinned = any(today <= d <= b for d in kid_dates)
            p = max(prog) if prog else None
            stale = (last - p >= STALE_ROUNDS) if p else (today - a).days >= 21
            if stale and not pinned:
                out.append((c["id"], "停住：%s 起就在區間裡，%s；底下沒有今天以後的日子" % (
                    gm.fmt(a), ("上次進度 #%d，隔 %d 回" % (p, last - p)) if p else "從來沒有進度"),
                    gm.clip(c["text"], 50)))
        # B
        elif today < a <= today + dt.timedelta(days=SOON) and (b - a).days >= 3:
            if not any(a <= d <= b for d in kid_dates):
                out.append((c["id"], "%s 開始、%s 結束，還沒定哪一天" % (gm.fmt(a), gm.fmt(b)), gm.clip(c["text"], 50)))
    # C
    ct = os.path.join(HERE, "cold", "canon_timeline.md")
    if os.path.exists(ct):
        for line in open(ct, encoding="utf-8").read().split("\n"):
            m = re.match(r"^- ◇?(\d{4})/(\d{1,2})/(\d{1,2}) \| (.+?) \| (.+)$", line)
            if not m:
                continue
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if not (today - dt.timedelta(days=CANON_BACK) <= d <= today + dt.timedelta(days=CANON_AHEAD)):
                continue
            keys = [k.strip() for k in re.split(r"[、,]", m.group(5)) if k.strip()]
            if not any(k in cal_text or k in pool_text for k in keys):
                out.append(("原作:" + keys[0], "%s 原作事件沒排進排程或時事池" % gm.fmt(d), gm.clip(m.group(4), 50)))
    # D
    soon_text = "\n".join(c["line"] + "\n" + "\n".join(c["children"]) for c in items
                          if c["span"] and c["span"][0] <= today + dt.timedelta(days=SOON) and c["span"][1] >= today)
    for line in gm.read("11_now.md").split("\n"):
        m = re.match(r"^- \*\*([^*]+)\*\*：(.*)$", line)
        if not m or "｜" in m.group(1):
            continue
        name, body = m.group(1), m.group(2).split("｜（更早")[0]
        if not WAIT_RE.search(body):
            continue
        ds = [d for d in _dates(body, today) if d <= today]
        if not ds or (today - max(ds)).days < WAIT_DAYS:
            continue
        if name in soon_text:
            continue
        out.append(("人:" + name, "%s 以後就沒動，還在等" % gm.fmt(max(ds)), gm.clip(body, 50)))
    ack = acked()
    return [x for x in out if x[0] not in ack], today, last


def lines():
    items, today, last = report()
    due = split_due(today)
    tail = []
    if due:
        tail = ["【該分場】%d 條（跟玩家定日子、照天分好、刪掉 [註 待分場] 才會消失；標「擋」的不能存檔）" % len(due)]
        tail += ["· %s%s｜%s｜%s" % (i, "〔擋〕" if b else "", w, t) for i, b, w, t in due]
    if not items:
        return ["【落後】0 條（%s，#%d）" % (gm.fmt(today), last)] + tail
    out = ["【落後】%d 條（%s，#%d｜存檔前要處理：cal.py note／add 定日子，或 delta 寫 lag: 代號 | 為什麼）" % (len(items), gm.fmt(today), last)]
    out += ["· %s｜%s｜%s" % x for x in items]
    return out + tail


def gate():
    """save.py 用：回傳沒處理的代號清單（A–D）"""
    return [x[0] for x in report()[0]]


def split_gate(delta_text=""):
    """save.py 用：E 裡要擋的。delta_text＝不走 _pending 存檔時那份 delta（拿它的遊戲時間）。"""
    today = now_point()[0]
    m = re.search(r"遊戲時間：(\d{4})/(\d{1,2})/(\d{1,2})", delta_text)
    if m:
        today = max(today, dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
    return ["%s（%s）" % (x[0], x[2]) for x in split_due(today) if x[1]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines()))
