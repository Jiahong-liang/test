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
        "08_recap_y1.md", "cold/07_pools_log.md", "cold/seeds_done.md"]
LOGS = ["05_log_y2.md", "05_log_y1.md"]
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
def year_of(month):
    """二年級學年：9–12 月＝1992，1–8 月＝1993。"""
    return 1992 if month >= 9 else 1993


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


def rounds(name="05_log_y2.md"):
    """[(回合號, 標題行, 起始行index, 結束行index)]，行 index 以 \\n 切。"""
    lines = read(name).split("\n")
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


def clip(s, n):
    return s if len(s) <= n else s[:n] + "…"
