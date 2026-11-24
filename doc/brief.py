# 回合簡報：把「這一回合要看的東西」一次印出來，取代整檔讀 04／03／09。
#
#   python -X utf8 -I doc/brief.py                      現在＋接下來十天的排程＋節奏提醒＋抽意外
#   python -X utf8 -I doc/brief.py --cast Idalie,Daphne,Pansy [--pov Idalie]  再加：在場人近況、POV 盲區護欄、人物卡（自動算年級）、回饋
#   python -X utf8 -I doc/brief.py --last               再加：最後一回合全文（重開時用）
#   選項：--days N（排程往後看幾天，預設 10）  --date M/D（從哪天看起，預設＝04 的遊戲時間）
#         --pov Ellery|Idalie（本場主視角，預設 Ellery）  --ida（抽一招 Ida 暗中出手）  --no-roll（不抽）  --refs（印出處原文）
import argparse
import datetime as dt
import os
import random
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

ALIAS = {
    "Ida": "Idalie", "她": "Idalie", "Fred": "Fred、George", "George": "Fred、George", "雙胞胎": "Fred、George",
    "Hilliard": "Robert Hilliard", "Eddie": "Eddie Carmichael", "Greengrass": "Daphne", "Davis": "Tracey",
    "媽": "爸／媽", "爸": "爸／媽", "Cordelia": "爸／媽", "Julian": "爸／媽",
    "Malfoy": "Draco", "Parkinson": "Pansy", "Bulstrode": "Millicent", "Farley": "Gemma",
    "Clearwater": "Penelope", "東雲夫人": "真澄", "東雲真澄": "真澄", "媽（Ida）": "真澄",
    "Graham": "Graham／Linda", "Linda": "Graham／Linda",
}
# 節奏門檻：隔幾回合算到期（00_rules｜依 @模式 切換）
DUE_TERM = {"時事": 4, "同時別處": 2, "配角整場": 3, "Idalie段": 3}
DUE_SUMMER = {"時事": 3, "同時別處": 3, "配角整場": 3, "Idalie段": 2}
WATCH_TERM = ["Lisa", "Roz", "Fred", "Anthony", "Michael", "Terry", "Ernie", "Harry", "Ron", "Hermione", "Luna",
              "Padma", "Penelope", "Hilliard", "Pansy", "Millicent", "Astoria", "Warrington", "Draco", "Neville",
              "Hagrid|海格", "Flitwick", "麥教授", "Snape", "Lupin", "Sprout", "Brioche", "Justin", "Cedric", "Ginny",
              "Agnes", "Cho", "Gemma|Farley", "Wood"]
WATCH_SUMMER = ["Roz", "Julian|爸", "Cordelia|媽", "Ernie", "Harry", "Ron", "Hermione", "Daphne", "Tracey",
                "Astoria", "真澄", "Aurélien", "Solène", "Hélène", "Edmund", "Graham", "Linda", "Sam",
                "Pipeau", "Odile", "Wood", "Brioche"]


def sec(title):
    print("\n" + "=" * 8 + " " + title + " " + "=" * 8)


def section_of(text, head):
    """取 '## head' 到下一個 '## ' 之間。"""
    m = re.search(r"^## %s.*?$" % re.escape(head), text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    n = re.search(r"^## ", rest, re.M)
    return rest[:n.start()] if n else rest


def _parse_topic_leaves(block_text, ptopics):
    """從話題庫區塊（A 或 B）取出所有可抽的葉節點條目：(is_summer, is_done, text)。"""
    lines = block_text.split("\n")
    leaves, in_summer = [], False
    for idx, line in enumerate(lines):
        if re.match(r"^- ", line):
            in_summer = ("暑假專用" in line)
            nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
            if not re.match(r"^  - ", nxt):
                done = ("☑" in line) or any(k in line for k in ptopics)
                leaves.append((in_summer, done, line[2:].strip()))
        elif re.match(r"^  - ", line):
            body = line[4:].strip()
            if body.startswith("（界線："):
                continue
            done = ("☑" in line) or any(k in line for k in ptopics)
            leaves.append((in_summer, done, body))
    return leaves


def suggest_topics(pools_text, pdelta, cur_mode, cast, pov_name):
    """依在場人與 @模式，從 07_pools〈二～七、日常素材庫〉抽未演話題（不硬塞，純參考）。"""
    GROUP_C = {"Roz", "爸／媽", "Ernie", "Michael", "Terry", "Anthony", "Stephen", "Padma",
               "Lisa", "Agnes", "Robert Hilliard", "Penelope", "Luna"}
    has_ida = "Idalie" in cast
    has_dorm = has_ida and any(c in cast for c in ("Daphne", "Tracey", "Millicent"))
    has_couple = has_ida and (pov_name == "Ellery" or "Ellery" in cast)
    has_c = any(c in GROUP_C for c in cast) or (not has_ida and pov_name == "Ellery" and bool(cast))
    if not (has_dorm or has_couple or has_c):
        return []
    sec_t = section_of(pools_text, "二～七、日常素材庫")
    if not sec_t:
        return []
    ptopics = []
    for n in sorted(pdelta):
        in_tp = False
        for line in pdelta[n].split("\n"):
            m = re.match(r"^([a-z_]+[+\-]?):\s*(.*)$", line)
            if m:
                in_tp = (m.group(1) == "topic")
                if in_tp and m.group(2).strip():
                    ptopics.append(m.group(2).strip())
            elif in_tp and line.strip():
                ptopics.append(re.sub(r"^\s*-\s+", "", line).strip())
    i_a = sec_t.find("**A. ")
    i_b = sec_t.find("**B. ")
    i_c = sec_t.find("**C. ")
    blocks = []
    if has_dorm and i_a >= 0:
        end_a = i_b if i_b > i_a else (i_c if i_c > i_a else len(sec_t))
        blocks.append(("A. Ida 寢室三人組", sec_t[i_a:end_a]))
    if has_couple and i_b >= 0:
        end_b = i_c if i_c > i_b else len(sec_t)
        blocks.append(("B. Ellery × Ida", sec_t[i_b:end_b]))
    if has_c and i_c >= 0:
        blocks.append(("C. 雷院室友＆Marlowe 家人", sec_t[i_c:]))
    out = []
    for label, blk in blocks:
        leaves = _parse_topic_leaves(blk, ptopics)
        if cur_mode == "暑假":
            pool = [x for x in leaves if x[0]]
            undone = [x[2] for x in pool if not x[1]]
            if len(undone) < 2:
                extra = [x[2] for x in leaves if not x[0] and not x[1]]
                picks = undone + random.sample(extra, min(2 - len(undone), len(extra)))
            else:
                picks = random.sample(undone, 2)
            done_cnt, tot_cnt = sum(1 for x in pool if x[1]), len(pool)
            mode_tag = "暑假池"
        else:
            pool = [x for x in leaves if not x[0]]
            undone = [x[2] for x in pool if not x[1]]
            picks = random.sample(undone, min(2, len(undone)))
            done_cnt, tot_cnt = sum(1 for x in pool if x[1]), len(pool)
            mode_tag = "學期池"
        out.append((label, mode_tag, done_cnt, tot_cnt, picks))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cast", default="")
    ap.add_argument("--pov", default="Ellery", help="本場主視角（預設 Ellery；Idalie 側可傳 --pov Idalie）")
    ap.add_argument("--days", type=int, default=10)
    ap.add_argument("--date", default="")
    ap.add_argument("--last", action="store_true")
    ap.add_argument("--ida", action="store_true")
    ap.add_argument("--no-roll", action="store_true")
    ap.add_argument("--no-rules", action="store_true", help="略過尾端規則摘錄")
    ap.add_argument("--refs", action="store_true")
    ap.add_argument("--sample", default="auto", choices=["auto", "letter", "family", "greengrass", "london_home", "school", "none"],
                    help="印一段舊 log 原文對齊語感（預設 auto 依在場人選，none 關閉）")
    a = ap.parse_args()

    state = gm.read("04_state.md")
    cur_mode = gm.mode(state)
    DUE = DUE_SUMMER if cur_mode == "暑假" else DUE_TERM
    WATCH = WATCH_SUMMER if cur_mode == "暑假" else WATCH_TERM
    today = gm.game_date(state)
    if a.date:
        mo, da = a.date.split("/")
        today = gm.mkdate(int(mo), int(da))
    last = gm.last_saved(state)
    # 2026/11/20 玩家定：未存回合放 doc/_pending/，回合間不改遊戲檔 → brief 要自己把未存的補進來
    pend = [(n, f, dl) for n, f, dl in gm.pending_rounds() if n > last]
    pdelta = {n: (gm.read(dl) if dl else "") for n, f, dl in pend}

    sec("現在（04_state）")
    body = state.split("## 存檔點", 1)[1] if "## 存檔點" in state else state
    if pend:
        # L614：有未存回合時，04_state 的舊〈現在〉與〈待選〉已被 _pending 取代，隱藏免干擾
        body = re.sub(r"\n## 現在\n.*?(?=\n## )", "\n（舊〈現在〉已由下方未存回合取代）\n", body, flags=re.S)
        body = re.sub(r"\n## 待選[^\n]*\n.*?(?=\n## )", "\n", body, flags=re.S)
    print("## 存檔點" + body.rstrip())
    if pend:
        sec("★未存回合（doc/_pending｜04 還停在 #%d，下面以未存回合為準）" % last)
        for n, f, dl in pend:
            head = gm.read(f).split("\n", 1)[0]
            print("- %s%s" % (gm.clip(head, 200), "" if dl else "　★缺 delta"))
        if len(pend) >= 2:
            print("★已累積 %d 回合未存：玩家說「繼續」或選選項 → 先跑 save.py --pending 存檔，再寫下一回合（00_rules〈自動存檔〉）" % len(pend))
        lt = gm.read(pend[-1][1])
        k = lt.find("▶待選")
        if k >= 0:
            print("\n【最新待選（#%d 結尾，取代 04〈待選〉）】" % pend[-1][0])
            print(lt[k:].split("\n\n**已查**")[0].split("\n**已查**")[0].rstrip())
        today_p = None
        for n in sorted(pdelta):
            st = [l for l in pdelta[n].split("\n") if re.match(r"^(state:\s*|-\s*)?遊戲時間：", l.strip())]
            if st:
                today_p = gm.game_date("- 遊戲時間：" + st[-1].split("遊戲時間：", 1)[1])
        if today_p and not a.date:
            today = today_p
            print("（排程以未存回合的遊戲時間 %s 起算）" % gm.fmt(today))
        last = pend[-1][0]

    # ---------- 強制中斷點（L583）＋滿月＋在途信 ----------
    for d, why in gm.stops(state):
        if today >= d:
            print("\n" + "★" * 30 + "\n★★★ 停！遊戲時間 %s 已經到中斷點 %s：%s\n★★★ 不准寫下一回合。先停下來跟玩家討論，討論完把 04〈等玩家決定〉那行 @停 刪掉。\n" % (gm.fmt(today), gm.fmt(d), why) + "★" * 30 + "\n")
        elif (d - today).days <= 10:
            print("\n★ 中斷點快到了：%s（還有 %d 天）：%s → 下一兩回合不要跳過這天，停在它前面\n" % (gm.fmt(d), (d - today).days, why))
    fm = gm.full_moon_near(today)
    if fm:
        fmd, diff = fm
        rel = "今天" if diff == 0 else ("還有 %d 天" % diff if diff > 0 else "剛過 %d 天" % (-diff))
        print("\n★ 滿月提醒（Lupin）：%s 滿月（%s）→ 氣色差／疲憊，當晚或隔天可能請假由 Snape 代課\n" % (gm.fmt(fmd), rel))
    # 疊加未存回合的 mail+ / mail-
    mails = list(gm.in_transit_mail(state))
    for n in sorted(pdelta):
        for line in pdelta[n].split("\n"):
            m_add = re.match(r"^mail\+:\s*(.+)$", line)
            m_del = re.match(r"^mail-:\s*(.+)$", line)
            if m_add:
                txt = m_add.group(1).strip()
                mm = re.search(r"預計\s*(\d{4}/\d{1,2}/\d{1,2}|\d{1,2}/\d{1,2})", txt)
                sp = gm.parse_when(mm.group(1)) if mm else None
                mails.append((txt + "（#%d 未存）" % n, sp[0] if sp else None))
            elif m_del:
                key = m_del.group(1).strip()
                mails = [(t, arr) for t, arr in mails if key not in t]
    if mails:
        due_mails = [(t, arr) for t, arr in mails if arr is None or arr <= today + dt.timedelta(days=2)]
        if due_mails:
            sec("★在途信提醒（已到或兩天內會到；收到後在 delta 寫 mail-: 關鍵字）")
            for t, arr in due_mails:
                tag = "【已到達】" if (arr and arr <= today) else ("【快到】" if arr else "")
                print("- %s%s" % (tag, t))
    # ---------- 時事池補貨與過期提醒（07_pools 十之二）----------
    pools_t = gm.read("07_pools.md")
    sec10 = section_of(pools_t, "十之二、時事池")
    max_stock, exp_news = None, []
    for m_hd in re.finditer(r"^### (\d{4})\s*年\s*(\d{1,2})(?:[–\-](\d{1,2}))?\s*月", sec10, re.M):
        yy, m2 = int(m_hd.group(1)), int(m_hd.group(3) or m_hd.group(2))
        ld = 31 if m2 in (1, 3, 5, 7, 8, 10, 12) else (28 if m2 == 2 else 30)
        end_d = dt.date(yy, m2, ld)
        if max_stock is None or end_d > max_stock:
            max_stock = end_d
    for line in sec10.split("\n"):
        mm = re.match(r"^(\d+)\.\s*〔時效｜(?:★)?(\d{1,2}/\d{1,2})", line)
        if mm and "☑" not in line:
            sp = gm.parse_when(mm.group(2))
            if sp and sp[1] + dt.timedelta(days=14) < today:
                exp_news.append("%s（%s）" % (mm.group(1), mm.group(2)))
    if max_stock and (max_stock - today).days <= 25:
        print("\n★ 時事池補貨提醒：07_pools 時事只備到 %s（距今 %d 天）→ 請列下兩個月時事給玩家討論補貨\n" % (max_stock.strftime("%Y/%m/%d"), (max_stock - today).days))
    if exp_news:
        print("★ 時事池過期（〔時效〕過後逾兩週未用，存檔時可下架搬冷檔）：%s" % "、".join(exp_news[:8]))

    # ---------- 接下來幾天 ----------
    cal_text = gm.read("10_calendar.md")
    tt = dict(re.findall(r"^@課表 (.): (.*)$", cal_text, re.M))
    prog = dict(re.findall(r"^@進度 (\d+): (.*)$", cal_text, re.M))
    sec("接下來幾天（模式：%s｜下一回合從 %s 之後接）" % (cur_mode, gm.fmt(today)))
    for k in range(0, 5):
        d = today + dt.timedelta(days=k)
        print("%s  %s" % (gm.fmt(d), tt.get(gm.wd(d), "")))
    for mo in sorted({today.month, (today + dt.timedelta(days=a.days)).month}):
        if str(mo) in prog:
            print("【%d 月進度】%s" % (mo, prog[str(mo)]))
    lessons = re.findall(r"^@上課 (\S+): (.*)$", cal_text, re.M)
    if lessons and cur_mode != "暑假":
        print("【各科上次上到哪】（上課從這裡接、不要退回舊進度；演完在 delta 寫 lesson: 科目=這堂講到哪）")
        for subj, what in lessons:
            print("  %s：%s" % (subj, what))

    # ---------- 排程 ----------
    end = today + dt.timedelta(days=a.days)
    cal = gm.calendar()
    # 未存回合已經演掉／決定不演的排程：不再列成待演（存檔時才搬冷檔）
    pdone = {}
    for n in sorted(pdelta):
        for line in pdelta[n].split("\n"):
            m = re.match(r"^(done|drop):\s*(.*)$", line)
            if m:
                for cid in re.findall(r"C\d+", m.group(2)):
                    pdone[cid] = "#%d %s" % (n, "已演" if m.group(1) == "done" else "不演")
    cal = [c for c in cal if c["id"] not in pdone]
    near, month_wide, hard, overdue = [], [], [], []
    for c in cal:
        if not c["span"]:
            continue
        s, e, whole = c["span"]
        if e < today:
            overdue.append(c)
        elif whole and s.month in {today.month, end.month} and s.year == today.year:
            month_wide.append(c)
        elif s <= end:
            near.append(c)
        elif c["kind"] == "硬" and s <= today + dt.timedelta(days=45):
            hard.append(c)
    sec("排程：%s～%s（10_calendar｜硬＝日期不動，軟＝方向）" % (gm.fmt(today), gm.fmt(end)))
    if pdone:
        print("（未存回合已處理、不列：%s）" % "、".join("%s %s" % (k, v) for k, v in pdone.items()))
    for c in sorted(near, key=lambda c: c["span"][0]):
        s = c["span"][0]
        w = "（%s）" % gm.wd(s) if re.match(r"^\d+/\d+", c["when"]) else ""
        print("- [%s] %s%s | %s | %s | %s" % (c["id"], c["when"], w, c["kind"], c["text"], c["refs"]))
    if month_wide:
        print("— 這個月哪天都可以 —")
        for c in month_wide:
            print("- [%s] %s | %s | %s | %s" % (c["id"], c["when"], c["kind"], c["text"], c["refs"]))
    if overdue:
        print("— ★過了日期還沒演（軟的可以漂，★不能輕易不演、過期要補，drop 先問玩家；存檔時處理：done／move／drop）—")
        for c in overdue:
            print("- [%s] %s | %s | %s" % (c["id"], c["when"], c["kind"], gm.clip(c["text"], 90)))
    if hard:
        print("— 之後 45 天內的硬節點 —")
        for c in sorted(hard, key=lambda c: c["span"][0]):
            print("- [%s] %s（%s）%s" % (c["id"], c["when"], gm.wd(c["span"][0]), gm.clip(c["text"], 70)))
    # 近三回合都在消排程 → 提醒留一點呼吸空間給排程外小插曲（L601）
    cdone_t = gm.read("cold/calendar_done.md") if gm.exists("cold/calendar_done.md") else ""
    recent_cal_rounds = set()
    for rnum in range(max(1, last - 2), last + 1):
        if re.search(r"☑[^\n]*#%d\b" % rnum, cdone_t) or any(v.startswith("#%d 已演" % rnum) for v in pdone.values()):
            recent_cal_rounds.add(rnum)
    if len(recent_cal_rounds) >= 2:
        print("★節奏留白提醒：最近三回合有 %d 回都在消必演排程 → 這回合可放心留半場給排程外的小插曲／即興日常（別讓硬節點過期即可）。" % len(recent_cal_rounds))

    if a.refs:
        rows, sd = gm.ledger_rows(), gm.seeds()
        seen = set()
        sec("三天內條目的出處原文")
        for c in near:
            if c["span"][0] > today + dt.timedelta(days=3):
                continue
            for r in re.findall(r"L\d{3,}", c["refs"]):
                if r in rows and r not in seen:
                    seen.add(r)
                    print(gm.clip(rows[r][1], 900))
            for r in re.findall(r"種(\d+)", c["refs"]):
                if r in sd and "s" + r not in seen:
                    seen.add("s" + r)
                    print("種" + gm.clip(sd[r][1], 600))

    # ---------- 節奏 ----------
    lines, rs = gm.rounds(pending=True)
    sec("節奏提醒（最後回合 #%d）" % last)
    lastval = dict(re.findall(r"^@上次 (.+?): (.*)$", state, re.M))
    # 未存回合的 count／accident／ida 蓋上去（存檔時 save.py 會寫進 04）
    for n in sorted(pdelta):
        for line in pdelta[n].split("\n"):
            m = re.match(r"^(count|accident|ida):\s*(.*)$", line)
            if not m or not m.group(2).strip():
                continue
            if m.group(1) == "count":
                for c in gm.split_top(m.group(2)):
                    if c.strip():
                        k2, _, note = c.strip().partition("=")
                        lastval[k2.strip()] = ("#%d %s（未存）" % (n, note.strip())).strip()
            else:
                lastval["意外" if m.group(1) == "accident" else "Ida出手"] = "#%d %s（未存）" % (n, gm.clip(m.group(2), 40))
    for key, val in lastval.items():
        m = re.search(r"#(\d+)", val)
        gap = last - int(m.group(1)) if m else None
        flag = ""
        if key in DUE and gap is not None and gap + 1 >= DUE[key]:
            flag = "  ← ★這回合該有了（門檻 %d 回合）" % DUE[key]
        print("%s：%s（隔 %s 回合）%s" % (key, val, gap, flag))
    recent = rs[-25:]
    seen = {}
    for n, head, i, j in recent:
        text = "\n".join(lines[i + 1:j])
        cut = text.find("▶待選")
        prose = text[:cut] if cut > 0 else text
        for w in WATCH:
            if re.search(w, prose):
                seen[w] = n
    gone = sorted(((last - seen.get(w, last - 25), w) for w in WATCH), reverse=True)
    print("最久沒出場（最近 25 回合正文）：" + "、".join("%s %s" % (w.split("|")[0], ("#%d" % seen[w]) if w in seen else "25+ 回合沒有") for g, w in gone[:12]))
    for k, v in re.findall(r"^@暫停 (.+?): (.*)$", state, re.M):
        print("暫停的梗：%s → %s" % (k, v))

    sec("前三回合的骨架（開場、視角、收尾、地點至少兩項不同）")
    for n, head, i, j in rs[-3:]:
        print(gm.clip(head, 260))

    if not a.no_roll:
        sec("抽（roll_round.py）")
        cmd = [sys.executable, "-X", "utf8", "-I", gm.path("roll_round.py")] + (["--ida"] if a.ida else [])
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").stdout
        k = out.find("== 意外")
        print(out[k:].rstrip() if k >= 0 else out.rstrip())

    # ---------- 在場的人 ----------
    cast = [ALIAS.get(x.strip(), x.strip()) for x in a.cast.split(",") if x.strip()]
    if cast:
        now = gm.read("11_now.md")
        reg = gm.read("02_registry.md")
        sec("在場的人：近況（11_now）")
        m = re.search(r"^## 一、.*?\n(.*?)^## 二", now, re.M | re.S)
        if m and ("Idalie" in cast):
            print(m.group(1).strip())
        for line in section_of(now, "二、這陣子").split("\n"):
            hm = re.match(r"^- \*\*(.+?)\*\*", line)
            if hm and (any(c in hm.group(1) for c in cast) or "想做的" in hm.group(1)):
                print(line)
        sec("在場的人：最近知情（提到他們的片段）")
        for line in section_of(now, "三、最近知情").split("\n"):
            if not line.startswith("- **#"):
                continue
            tag = line.split("：", 1)[0]
            frs = [f for f in line.split("｜") if any(c in f or (c == "Idalie" and "Ida" in f) for c in cast) or "Ellery" in f]
            if frs:
                print(tag + "：" + "｜".join(f.split("：", 1)[-1] if f.startswith("- **#") else f for f in frs))
        sec("在場的人：長期知情表（主視角：%s｜有在場人或 POV 盲區的列）" % a.pov)
        pov_name = ALIAS.get(a.pov, a.pov)
        pov_blind, cast_rows = [], []
        for line in section_of(now, "四、長期知情表").split("\n"):
            if not line.startswith("|") or line.startswith("|---") or line.startswith("| 事實"):
                continue
            cells = line.split("|")
            others = [c for c in cast if c not in ("Ellery", "Idalie")]
            is_blind = len(cells) > 3 and (pov_name in cells[3] or (pov_name == "Idalie" and "Ida" in cells[3]))
            touches_cast = any(c in line or (c == "Idalie" and "Ida" in line) for c in cast)
            is_public_done = len(cells) > 2 and "全校" in cells[2] and not is_blind
            if is_blind and touches_cast:
                pov_blind.append(gm.clip(line, 300))
            elif not is_public_done and any(c in line for c in others):
                cast_rows.append(gm.clip(line, 300))
        if pov_blind:
            print("【POV 護欄｜%s 不知道（玩家看過也不能露口風）】" % pov_name)
            for row in pov_blind:
                print(row)
        for row in cast_rows:
            print(row)
        sec("在場的人：人物卡與稱呼（02_registry｜自動換算 %d–%d 學年年級）" % (gm.YEAR_START, gm.YEAR_START + 1))
        def _grade_hint(line):
            m_en = re.search(r"(19[89]\d)\s*入學", line)
            return (" 〔今年：%s〕" % gm.cohort_grade(int(m_en.group(1)))) if m_en else ""
        # L614：展開複合稱呼，並相容 | ★**名字** 表格列（原正規式漏掉所有家族與配角卡）
        EXP = {"爸／媽": ["Julian", "Cordelia"], "Graham／Linda": ["Graham", "Linda"],
               "Roz": ["Roz", "Rosalind"], "Fred、George": ["Fred", "George"],
               "真澄": ["真澄", "東雲真澄"], "麥教授": ["麥教授", "McGonagall"]}
        card_keys = []
        for c in cast + ["Ellery"]:
            card_keys.extend(EXP.get(c, [c]))
        NON_PERSON = {"外型", "杖", "頭髮", "香味", "經痛", "隨身", "身高", "房子", "人情", "立場",
                      "家裡", "鉤子", "寒假", "睡覺會打呼", "喃喃自語＝法文", "代理行的人（用法）", "大人", "群眾", "其他"}
        voice_sec = section_of(reg, "〇之四、人設語氣與對象切換表")
        reg_cards = reg.replace(voice_sec, "") if voice_sec else reg
        for line in reg_cards.split("\n"):
            hm = re.match(r"^\| ★*\*\*(.+?)\*\*", line)
            if not hm:
                continue
            label = hm.group(1).strip()
            if label in NON_PERSON:
                continue
            if any((len(k) >= 2 and (k == label or k in label or label in k)) for k in card_keys):
                print(gm.clip(line, 900) + _grade_hint(line))
        # 2026/11/16：配角的卡在 02 是條列格式（- ★**Lisa Turpin**：…），以前漏印 → Lisa 只會畫畫
        minor = [c for c in cast if c not in ("Ellery", "Idalie")]
        got = {}
        for line in reg_cards.split("\n"):
            hm = re.match(r"^- ★*\*\*(.+?)\*\*", line)
            if not hm:
                continue
            for c in minor:
                key = c.split("、")[0].split(" ")[-1] if c.startswith("Robert") else c.split("、")[0]
                if key in hm.group(1) and got.get(c, 0) < 3:
                    got[c] = got.get(c, 0) + 1
                    print(gm.clip(line, 700) + _grade_hint(line))
                    break
        # L617：依在場人自動載入〈〇之四、人設語氣與對象切換表〉，寫前直接對照身分×年紀×說話對象
        if voice_sec:
            staff_keys = {"麥教授", "McGonagall", "Snape", "Flitwick", "Lupin",
                          "Hilliard", "Robert Hilliard", "Percy", "Penelope"}
            v_rows = []
            for line in voice_sec.split("\n"):
                hm = re.match(r"^\| \*\*(.+?)\*\*", line)
                if not hm:
                    continue
                label = hm.group(1).strip()
                hit = any((len(k) >= 2 and (k == label or k in label or label in k)) for k in card_keys)
                if not hit and label == "師長與級長" and (set(card_keys) & staff_keys):
                    hit = True
                if hit:
                    v_rows.append(line)
            if v_rows:
                sec("在場的人：語氣與對象切換（02_registry 〇之四｜按人設×年紀×對象切，不混為一談）")
                for r in v_rows:
                    print(r)
        # L619：依在場人自動附帶 1–3 行「出身與場域常識提醒」（單一來源見 01_world 七之二），不膨脹規則、不排擠他項
        c_all = set(card_keys)
        bg_hints = []
        if c_all & {"Idalie", "Daphne", "Astoria", "真澄", "東雲真澄", "Aurélien", "Hélène", "Edmund",
                    "Draco", "Pansy", "Lucius", "Narcissa", "Odile", "Hollis", "Garnier", "Solène", "Armand", "Ernie"}:
            bg_hints.append("- 【純血宅／純血巫師】小精靈與魔法家務、油燈蠟燭、貓頭鷹呼嚕網；無電器耗材／開關插頭／麻瓜郵局公車與名牌衣價直覺（Ida 僅知卡帶幾鎊）。")
        if c_all & {"Julian", "Cordelia", "Roz", "Rosalind", "Pemberton"}:
            bg_hints.append("- 【Marlowe 家（L605）】除呼嚕網與緊急防護外走麻瓜日常不用魔法；Julian 知情仍用麻瓜框架看世界，Pemberton 太太會腦補成劍橋實驗。")
        if c_all & {"Tracey", "Graham", "Linda", "Sam"}:
            bg_hints.append("- 【Davis 家／半血】店與家全麻瓜日常（收銀機、電視、黑膠）；Linda／Sam 用麻瓜框架看事；Tracey 11 歲才進魔法界，對純血禮數與家族史有盲區。")
        if c_all & {"Ron", "Ginny", "Fred", "George", "Percy", "Molly", "Arthur"}:
            bg_hints.append("- 【Weasley 家】全屋魔法主導；對麻瓜日常好奇但常搞錯細節（電話、郵票、英鎊面額）。")
        if c_all & {"Hermione", "Justin", "Colin", "Dean", "Lisa"}:
            bg_hints.append("- 【麻瓜出身】習慣麻瓜邏輯思考；對巫師老規矩、純血階級與不寫下來的忌諱常沒概念。")
        if bg_hints:
            print("\n【出身與場域常識提醒（01_world 七之二｜L619）】")
            for bh in bg_hints:
                print(bh)
        # 2026/11/16：最近三次出場做了什麼（避免同一個人每次都做同一件事）
        sec("在場的人：最近三次出場（同樣的動作／說法／互動類型別再用）")
        lines_l, rs_l = gm.rounds(pending=True)
        for c in minor:
            keys = [k for k in re.split(r"[、／]", c) if k] + [k for k, v in ALIAS.items() if v == c and re.match(r"[A-Za-z]", k)]
            keys = [k.split(" ")[-1] if k.startswith("Robert") else k for k in keys]
            hits = []
            for n, head, i, j in reversed(rs_l):
                body = lines_l[i + 1:j]
                cut = next((x for x, l in enumerate(body) if l.startswith("▶待選")), len(body))
                found = [l.strip() for l in body[:cut] if any(k in l for k in keys) and l.strip()]
                if found:
                    hits.append("#%d：%s" % (n, " ／ ".join(gm.clip(f, 70) for f in found[:2])))
                if len(hits) >= 3:
                    break
            print("- %s｜%s" % (c, "｜".join(hits) if hits else "（最近沒出場）"))
        sec("玩家回饋裡提到他們的話（cold/feedback_log，最新在前，最多 6 句）")
        fb = gm.read("cold/feedback_log.md").split("\n")
        hits = []
        for line in reversed(fb):
            if not line.startswith("- "):
                continue
            tag = line[2:].split("：", 1)[0]
            for f in line.split("｜"):
                if any(c in f or (c == "Idalie" and "Ida" in f) for c in cast if c != "Ellery"):
                    hits.append("%s｜%s" % (gm.clip(tag, 22), gm.clip(f.split("：", 1)[-1] if f.startswith("- ") else f, 200)))
        for h in hits[:6]:
            print("- " + h)
        topics = suggest_topics(pools_t, pdelta, cur_mode, cast, pov_name)
        if topics:
            sec("順手話題參考（07_pools 未演｜氣氛合就融進聊天，不合略過、絕不硬塞；演了在 delta 寫 topic: 唯一關鍵字）")
            for label, mode_tag, done_cnt, tot_cnt, picks in topics:
                print("【%s｜%s已演 %d/%d 條】" % (label, mode_tag, done_cnt, tot_cnt))
                if picks:
                    for p in picks:
                        print("  - " + gm.clip(p, 220))
                else:
                    print("  （本池未演條目已全部消化，可補新素材）")

    if a.last:
        n, head, i, j = rs[-1]
        sec("最後一回合全文 #%d" % n)
        print("\n".join(lines[i:j]).rstrip())
    if a.sample != "none" and (a.sample != "auto" or cast):
        print_voice_sample(a.sample, cast, a.pov, cur_mode, has_mail=bool(mails))
    print("\n（查證：python -X utf8 -I doc/q.py 關鍵字 ／ L428 ／ 種433 ／ C045 ／ #498｜Idalie 側簡報加 --pov Idalie）")
    if not a.no_rules:
        print_core_rules()


SAMPLES = {
    "letter": ("05_log_y2.md", 27138, 27160, "#404 Idalie 書信原聲範本"),
    "family": ("05_log_y2.md", 22830, 22890, "#395 劍橋家庭與鄰居白描"),
    "greengrass": ("05_log_y2.md", 1790, 1845, "#235 Greengrass 家與騎馬白描"),
    "london_home": ("05_log_y2.md", 28028, 28103, "#408 倫敦 de Valombre 家平實白描"),
    "school": ("05_log_y2.md", 118456, 118510, "#649 群戲短對白與平實口氣"),
}


def print_voice_sample(kind, cast, pov, cur_mode, has_mail=False):
    """L612/L621/L623：直接印一段同類型舊 log 原文對齊白描手感；有在途信或暑假 Idalie 回合同步附印 #404 書信原聲。"""
    explicit = kind != "auto"
    if kind == "auto":
        cset = set(cast)
        if cset & {"Aurélien", "真澄", "東雲真澄", "Pipeau", "Odile", "Hollis"}:
            kind = "london_home"
        elif pov == "Idalie" or cset & {"Daphne", "Astoria", "Hélène", "Edmund"}:
            kind = "greengrass" if cur_mode == "暑假" else "school"
        elif cset & {"爸／媽", "Roz"}:
            kind = "family"
        elif cur_mode == "暑假":
            kind = "letter"
        else:
            kind = "school"
    picks = [kind]
    if not explicit and kind != "letter" and (has_mail or (cur_mode == "暑假" and ("Idalie" in set(cast) or pov == "Idalie"))):
        picks.append("letter")
    for k in picks:
        fname, s_ln, e_ln, label = SAMPLES[k]
        if not gm.exists(fname):
            continue
        ls = gm.read(fname).split("\n")
        excerpt = "\n".join(ls[s_ln - 1:min(e_ln, len(ls))]).strip()
        if excerpt:
            sec("語感對照範本（%s｜動筆前掃一遍，抓平實白描、不抄句子）" % label)
            print(excerpt)


def core_rules_text():
    """2026/11/17 玩家：壓縮／換電腦後漏讀規則 → 每回合 brief 都把最常犯的判斷型規則印出來（不靠自己記得去讀）。
    來源是 style.md 原文，改規則只改 style.md。rules_inject.py（SessionStart hook）也用這個。"""
    st = gm.read("style.md")
    parts = []
    for head in ("一、最優先", "二、文風基準", "三、對白"):
        body = section_of(st, head).strip()
        if body:
            parts.append("## " + head + "\n" + body)
    # 2026/11/17 玩家：「劇情架構、人物不要死板」也要每次都在 → 加 00_rules〈最優先②〉＋style〈四〉立體、不當鸚鵡、兩人不制式
    rules = gm.read("00_rules.md")
    body = section_of(rules, "最優先②").strip()
    if body:
        parts.append("## 00_rules〈最優先②〉不死板、會有意外\n" + body)
    keep = []
    # 2026/11/17 玩家：「人物不能都一直願意或有時間服務我們」→ 加 場景要換／找人可能撲空、不要什麼都太順
    for pat in (r"立體", r"NPC 不是話題鸚鵡", r"場景要換、找人可能撲空", r"不要什麼都太順",
                r"\*\*Ellery × Idalie\*\*", r"記性強弱看四件事", r"動物偏好"):
        m = re.search(r"^- .*%s.*$" % pat, st, re.M)
        if m:
            keep.append(m.group(0))
    if keep:
        parts.append("## style〈四〉角色（立體、不當鸚鵡、會撲空、不太順、兩人不制式、記性 L444）\n" + "\n".join(keep))
    return "\n\n".join(parts)


def print_core_rules():
    sec("每回合必看：style.md 判斷型規則摘錄（全文仍要在重開時整檔讀 00_rules、style）")
    print(core_rules_text())


if __name__ == "__main__":
    main()
