# 共用函式：brief.py / q.py / save.py / check_consistency.py 都用這一份。
import datetime as dt
import os
import re

DOC = os.path.dirname(os.path.abspath(__file__))
WEEK = "一二三四五六日"
HOT = ["04_state.md", "10_calendar.md", "11_now.md", "12_seeds.md", "09_ledger.md",
       "02_registry.md", "01_world.md", "03_design.md", "07_pools.md", "style.md", "00_rules.md",
       "cold/postwar_agenda.md"]  # ★L876：戰後議程討論時常改，q.py 熱檔一起搜
COLD = ["cold/09_ledger_done.md", "cold/calendar_done.md", "cold/know_log.md", "cold/feedback_log.md",
        "cold/04_state_v1.md", "cold/03_design_v1.md", "06_archive_y2.md", "06_archive_y1.md",
        "08_recap_y1.md", "08_recap_y2.md", "cold/07_pools_log.md", "cold/seeds_done.md", "cold/11_now_y2end.md",
        "cold/02_registry_y1.md", "cold/debts_y1y2.md"]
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
    """{回合號: 日期}：y2 用舊規則（9–12＝1992、其餘 1993）；CUR_LOG 從 y2 最後一天往後接。
    ★暑假雙線穿插（Ellery 側與 Ida 側日期可能相差一兩週）→ 容許往回最多 45 天，且 prev 只往前推不倒退。"""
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
    last_day = 31 if mo in (1, 3, 5, 7, 8, 10, 12) else (29 if mo == 2 and y % 4 == 0 else (28 if mo == 2 else 30))
    if part in ("初", "上", "上旬"):
        return dt.date(y, mo, 1), dt.date(y, mo, 10), False
    if part in ("中", "中旬"):
        return dt.date(y, mo, 11), dt.date(y, mo, 20), False
    if part in ("底", "下", "下旬"):
        return dt.date(y, mo, 21), dt.date(y, mo, last_day), False
    return dt.date(y, mo, 1), dt.date(y, mo, last_day), True


def parse_when(s):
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
    m = re.match(r"^(\d{4})/(\d{1,2})月?\s*(初|中|底|上旬|中旬|下旬|上|下)?$", s)
    if m:
        return _month_part(int(m.group(1)), int(m.group(2)), m.group(3))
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
    m = re.match(r"^(\d{1,2})月\s*(初|中|底|上旬|中旬|下旬|上|下)?$", s)
    if m:
        mo = int(m.group(1))
        return _month_part(year_of(mo), mo, m.group(2))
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


# 1993/9–1994/6 真實英國滿月日（Meeus 天文算式，英國當地時間 BST/GMT；三年級 Lupin 參考用）
FULL_MOONS = [
    dt.date(1993, 9, 1), dt.date(1993, 9, 30), dt.date(1993, 10, 30), dt.date(1993, 11, 29),
    dt.date(1993, 12, 28), dt.date(1994, 1, 27), dt.date(1994, 2, 26), dt.date(1994, 3, 27),
    dt.date(1994, 4, 25), dt.date(1994, 5, 25), dt.date(1994, 6, 23),
]


def full_moon_near(d, window=2):
    """若 d 在滿月前後 window 天內且已進入三年級學期（1993/9/1 起），回傳 (滿月日, 天數差)。"""
    if not d or d < dt.date(1993, 9, 1):
        return None
    for fm in FULL_MOONS:
        diff = (fm - d).days
        if -window <= diff <= window:
            return fm, diff
    return None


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
    for name in ["12_seeds.md", "cold/seeds_done.md", "cold/04_state_v1.md"]:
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
}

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
