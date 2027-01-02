# 共用函式：brief.py / q.py / save.py / check_consistency.py 都用這一份。
import calendar as _calendar
import datetime as dt
import os
import re
import tempfile

DOC = os.path.dirname(os.path.abspath(__file__))
WEEK = "一二三四五六日"
# ---------- 檔案登記（★L877：唯一一份；別的程式都從這裡推，不要在別處另抄清單）----------
# HOT＝還在改的檔（q.py 先搜、check_consistency 查帳本 ID 與超長行）。新增一個還在改的檔＝只加在這裡；
# 沒登記的 .md 會被 check_consistency 抓出來（unregistered_docs）。
HOT = ["04_state.md", "10_calendar.md", "11_now.md", "12_seeds.md", "09_ledger.md", "13_facets.md", "14_threads.md",
       "02_registry.md", "01_world.md", "03_design.md", "cold/03_y6_postwar.md", "cold/married_life.md", "_ids.md", "07_pools.md", "style.md", "00_rules.md",
       "cold/postwar_agenda.md", "cold/postwar_threads.md", "cold/postwar_letters.md",
       "cold/calendar_future.md"]  # ★L876：戰後議程討論時常改，q.py 熱檔一起搜｜★L1062：線索總表每條 L 都改、信件定稿要搜得到

# ---------- 學年與 log（★L877：從檔名自動推，換年級不用改程式）----------
# 換年級＝新建 doc/05_log_y{N}.md（先空著也可以），下面全部跟著變：CUR_LOG＝最大的 N、LIVE＝最後兩年、
# YEAR_START＝那一年 9 月的西元年。FIRST_YEAR 是故事常數（Ellery 1991/9 入學），不用改。
FIRST_YEAR = 1991
LOG_RE = re.compile(r"^05_log_y(\d+)\.md$")
RECAP_RE = re.compile(r"^08_recap_y(\d+)\.md$")
ARCHIVE_RE = re.compile(r"^06_archive_y(\d+)\.md$")


def school_year_start(n):
    """N 年級那一學年 9 月的西元年（一年級＝FIRST_YEAR）。"""
    return FIRST_YEAR + n - 1


def derive_logs(names):
    """純函式（可單獨測）：由 doc/ 底下的檔名推出 (CUR_LOG, LIVE, LOGS, YEAR_START)。"""
    ns = sorted({int(m.group(1)) for x in names for m in [LOG_RE.match(x)] if m})
    if not ns:
        raise SystemExit("doc/ 底下找不到任何 05_log_y{N}.md")
    logs = ["05_log_y%d.md" % k for k in reversed(ns)]
    live = ["05_log_y%d.md" % k for k in ns[-2:]]
    return logs[0], live, logs, school_year_start(ns[-1])


def year_num(name, pat=LOG_RE):
    m = pat.match(os.path.basename(name))
    return int(m.group(1)) if m else None


def derive_cold(root):
    """冷檔（只查不改）：cold/ 底下沒列在 HOT 的（*_done 先）、06_archive、08_recap（新的先）、memory_backup。"""
    def mds(sub):
        d = os.path.join(root, sub)
        return sorted(f for f in os.listdir(d) if f.endswith(".md")) if os.path.isdir(d) else []
    cold = ["cold/" + f for f in mds("cold") if "cold/" + f not in HOT]
    cold.sort(key=lambda f: (not f.endswith("_done.md"), f))
    top = mds("")
    for pat in (ARCHIVE_RE, RECAP_RE):
        cold += sorted((f for f in top if pat.match(f)), key=lambda f: -year_num(f, pat))
    cold += ["memory_backup/" + f for f in mds("memory_backup")]
    return cold


def unregistered_docs(root=None):
    """doc/ 底下的 .md 沒有歸到 HOT／冷檔／log 的（新檔忘了登記）。_pending 是暫存、_discuss 是討論草稿（L1196），不算。"""
    root = root or DOC
    known = set(HOT) | set(derive_cold(root))
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [x for x in dns if x not in ("_pending", "_discuss", "__pycache__") and not x.startswith(".")]  # .git、.ipynb_checkpoints 等隱藏資料夾不算
        for f in fns:
            if not f.endswith(".md"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/")
            if rel not in known and not LOG_RE.match(rel):
                out.append(rel)
    return sorted(out)


CUR_LOG, LIVE, LOGS, YEAR_START = derive_logs(os.listdir(DOC))
CUR_YEAR = year_num(CUR_LOG)
COLD = derive_cold(DOC)
RECAPS = [f for f in COLD if RECAP_RE.match(f)]  # 各年級總結，新的先（fact_probe 用）
# 凍結檔＝以前年級的 log／總結（不查日期、不准 edit）
FROZEN = {f for f in os.listdir(DOC) if (year_num(f) or CUR_YEAR) < CUR_YEAR or (year_num(f, RECAP_RE) or CUR_YEAR) < CUR_YEAR}

# ---------- 長條目格式（★L876、L877：一個｜分段一行）----------
LONG_LINE = 2000  # Read 類工具一行約 2000 字就截斷（Claude、Gemini 都是）
SEG = "｜"


def is_table_row(line):
    return line.lstrip().startswith("|")


def split_long_lines(text, limit=None):
    """只插換行、不改內容：非表格、不在 ``` 區塊裡、超過 limit 字的行，在每個｜前面換行；
    以｜開頭的行前面若是空行（而且再前面有內容）就把空行拿掉，讓它接回上一段。回傳 (新文字, 動了幾處)。"""
    limit = limit or LONG_LINE
    out, n, fence = [], 0, False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
            out.append(line)
            continue
        pieces = [line]
        if not fence and not is_table_row(line) and len(line) > limit and SEG in line[1:]:
            cut = [i for i, ch in enumerate(line) if ch == SEG and i > 0]
            pieces = [line[a:b] for a, b in zip([0] + cut, cut + [len(line)])]
            n += 1
        for p in pieces:
            if not fence and p.startswith(SEG) and out and not out[-1].strip():
                k = len(out)
                while k > 0 and not out[k - 1].strip():
                    k -= 1
                if k > 0:
                    del out[k:]
                    n += 1
            out.append(p)
    return "\n".join(out), n


def long_lines(text, limit=None):
    """超過 limit 字、而且 split_long_lines 拆不掉的行（表格列、沒有｜的行；``` 區塊除外）。"""
    limit = limit or LONG_LINE
    out, fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and len(line) > limit:
            out.append(line)
    return out


def cut_table_cell(text, key, title):
    """★L878：表格列太長（表格不能換行）→ 把最長那格搬到表格正下方。純函式，只搬不改字。
    那格留第一個｜分段＋「見下方〈title〉」；搬出去的放在表格後面空一行的段落：
    「**〈title〉**（上表「欄名」那格搬出，一字不改）：第二段」接著每個｜分段一行。
    key＝那一列裡唯一的一段字。找不到、不只一列、不是表格列都報錯（SystemExit）。"""
    lines = text.split("\n")
    hit = [i for i, l in enumerate(lines) if key in l]
    if len(hit) != 1:
        raise SystemExit("tablecut：「%s」要剛好出現在一行，現在 %d 行" % (key, len(hit)))
    i = hit[0]
    row = lines[i]
    if not is_table_row(row) or row.count("|") < 3:
        raise SystemExit("tablecut：「%s」那一行不是表格列" % key)
    cells = row.split("|")
    c = max(range(1, len(cells) - 1), key=lambda k: len(cells[k]))
    label = re.sub(r"[★*]|（.*", "", cells[1]).strip() or "那格"
    segs = cells[c].strip().split(SEG)
    keep, moved = (segs[:1], segs[1:]) if len(segs) > 1 else ([], segs)
    pointer = "★細節全文＝表格正下方〈%s〉（表格列太長、讀檔會截斷，搬出去、一字不改）" % title
    cells[c] = " " + SEG.join(keep + [pointer]) + " "
    lines[i] = "|".join(cells)
    j = i
    while j + 1 < len(lines) and is_table_row(lines[j + 1]):
        j += 1
    block = ["", "**〈%s〉**（上表「%s」那格搬出，一字不改）：%s" % (title, label, moved[0])] + [SEG + s for s in moved[1:]]
    if j + 1 < len(lines) and lines[j + 1].strip():
        block.append("")
    lines[j + 1:j + 1] = block
    return "\n".join(lines)


def path(name):
    return os.path.join(DOC, name)


def exists(name):
    return os.path.exists(path(name))


def read(name):
    """讀成 \\n 換行的字串。"""
    with open(path(name), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def newline_counts(raw):
    """(CRLF 行數, 單獨 LF 行數)；兩個都 >0＝換行混用（★L878：手改工具會插進 LF 行，逐行腳本會算錯行號）。"""
    crlf = raw.count(b"\r\n")
    return crlf, raw.count(b"\n") - crlf


def newline_of(name):
    """這個檔該用的換行：哪一種多就用哪一種（混用的檔寫回時就統一了）。"""
    if not exists(name):
        return "\n"
    with open(path(name), "rb") as f:
        crlf, lf = newline_counts(f.read())
    return "\r\n" if crlf > lf else "\n"


def newline_mixed(name):
    if not exists(name):
        return False
    with open(path(name), "rb") as f:
        return min(newline_counts(f.read())) > 0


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
def _game_day():
    """每次即時讀 04_state 遊戲日期（避免模組級快取在同行程修改檔案或測試時過期）。"""
    try:
        return game_date()
    except OSError:
        return None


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
    """{回合號: 日期}：LIVE 的 log 依序往後接（★L877：不再寫死檔名與年份）。
    每個 N 年級 log 的起點＝school_year_start(N) 那年 6/1（暑假前；有上一個檔就從它最後一天接）。
    ★暑假雙線穿插（Ellery 側與 Ida 側日期可能相差一兩週）→ 容許往回最多 45 天，且 prev 只往前推不倒退。"""
    out, prev = {}, None
    for name in LIVE:
        if not exists(name):
            continue
        floor = dt.date(school_year_start(year_num(name) or CUR_YEAR), 6, 1)
        for line in read(name).split("\n"):
            m = HEAD_RE.match(line)
            if not m:
                continue
            ds = [(int(a), int(b)) for a, b in re.findall(r"(\d{1,2})/(\d{1,2})（", line)] or [(int(m.group(2)), int(m.group(3)))]
            got = []
            for mo, da in ds:
                base = prev or floor
                cands = []
                for y in (base.year - 1, base.year, base.year + 1):
                    try:
                        cands.append(dt.date(y, mo, da))
                    except ValueError:
                        pass
                d = next((x for x in cands if x >= base - dt.timedelta(days=45)), cands[-1])
                got.append(d)
            out[int(m.group(1))] = max(got)
            prev = max(prev, max(got)) if prev else max(got)
    return out


def mkdate(mo, da, year=None):
    return dt.date(year or year_of(mo), mo, da)


def wd(d):
    return WEEK[d.weekday()]


def fmt(d):
    return "%d/%d（%s）" % (d.month, d.day, wd(d))


def _month_part(y, mo, part):
    last_day = _calendar.monthrange(y, mo)[1]
    if part in ("初", "上", "上旬"):
        return dt.date(y, mo, 1), dt.date(y, mo, 10), False
    if part in ("中", "中旬"):
        return dt.date(y, mo, 11), dt.date(y, mo, 20), False
    if part in ("底", "下", "下旬"):
        return dt.date(y, mo, 21), dt.date(y, mo, last_day), False
    return dt.date(y, mo, 1), dt.date(y, mo, last_day), True


def parse_when(s):
    """排程日期欄 → (起, 迄, 是否整月)；日期不存在（13 月、2/30）也回 None，不丟例外。"""
    if "|" in s:
        return None
    try:
        return _parse_when(s)
    except ValueError:
        return None


def _parse_when(s):
    """排程日期欄 → (起, 迄, 是否整月)。支援 YYYY/M/D、YYYY/M/D–M/D、YYYY/M 上旬、M/D、M月初 等；看不懂回 None。"""
    s = re.sub(r"[（(][^）)]*[）)]", "", s).strip()
    # 帶年份的完整日期／區間：1993/7/31、1993/9/2–9/7、1993/8/15~、1993/7/28–8/2
    m = re.match(r"^(\d{4})/(\d{1,2})/(\d{1,2})(?:[–\-](?:(\d{4})/)?(?:(\d{1,2})/)?(\d{1,2}))?(~)?$", s)
    if m:
        y1, mo1, da1 = int(m.group(1)), int(m.group(2)), int(m.group(3))
        a = dt.date(y1, mo1, da1)
        b = a
        if m.group(6):
            y2 = int(m.group(4)) if m.group(4) else y1
            mo2 = int(m.group(5)) if m.group(5) else mo1
            b = dt.date(y2, mo2, int(m.group(6)))
        if m.group(7):
            b = a + dt.timedelta(days=3)
        return a, b, False
    # 帶年份的月／旬：1993/9、1993/10 上旬、1993/10 中、1993/7月下旬
    m = re.match(r"^(\d{4})/(\d{1,2})\s*月?\s*(初|中|底|上旬|中旬|下旬|上|下)?$", s)
    if m:
        return _month_part(int(m.group(1)), int(m.group(2)), m.group(3))
    if re.match(r"^\d{4}", s):
        return _parse_year_when(s)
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
    m = re.match(r"^(\d{1,2})月\s*(初|中|底|上旬|中旬|下旬|上|下)?$", s)
    if m:
        mo = int(m.group(1))
        return _month_part(year_of(mo), mo, m.group(2))
    return None


# ---------- 排程 ----------
# ★2026/12/07（玩家「現在一直規劃劇情但都還沒開始推進，calendar 怎麼辦」）：排程拆兩檔
#   10_calendar.md          ＝活檔：這學年（到 8/31）＋往後 45 天內的。brief 讀、預算 30,000 字只算這檔。
#   cold/calendar_future.md ＝未來檔：更遠的規劃（下一學年起、戰後）。存檔時日期進範圍自動搬回活檔。
#   cold/calendar_done.md   ＝演完或不演。
# 編號三檔共用一個號碼池（next_cal_id）；新增／改期／不演請用 cal.py（規劃時）或 delta 的 cal:／move:／drop:（存檔時）。
CAL_RE = re.compile(r"^- \[(C\d+)\] ([^|]+)\|([^|]+)\|(.*)\|([^|]*)$")
CAL_ID_RE = re.compile(r"\[(C\d{3,})\]")
CAL_ACTIVE = "10_calendar.md"
CAL_FUTURE = "cold/calendar_future.md"
CAL_DONE = "cold/calendar_done.md"
CAL_UNDATED = "## 待定（日期還沒定）"
FUTURE_HEAD = ("# calendar_future ｜ 遠期排程（冷檔｜★日期進入範圍時 save.py 自動搬回 10_calendar）\n\n"
               "> 格式跟 10_calendar 一樣：`- [C編號] 日期 | 硬／軟 | 內容 | 出處`。範圍＝這學年結束（8/31）或今天＋45 天，取較晚的；範圍內的不能放這裡。\n"
               "> 用 `python3 -X utf8 -I doc/cal.py add／move／drop／promote／list` 改，不手動排序；條目只寫方向＋核心一兩句，超過約 300 字的細節放設計檔、這裡留指向。\n"
               "> 戰後（1999）的逐日定案在 03 六-10⑧ 與 cold/postwar_threads.md，這裡只放開演時一定要被提醒的硬節點（L1062）。\n")


def _yw_point(tok, year=None):
    """區間的一端 → (起, 迄)。tok 例：1995/1/29、1996/8、2 月初、1994/6、9。year＝從左端繼承。"""
    tok = tok.strip()
    m = re.match(r"^(?:(\d{4})/)?(\d{1,2})/(\d{1,2})$", tok)
    if m:
        y = int(m.group(1)) if m.group(1) else year
        if y is None:
            return None
        d = dt.date(y, int(m.group(2)), int(m.group(3)))
        return d, d
    m = re.match(r"^(?:(\d{4})/)?(\d{1,2})\s*(月)?\s*(初|中|底|上旬|中旬|下旬|上|下)?$", tok)
    if m:
        y = int(m.group(1)) if m.group(1) else year
        if y is None:
            return None
        n = int(m.group(2))
        a, b, _ = _month_part(y, n, m.group(4))
        return a, b
    return None


def _parse_year_when(s):
    """parse_when 的補充（★2026/12/07）：遠期排程常見的寫法。
    1996/8–9、1997/4–5、1993/12–1994/6（月份區間）、1995/1/29–2 月初（日到旬）、
    1995/6 期末、1995/12 寒假（後面帶說明字）、1995、1995 夏、1995 暑假（整年／季）。
    「1994 開學」這種只有年份＋別的字＝看不懂、回 None（放未來檔〈待定〉，不猜成 1/1）。"""
    # 後面帶說明字：1995/6 期末、1994/7/3 晚上
    m = re.match(r"^(\d{4}/\d{1,2}(?:/\d{1,2})?(?:\s*月)?(?:\s*(?:初|中|底|上旬|中旬|下旬|上|下)(?![^\s]))?)\s+([^\d–\-~\s].*)$", s)
    if m and not re.match(r"^\d{4}/\d{1,2}(?:/\d{1,2})?$", s):
        r = _parse_when(m.group(1))
        if r:
            return r
    # 區間：左端帶年份
    m = re.match(r"^(\d{4}/[^–\-~]+?)\s*[–\-~]\s*(\S.*)$", s)
    if m:
        left = _yw_point(m.group(1))
        if left:
            y0 = left[0].year
            right_tok = m.group(2).strip()
            dm = re.match(r"^([\d/]+(?:\s*月)?(?:\s*(?:初|中|底|上旬|中旬|下旬|上|下))?)\s+\S", right_tok)
            if dm and not _yw_point(right_tok, year=y0):
                right_tok = dm.group(1)  # 右端後面帶說明字（1996/8–9 開學前）
            left_day = re.match(r"^\d{4}/\d{1,2}/\d{1,2}$", m.group(1).strip())
            if left_day and re.match(r"^\d{1,2}$", right_tok.strip()):
                right_tok = "%d/%d/%s" % (y0, left[0].month, right_tok.strip())  # 1995/6/2–5 ＝ 6/2 到 6/5
            right = _yw_point(right_tok, year=y0)
            if right:
                if right[1] < left[0] and not re.match(r"^\d{4}/", right_tok.strip()):
                    right = _yw_point(right_tok, year=y0 + 1)
                if right and right[1] >= left[0]:
                    return left[0], right[1], False
    # 整年／季
    m = re.match(r"^(\d{4})\s*暑假$", s)
    if m:
        y = int(m.group(1))
        return dt.date(y, 7, 1), dt.date(y, 8, 31), False
    m = re.match(r"^(\d{4})\s*(春|夏|秋|冬)?$", s)
    if m:
        y = int(m.group(1))
        season = {"春": (3, 5), "夏": (6, 8), "秋": (9, 11)}
        if m.group(2) == "冬":
            return dt.date(y, 12, 1), dt.date(y + 1, 2, _calendar.monthrange(y + 1, 2)[1]), False
        if m.group(2):
            a, b = season[m.group(2)]
            return dt.date(y, a, 1), dt.date(y, b, _calendar.monthrange(y, b)[1]), False
        return dt.date(y, 1, 1), dt.date(y, 12, 31), False
    return None


def school_year_end(d):
    """d 所在學年的最後一天（8/31）：9–12 月 → 隔年 8/31；1–8 月 → 當年 8/31。"""
    return dt.date(d.year + 1 if d.month >= 9 else d.year, 8, 31)


def active_horizon(d):
    """活檔範圍的最後一天：這學年結束、或 d＋45 天，取較晚的（暑假時下一學年開頭會自動進來）。"""
    return max(school_year_end(d), d + dt.timedelta(days=45))


def cal_start(line):
    """排程行 → 起始日（看不懂回 None）。"""
    m = CAL_RE.match(line)
    if not m:
        return None
    sp = parse_when(m.group(2))
    return sp[0] if sp else None


def cal_route(line, today):
    """這條排程該放哪一檔：起始日在範圍內 → 活檔；更遠或日期待定 → 未來檔。"""
    st = cal_start(line)
    if st is not None and st <= active_horizon(today):
        return CAL_ACTIVE
    return CAL_FUTURE


# ★2026/12/07（L1186）子行：標題行底下 2 空格開頭的行，跟著條目整塊搬。
#   [b1] 還沒演的一拍（演完 delta 寫 beat: C123 b1 | 摘要 → 搬 calendar_done 記成 [C123.b1] ☑#N）
#   [註 #N] 演中長出的約定／進度（delta cal_note: C123 | 內容；規劃時 cal.py note）
#   [守] 整條都要守的界線　[參] 指向設計檔
CHILD_RE = re.compile(r"^  \[(b\d+|註[^\]]*|守|參)\] (.+)$")
BEAT_DONE_RE = re.compile(r"^- \[(C\d+)\.(b\d+)\] (.*)$")


def _cal_file_items(name, source, text=None):
    out = []
    if text is None:
        if not exists(name):
            return out
        text = read(name)
    cur = None
    for ln, line in enumerate(text.split("\n"), 1):
        m = CAL_RE.match(line)
        if m:
            cur = {"id": m.group(1), "when": m.group(2).strip(), "kind": m.group(3).strip(),
                   "text": m.group(4).strip(), "refs": m.group(5).strip(), "line": line, "ln": ln,
                   "span": parse_when(m.group(2)), "source": source, "file": name,
                   "beats": [], "notes": [], "guards": [], "sees": [], "children": []}
            out.append(cur)
            continue
        c = CHILD_RE.match(line)
        if c and cur is not None:
            tag, body = c.group(1), c.group(2).strip()
            cur["children"].append(line)
            if tag.startswith("b"):
                cur["beats"].append((tag, body))
            elif tag.startswith("註"):
                cur["notes"].append((tag, body))
            elif tag == "守":
                cur["guards"].append(body)
            else:
                cur["sees"].append(body)
        elif not line.startswith("  "):
            cur = None
    return out


def cal_beats_done(cid=None, text=None):
    """calendar_done 裡已演／不演的拍子 → [(C 編號, bK, 那一行)]。"""
    if text is None:
        text = read(CAL_DONE) if exists(CAL_DONE) else ""
    out = []
    for l in text.split("\n"):
        m = BEAT_DONE_RE.match(l)
        if m and (cid is None or m.group(1) == cid):
            out.append((m.group(1), m.group(2), l))
    return out


def cal_next_bid(cid, *texts):
    """這條排程下一個拍子編號（活檔、未來檔、done 一起掃，演完搬走的號不重用）。"""
    nums = []
    for t in texts:
        nums += [int(x) for x in re.findall(r"\[%s\.b(\d+)\]" % re.escape(cid), t)]
        _, blk = cal_pop(t, cid)
        for l in blk[1:]:
            m = re.match(r"^  \[b(\d+)\]", l)
            if m:
                nums.append(int(m.group(1)))
    return "b%d" % (max(nums + [0]) + 1)


def cal_pop_beat(text, cid, bid):
    """拿掉某條排程底下的一拍。回 (新文字, 那一拍的內文, 這條剩幾拍)；找不到回 None。"""
    if not re.fullmatch(r"b\d+", bid or ""):  # ★agy L1186 審：只拿拍子，[守]／[參]／[註] 不准從這裡刪
        return None
    lines = text.split("\n")
    i = next((k for k, l in enumerate(lines) if l.startswith("- [%s]" % cid)), None)
    if i is None:
        return None
    j = i + 1
    hit, left = None, 0
    while j < len(lines) and lines[j].startswith("  "):
        m = CHILD_RE.match(lines[j])
        if m and m.group(1) == bid and hit is None:
            hit = j
        elif m and m.group(1).startswith("b"):
            left += 1
        j += 1
    if hit is None:
        return None
    body = CHILD_RE.match(lines[hit]).group(2)
    del lines[hit]
    return "\n".join(lines), body, left


def cal_add_child(text, cid, child):
    """在某條排程整塊的最後面加一行子行（child 不含前面兩個空格）。找不到回 None。"""
    lines = text.split("\n")
    i = next((k for k, l in enumerate(lines) if l.startswith("- [%s]" % cid)), None)
    if i is None:
        return None
    j = i + 1
    while j < len(lines) and lines[j].startswith("  "):
        j += 1
    lines.insert(j, "  " + child)
    return "\n".join(lines)


def calendar(include_future=False):
    """排程條目。include_future＝連未來檔一起（source＝'active'／'future'）。"""
    out = _cal_file_items(CAL_ACTIVE, "active")
    if include_future:
        out += _cal_file_items(CAL_FUTURE, "future")
    return out


def next_cal_id(*texts):
    """下一個排程編號：三檔（活檔、未來檔、done）一起掃。小於 900 的用完才接在最大號後面。
    texts 給了就用給的文字（save.py 在記憶體裡改的版本），沒給就讀檔。"""
    if not texts:
        texts = tuple(read(n) for n in (CAL_ACTIVE, CAL_FUTURE, CAL_DONE) if exists(n))
    nums = [int(x[1:]) for t in texts for x in CAL_ID_RE.findall(t)]
    low = [n for n in nums if n < 900]
    n = max(low + [0]) + 1
    if n >= 900 or n in nums:
        n = max(nums + [0]) + 1
    return "C%03d" % n


def _cal_blocks(lines):
    """排程區（第一條 C 之後）→ [(條目行, [跟在後面的附註行])]；'## ' 標題與空行不保留（排版時重產）。"""
    blocks = []
    for l in lines:
        if CAL_RE.match(l) or re.match(r"^- \[C\d+\]", l):
            blocks.append([l, []])
        elif l.strip() and not l.startswith("## ") and blocks:
            blocks[-1][1].append(l)
        elif l.strip() and not l.startswith("## "):
            blocks.append([None, [l]])
    return blocks


def cal_layout(text, by_year=False):
    """排版：第一條 C 以前（說明、課表、@行、第一個小節標題）原樣保留；條目照起始日排（同日照原本順序）；
    日期看不懂的放最後〈待定〉。by_year＝未來檔，依學年自動加「## YYYY–YYYY 學年」標題（1998/9 起寫「戰後」，L1187）。"""
    lines = text.rstrip("\n").split("\n")
    first = next((i for i, l in enumerate(lines) if re.match(r"^- \[C\d+\]", l)), None)
    if first is None:
        if by_year:  # 未來檔被搬空：拿掉留下的學年／待定標題
            while lines and (not lines[-1].strip() or lines[-1].startswith("## ")):
                lines.pop()
        return "\n".join(lines) + "\n"
    head = lines[:first]
    while head and not head[-1].strip():
        head.pop()
    if by_year:
        while head and head[-1].startswith("## "):
            head.pop()
            while head and not head[-1].strip():
                head.pop()
    blocks = _cal_blocks(lines[first:])
    dated, undated = [], []
    for k, (l, extra) in enumerate(blocks):
        st = cal_start(l) if l else None
        (dated if st else undated).append((st, k, l, extra))
    dated.sort(key=lambda x: (x[0], x[1]))
    out = head + [""]
    cur_year = None
    for st, _, l, extra in dated:
        if by_year:
            sy = st.year if st.month >= 9 else st.year - 1
            if sy != cur_year:
                if cur_year is not None:
                    out.append("")
                # ★L1187：七年級（FIRST_YEAR+6 那學年）以後沒有學年了 → 「戰後」
                lab = "學年" if sy < FIRST_YEAR + 7 else "戰後（9 月起算）"
                out += ["## %d–%d %s" % (sy, sy + 1, lab), ""]
                cur_year = sy
        out += ([l] if l else []) + extra
    if undated:
        out += ["", CAL_UNDATED, ""]
        for _, _, l, extra in undated:
            out += ([l] if l else []) + extra
    return "\n".join(out) + "\n"


def cal_guess_year(mo, da, span):
    """條目內文沒寫年份的 M/D → 用條目日期欄 span 推年份：落在區間內優先，否則離區間最近（半年內）；推不出回 None。"""
    best = None
    for y in range(span[0].year - 1, span[1].year + 2):
        try:
            d = dt.date(y, mo, da)
        except ValueError:
            continue
        dist = 0 if span[0] <= d <= span[1] else min(abs((d - span[0]).days), abs((d - span[1]).days))
        key = (dist, abs((d - span[0]).days))
        if dist <= 183 and (best is None or key < best[0]):
            best = (key, y)
    return best[1] if best else None


def cal_pop(text, cid):
    """把一條排程（連同底下的附註行，例如超長行被拆開的｜段）整塊拿出來。回 (剩下的文字, [那幾行]) ；找不到回 (text, [])。"""
    lines = text.split("\n")
    i = next((k for k, l in enumerate(lines) if l.startswith("- [%s]" % cid)), None)
    if i is None:
        return text, []
    j = i + 1
    while j < len(lines) and lines[j].strip() and not lines[j].startswith("## ") and not re.match(r"^- \[C\d+[\].]", lines[j]):
        j += 1
    return "\n".join(lines[:i] + lines[j:]), lines[i:j]


def cal_find(cid, texts):
    """texts＝{檔名: 文字}；回 (檔名, 行號 index) 或 None。"""
    for name, t in texts.items():
        for i, l in enumerate(t.split("\n")):
            if l.startswith("- [%s]" % cid):
                return name, i
    return None


def cal_promote(active_text, future_text, today, until=None):
    """未來檔裡起始日 ≤ 範圍（或 ≤ until）的搬回活檔。回 (新活檔, 新未來檔, 搬了哪些編號)。"""
    limit = until or active_horizon(today)
    keep, move, moved = [], [], []
    flines = future_text.rstrip("\n").split("\n")
    first = next((i for i, l in enumerate(flines) if re.match(r"^- \[C\d+\]", l)), len(flines))
    for l, extra in _cal_blocks(flines[first:]):
        st = cal_start(l) if l else None
        if l and st is not None and st <= limit:
            move += [l] + extra
            moved.append(CAL_RE.match(l).group(1))
        else:
            keep += ([l] if l else []) + extra
    if not moved:
        return active_text, future_text, []
    a = active_text.rstrip("\n") + "\n" + "\n".join(move) + "\n"
    f = "\n".join(flines[:first] + keep) + "\n"
    return cal_layout(a), cal_layout(f, by_year=True), moved


def cal_demote(active_text, future_text, today):
    """活檔裡起始日超出範圍、或日期看不懂的條目 → 搬去未來檔（cal.py tidy 用；save 不自動做）。"""
    limit = active_horizon(today)
    alines = active_text.rstrip("\n").split("\n")
    first = next((i for i, l in enumerate(alines) if re.match(r"^- \[C\d+\]", l)), len(alines))
    keep, move, moved = [], [], []
    for l, extra in _cal_blocks(alines[first:]):
        m = CAL_RE.match(l) if l else None  # 格式壞掉的留在原檔，讓 check_consistency 報格式錯
        st = cal_start(l) if m else None
        if m and (st is None or st > limit):
            move += [l] + extra
            moved.append(m.group(1))
        else:
            keep += ([l] if l else []) + extra
    if not moved:
        return active_text, future_text, []
    base = future_text if future_text.strip() else FUTURE_HEAD
    f = base.rstrip("\n") + "\n" + "\n".join(move) + "\n"
    a = "\n".join(alines[:first] + keep) + "\n"
    return cal_layout(a), cal_layout(f, by_year=True), moved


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


# ---------- ★2026/12/07（玩家「搬遠期檔案以後會記得搬回來、要長期固定運作」；Claude×agy）----------
# 04 的錨點：`@停 YYYY/M/D：事由`（要問玩家）、`@喚回 觸發 cold/檔〈段〉：要做的事`（GM 自己做完）。
# 觸發三種：YYYY/M/D（過了那天還在＝ERROR）｜before:C###（那條排程演完了還在＝ERROR）｜@每學年（7–8 月提醒）。
# 延期只能問玩家（沒有「自己寫理由順延」）。做完：刪 04 那行，冷檔那段標題改 `## [已喚回 #N｜落地位置] 段名`。
RECALL_RE = re.compile(r"^@喚回 (\d{4}/\d{1,2}/\d{1,2}|before:C\d+|@每學年)\s+(.+?)[:：]\s*(.*)$", re.M)
COLD_REF_RE = re.compile(r"cold/([\w\-]+\.md)(?:〈([^〉]+)〉)?")
COLD_HISTORY_RE = re.compile(r"(_done|_log|_cold)\.md$|_y1|_y2")  # 歷史紀錄：不用喚回
COLD_AUTO = {"calendar_future.md", "todo_resume.md", "canon_timeline.md"}  # 已有專屬自動機制（cal.py 依日期搬回；重開口令；lag.py 每回對帳）


def recalls(text=None):
    """[(觸發, 目標文字, 要做的事, 原行)]"""
    text = text if text is not None else read("04_state.md")
    return [(m.group(1), m.group(2), m.group(3), m.group(0)) for m in RECALL_RE.finditer(text)]


def anchor_refs(text=None):
    """04 的 @停、@喚回 行指到的 [(檔名, 段名或 None, 原行)]。"""
    text = text if text is not None else read("04_state.md")
    out = []
    for line in text.split("\n"):
        if line.startswith("@停 ") or line.startswith("@喚回 "):
            for m in COLD_REF_RE.finditer(line):
                out.append((m.group(1), m.group(2), line))
    return out


def cold_sections(text):
    """冷檔的 ## 段 → [(段名, 是否已喚回, 段內文字)]。段名＝標題去掉前後空白（備註寫下一行 >，不寫在標題括號裡）。"""
    out = []
    parts = re.split(r"(?m)^## ", text)
    for p in parts[1:]:
        head, _, body = p.partition("\n")
        head = head.strip()
        out.append((head, head.startswith("[已喚回"), body))
    return out


def recall_issues(state_text, today, cal_live, cal_gone, cold_text=None):
    """[(level, msg)]：錨點過期、綁的排程演完了、每學年提醒；cold_text(name)→內容（None＝讀檔）。"""
    cold_text = cold_text or (lambda n: read("cold/" + n) if exists("cold/" + n) else None)
    out = []
    for trig, target, todo, line in recalls(state_text):
        if re.match(r"^\d{4}/", trig):
            y, mo, d = (int(x) for x in trig.split("/"))
            if today and today > dt.date(y, mo, d):
                out.append(("ERROR", "04 `@喚回 %s` 過期了還在（%s）→ 做完那件事、刪這行、冷檔那段標〔已喚回〕；延期只能問玩家" % (trig, clip(todo, 60))))
        elif trig.startswith("before:"):
            cid = trig.split(":", 1)[1]
            if cid in cal_gone and cid not in cal_live:
                out.append(("ERROR", "04 `@喚回 %s`：%s 已經演完或拿掉了，這行還在 → 補做、刪行、冷檔那段標〔已喚回〕" % (trig, cid)))
        elif trig == "@每學年" and today and today.month in (7, 8):
            out.append(("WARN", "暑假＝開學前規劃：照 %s 逐項打勾（04 `@喚回 @每學年`）" % clip(target, 60)))
    for f, sec, line in anchor_refs(state_text):
        t = cold_text(f)
        if t is None:
            out.append(("ERROR", "04 錨點指到 cold/%s，檔案不存在：%s" % (f, clip(line, 60))))
        elif sec and not any(h == sec and not done for h, done, _ in cold_sections(t)):
            out.append(("ERROR", "04 錨點指到 cold/%s〈%s〉，找不到這一段（或已標〔已喚回〕卻沒刪錨點）" % (f, sec)))
    return out


def cold_governance_issues(state_text, names, hot, cold_text=None, valid_ref=None):
    """整個 cold/ 零孤兒：每個檔要嘛是歷史紀錄、已有自動機制、檔頭 `> @封存：理由`，要嘛檔頭 `> @需喚回：整檔／分段` 且有錨點。
    錨點＝04 的 @停／@喚回，或「被錨定的分段冷檔」那一段裡寫到的 cold/檔名（遞移，04 才不用一行列五個檔）。"""
    cold_text = cold_text or (lambda n: read("cold/" + n) if exists("cold/" + n) else "")
    valid_ref = valid_ref or (lambda s: bool(re.search(r"#\d+|L\d+|C\d+", s)))
    out = []
    refs = anchor_refs(state_text)
    anchored = {(f, s) for f, s, _ in refs}
    files_anchored = {f for f, _, _ in refs}
    for f, s, _ in refs:  # 遞移：被錨定的段裡提到的冷檔也算有錨點
        if s:
            for h, done, body in cold_sections(cold_text(f)):
                if h == s and not done:
                    files_anchored |= {m.group(1) for m in COLD_REF_RE.finditer(body)}
    for n in sorted(names):
        if COLD_HISTORY_RE.search(n) or n in COLD_AUTO:
            continue
        head = "\n".join(cold_text(n).split("\n")[:6])
        if "@封存" in head:
            continue
        m = re.search(r"@需喚回[：:]\s*(整檔|分段)", head)
        if not m:
            out.append(("ERROR", "cold/%s 沒歸類：檔頭加 `> @封存：理由`（不會再用），或 `> @需喚回：整檔／分段` 並在 04 掛 @停／@喚回 指向它" % n))
            continue
        if m.group(1) == "整檔" and n not in files_anchored:
            out.append(("ERROR", "cold/%s 標了需喚回，可是 04 沒有任何 @停／@喚回 指向它（到時候會沒人記得）" % n))
        if m.group(1) == "分段":
            for h, done, body in cold_sections(cold_text(n)):
                if done:
                    if not valid_ref(h):
                        out.append(("ERROR", "cold/%s〈%s〉標了已喚回，要附回合／L／C 編號（落地在哪）" % (n, h)))
                elif (n, h) not in anchored:
                    out.append(("ERROR", "cold/%s〈%s〉沒有 04 的 @停／@喚回 指向它" % (n, h)))
    return out


# ---------- ★2026/12/07（玩家「劇情資訊散成一片、沒被安排進去」；Claude×agy）----------
LEDGER_SLIM_FROM = 1196  # 這號起的新帳本列：只寫結論＋理由＋落在哪（≤300 字），一定要有演前看得到的歸宿
LEDGER_HOME_RE = re.compile(r"C\d{3,}|14_threads|far_agenda|@停|@喚回|種\d+|免排")


def seed_deadlines_soon(seeds_text, today, near_cids, days=10):
    """種子期限在 days 天內、或期限綁的 C 已經在近期排程 → [(種號, 期限, 一句)]。"""
    out = []
    for line in seeds_text.split("\n"):
        m = re.match(r"^(\d+)\. (.*)$", line)
        dl = re.search(r"〔期限：([^〕]+)〕", line)
        if not (m and dl):
            continue
        hit = bool(set(re.findall(r"C\d{3,}", dl.group(1))) & set(near_cids))
        for tok in re.split(r"[、／，,]", dl.group(1)):
            tok = tok.strip()
            if not hit and re.match(r"^(?:\d{4}/)?\d{1,2}/\d{1,2}", tok):
                span = parse_when(tok)
                if span and today and 0 <= (span[1] - today).days <= days:
                    hit = True
        if hit:
            out.append((m.group(1), dl.group(1), clip(re.sub(r"[★【】]|新｜#\d+", "", m.group(2)), 60)))
    return out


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


def mode(text=None):
    """04_state 的 @模式（暑假／學期）；沒寫預設學期。"""
    text = text if text is not None else read("04_state.md")
    m = re.search(r"^@模式\s+(\S+)", text, re.M)
    return m.group(1) if m else "學期"


def in_transit_mail(text=None):
    """04_state 的 @在途信 → [(原文, 預計到達日或None)]。格式：@在途信 寄出日｜寄→收｜管道｜預計M/D到｜摘要"""
    text = text if text is not None else read("04_state.md")
    out = []
    for line in re.findall(r"^@在途信\s+(.+)$", text, re.M):
        m = re.search(r"預計\s*(\d{4}/\d{1,2}/\d{1,2}|\d{1,2}/\d{1,2})", line)
        arr = None
        if m:
            sp = parse_when(m.group(1))
            arr = sp[0] if sp else None
        out.append((line.strip(), arr))
    return out


# ---------- 滿月（★L877：改成算的，任何年份都能用；原本只寫死 1993/9–1994/6）----------
# Meeus《Astronomical Algorithms》第 49 章（主要週期項，誤差幾分鐘），換成英國當地日期（GMT／BST）。
LUPIN_FROM = dt.date(1993, 9, 1)  # 故事常數：Lupin 到校那天起才提醒滿月


def _full_moon_jde(k):
    import math
    k = k + 0.5
    T = k / 1236.85
    jde = 2451550.09766 + 29.530588861 * k + 0.00015437 * T ** 2 - 0.000000150 * T ** 3 + 0.00000000073 * T ** 4
    E = 1 - 0.002516 * T - 0.0000074 * T ** 2
    r = math.radians
    M = r(2.5534 + 29.10535670 * k - 0.0000014 * T ** 2 - 0.00000011 * T ** 3)
    Mp = r(201.5643 + 385.81693528 * k + 0.0107582 * T ** 2 + 0.00001238 * T ** 3 - 0.000000058 * T ** 4)
    F = r(160.7108 + 390.67050284 * k - 0.0016118 * T ** 2 - 0.00000227 * T ** 3 + 0.000000011 * T ** 4)
    Om = r(124.7746 - 1.56375588 * k + 0.0020672 * T ** 2 + 0.00000215 * T ** 3)
    s = math.sin
    jde += (-0.40614 * s(Mp) + 0.17302 * E * s(M) + 0.01614 * s(2 * Mp) + 0.01043 * s(2 * F)
            + 0.00734 * E * s(Mp - M) - 0.00515 * E * s(Mp + M) + 0.00209 * E * E * s(2 * M)
            - 0.00111 * s(Mp - 2 * F) - 0.00057 * s(Mp + 2 * F) + 0.00056 * E * s(2 * Mp + M)
            - 0.00042 * s(3 * Mp) + 0.00042 * E * s(M + 2 * F) + 0.00038 * E * s(M - 2 * F)
            - 0.00024 * E * s(2 * Mp - M) - 0.00017 * s(Om) - 0.00007 * s(Mp + 2 * M)
            + 0.00004 * s(2 * Mp - 2 * F) + 0.00004 * s(3 * M) + 0.00003 * s(Mp + M - 2 * F)
            + 0.00003 * s(2 * Mp + 2 * F) - 0.00003 * s(Mp + M + 2 * F) + 0.00003 * s(Mp - M + 2 * F)
            - 0.00002 * s(Mp - M - 2 * F) - 0.00002 * s(3 * Mp + M) + 0.00002 * s(4 * Mp))
    return jde


def _uk_local(utc):
    """UTC → 英國當地時間：BST＝三月最後一個禮拜日 01:00 UTC 到十月最後一個禮拜日 01:00 UTC。"""
    def last_sunday(y, mo):
        d = dt.date(y, mo, 31)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    y = utc.year
    on = dt.datetime.combine(last_sunday(y, 3), dt.time(1))
    off = dt.datetime.combine(last_sunday(y, 10), dt.time(1))
    return utc + dt.timedelta(hours=1) if on <= utc < off else utc


def full_moons(start, end):
    """[start, end] 之間的滿月（英國當地日期）。"""
    out = []
    k = int((start.year + (start.timetuple().tm_yday - 1) / 365.25 - 2000) * 12.3685) - 2
    while True:
        jd = _full_moon_jde(k)
        utc = dt.datetime(2000, 1, 1, 12) + dt.timedelta(days=jd - 2451545.0)
        day = _uk_local(utc).date()
        if day > end:
            return out
        if day >= start:
            out.append(day)
        k += 1


def full_moon_near(d, window=2):
    """若 d 在滿月前後 window 天內（而且 Lupin 已經到校，LUPIN_FROM 起），回傳 (滿月日, 天數差)。"""
    if not d or d < LUPIN_FROM:
        return None
    for fm in full_moons(d - dt.timedelta(days=window + 1), d + dt.timedelta(days=window + 1)):
        diff = (fm - d).days
        if -window <= diff <= window:
            return fm, diff
    return None


# ---------- Ida 經期（L1077：日期表寫在 10_calendar 的 @經期 行；不必演，撞劇情才寫）----------
def period_dates():
    """讀 10_calendar 的「@經期 名字: YYYY-MM-DD, …」→ {名字: [date, …]}。"""
    out = {}
    for line in read("10_calendar.md").split("\n"):
        m = re.match(r"^@經期\s*([^:：]+)[:：]\s*(.+)$", line.strip())
        if not m:
            continue
        ds = []
        for t in re.findall(r"\d{4}-\d{1,2}-\d{1,2}", m.group(2)):
            y, mo, d = map(int, t.split("-"))
            ds.append(dt.date(y, mo, d))
        out[m.group(1).strip()] = ds
    return out


def period_near(d, before=2, after=4):
    """d 落在某人經期開始前 before 天～開始後 after 天內 → [(名字, 開始日, 天數差)]。"""
    hits = []
    if not d:
        return hits
    for who, ds in period_dates().items():
        for p in ds:
            diff = (p - d).days
            if -after <= diff <= before:
                hits.append((who, p, diff))
    return hits


def cohort_grade(entry_year):
    """由入學年（例 1991）對照 YEAR_START 算今年幾年級或已畢業。"""
    g = YEAR_START - entry_year + 1
    if g < 1:
        return "%d 入學（尚未入學）" % entry_year
    if g > 7:
        return "已畢業（%d 畢）" % (entry_year + 7)
    return "%s年級" % "一二三四五六七"[g - 1]


def seeds():
    out = {}
    for name in ["12_seeds.md", "cold/seeds_done.md"]:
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


def capped(items, n):
    """只列前 n 條，多的不默默丟：最後補一行「另有 K 條」（2026/11/30）。"""
    if len(items) <= n:
        return items
    return items[:n] + ["（另有 %d 條同類沒列，修完重跑會出現）" % (len(items) - n)]


# ---------- 角色別名正規化（單一來源：brief / save / check_draft / check_consistency 共用）----------
PERSON_ALIAS = {
    "Ida": "Idalie", "她": "Idalie",
    "Rosalind": "Roz", "Rosalind Marlowe": "Roz",
    "Julian": "爸", "Julian Marlowe": "爸", "Julian（爸）": "爸",
    "Cordelia": "媽", "Cordelia Marlowe": "媽", "Cordelia（媽）": "媽",
    "東雲真澄": "真澄", "東雲夫人": "真澄", "媽（Ida）": "真澄",
    "Greengrass": "Daphne", "Daphne Greengrass": "Daphne",
    "Davis": "Tracey", "Tracey Davis": "Tracey",
    "Astoria Greengrass": "Astoria",
    "Hélène Greengrass": "Hélène", "Edmund Greengrass": "Edmund",
    "Graham Davis": "Graham", "Linda Davis": "Linda", "Sam Davis": "Sam",
    "Solène Aubry": "Solène", "Aurélien de Valombre": "Aurélien",
    "Odile Ferrand": "Odile",
    "Malfoy": "Draco", "Draco Malfoy": "Draco",
    "Narcissa Malfoy": "Narcissa", "Lucius Malfoy": "Lucius",
    "Parkinson": "Pansy", "Pansy Parkinson": "Pansy",
    "Bulstrode": "Millicent", "Millicent Bulstrode": "Millicent",
    "Farley": "Gemma", "Gemma Farley": "Gemma",
    "Clearwater": "Penelope", "Penelope Clearwater": "Penelope",
    "Robert Hilliard": "Hilliard", "Hilliard": "Hilliard",
    "Eddie": "Eddie Carmichael",
    "Fred": "Fred、George", "George": "Fred、George", "雙胞胎": "Fred、George", "Fred／George": "Fred、George",
    "McGonagall": "麥教授", "Dumbledore": "鄧不利多", "Hagrid": "海格",
    "Remus Lupin": "Lupin", "Pince 女士": "Pince", "Filch／Mrs. Norris": "Filch",
    "Ernie Macmillan": "Ernie", "Lisa Turpin": "Lisa", "Mandy Brocklehurst": "Mandy",
    "Morag MacDougal": "Morag", "Megan Jones": "Megan", "Hannah Abbott": "Hannah",
    "Susan Bones": "Susan", "Katie Bell": "Katie", "Lee Jordan": "Lee",
    "Luna Lovegood": "Luna", "Agnes Fairweather": "Agnes", "Cassandra Selwyn": "Cassandra",
    "Blaise Zabini": "Blaise", "Cho Chang": "Cho", "Marietta Edgecombe": "Marietta",
    "Lavender Brown、Parvati Patil": "Lavender、Parvati",
    "Lavender Brown": "Lavender、Parvati", "Lavender": "Lavender、Parvati",
    "Angelina Johnson": "Angelina", "Oliver Wood": "Wood", "Percy Weasley": "Percy",
    "Neville Longbottom": "Neville", "Ginny Weasley": "Ginny", "Ron Weasley": "Ron",
    "Harry Potter": "Harry", "Hermione Granger": "Hermione", "Cedric Diggory": "Cedric",
    "Justin Finch-Fletchley": "Justin", "Padma Patil": "Padma",
    "Michael Corner": "Michael", "Terry Boot": "Terry", "Anthony Goldstein": "Anthony",
    "Stephen Cornfoot": "Stephen",
    # 三年級新增主要與高頻配角（L629／L398）
    "Nora Aldridge": "Nora", "Beatrice Fawley": "Beatrice", "Bea Fawley": "Beatrice", "Bea": "Beatrice",
    "Toby Whitaker": "Toby", "Callum Mercer": "Callum", "Felix Hargreaves": "Felix",
    "Mirabel Burke": "Mirabel", "Imogen Rosier": "Imogen", "Honoria Yaxley": "Honoria",
    "Bryony Hartwell": "Bryony", "Glenys Pike": "Glenys", "Hector Pryce": "Hector",
    "Zacharias Smith": "Zacharias", "Roger Davies": "Roger",
    "Seamus Finnigan": "Seamus", "Dean Thomas": "Dean", "Parvati Patil": "Parvati",
    # 2026/12/20（11_now 整理、agy 複查）：同一人兩列沒歸併的別名
    "Smith": "Zacharias", "Peeves": "皮皮鬼", "Kevin Entwhistle": "Kevin", "Hooch 夫人": "Hooch",
    "Ernie、Justin": "Justin、Ernie", "Colin Creevey": "Colin",
}


def roll_receipt_paths():
    """brief.py／check_draft.py 共用的當回變局檢定收據路徑（優先寫 _pending/.last_roll，次選暫存資料夾）。"""
    return [path(PENDING + "/.last_roll"), os.path.join(tempfile.gettempdir(), "hogwarts_last_roll.txt")]

# 02_registry 查卡片與語氣表時展開的鍵（單人→對應卡片主詞）
REGISTRY_KEYS = {
    "爸": ["Julian", "爸"],
    "媽": ["Cordelia", "媽"],
    "Roz": ["Roz", "Rosalind"],
    "Fred、George": ["Fred", "George"],
    "真澄": ["真澄", "東雲真澄"],
    "麥教授": ["麥教授", "McGonagall"],
    "鄧不利多": ["鄧不利多", "Dumbledore"],
    "海格": ["海格", "Hagrid"],
    "Hilliard": ["Hilliard", "Robert Hilliard"],
    "Gemma": ["Gemma", "Farley"],
    "Eddie Carmichael": ["Eddie", "Carmichael"],
}


def canon_name(name):
    s = name.strip()
    return PERSON_ALIAS.get(s, s)


# ---------- 統一場景解析器（rhythm_check / check_draft 共用；覆蓋率 100%）----------
MUGGLE_PLACE_RE = re.compile(r"劍橋|Marlowe\s*家|麻瓜|唱片行|Half Note|女貞路|小惠因區|倫敦街|破釜|車站|市場")
WIZ_PLACE_RE = re.compile(
    r"de Valombre|倫敦大宅|倫敦分行|巴黎|南法|祖母家|Greengrass|外公家|Macmillan|"
    r"斜角巷|活米村|霍格華茲|大廳|交誼廳|寢室|圖書館|教室|地窖|溫室|天文塔|琴房|房間|走廊|球場|湖|醫療廂房|貓頭鷹棚|馬廄|陋居"
)


def _classify_scene(place, pov, is_ida, is_elsewhere, cur_mode):
    has_muggle = bool(MUGGLE_PLACE_RE.search(place))
    has_wiz = bool(WIZ_PLACE_RE.search(place))
    if has_muggle and has_wiz:
        domain = "mixed"
    elif has_muggle:
        domain = "muggle"
    elif has_wiz or is_ida or (cur_mode != "暑假" and not has_muggle):
        domain = "wizard"
    else:
        domain = "unknown"
    is_marlowe_home = (not is_ida and not is_elsewhere and bool(re.search(r"劍橋|Marlowe\s*家", place)))
    return domain, is_marlowe_home


def parse_scenes(text, cur_mode=None):
    """將回合全文切成場景列表（不含待選區；開頭無標頭段依 ### 標題地點自動建場，零掉字）。
    回傳 list[dict]: {place, pov, is_ida, is_elsewhere, domain, is_marlowe_home, body}
    """
    cur_mode = cur_mode or mode()
    cut = text.split("▶待選")[0]
    cut = cut.split("**▶待選")[0]
    raw_lines = cut.split("\n")

    # 從頂部標題抽初始地點（開頭沒有 〔...〕 或 ── 時使用）
    top_place = ""
    for l in raw_lines[:5]:
        m = re.match(r"^### #\d+ ｜ (.+)$", l.strip())
        if m:
            seg0 = m.group(1).split("→")[0]
            seg0 = re.split(r"（(?![一二三四五六日]）)", seg0)[0].strip()
            top_place = seg0
            break

    scenes_out = []
    cur = None  # (place, pov, is_ida, is_elsewhere)
    buf = []

    def flush():
        nonlocal cur, buf
        if cur is not None:
            body = "\n".join(buf).strip()
            if body:
                place, pov, is_ida, is_elsewhere = cur
                domain, is_mh = _classify_scene(place, pov, is_ida, is_elsewhere, cur_mode)
                scenes_out.append({
                    "place": place, "pov": pov, "is_ida": is_ida, "is_elsewhere": is_elsewhere,
                    "domain": domain, "is_marlowe_home": is_mh, "body": body,
                })
        buf = []

    n_lines = len(raw_lines)
    for idx, line in enumerate(raw_lines):
        s = line.strip()
        if s.startswith("### #") or s.startswith("▶"):
            continue
        m_ida = re.match(r"^── *(Idalie|Daphne)｜(.+?) *──$", s)
        m_bar = (not m_ida) and re.match(r"^── *(.+?) *──$", s)
        m_brk = re.match(r"^〔([^〕]+)〕(.{0,60})$", s)
        if m_ida:
            flush()
            cur = (m_ida.group(2).strip(), m_ida.group(1), True, False)
            continue
        if m_bar:
            flush()
            place = m_bar.group(1).strip()
            is_el = "同時" in place
            cur = (place, "elsewhere" if is_el else "Ellery", False, is_el)
            continue
        if m_brk:
            flush()
            place = (m_brk.group(1) + m_brk.group(2)).strip()
            is_el = "同時" in place
            cur = (place, "elsewhere" if is_el else "Ellery", False, is_el)
            continue
        if s == "---":
            # 若分隔線後無新標頭，但由 Idalie/同時段切回第一人稱劍橋段（如 #667），自動切場
            nxt = ""
            for j in range(idx + 1, min(idx + 5, n_lines)):
                if raw_lines[j].strip():
                    nxt = raw_lines[j].strip()
                    break
            if nxt and not nxt.startswith(("──", "〔", "▶")) and cur is not None and (cur[2] or cur[3]):
                if "劍橋" in nxt or (re.search(r"(?:^|[，。！？])我", nxt) and "Idalie" not in nxt):
                    flush()
                    cur = ("劍橋・Marlowe 家" if "劍橋" in nxt else (top_place or "Ellery 段"), "Ellery", False, False)
                    continue
            if cur is not None:
                buf.append(line)
            continue
        if not s and cur is None:
            continue
        if cur is None:
            is_ida0 = ("Idalie" in top_place or "Daphne" in top_place)
            is_el0 = "同時" in top_place
            pov0 = "Idalie" if is_ida0 else ("elsewhere" if is_el0 else "Ellery")
            cur = (top_place or "主場", pov0, is_ida0, is_el0)
        buf.append(line)
    flush()
    return scenes_out

# ★L1163（玩家 2026/12/07）：Ida 五年級心理軸一定要在演到時帶出來
PSYCH_FILE = "cold/ida_y5_psych.md"
PSYCH_FROM, PSYCH_TO = dt.date(1995, 6, 24), dt.date(1996, 5, 20)


def psych_axis_issues(last_played, state_text, file_exists=True):
    """回傳 [(等級, 訊息)]。規則：
    ①心理軸檔不見＝ERROR ②還沒到 1995/6/24：04 要嘛還留著 `@停 1995/…`，要嘛〈常駐限制〉已掛上心理軸，兩樣都沒有＝ERROR（停點被誤刪）
    ③1995/6/24–1996/5/20 之間：〈常駐限制〉沒掛心理軸＝ERROR ④過了 1996/5/20 還掛著＝WARN（該撤）。"""
    out = []
    if not file_exists:
        out.append(("ERROR", PSYCH_FILE + " 不見了：Ida 五年級心理軸是單一來源（L1158–L1163），不能刪"))
    m = re.search(r"^## 常駐限制.*?$(.*?)(?=^## )", state_text, re.S | re.M)
    hung = bool(m and "ida_y5_psych" in m.group(1))
    has_stop = bool(re.search(r"^@停 1995/\d{1,2}/\d{1,2}[:：].*ida_y5_psych", state_text, re.M))
    if last_played is None:
        return out
    if last_played < PSYCH_FROM:
        if not (has_stop or hung):
            out.append(("ERROR", "04 的 `@停 1995/6/20`（Ida 五年級心理軸提醒）不見了，〈常駐限制〉也還沒掛 " + PSYCH_FILE + "：補回停點或直接掛上（L1160、L1163）"))
    elif last_played <= PSYCH_TO:
        if not hung:
            out.append(("ERROR", "遊戲已進 1995/6/24–1996/5/20，04〈常駐限制〉要掛【Ida 五年級心理軸】指向 " + PSYCH_FILE + "（整檔讀過再演；L1160、L1163）"))
    elif hung:
        out.append(("WARN", "已過 1996/5/20：04〈常駐限制〉的【Ida 五年級心理軸】可以撤了（戰後那一年改由 `@停 1998/5/2` 提醒讀〈第五部〉）"))
    return out

def shelters():
    """L1225：_discuss/*.md 裡「> @收容處：名稱｜年份 A-B｜關鍵字 x,y｜說明」→ [dict(file,name,y0,y1,keys,note)]。
    brief.py --last 頂端印提醒、check_consistency 用來掃本次 git diff 新增的散寫。"""
    out = []
    d = os.path.join(DOC, "_discuss")
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".md"):
            continue
        with open(os.path.join(d, fn), encoding="utf-8") as f:
            for ln in f:
                m = re.match(r"\s*>\s*@收容處：(.+)", ln)
                if not m:
                    continue
                parts = [p.strip() for p in m.group(1).split("｜")]
                item = {"file": "_discuss/" + fn, "name": parts[0], "y0": 0, "y1": 0, "keys": [], "note": ""}
                for p in parts[1:]:
                    ym = re.match(r"年份\s*(\d{4})\s*[-–]\s*(\d{4})", p)
                    if ym:
                        item["y0"], item["y1"] = int(ym.group(1)), int(ym.group(2))
                    elif p.startswith("關鍵字"):
                        item["keys"] = [k.strip() for k in p[3:].split(",") if k.strip()]
                    elif not item["note"]:
                        item["note"] = p
                out.append(item)
    return out
