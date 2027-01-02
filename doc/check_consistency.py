#!/usr/bin/env python3
"""一致性檢查（★2026/11/4 建立）。每次存檔前跑一次：

    python3 -I doc/check_consistency.py

ERROR 會讓程式以非零狀態結束；WARN 需要人工看過再決定。
檢查項目：
  1. 日期＋星期是否相符（文字裡的「1992/11/2（禮拜一）」「10/23（週五）」等）
  2. 帳本 09_ledger.md：狀態合法、作廢列有指向、指向存在、週幾正確、
     「未演」不能早於最後已演的日期、「已演」不能晚於最後已演的日期
  3. 禁用說法（已作廢的舊寫法又冒出來）
  4. 種子（04 五）編號不重複
  5. 帳本 ID 引用（L 三位數）是否存在（含 cold/postwar_agenda.md）
  5-1. 超長行（非表格行 > 2000 字）與斷開的｜分段（L876）
  6. 04 一〈現在〉的「最後存檔」回合號是否等於 log 最大回合號
  7. 回合引用 #N 超過最大回合號（可能是未來計畫，要人工確認）
  8. 種子〔期限：…〕的排程都演完／日期過了；帳本「未演」列引用的排程都演完了（L567）
"""
import datetime as dt
import glob
import os
import re
import sys

DOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DOC)
import gm  # noqa: E402
WEEK = "一二三四五六日"
ERR, WARN = [], []


def err(msg):
    ERR.append(msg)


def warn(msg):
    WARN.append(msg)


def read(name):
    with open(os.path.join(DOC, name), encoding="utf-8") as f:
        return f.read().splitlines()


# ---------- 0. 最後已演的回合與日期 ----------
def last_log():
    # 2026/11/23 換三年級：日期算法收進 gm.header_dates（y2 舊規則、y3 從 6/26 往後接）
    dates = gm.header_dates()
    return max(dates), dates


LAST_TURN, TURN_DATES = last_log()
LAST_PLAYED = max(TURN_DATES.values())  # 最後已演的遊戲日期（#328 → 1992/11/2）


# ---------- 1. 文字裡的日期＋星期 ----------
DATE_WD = re.compile(
    r"(?:(\d{4})/)?(\d{1,2})/(\d{1,2})\s*[（(]?\s*(?:禮拜|週)([一二三四五六日天])\s*[）)]?"
)


def check_weekdays(name, lines):
    strict = name in (gm.CUR_LOG, "04_state.md", "10_calendar.md")
    for i, line in enumerate(lines, 1):
        for m in DATE_WD.finditer(line):
            y, mo, da, w = m.groups()
            mo, da = int(mo), int(da)
            # 現行 log／狀態／排程嚴格對當學年；跨年參考檔（名冊／設計／池／種子等）容許落在故事已演年份 FIRST_YEAR..YEAR_START+1，防換年級誤報舊事件
            if y is not None:
                ys = [int(y)]
            elif strict:
                ys = [gm.year_of(mo), (gm.YEAR_START - 1) if mo >= 9 else gm.YEAR_START]
                if name == "10_calendar.md":
                    ys.append(gm.year_of(mo) + 1)  # 暑假時下一學年開頭已搬回活檔（cold/calendar_future 自動搬回）
            else:
                ys = list(range(gm.YEAR_START + 1, gm.FIRST_YEAR - 1, -1))
            ok, real = False, None
            for yy in ys:
                try:
                    t = dt.date(yy, mo, da)
                except ValueError:
                    continue
                real = real or WEEK[t.weekday()]
                ok = ok or WEEK[t.weekday()] == w.replace("天", "日")
            if real is None:
                err(f"{name}:{i} 日期不存在 {m.group(0)}")
                continue
            if not ok:
                err(f"{name}:{i} 星期不符 {m.group(0)}（實際週{real}）")


# ---------- 2. 帳本 ----------
STATUS_OK = {"定案", "定案（未演）", "定案（日期待查）", "已演", "待定", "待選", "提案（未寫入 03）", "作廢"}


def check_ledger():
    rows = {}
    led = read("09_ledger.md")
    if os.path.exists(os.path.join(DOC, "cold", "09_ledger_done.md")):
        led = led + read("cold/09_ledger_done.md")
    for line in led:
        if not re.match(r"^\| L\d{3,} \|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7:
            err(f"09_ledger 欄位不足：{line[:60]}")
            continue
        lid, fact, date, wk, st, src, note = cells[:7]
        if lid in rows and lid not in {"L1087"}:  # L1087 舊撞號（十一月骨架／照片痣），兩邊都已被引用，保留
            err(f"{lid} 帳本編號重複：兩列同號（多半是兩個對話同時開號），後寫的那列改用下一個號、連引用一起改")
        rows[lid] = dict(date=date, wk=wk, st=st, note=note, fact=fact)
    for lid, r in rows.items():
        base = re.sub(r"[（(].*", "", r["st"]).strip()
        if r["st"] not in STATUS_OK and base not in {s.split("（")[0] for s in STATUS_OK}:
            err(f"{lid} 狀態不合法：{r['st']}")
        if r["date"] != "—":
            try:
                t = dt.date.fromisoformat(r["date"])
            except ValueError:
                err(f"{lid} 日期格式錯：{r['date']}")
                continue
            real = "週" + WEEK[t.weekday()]
            if r["wk"] != real:
                err(f"{lid} 週幾填錯：寫 {r['wk']}，實際 {real}")
            if r["st"].startswith("已演") and t > LAST_PLAYED:
                err(f"{lid} 標已演，但日期 {r['date']} 晚於最後已演 {LAST_PLAYED}")
            # 同一天的「未演」允許（回合停在當天清晨，當天稍晚的事還沒演）
            if r["st"].startswith("定案（未演）") and t < LAST_PLAYED:
                err(f"{lid} 標未演，但日期 {r['date']} 早於最後已演 {LAST_PLAYED}")
        if r["st"] == "作廢":
            m = re.search(r"L\d{3,}", r["note"])
            if not m:
                err(f"{lid} 作廢卻沒有「指向」")
            elif m.group(0) not in rows:
                err(f"{lid} 指向的 {m.group(0)} 不存在")
            elif rows[m.group(0)]["st"] == "作廢":
                err(f"{lid} 指向的 {m.group(0)} 也是作廢（要指向有效的）")
    return set(rows)


# ---------- 3. 禁用說法（舊寫法）----------
BANNED = [
    (r"Pucey[^。\n]{0,12}不記仇", "Pucey 不記仇是舊寫法（已改記仇，種子 89）"),
    (r"Hector[^。\n]{0,12}活米村", "Hector 活米村推派是舊寫法（三年級起才能去）"),
    (r"赫敏", "赫＝赫夫帕夫，Hermione 不要寫成赫敏"),
    (r"1/29[（(]?\s*週三", "1/29 週三是舊寫法（1993/1/29 是週五）"),
    (r"透過 Ellery 遞紙條", "Terry 透過 Ellery 遞紙條是舊寫法（L008）"),
    (r"Hermione[^。\n]{0,10}同班", "Hermione 與 Ellery 無同一堂必修課（L009）"),
    (r"Terry[^。\n]{0,8}說耶誕前(?:你|我)[^。\n]{0,6}超過(?:你|我)", "Terry 的賭方向是 Ellery 超過 Michael（種子 66、L041）"),
    (r"Daphne[^。\n]{0,10}每一家都認識", "Daphne 每一家都認識的人設已作廢（L571）"),
]


def check_banned(name, lines):
    for i, line in enumerate(lines, 1):
        for pat, msg in BANNED:
            if re.search(pat, line):
                err(f"{name}:{i} {msg}")


# ---------- 4. 種子編號 ----------
def check_seeds():
    seen = {}
    for i, line in enumerate(read("12_seeds.md"), 1):
        m = re.match(r"^(\d+)\. ", line)
        if m:
            n = int(m.group(1))
            if n in seen:
                err(f"12_seeds:{i} 種子 {n} 重複（第一次在 {seen[n]} 行）")
            seen[n] = i
    done_path = os.path.join(DOC, "cold", "seeds_done.md")
    if os.path.exists(done_path):
        cold = {int(m.group(1)) for l in read("cold/seeds_done.md") for m in [re.match(r"^(\d+)\. ", l)] if m}
        for n in sorted(set(seen) & cold):
            err(f"12_seeds:{seen[n]} 種子 {n} 與 cold/seeds_done.md 撞號")
    return set(seen)


# ---------- 5. 帳本 ID 引用 ----------
# ★（L877）查的檔＝gm.HOT（唯一登記處）扣掉帳本本身（帳本 ID 由 check_ledger 逐列驗）；檔案不在就跳過
REF_FILES = [n for n in gm.HOT if n != "09_ledger.md"]


def check_ledger_refs(valid):
    for name in REF_FILES:
        if not os.path.exists(os.path.join(DOC, name)):
            continue
        for i, line in enumerate(read(name), 1):
            for m in re.finditer(r"\bL(\d{3,4})\b", line):
                # 排除 log 行號引用（如 log L1526、y2 L5510；任何年級 yN 都算）
                before = line[max(0, m.start() - 12):m.start()]
                if re.search(r"(?:log|y\d+|第)\s*$", before, re.I):
                    continue
                lid = "L" + m.group(1)
                if lid not in valid:
                    err(f"{name}:{i} 引用了不存在的帳本 ID {lid}")


# ---------- 5-1. 超長行與斷開的｜分段（★L876、L877）----------
# 03 六-10 以前整條塞在一行（11 萬字），搜尋只回報「第 112 行」、q.py 每行只印三段、編輯只能整行替換。
# 規則：長條目一個｜分段一行，新的一行以｜開頭、緊接上一行（Markdown 照樣同一段）。上限與拆法在 gm（唯一一份）。
LINE_FILES = list(gm.HOT) + [c for c in gm.COLD if c not in gm.HOT]  # ★2026/11/30：冷檔也查（Read 一行約 2000 字就截斷，冷檔照樣會被讀；log 不動不查）
FIX_HINT = "跑 python3 -X utf8 -I doc/fmt_docs.py --write 自動修（只動換行，不改字）"


def line_issues(name, lines):
    """回傳問題清單：非表格、不在 ``` 區塊裡的行超過 gm.LONG_LINE 字；以｜開頭的分段前面沒有內容。"""
    out, prev, fence = [], None, False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            prev = line
            continue
        if not fence and len(line) > gm.LONG_LINE:
            if gm.is_table_row(line):  # ★L878：表格列不能換行，也不能放著被截斷
                how = ("帳本列 → 精簡，或把後來的補充另開一列新 L" if name == "09_ledger.md" else
                       "表格列不能換行 → 把最長那格整段搬到表格正下方的「### 名稱」區塊（一個｜分段一行），"
                       "格子裡留第一句重點＋「見下方〈名稱〉」（做法同 02〈外型細節〉L878）")
            else:
                how = FIX_HINT if gm.SEG in line[1:] else "這行沒有｜可以拆 → 手動分段或精簡"
            out.append(f"{name}:{i} 一行 {len(line)} 字（上限 {gm.LONG_LINE}；讀檔工具會截斷）→ {how}")
        if not fence and gm.is_table_row(line) and not line.rstrip().endswith("|"):  # ★L879
            out.append(f"{name}:{i} 表格列最後一個 | 後面還有字（Markdown 不顯示、搬格搬不到；多半是 edit 接在行尾）→ 把那段移到收尾的 | 前面")
        if not fence and line.startswith(gm.SEG) and (prev is None or not prev.strip()):
            out.append(f"{name}:{i} 以｜開頭的分段前面沒有內容（空行或檔案開頭）＝跟上一段斷開了 → {FIX_HINT}")
        prev = line
    return out


def check_lines():
    for name in LINE_FILES:
        if os.path.exists(os.path.join(DOC, name)):
            for msg in line_issues(name, read(name)):
                warn(msg)
            if gm.newline_mixed(name):  # ★L878
                warn(f"{name} 換行混用（CRLF 跟單獨 LF 都有；逐行處理的腳本會算錯行號）→ {FIX_HINT}")
    for name in gm.unregistered_docs():
        warn(f"{name} 沒有登記（不在 gm.HOT、不是 cold／log／recap／archive）→ 還在改的檔加進 gm.HOT，只查的搬進 cold/；不然 q.py 搜不到、檢查也不會跑")


CARD_ROW_MAX = 750  # 〈〇、人物卡〉單列上限（字）；brief.py 整列印，太長會把 6 人大場簡報撐過 Read 單次 45 KB


def check_card_rows():
    """2026/11/30 玩家：「人物卡加長後失敗會怎麼處理、確認機制會運作」。
    brief.py 把〈〇、人物卡〉整列印（不截斷）→ 這裡是存檔／重開必跑的那道關：列太長就 WARN 並給改法。"""
    reg = "\n".join(read("02_registry.md"))
    m = re.search(r"^## 〇、人物卡.*?$(.*?)^## ", reg, re.M | re.S)
    if not m:
        warn("02_registry 找不到〈〇、人物卡〉→ brief.py 印不出人物卡，查標題有沒有被改")
        return
    for line in m.group(1).split("\n"):
        hm = re.match(r"^\| ★*\*\*?(.+?)\*\*?\s*\|", line)
        if hm and len(line) > CARD_ROW_MAX:
            warn(f"02〈〇、人物卡〉「{hm.group(1)}」那列 {len(line)} 字 > {CARD_ROW_MAX}（brief.py 整列印，太長會把大場簡報撐過 Read 單次 45 KB）"
                 f"→ 改法：不是每場都要看的（背景、出處、舊例）搬去 02 該人物的長表（如〈二〉〈設定〉，q.py 查得到），"
                 f"「事實（不能違反）」欄留著；不准把 brief.py 的截斷加回去")


# ---------- 6. 最後存檔一致 ----------
def check_saved_turn():
    text = "\n".join(read("04_state.md"))
    m = re.search(r"最後存檔：#(\d+)", text)
    if not m:
        err("04_state 找不到「最後存檔：#N」")
        return
    if int(m.group(1)) != LAST_TURN:
        err(f"04_state 最後存檔 #{m.group(1)}，但 log 最大回合是 #{LAST_TURN}")


# ---------- 6-1. 未存回合（doc/_pending，2026/11/20）----------
def check_pending():
    d = os.path.join(DOC, "_pending")
    if not os.path.isdir(d):
        return
    ns = sorted(int(m.group(1)) for f in os.listdir(d) for m in [re.match(r"^(\d+)\.md$", f)] if m)
    log = gm.log_text(False)
    for n in ns:
        if n <= LAST_TURN:
            body = "\n".join(read(f"_pending/{n}.md")).strip("\n")
            if body in log:
                warn(f"_pending/{n}.md 已經存進 log → push 成功後跑 save.py --clear")
            else:
                err(f"_pending/{n}.md 回合號已存（最大 #{LAST_TURN}），可是全文跟 log 不一樣 → 人工比對")
        if not os.path.exists(os.path.join(d, f"{n}.delta.md")):
            warn(f"_pending/{n}.md 沒有 delta（{n}.delta.md）")
    todo = [n for n in ns if n > LAST_TURN]
    if todo and todo != list(range(LAST_TURN + 1, LAST_TURN + 1 + len(todo))):
        err(f"_pending 未存回合不連續：{todo}（應該從 #{LAST_TURN + 1} 接起）")
    if len(todo) >= 4:
        warn(f"_pending 已累積 {len(todo)} 回合未存（#{todo[0]}–#{todo[-1]}）→ 玩家說「繼續」就先存檔")


# ---------- 7. 回合引用超界 ----------
def check_turn_refs():
    for name in [n for n in gm.HOT if gm.exists(n)]:  # ★L877：跟著 gm.HOT（原本漏了 00／01／02／07／style／議程）
        for i, line in enumerate(read(name), 1):
            for m in re.finditer(r"#(\d{2,4})\b", line):
                n = int(m.group(1))
                # 排除舊 log 行號誤寫（如「y1 log 舊文（#2884 一帶）」）
                if n > LAST_TURN and "沒有寫 #" not in line and not re.search(r"一帶", line[m.end():m.end() + 4]):
                    warn(f"{name}:{i} 引用 #{n}，超過最大回合 #{LAST_TURN}（計畫用？請確認）")


def check_log_structure():
    """log 的標題不得重複；#N 的待選必須與 04 的「#N 結尾待選」一致（同一個 N、同一組選項開頭）。"""
    lines = gm.log_text(False).split("\n")
    seen = {}
    for i, line in enumerate(lines, 1):
        m = re.match(r"^### #(\d+) ", line)
        if m:
            n = int(m.group(1))
            if n in seen:
                err(f"近期 log（y2＋y3）第 {i} 行 回合 #{n} 標題重複（第一次在 {seen[n]} 行）")
            seen[n] = i
    last_choice = None
    for i, line in enumerate(lines):
        m = re.match(r"^▶待選（#(\d+) 結尾）：(.*)", line)
        if m:
            text = m.group(2)
            # 待選也可能寫成多行列表（1. 2. 3. …），一起收進來比對
            for nxt in lines[i + 1:i + 80]:
                if nxt.startswith("已查") or nxt.startswith("### "):
                    break
                if re.match(r"^\s*\d+\.\s", nxt):
                    text += " " + nxt.strip()
            last_choice = (int(m.group(1)), text)
    st = "\n".join(read("04_state.md"))
    m = re.search(r"^## 待選（唯一有效｜#(\d+) 結尾）\n(.*?)(?=^## )", st, re.M | re.S)
    if not m or last_choice is None:
        warn("無法比對 04〈待選〉與 log 待選")
        return
    if int(m.group(1)) != last_choice[0]:
        err(f"04〈待選〉是 #{m.group(1)}，但 log 最後一個待選是 #{last_choice[0]}")
        return
    first = re.search(r"^1\.\s*(.{4,8})", m.group(2), re.M)
    if first and first.group(1)[:6] not in last_choice[1]:
        err(f"04〈待選〉的選項與 log #{last_choice[0]} 不一致（首項「{first.group(1)[:6]}」在 log 中找不到）")


# ---------- 8. 排程（10_calendar）與現在（04）----------
def check_calendar(valid, seeds):
    sys.path.insert(0, DOC)
    import gm
    ids = {}
    n = 0
    gd0 = gm.game_date("\n".join(read("04_state.md")))
    today = max(d for d in (gd0, LAST_PLAYED) if d)
    horizon = gm.active_horizon(today)
    files = [gm.CAL_ACTIVE] + ([gm.CAL_FUTURE] if os.path.exists(os.path.join(DOC, gm.CAL_FUTURE)) else [])
    for fname in files:
        short = fname.replace("cold/", "").replace(".md", "") if fname != gm.CAL_ACTIVE else "10_calendar"
        future = fname == gm.CAL_FUTURE
        for i, line in enumerate(read(fname), 1):
            if not line.startswith("- ["):
                continue
            m = gm.CAL_RE.match(line)
            if not m:
                err(f"{short}:{i} 格式不對（- [C###] 日期 | 硬／軟 | 內容 | 出處）：{line[:50]}")
                continue
            if not future:
                n += 1
            cid, when, kind, text, refs = [x.strip() for x in m.groups()]
            if cid in ids:
                err(f"{short}:{i} 編號 {cid} 重複（第一次在 {ids[cid]}）")
            ids[cid] = f"{short}:{i}"
            if kind not in ("硬", "軟"):
                err(f"{short}:{i} {cid} 第二欄要寫「硬」或「軟」")
            span = gm.parse_when(when)
            if not span and not when.startswith("待定") and (future or int(cid[1:]) < 900):  # ★L1842 未來檔讀不懂的日期會沉到檔尾、到期不提醒
                err(f"{short}:{i} {cid} 日期看不懂：{when}")
            elif span and span[1] < LAST_PLAYED:
                # ★2026/12/14（Claude×agy 第四輪共識：玩家不會隨時盯）硬節點過期＝ERROR；軟排程過期超過 7 天也＝ERROR（擋存檔），7 天內 WARN
                late = (LAST_PLAYED - span[1]).days
                (err if kind == "硬" or late > 7 else warn)(
                    f"{short}:{i} {cid}（{kind}）日期 {when} 已經過了{'（超過 7 天，擋存檔）' if kind == '軟' and late > 7 else ''}還在排程裡：演了就 done，不演就 move；drop 先問玩家")
            if future and span and span[0] <= horizon:
                err(f"{short}:{i} {cid} 日期 {when} 已進活檔範圍（到 {horizon}）還在未來檔 → python3 -X utf8 -I doc/cal.py promote（存檔時也會自動搬）")
            for mm in re.finditer(r"(?:(\d{4})/)?(\d{1,2})/(\d{1,2})（([一二三四五六日])）", text):
                yr = int(mm.group(1)) if mm.group(1) else None
                if yr is None and span:
                    # 沒寫年份 → 用條目日期欄推（暑假時下一學年的條目搬回活檔，不能用這學年去猜）
                    yr = gm.cal_guess_year(int(mm.group(2)), int(mm.group(3)), span)
                if yr is None and future:
                    continue  # 未來檔沒寫年份、日期欄也看不懂：猜不出哪一年，不查
                try:
                    d = gm.mkdate(int(mm.group(2)), int(mm.group(3)), year=yr)
                except ValueError:
                    err(f"{short}:{i} {cid} 內文 {mm.group(0)} 不是真的日期")
                    continue
                if gm.wd(d) != mm.group(4):
                    err(f"{short}:{i} {cid} 內文 {mm.group(0)} 星期錯（實際禮拜{gm.wd(d)}）")
    # ★L1186 子行：標題行底下只能是「兩個空格＋[bK]／[註…]／[守]／[參]」；拍子編號不重複、不跟 done 撞；子行裡的日期星期照驗
    done_text = "\n".join(read("cold/calendar_done.md")) if os.path.exists(os.path.join(DOC, "cold", "calendar_done.md")) else ""
    done_beats = {}
    for cid_, bid_, _ in gm.cal_beats_done(text=done_text):
        done_beats.setdefault(cid_, set()).add(bid_)
    for fname in files:
        short = fname.replace("cold/", "").replace(".md", "") if fname != gm.CAL_ACTIVE else "10_calendar"
        cur, span, seen, started = None, None, set(), False
        for i, line in enumerate(read(fname), 1):
            m = gm.CAL_RE.match(line)
            if m:
                cur, span, seen, started = m.group(1), gm.parse_when(m.group(2)), set(), True
                continue
            if not line.strip() or line.startswith("## "):
                cur = None
                continue
            if not started or line.startswith("- ["):
                if line.startswith("- ["):  # ★agy L1186 審：格式壞掉的條目行也要斷開，子行不能掛到上一條
                    cur = None
                continue
            c = gm.CHILD_RE.match(line)
            if cur is None or not c:
                err(f"{short}:{i} 排程區的散行（子行要接在條目正下方、兩個空格＋[b1]／[註 #N]／[守]／[參]＋空格＋內容）：{line[:40]}")
                continue
            tag = c.group(1)
            if tag.startswith("b"):
                if tag in seen:
                    err(f"{short}:{i} {cur} 的 [{tag}] 重複")
                if tag in done_beats.get(cur, set()):
                    err(f"{short}:{i} {cur} 的 [{tag}] 跟 cold/calendar_done 已演的 [{cur}.{tag}] 撞號（新拍子用 cal.py beat-add 自動編號）")
                seen.add(tag)
                # ★L2069：拍的開頭寫了日期、卻不在標題的日期裡＝到那天簡報印不出來 → 拆開或把標題改成範圍
                dm = re.match(r"^(?:（[^）]*）|〔[^〕]*〕|★|\s)*【?(\d{1,2})/(\d{1,2})(?!\d)", c.group(2))
                if dm and span:
                    try:
                        d0 = dt.date(gm.cal_guess_year(int(dm.group(1)), int(dm.group(2)), span), int(dm.group(1)), int(dm.group(2)))
                    except (ValueError, TypeError):
                        d0 = None
                    if d0 and not span[0] <= d0 <= span[1]:
                        warn(f"{short}:{i} {cur} 的 [{tag}] 是 {d0.month}/{d0.day}，標題日期沒有包到（L2069：照天拆開，或把標題改成範圍）")
            for mm in re.finditer(r"(?:(\d{4})/)?(\d{1,2})/(\d{1,2})（([一二三四五六日])）", c.group(2)):
                yr = int(mm.group(1)) if mm.group(1) else (gm.cal_guess_year(int(mm.group(2)), int(mm.group(3)), span) if span else None)
                if yr is None:
                    continue
                try:
                    d = dt.date(yr, int(mm.group(2)), int(mm.group(3)))
                except ValueError:
                    err(f"{short}:{i} {cur} 子行 {mm.group(0)} 不是真的日期")
                    continue
                if gm.wd(d) != mm.group(4):
                    err(f"{short}:{i} {cur} 子行 {mm.group(0)} 星期錯（實際禮拜{gm.wd(d)}）")
    for c in gm.calendar(include_future=True):
        if not c["beats"] and c["id"] in done_beats:
            warn(f"{c['file']} {c['id']} 的拍子都演完了（calendar_done 有 {len(done_beats[c['id']])} 拍）→ 沒別的要演就 done: {c['id']}")
        # ★L1187（第 5 步收緊）：出處欄有 ★＝舊寫法把演中紀錄接進出處欄（brief 過期提醒看不到）
        if "★" in c["refs"]:
            err(f"{c['file']} {c['id']} 出處欄有 ★（演中紀錄要寫成子行 [註 #N]、演完的拍子搬 calendar_done）：{c['refs'][:40]}")
        lim = 150 if c["beats"] else 300
        if len(c["text"]) > lim:
            warn(f"{c['file']} {c['id']} 標題 {len(c['text'])} 字（{'有拍子＞150' if c['beats'] else '＞300'}）→ 拆成 [b]／[守]／[參] 子行，細節放設計檔")
        for tag_, body_ in c["beats"]:
            if len(body_) > 300:
                warn(f"{c['file']} {c['id']} [{tag_}] {len(body_)} 字（＞300）→ 界線放 [守]、後果放 [參]，還是太長就把細節放設計檔")
    if n == 0:
        warn("10_calendar 沒有任何排程")
    done_cal_path = os.path.join(DOC, "cold", "calendar_done.md")
    if os.path.exists(done_cal_path):
        cold_cids = set(re.findall(r"\[(C\d+)\]", "\n".join(read("cold/calendar_done.md"))))
        for cid in sorted(set(ids) & cold_cids):
            err(f"{ids[cid]} 排程 {cid} 與 cold/calendar_done.md 撞號")
    st = "\n".join(read("04_state.md"))
    gd = gm.game_date(st)
    if not gd:
        err("04_state〈現在〉找不到「遊戲時間：YYYY/M/D」")
    elif gd < LAST_PLAYED:
        err(f"04_state 遊戲時間 {gd} 早於 log 最後已演 {LAST_PLAYED}")
    for mline, arr in gm.in_transit_mail(st):
        if arr and arr + dt.timedelta(days=3) < LAST_PLAYED:
            warn(f"04_state 在途信已過預計到達日（{arr}）超過三天還沒收掉（mail-）：{gm.clip(mline, 60)}")
    # 檢查 @暫停 的鍵名都對應得到 @梗（避免像「領帶梗 vs 領帶」脫鉤失效）
    gag_keys = set(re.findall(r"^@梗 (.+?): ", st, re.M))
    for pkey in re.findall(r"^@暫停 (.+?): ", st, re.M):
        if pkey not in gag_keys:
            err(f"04_state @暫停「{pkey}」找不到對應的 @梗「{pkey}」（rhythm_check 會失效）")
    # 檢查 11_now〈二、這陣子〉沒有同名／別名分裂的重複角色列
    now_lines = read("11_now.md")
    in_s2, seen_now = False, {}
    for ln_i, l in enumerate(now_lines, 1):
        if l.startswith("## 二、這陣子"):
            in_s2 = True
            continue
        if in_s2 and l.startswith("## "):
            break
        if in_s2:
            m = re.match(r"^- \*\*(.+?)\*\*", l)
            if not m:
                continue
            rname = m.group(1).strip()
            if "想做的" in rname or rname.startswith("（"):
                continue
            cn = gm.canon_name(rname)
            if cn in seen_now:
                err(f"11_now:{ln_i} 角色列「{rname}」與第 {seen_now[cn][0]} 行「{seen_now[cn][1]}」對應同一個規範名「{cn}」（請合併）")
            else:
                seen_now[cn] = (ln_i, rname)
    # 預算：熱檔長回去就提醒（省成本靠的是這些檔一直很小）
    # ★2026/12/07 玩家同意：規則檔超過＝ERROR（加新規則前先合併或刪舊的）；資料檔只 WARN（演到一半不卡，靠 health／歸檔）。單位統一 UTF-8 bytes。
    for name, cap, hard in RULE_BUDGETS:
        size = len("\n".join(read(name)).encode("utf-8")) if hard else sum(len(x) + 1 for x in read(name))
        if size > cap:
            (err if hard else warn)(f"{name} {size} {'bytes' if hard else '字'}，超過預算 {cap}：" + ("規則檔＝先合併或刪舊規則再加新的（搬去工具檔頭／冷檔，不刪資訊）" if hard else "把過期的、歷史的搬到 cold/"))
    for name, cap in (("11_now.md", 700), ("10_calendar.md", 900), ("04_state.md", 500)):
        for i, line in enumerate(read(name), 1):
            if len(line) > cap and not line.startswith("|"):
                warn(f"{name}:{i} 這一行 {len(line)} 字，超過 {cap}：只留現在要用的，其餘靠 log／q.py")
    for dup in ("gm_notes.md", "voice_samples.md"):
        if os.path.exists(os.path.join(DOC, dup)):
            warn(f"{dup} 已經併進 style.md，不該再出現")


# ---------- 8. 種子期限、帳本狀態過時（★2026/11/22，L567）----------
def check_birthdays():
    """L1128：03 六-59 生日總表裡，本學年最後已演日期以後的生日，都要已經排進 10_calendar。"""
    try:
        import birthdays
        year = LAST_PLAYED.year if LAST_PLAYED.month >= 9 else LAST_PLAYED.year - 1
        for r, y in birthdays.missing(year, after=LAST_PLAYED):
            msg = f"生日還沒排進 10_calendar：{r['name']} {y}/{r['m']}/{r['d'] or '?'}（{r['tier']}）→ python3 -X utf8 -I doc/birthdays.py --write（L1128）"
            soon = r["d"] is not None and (dt.date(y, r["m"], r["d"]) - LAST_PLAYED).days <= 30
            (err if soon else warn)(msg + ("｜★30 天內，不排不准存" if soon else ""))
        # 排了卻過了日期還沒演（沒 done／move／drop）→ 不准存（玩家：「你確認不會到時候漏喔」）
        for i, line in enumerate(read("10_calendar.md"), 1):
            mm = re.match(r"- \[(C\d+)\] (\d{4})/(\d{1,2})/(\d{1,2})[^|]*\|[^|]*\|([^|]*)", line)
            if not mm or not re.search(r"【生日｜|歲生日", mm.group(5)[:40]):
                continue
            d0 = dt.date(int(mm.group(2)), int(mm.group(3)), int(mm.group(4)))
            if d0 < LAST_PLAYED:
                err(f"10_calendar:{i} {mm.group(1)} 生日 {d0} 已經過了還沒演（最後已演 {LAST_PLAYED}）→ 補演、或存檔時 done／move；drop 先問玩家（L1128）")
        # 只有月份的生日（例：Terry「1994/8」）→ 那個月過完還沒演也擋
        for i, line in enumerate(read("10_calendar.md"), 1):
            mm = re.match(r"- \[(C\d+)\] (\d{4})/(\d{1,2}) \|[^|]*\|([^|]*)", line)
            if not mm or not re.search(r"【生日｜", mm.group(4)[:40]):
                continue
            y0, m0 = int(mm.group(2)), int(mm.group(3))
            end = dt.date(y0 + (m0 == 12), m0 % 12 + 1, 1)
            if end <= LAST_PLAYED:
                err(f"10_calendar:{i} {mm.group(1)} 生日 {y0}/{m0} 那個月過完了還沒演（最後已演 {LAST_PLAYED}）→ 補演或 done／move（L1128）")
        if LAST_PLAYED.month in (7, 8):
            nxt = birthdays.missing(year + 1)
            if nxt:
                warn(f"下一學年（{year + 1}–{year + 2}）還有 {len(nxt)} 個生日沒排 → 開學前跑 birthdays.py --year {year + 1} --write（00_rules 8之二）")
    except Exception as e:  # noqa: BLE001
        warn(f"birthdays.py 讀不到生日總表：{e}")


def check_deadlines():
    sys.path.insert(0, DOC)
    import gm
    live = {c["id"] for c in gm.calendar(include_future=True)}
    done_path = os.path.join(DOC, "cold", "calendar_done.md")
    done_text = "\n".join(read("cold/calendar_done.md")) if os.path.exists(done_path) else ""
    done = set(re.findall(r"\[(C\d+)\]", done_text))
    for i, line in enumerate(read("12_seeds.md"), 1):
        m = re.match(r"^(\d+)\. ", line)
        dl = re.search(r"〔期限：([^〕]+)〕", line)
        if not (m and dl):
            continue
        cs = set(re.findall(r"C\d{3,}", dl.group(1)))
        if cs and not (cs & live):
            warn(f"12_seeds:{i} 種{m.group(1)} 期限 {'、'.join(sorted(cs))} 都演完了：收掉（close）或改期限")
        cur_mode = gm.mode()
        for tok in re.split(r"[、／，,]", dl.group(1)):
            tok = tok.strip()
            span = gm.parse_when(tok) if re.match(r"^(?:\d{4}/)?\d{1,2}(?:/\d{1,2})?", tok) else None
            if span and span[1] < LAST_PLAYED:
                warn(f"12_seeds:{i} 種{m.group(1)} 期限 {tok} 已經過了：收掉、推進或改期限")
            elif tok == "暑假" and cur_mode != "暑假":
                warn(f"12_seeds:{i} 種{m.group(1)} 期限「暑假」但目前已切換 @模式 {cur_mode}：收掉、推進或改期限")
    for i, line in enumerate(read("09_ledger.md"), 1):
        if not re.match(r"^\| L\d{3,} \|", line):
            continue
        c = line.split("|")
        st = c[5].strip() if len(c) > 5 else ""
        if not st.startswith("定案（未演") or "部分" in st:
            continue
        cs = set(re.findall(r"C\d{3,}", line))
        if cs and not (cs & live) and (cs & done):
            warn(f"09_ledger:{i} {c[1].strip()} 狀態「{st[:12]}」，可是引用的 {'、'.join(sorted(cs))} 都演完了：改狀態或搬冷檔")


RULE_BUDGETS = (("00_rules.md", 25 * 1024, True), ("style.md", 26 * 1024, True),  # 規則檔：UTF-8 bytes、ERROR
                ("04_state.md", 6000, False), ("10_calendar.md", 30000, False))  # 資料檔：字數、WARN（舊尺不變）



def migration_list_issues(lists):
    """L1224：_discuss 裡標「@搬檔清單」的檔，清單（- [ ] 開頭）列的 .md 路徑若已不存在＝WARN（清單過期，找不到會被誤當已處理）。
    lists＝[(檔名, 全文)]；回傳 [(等級, 訊息)]。"""
    out = []
    for name, text in lists:
        if "@搬檔清單" not in text:
            continue
        for ln in text.splitlines():
            if not ln.lstrip().startswith("- ["):
                continue
            for path in re.findall(r"`([^`\s]+\.md)`", ln):
                if not os.path.exists(os.path.join(DOC, path)):
                    out.append(("WARN", "%s 搬檔清單指到不存在的 %s（改名或刪了？更新清單）" % (name, path)))
    return out


def check_migration_lists():
    lists = []
    for path in sorted(glob.glob(os.path.join(DOC, "_discuss", "*.md"))):
        with open(path, encoding="utf-8") as f:
            lists.append(("_discuss/" + os.path.basename(path), f.read()))
    for lvl, msg in migration_list_issues(lists):
        (warn if lvl == "WARN" else err)(msg)


def shelter_diff_issues(shelters, added):
    """L1225：本次 git diff 新增的行（added＝[(檔, 行)]）裡，收容處的年份與關鍵字在 100 字內共現＝WARN（寫在收容處以外）。
    排除：收容處本身、log／總結、1998–99 設計檔、02_registry、_pending、帳本。無狀態，不存基準。"""
    out, seen = [], set()
    skip = re.compile(r"^(05_log|06_archive|08_recap|09_ledger|_pending/|_ids|cold/03_y6_postwar|cold/00_rules_v1|cold/style_v1|02_registry|cold/09_ledger_done|cold/calendar_done)")
    for sh in shelters:
        if not sh["keys"] or not sh["y0"]:
            continue
        yr = re.compile(r"(?<!\d)(%s)(?!\d)" % "|".join(str(y) for y in range(sh["y0"], sh["y1"] + 1)))
        kw = re.compile("|".join(re.escape(k) for k in sh["keys"]))
        listed = set(sh.get("listed", []))  # 已登記在搬檔清單的檔＝開談那天逐行掃，不再提醒
        for name, line in added:
            if name == sh["file"] or name in listed or skip.match(name) or (name, sh["name"]) in seen:
                continue
            hit = False
            for m in kw.finditer(line):
                if yr.search(line[max(0, m.start() - 100):m.end() + 100]):
                    hit = True
                    break
            if hit:
                seen.add((name, sh["name"]))
                out.append(("WARN", "%s 新增了「%s」範圍的內容（年份＋關鍵字）→ 搬進 %s，或在它的搬檔清單加一行" % (name, sh["name"], sh["file"])))
    return out


def check_shelter_diff():
    import subprocess
    shel = gm.shelters()
    if not shel:
        return
    for sh in shel:
        try:
            with open(os.path.join(DOC, sh["file"]), encoding="utf-8") as f:
                sh["listed"] = [p for ln in f if ln.lstrip().startswith("- [") for p in re.findall(r"`([^`\s]+\.md)`", ln)]
        except OSError:
            sh["listed"] = []
    try:
        diff = subprocess.run(["git", "-c", "core.quotepath=off", "-C", DOC, "diff", "HEAD", "--unified=0", "--", "."],
                              capture_output=True, text=True, encoding="utf-8", timeout=30).stdout
    except Exception:
        return
    added, cur = [], None
    for ln in diff.splitlines():
        if ln.startswith("+++ "):
            p = ln[4:]
            cur = p.split("/doc/", 1)[1] if "/doc/" in "/" + p else None
        elif ln.startswith("+") and not ln.startswith("+++") and cur:
            added.append((cur, ln[1:]))
    # 新檔（未追蹤）整檔當新增＝新開的檔也躲不掉
    try:
        new = subprocess.run(["git", "-c", "core.quotepath=off", "-C", DOC, "ls-files", "--others", "--exclude-standard", "--", "."],
                             capture_output=True, text=True, encoding="utf-8", timeout=30).stdout.split()
    except Exception:
        new = []
    for rel in new:
        if rel.endswith(".md"):
            try:
                with open(os.path.join(DOC, rel), encoding="utf-8") as f:
                    added += [(rel, ln) for ln in f.read().splitlines()]
            except OSError:
                pass
    for lvl, msg in shelter_diff_issues(shel, added):
        (warn if lvl == "WARN" else err)(msg)

def main():
    files = sorted(glob.glob(os.path.join(DOC, "*.md")))
    skip = gm.FROZEN  # ★L877：以前年級的 log／總結（從檔名推，不再寫死 y1、y2）不檢查日期
    for path in files:
        name = os.path.basename(path)
        if name in skip or name.startswith("06_archive"):
            continue
        lines = read(name)
        if name != "09_ledger.md":  # 帳本的星期由 check_ledger 逐列比對
            check_weekdays(name, lines)
        if name not in ("09_ledger.md", gm.CUR_LOG):  # 帳本與 log 會引用舊寫法來說明作廢
            check_banned(name, lines)
    # 非頂層熱檔（如 cold/postwar_agenda.md）也做禁用舊寫法檢查
    for name in gm.HOT:
        if "/" in name and os.path.exists(os.path.join(DOC, name)):
            check_banned(name, read(name))
    valid = check_ledger()
    seeds = check_seeds()
    check_ledger_refs(valid)
    check_lines()
    check_card_rows()
    check_calendar(valid, seeds)
    check_saved_turn()
    check_pending()
    check_turn_refs()
    check_log_structure()
    check_deadlines()
    check_birthdays()
    check_psych_axis()
    check_facets_file()
    check_tools_sync()
    check_recall()
    check_reserved_ids()
    check_plot_links()
    check_migration_lists()
    check_shelter_diff()
    for w in WARN:
        print("WARN ", w)
    for e in ERR:
        print("ERROR", e)
    print(f"\n最大回合 #{LAST_TURN}｜最後已演日期 {LAST_PLAYED}｜ERROR {len(ERR)}｜WARN {len(WARN)}")
    return 1 if ERR else 0


# ---------- ★2026/12/07（玩家「劇情資訊散成一片」；Claude×agy）低誤報的三條 ----------
def plot_link_issues(texts, cal_all, cal_done_only, ledger_lines):
    """①指到不存在的排程編號 ②14_threads「下一拍」指到已演完的 C ③L1196 起新帳本列：太長 WARN、沒有演前看得到的歸宿 ERROR。"""
    out = []
    for name, t in texts.items():
        bad = sorted({c for c in re.findall(r"(?<![\w])(C\d{3,4})(?!\d)", t) if c not in cal_all})
        if bad:
            out.append(("WARN", "%s 指到不存在的排程：%s（拆走了？改指新的編號）" % (name, "、".join(bad[:8]))))
    for i, line in enumerate(texts.get("14_threads.md", "").split("\n"), 1):
        m = re.search(r"下一拍[：:](.*)$", line)
        if m:
            gone = sorted({c for c in re.findall(r"C\d{3,4}", m.group(1)) if c in cal_done_only})
            if gone and not re.search(r"已演", m.group(1)):
                out.append(("WARN", "14_threads:%d 下一拍還寫著已演完的 %s → 更新下一拍" % (i, "、".join(gone))))
    for line in ledger_lines:
        m = re.match(r"^\| L(\d+) \|", line)
        if not m or int(m.group(1)) < gm.LEDGER_SLIM_FROM:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 7:
            if len(cells[1]) > 300:
                out.append(("WARN", "L%s 帳本列 %d 字（>300）：帳本只寫結論＋理由＋落在哪，細節回唯一的家（設計檔／排程）" % (m.group(1), len(cells[1]))))
            if not gm.LEDGER_HOME_RE.search(cells[6] + cells[1]):
                out.append(("ERROR", "L%s 沒有演前看得到的歸宿：落地欄要寫 C###／14_threads／far_agenda／種###，或「設定免排」" % m.group(1)))
    return out


def check_plot_links():
    cal_texts = {n: "\n".join(read(n)) for n in ("10_calendar.md", gm.CAL_FUTURE, gm.CAL_DONE) if os.path.exists(os.path.join(DOC, n))}
    cal_all = set(re.findall(r"\[(C\d+)[\].]", "\n".join(cal_texts.values())))
    live = set(re.findall(r"\[(C\d+)[\].]", cal_texts.get("10_calendar.md", "") + cal_texts.get(gm.CAL_FUTURE, "")))
    done_only = cal_all - live
    names = ["14_threads.md", "12_seeds.md", "11_now.md", "04_state.md", "03_design.md", "cold/03_y6_postwar.md", "cold/married_life.md", "cold/far_agenda.md",
             "10_calendar.md", gm.CAL_FUTURE, "13_facets.md"]
    texts = {n: "\n".join(read(n)) for n in names if os.path.exists(os.path.join(DOC, n))}
    for level, msg in plot_link_issues(texts, cal_all, done_only, read("09_ledger.md")):
        (err if level == "ERROR" else warn)(msg)


# ---------- ★2026/12/07（玩家：有可能會開多對話）newid.py 保留表 ----------
def reserved_issues(ids_text, used_text, now):
    """保留表撞號＝ERROR；保留超過兩天、號碼在檔裡找不到＝WARN（保留了沒用）。"""
    out, seen = [], {}
    for line in ids_text.split("\n"):
        m = re.match(r"^- ((?:L|C|種)\d+)｜(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}｜", line)
        if not m:
            continue
        nid, day = m.group(1), dt.date.fromisoformat(m.group(2))
        if nid in seen:
            out.append(("ERROR", "_ids.md 同一個號碼保留了兩次：%s（兩個對話撞號 → 後一個改號）" % nid))
        seen[nid] = day
        pat = r"\[%s\]" % nid if nid.startswith("C") else (r"^%s\. " % nid[1:] if nid.startswith("種") else r"\| %s \|" % nid)
        if (now - day).days > 2 and not re.search(pat, used_text, re.M):
            out.append(("WARN", "_ids.md 保留的 %s（%s）兩天了還沒用 → 用掉或刪那行" % (nid, day)))
    return out


def check_reserved_ids():
    if not os.path.exists(os.path.join(DOC, "_ids.md")):
        return
    used = "\n".join("\n".join(read(n)) for n in ("09_ledger.md", "cold/09_ledger_done.md", "10_calendar.md", gm.CAL_FUTURE,
                                                  gm.CAL_DONE, "12_seeds.md", "cold/seeds_done.md")
                     if os.path.exists(os.path.join(DOC, n)))
    for level, msg in reserved_issues("\n".join(read("_ids.md")), used, dt.date.today()):
        (err if level == "ERROR" else warn)(msg)


# ---------- ★2026/12/07（玩家：搬遠期檔案以後會記得搬回來）錨點到期＋整個 cold/ 零孤兒 ----------
def check_recall():
    state = "\n".join(read("04_state.md"))
    g = gm.game_date(state)
    today = max([d for d in (g, LAST_PLAYED) if d] or [None]) if (g or LAST_PLAYED) else None
    live = set(re.findall(r"^- \[(C\d+)\]", "\n".join(read("10_calendar.md")) + "\n" +
                          ("\n".join(read(gm.CAL_FUTURE)) if os.path.exists(os.path.join(DOC, gm.CAL_FUTURE)) else ""), re.M))
    gone = set(re.findall(r"^- \[(C\d+)\]", "\n".join(read(gm.CAL_DONE)), re.M)) if os.path.exists(os.path.join(DOC, gm.CAL_DONE)) else set()
    for level, msg in gm.recall_issues(state, today, live, gone):
        (err if level == "ERROR" else warn)(msg)
    for d, why in gm.stops(state):  # agy：@停 只看回合標題會被「標題前一天、結尾跨過去」繞過 → 已演日期到了也算
        if LAST_PLAYED and LAST_PLAYED >= d:
            err("已演到 %s，可是 04 的 `@停 %s` 還在（%s）→ 先跟玩家討論，討論完刪那行" % (gm.fmt(LAST_PLAYED), gm.fmt(d), gm.clip(why, 50)))
    names = [os.path.basename(x) for x in glob.glob(os.path.join(DOC, "cold", "*.md"))]
    for level, msg in gm.cold_governance_issues(state, names, gm.HOT):
        (err if level == "ERROR" else warn)(msg)


# ---------- ★2026/12/07（Claude×agy 機制審查）規則提到的工具／delta 鍵都要真的存在（零人工清冊）----------
def tools_sync_issues(rules_text, style_text, save_text, pys, imported):
    """回 [(level, msg)]。pys＝doc/*.py 檔名；imported＝被別支 import 的內部模組名。"""
    out = []
    m = re.search(r"^KNOWN = \{(.*?)\}", save_text, re.S | re.M)
    known = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    for key in sorted(set(re.findall(r"`([a-z_]+[+-]?):", rules_text + "\n" + style_text))):
        if known and key not in known:
            out.append(("ERROR", "00_rules／style 提到 delta 鍵「%s:」，save.py 不認得（打錯或已改名）" % key))
    for py in sorted(set(re.findall(r"\b([a-z_]+\.py)\b", rules_text))):
        if py not in pys:
            out.append(("ERROR", "00_rules 提到 %s，doc/ 裡沒有這支" % py))
    for py in sorted(pys):
        if py not in rules_text and py[:-3] not in imported and not py.startswith("test_"):
            out.append(("WARN", "doc/%s 沒寫進 00_rules 工具那一行（給人用的工具要登記；被別支 import 的內部模組不用）" % py))
    return out


def check_tools_sync():
    pys = {os.path.basename(x) for x in glob.glob(os.path.join(DOC, "*.py"))}
    imported = set()
    for py in pys:
        src = "\n".join(read(py))
        imported |= set(re.findall(r"^\s*import (\w+)", src, re.M)) | set(re.findall(r"^\s*from (\w+) import", src, re.M))
        imported |= {x[:-3] for x in pys if x != py and x in src}  # 用子程序跑的（run('tic_scan.py')）也算內部
    for level, msg in tools_sync_issues("\n".join(read("00_rules.md")), "\n".join(read("style.md")),
                                        "\n".join(read("save.py")), pys, imported):
        (err if level == "ERROR" else warn)(msg)


# ---------- ★2026/12/07 13_facets 結構健檢（agy 審出 facets.py 寫回錯位、靜默寫壞 6 行）----------
def check_facets_file():
    import facets
    for name in (facets.FILE, facets.COLD):
        if os.path.exists(os.path.join(DOC, name)):
            for msg in facets.lint_text("\n".join(read(name))):
                err(msg.replace("13_facets:", name + ":", 1))
    if os.path.exists(os.path.join(DOC, facets.FILE)):
        pool = facets.Pool("\n".join(read(facets.FILE)))
        for who in facets.GROWTH_REQUIRED:
            p = pool.get(who)
            if p and not any(f.cls == "變" for f in p.facets):
                err("13_facets：%s 沒有任何 [變]（這學年怎麼變；L1194）→ 補一格「- [變] 階段｜已算／還不算／煞車點｜至 C…」" % who)
            elif p and not any(f.cls == "變" and not f.retired for f in p.facets):
                warn("13_facets：%s 的 [變] 全退休了 → 下次存檔要寫下一格（facet+: %s=變｜…｜至 C…）" % (who, who))


# ---------- ★L1163：Ida 五年級心理軸要在演到時掛上 ----------
def check_psych_axis():
    state = "\n".join(read("04_state.md"))
    exists = os.path.exists(os.path.join(DOC, gm.PSYCH_FILE))
    for level, msg in gm.psych_axis_issues(LAST_PLAYED, state, exists):
        (err if level == "ERROR" else warn)(msg)


if __name__ == "__main__":
    sys.exit(main())
