# 共用函式：brief.py / q.py / save.py / check_consistency.py 都用這一份。
import datetime as dt
import os
import re

DOC = os.path.dirname(os.path.abspath(__file__))
WEEK = "一二三四五六日"
HOT = ["04_state.md", "10_calendar.md", "11_now.md", "12_seeds.md", "09_ledger.md",
       "02_registry.md", "01_world.md", "03_design.md", "07_pools.md", "style.md", "00_rules.md"]
COLD = ["cold/09_ledger_done.md", "cold/calendar_done.md", "cold/know_log.md", "cold/feedback_log.md",
        "cold/04_state_v1.md", "cold/03_design_v1.md", "06_archive_y2.md", "06_archive_y1.md",
        "08_recap_y1.md", "08_recap_y2.md", "cold/07_pools_log.md", "cold/seeds_done.md", "cold/11_now_y2end.md"]
# ★2026/11/23 二年級結束換檔（L582）：寫入只寫 CUR_LOG；y1、y2 凍結只查。
# LIVE＝近期回合的上下文（brief／check_draft／rhythm 看前幾回合用），y2 留到三年級跑一陣子再拿掉。
CUR_LOG = "05_log_y3.md"
LIVE = ["05_log_y2.md", CUR_LOG]
LOGS = [CUR_LOG, "05_log_y2.md", "05_log_y1.md"]
YEAR_START = 1993  # 現在這個學年 9 月那一年（三年級＝1993）；下次換年級時改
if os.path.isdir(os.path.join(DOC, "memory_backup")):
    COLD += ["memory_backup/" + f for f in sorted(os.listdir(os.path.join(DOC, "memory_backup"))) if f.endswith(".md")]


def path(name):
    return os.path.join(DOC, name)


def exists(name):
    return os.path.exists(path(name))


def read(name):
    """讀成 \\n 換行的字串。"""
    with open(path(name), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def newline_of(name):
    if not exists(name):
        return "\n"
    with open(path(name), "rb") as f:
        return "\r\n" if b"\r\n" in f.read(200000) else "\n"


def write(name, text, nl=None):
    """照原檔的換行寫回去（新檔用 \\n）。"""
    nl = nl or newline_of(name)
    os.makedirs(os.path.dirname(path(name)), exist_ok=True)
    with open(path(name), "w", encoding="utf-8", newline="") as f:
        f.write(text.replace("\r\n", "\n").replace("\n", nl))


def append(name, text):
    old = read(name) if exists(name) else ""
    if old and not old.endswith("\n"):
        old += "\n"
    write(name, old + text)


# ---------- 日期 ----------
_GD = []


def _game_day():
    if not _GD:
        try:
            _GD.append(game_date())
        except OSError:
            _GD.append(None)
    return _GD[0]


def year_of(month):
    """沒寫年份的月份 → 年份。9–12 月＝YEAR_START；1–5 月＝YEAR_START+1；
    6–8 月：遊戲時間還在開學前（暑假）＝YEAR_START，開學後＝YEAR_START+1（學年尾的六月）。"""
    if month >= 9:
        return YEAR_START
    if month >= 6:
        g = _game_day()
        if g is None or g < dt.date(YEAR_START, 9, 1):
            return YEAR_START
    return YEAR_START + 1


def near_date(mo, da):
    """沒寫年份的日期 → 離現在遊戲時間最近的那一年（回合標題、草稿用：一定在遊戲時間前後幾個月內）。"""
    g = _game_day() or dt.date(YEAR_START, 9, 1)
    cands = []
    for y in (g.year - 1, g.year, g.year + 1):
        try:
            cands.append(dt.date(y, mo, da))
        except ValueError:
            pass
    return min(cands, key=lambda d: abs((d - g).days))


def header_dates():
    """{回合號: 日期}：y2 用舊規則（9–12＝1992、其餘 1993）；CUR_LOG 從 y2 最後一天往後一路接（日期不會倒退太多）。"""
    out, prev = {}, None
    for name in LIVE:
        if not exists(name):
            continue
        for line in read(name).split("\n"):
            m = HEAD_RE.match(line)
            if not m:
                continue
            ds = [(int(a), int(b)) for a, b in re.findall(r"(\d{1,2})/(\d{1,2})（", line)] or [(int(m.group(2)), int(m.group(3)))]
            got = []
            for mo, da in ds:
                if name == "05_log_y2.md":
                    d = dt.date(1992 if mo >= 9 else 1993, mo, da)
                else:
                    base = prev or dt.date(YEAR_START, 6, 26)
                    d = next(x for y in (base.year, base.year + 1) for x in [dt.date(y, mo, da)] if x >= base - dt.timedelta(days=3))
                got.append(d)
            out[int(m.group(1))] = max(got)
            prev = max(got)
    return out


def mkdate(mo, da, year=None):
    return dt.date(year or year_of(mo), mo, da)


def wd(d):
    return WEEK[d.weekday()]


def fmt(d):
    return "%d/%d（%s）" % (d.month, d.day, wd(d))


def parse_when(s):
    """排程日期欄 → (起, 迄, 是否整月)。看不懂回 None。"""
    s = s.strip()
    m = re.match(r"^(\d{4})/(\d{1,2})$", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        return dt.date(y, mo, 1), dt.date(y, mo, 28), True
    if re.match(r"^\d{4}", s):
        return None
    m = re.match(r"^(\d{1,2})/(\d{1,2})(?:[–\-](?:(\d{1,2})/)?(\d{1,2}))?(~)?$", s)
    if m:
        mo, da = int(m.group(1)), int(m.group(2))
        a = mkdate(mo, da)
        b = a
        if m.group(4):
            b = mkdate(int(m.group(3) or mo), int(m.group(4)))
        if m.group(5):
            b = a + dt.timedelta(days=3)
        return a, b, False
    m = re.match(r"^(\d{1,2})月(初|中|底)?$", s)
    if m:
        mo = int(m.group(1))
        y = year_of(mo)
        if m.group(2) == "初":
            return dt.date(y, mo, 1), dt.date(y, mo, 7), False
        if m.group(2) == "中":
            return dt.date(y, mo, 12), dt.date(y, mo, 20), False
        if m.group(2) == "底":
            return dt.date(y, mo, 25), dt.date(y, mo, 31 if mo in (1, 3, 5, 7, 8, 10, 12) else 30), False
        return dt.date(y, mo, 1), dt.date(y, mo, 28), True
    return None


# ---------- 排程 ----------
CAL_RE = re.compile(r"^- \[(C\d+)\] ([^|]+)\|([^|]+)\|(.*)\|([^|]*)$")


def calendar():
    out = []
    for ln, line in enumerate(read("10_calendar.md").split("\n"), 1):
        m = CAL_RE.match(line)
        if m:
            out.append({"id": m.group(1), "when": m.group(2).strip(), "kind": m.group(3).strip(),
                        "text": m.group(4).strip(), "refs": m.group(5).strip(), "line": line, "ln": ln,
                        "span": parse_when(m.group(2))})
    return out


# ---------- log ----------
HEAD_RE = re.compile(r"^### #(\d+) ｜ (\d{1,2})/(\d{1,2})")


# ---------- 未存回合（doc/_pending/，2026/11/20 玩家定：自動存檔機制）----------
# 每回合交稿時寫 _pending/<N>.md（回合全文，定稿版）＋ _pending/<N>.delta.md（這回合的 delta）。
# .gitignore 擋掉（doc/* 只放行 doc/*.md），重開機還在、不會被推上去；save.py --pending 存完、push 後 --clear 清掉。
PENDING = "_pending"


def pending_rounds():
    """[(回合號, 全文檔名, delta 檔名或 None)]，依回合號排序。檔名相對 doc/。"""
    d = path(PENDING)
    if not os.path.isdir(d):
        return []
    out = []
    for f in os.listdir(d):
        m = re.match(r"^(\d+)\.md$", f)
        if m:
            n = int(m.group(1))
            dl = "%s/%d.delta.md" % (PENDING, n)
            out.append((n, "%s/%s" % (PENDING, f), dl if exists(dl) else None))
    return sorted(out)


def pending_text(before=None):
    """未存回合的全文接在一起（只取比 04 最後存檔大的；before＝只取回合號小於它的）。"""
    last = last_saved()
    parts = [read(f).strip("\n") for n, f, _ in pending_rounds() if n > last and (before is None or n < before)]
    return "\n\n".join(parts)


def log_text(pending=True, before=None):
    """近期 log 全文（LIVE：y2＋現在這一年）；pending=True 時把 _pending 的未存回合接在後面（brief／check_draft／rhythm 用）。"""
    text = "\n".join(read(n).rstrip("\n") + "\n" for n in LIVE if exists(n))
    if pending:
        extra = pending_text(before)
        if extra:
            text = text.rstrip("\n") + "\n\n" + extra + "\n"
    return text


def rounds(name=None, pending=False, before=None):
    """[(回合號, 標題行, 起始行index, 結束行index)]，行 index 以 \\n 切。
    name=None＝近期 log（LIVE 接在一起）；pending=True（只對 name=None）：連 _pending 的未存回合一起算（存檔用的 save.py 不要開）。"""
    if name is None:
        text = log_text(pending, before)
    else:
        text = read(name) if exists(name) else ""
    lines = text.split("\n")
    idx = [(int(HEAD_RE.match(l).group(1)), i) for i, l in enumerate(lines) if HEAD_RE.match(l)]
    out = []
    for k, (n, i) in enumerate(idx):
        j = idx[k + 1][1] if k + 1 < len(idx) else len(lines)
        out.append((n, lines[i], i, j))
    return lines, out


def state_value(key, text=None):
    text = text if text is not None else read("04_state.md")
    m = re.search(r"^- %s：(.*)$" % re.escape(key), text, re.M)
    return m.group(1).strip() if m else ""


def game_date(text=None):
    v = state_value("遊戲時間", text)
    m = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})", v)
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def last_saved(text=None):
    text = text if text is not None else read("04_state.md")
    m = re.search(r"最後存檔：#(\d+)", text)
    return int(m.group(1)) if m else 0


def stops(text=None):
    """04〈等玩家決定〉的 `@停 YYYY/M/D：事由` ＝強制中斷點（L583）：遊戲時間到這天就不准再寫回合，先跟玩家討論；討論完把那行刪掉。"""
    text = text if text is not None else read("04_state.md")
    return [(dt.date(int(y), int(mo), int(da)), why.strip())
            for y, mo, da, why in re.findall(r"^@停 (\d{4})/(\d{1,2})/(\d{1,2})[:：]\s*(.*)$", text, re.M)]


def ledger_rows():
    rows = {}
    for name in ["09_ledger.md", "cold/09_ledger_done.md"]:
        if not exists(name):
            continue
        for line in read(name).split("\n"):
            m = re.match(r"^\| (L\d+) \|", line)
            if m:
                rows[m.group(1)] = (name, line)
    return rows


def seeds():
    out = {}
    for name in ["12_seeds.md", "cold/04_state_v1.md"]:
        if not exists(name):
            continue
        for line in read(name).split("\n"):
            m = re.match(r"^(\d+)\. ", line)
            if m and m.group(1) not in out:
                out[m.group(1)] = (name, line)
    return out


def split_top(s, seps=",，、"):
    """只在括號、引號外面切（count: 配角整場=葛院（Wood、Roz） 不會被切開）。"""
    out, cur, depth = [], "", 0
    for ch in s:
        if ch in "（(「『【":
            depth += 1
        elif ch in "）)」』】" and depth:
            depth -= 1
        if ch in seps and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


def clip(s, n):
    return s if len(s) <= n else s[:n] + "…"
