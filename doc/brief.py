# 回合簡報：把「這一回合要看的東西」一次印出來，取代整檔讀 04／03／09。
#
#   python -X utf8 -I doc/brief.py                      現在＋接下來十天的排程＋節奏提醒＋抽意外
#   python -X utf8 -I doc/brief.py --cast Idalie,Daphne,Pansy [--pov Idalie]  再加：在場人近況、POV 盲區護欄、人物卡（自動算年級）、回饋
#   python -X utf8 -I doc/brief.py --last               再加：最後一回合全文（重開時用）
#   選項：--days N（排程往後看幾天，預設 10）  --date M/D（從哪天看起，預設＝04 的遊戲時間）
#         --pov Ellery|Idalie（本場主視角，預設 Ellery）  --ida（抽一招 Ida 暗中出手）  --no-roll（不抽）  --refs（印出處原文）
import argparse
import calendar as _calendar
import datetime as dt
import io
import os
import random
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

# 節奏門檻：隔幾回合算到期（00_rules｜依 @模式 切換）
# ★L1412：同時別處不計數（原作有日期才帶）、不談兩人併入配角整場；學期加「兩人單獨」（暑假多半分開，不催）
DUE_TERM = {"時事": 4, "配角整場": 3, "Idalie段": 3, "兩人單獨": 3}
DUE_SUMMER = {"時事": 3, "配角整場": 3, "Idalie段": 2}
WATCH_TERM = ["Lisa", "Roz", "Fred", "Anthony", "Michael", "Terry", "Ernie", "Harry", "Ron", "Hermione", "Luna",
              "Padma", "Penelope", "Hilliard", "Pansy", "Millicent", "Astoria", "Warrington", "Draco", "Neville",
              "Hagrid|海格", "Flitwick", "麥教授", "Snape", "Lupin", "Sprout", "Brioche", "Justin", "Cedric", "Ginny",
              "Agnes", "Cho", "Gemma|Farley", "Wood"]
WATCH_SUMMER = ["Roz", "Julian|爸", "Cordelia|媽", "Ernie", "Harry", "Ron", "Hermione", "Daphne", "Tracey",
                "Astoria", "真澄", "Aurélien", "Solène", "Hélène", "Edmund", "Graham", "Linda", "Sam",
                "Pipeau", "Odile", "Wood", "Brioche"]
READ_MAX_BYTES = 45 * 1024  # Read 單次讀得完的安全上限（超過就分段，見 read_parts）
AUTO_FILE_BYTES = 28000


def read_parts(text, cap=READ_MAX_BYTES):
    """把簡報切成每段 ≤ cap*0.9 bytes 的 (offset, limit)（Read 的行號從 1 起）；盡量切在「========」段落標題前。"""
    lines = text.split("\n")
    if len(text.encode("utf-8")) <= cap:  # 整份在上限內＝一次讀完（不因 90% 預算誤拆）
        return [(1, len(lines))]
    budget = int(cap * 0.9)
    parts, start = [], 0
    while start < len(lines):
        acc, end, last_head = 0, len(lines), None
        for i in range(start, len(lines)):
            acc += len(lines[i].encode("utf-8")) + 1
            if lines[i].startswith("========") and i > start:
                last_head = i
            if acc > budget:
                end = i
                break
        if end < len(lines) and last_head is not None and last_head - start > (end - start) // 2:
            end = last_head  # 切在段落標題前，不把一個段落拆兩半
        end = max(end, start + 1)
        parts.append((start + 1, end - start))
        start = end
    return parts  # 超過此大小自動寫入 doc/_pending/brief.md，防終端中間截斷（Read 單次上限 46KB）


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


# ---------- 時事池日期解析（2026/12/01 共用：補貨、過期、到期抽籤三處同一支；支援跨年小節與起迄日）----------
_NEWS_HD = re.compile(r"^### (\d{4})\s*年\s*(\d{1,2})\s*月?(?:\s*[–\-～]\s*(?:(\d{4})\s*年\s*)?(\d{1,2})\s*月)?")


def news_sec_range(line):
    """「### 1993 年 9 月–1994 年 5 月」→ (1993, 9, 1994, 5)；「### 1993 年 7–8 月」→ (1993, 7, 1993, 8)。
    常駐／音樂／從前留下來的小節不算有日期 → None。"""
    head = line.split("（", 1)[0]  # 只看括號前，備註裡的字不算
    m = _NEWS_HD.match(head)
    if not m or re.search(r"常駐|音樂|留下來|月起", head):
        return None
    sy, sm = int(m.group(1)), int(m.group(2))
    em = int(m.group(4) or sm)
    if not (1 <= sm <= 12 and 1 <= em <= 12):
        return None
    ey = int(m.group(3)) if m.group(3) else (sy if em >= sm else sy + 1)
    return sy, sm, ey, em


def news_item_window(kind, tag, sy, sm, ey=None):
    """條目可用期間 (起, 迄)：〔時效｜10/3–10/16〕取起迄、單日迄＝起；〔一季｜9–10 月〕〔一季｜1993/10–1994/4〕取整月。
    只有跨年小節（ey > sy）才把「比起始月小的月份」算成下一年；同年小節一律 sy。只讀第一欄（｜前）。解析不到回 None。"""
    ey = sy if ey is None else ey
    tag = tag.split("｜", 1)[0]

    def yr(mo, explicit):
        return int(explicit) if explicit else (sy + 1 if (ey > sy and mo < sm) else sy)
    try:
        if kind == "時效":
            ds = re.findall(r"(?:(\d{4})/)?(\d{1,2})/(\d{1,2})", tag)
            if not ds:
                # ★L1187〔時效｜11 月上旬〕〔11 月中下〕〔11 月初／底〕〔10 月下旬–11 月上旬〕〔11 月上–中旬〕：
                #   上／初＝1–10、中＝11–20、下／底＝21–月底；取第一段的頭、最後一段的尾（月份沒寫就沿用前一段）
                toks = re.findall(r"(?:(?:(\d{4})/)?(\d{1,2})\s*月\s*)?([上中下初底])", tag)
                if not toks or not toks[0][1]:
                    return None
                parts, y_, m_ = [], None, None
                for ty, tm, tx in toks:
                    if tm:
                        m_ = int(tm)
                        y_ = yr(m_, ty)
                        if parts and not ty and (y_, m_) < parts[-1][:2]:  # 12 月下旬–1 月上旬＝跨年
                            y_ += 1
                    parts.append((y_, m_, {"初": "上", "底": "下"}.get(tx, tx)))
                (y0, m0, x0), (y1, m1, x1) = parts[0], parts[-1]
                lo = {"上": 1, "中": 11, "下": 21}[x0]
                hi = {"上": 10, "中": 20, "下": _calendar.monthrange(y1, m1)[1]}[x1]
                return dt.date(y0, m0, lo), dt.date(y1, m1, hi)
            y0, mo0, d0 = ds[0]
            a = dt.date(yr(int(mo0), y0), int(mo0), int(d0))
            if len(ds) == 1:
                return a, a
            y1, mo1, d1 = ds[1]
            b = dt.date(int(y1) if y1 else a.year, int(mo1), int(d1))
            if not y1 and b < a:  # 12/28–1/5＝迄日在下一年
                b = dt.date(a.year + 1, int(mo1), int(d1))
            return a, b
        mm = re.search(r"(?:(\d{4})/)?(\d{1,2})\s*月?\s*[–\-～]\s*(?:(\d{4})/)?(\d{1,2})", tag)
        if not mm:
            m1m = re.search(r"(?:(\d{4})/)?(\d{1,2})\s*月", tag)  # 單月〔一季｜10 月〕
            if not m1m:
                return None
            y1 = yr(int(m1m.group(2)), m1m.group(1))
            mo = int(m1m.group(2))
            return dt.date(y1, mo, 1), dt.date(y1, mo, _calendar.monthrange(y1, mo)[1])
        m1, m2 = int(mm.group(2)), int(mm.group(4))
        y1 = yr(m1, mm.group(1))
        y2 = int(mm.group(3)) if mm.group(3) else (y1 if m2 >= m1 else y1 + 1)
        return dt.date(y1, m1, 1), dt.date(y2, m2, _calendar.monthrange(y2, m2)[1])
    except ValueError:
        return None


def news_items(sec10):
    """逐條產出 (編號, 種類, 起, 迄, 麻瓜/巫師/None, 已勾, 原行)；只走有日期的小節。"""
    rng, side = None, None
    for line in sec10.split("\n"):
        if line.startswith("### "):
            rng, side = news_sec_range(line), None
            continue
        if rng is None:
            continue
        ms = re.match(r"^\*\*(麻瓜|巫師)", line.strip())
        if ms:
            side = ms.group(1)
            continue
        mi = re.match(r"^(\d+)\.\s*〔(時效|一季)｜★?([^〕]*)〕", line)
        if not mi:
            continue
        w = news_item_window(mi.group(2), mi.group(3), rng[0], rng[1], rng[2])
        if w:
            yield mi.group(1), mi.group(2), w[0], w[1], side, "☑" in line, line


def news_due(sec10, today, n=1):
    """★L1187：日期到了的時事（起日前 3 天～迄日、還沒用）。
    〔時效〕全列、不截斷（過了就沒了）；〔一季〕（跨度 ≤3 個月）隨機抽 n 條（★agy L1187 審：固定排序會每回同一組、餓死隨機補位）。"""
    hot, season = [], []
    for no, kind, a, b, side, done, l in news_items(sec10):
        if done or not (a - dt.timedelta(days=3) <= today <= b):
            continue
        if kind == "時效":
            hot.append((b, "【日期到了】" + l.strip()))
        elif kind == "一季" and (b.year - a.year) * 12 + (b.month - a.month) <= 2:
            season.append("【這季】" + l.strip())
    return [l for _, l in sorted(hot)] + random.sample(season, min(n, len(season)))


def news_stock(sec10, today, days=30):
    """時事池存量：未來 days 天內還沒用、日期對得上的〔時效〕＋跨度 ≤3 個月的〔一季〕，麻瓜／巫師分開數。"""
    end_win = today + dt.timedelta(days=days)
    out = {"麻瓜": [], "巫師": [], "未分類": []}
    for no, kind, a, b, side, done, _ in news_items(sec10):
        if done:
            continue
        if kind == "一季" and (b.year - a.year) * 12 + (b.month - a.month) > 2:
            continue
        if a <= end_win and b >= today:
            out[side or "未分類"].append(no)
    return out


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
    GROUP_C = {"Roz", "爸", "媽", "爸／媽", "Ernie", "Michael", "Terry", "Anthony", "Stephen", "Padma",
               "Lisa", "Agnes", "Hilliard", "Robert Hilliard", "Penelope", "Luna"}
    has_ida = "Idalie" in cast
    has_astoria_grp = any(c in cast for c in ("Astoria", "Nora", "Toby", "Bea", "Callum", "Felix"))
    has_dorm = (has_ida and any(c in cast for c in ("Daphne", "Tracey", "Millicent"))) or has_astoria_grp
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
    ap.add_argument("--side", default="", help="★2026/12/13 省 token：只講一兩句、路過的人（近況／人物卡各一行截短、不印語氣列、面向只印可用與冷卻）")
    ap.add_argument("--lean", action="store_true", help="★2026/12/13 省 token：近況拿掉「（更早：…）」、排程只看 6 天（--days 另給則照給）")
    ap.add_argument("--pov", default="Ellery", help="本場主視角（預設 Ellery；Idalie 側可傳 --pov Idalie）")
    ap.add_argument("--days", type=int, default=10)
    ap.add_argument("--date", default="")
    ap.add_argument("--last", action="store_true")
    ap.add_argument("--ida", action="store_true")
    ap.add_argument("--no-roll", action="store_true")
    ap.add_argument("--reroll", action="store_true", help="忽略本回已鎖定的隨機變局收據、強制重抽")
    ap.add_argument("--no-rules", action="store_true", help="（舊參數，現在預設就不印尾端規則摘錄）")
    ap.add_argument("--rules", action="store_true", help="印尾端規則摘錄（預設不印：hook 已注入、重開整檔讀）")
    ap.add_argument("--refs", action="store_true")
    ap.add_argument("--lore", action="store_true", help="展開 02_registry 一～七長線背景表（預設僅印人物卡／稱呼／語氣）")
    ap.add_argument("--out", default="", help="將完整簡報寫入指定檔，終端只印精要儀表板")
    ap.add_argument("--full", action="store_true", help="★2026/12/13：忽略「本對話已印過人物卡」紀錄，瘦身簡報照樣整份印人物卡／語氣")
    ap.add_argument("--stdout", action="store_true", help="強制全部印出到終端（關閉自動防截斷寫檔）")
    ap.add_argument("--v1", action="store_true", help="切回 1.0 完整舊版簡報（含 roll_round／反應標記／面向輪替／話題池／節奏提醒）")
    ap.add_argument("--as", dest="as_agent", default="", choices=["", "claude", "agy"], help="巢狀呼叫或測試時明確指定呼叫者（claude／agy）")
    ap.add_argument("--sample", default="auto", choices=["auto", "letter", "family", "greengrass", "london_home", "school", "none"],
                    help="印一段舊 log 原文對齊語感（2.0 預設 none，v1 預設 auto）")
    a = ap.parse_args()
    if a.cast.strip() or a.side.strip():
        import agy as _agy_lock
        _agy_lock.check_owner_gate("brief.py --cast", explicit=a.as_agent or None)
    if not a.v1:
        a.lean = True
        if "--days" not in sys.argv:
            a.days = 8
        if "--sample" not in sys.argv:
            a.sample = "none"
        a.no_roll = True
    else:
        if a.lean and "--days" not in sys.argv:
            a.days = 6
        if a.lean and "--sample" not in sys.argv:
            a.sample = "none"  # 連續同模式的回合，上一回全文就是語感對照；換場景（寫信、回家）再加 --sample auto
    if a.side.strip():
        a.cast = ",".join(x for x in (a.cast.split(",") + a.side.split(",")) if x.strip())

    real_stdout = sys.stdout
    buf = io.StringIO()
    sys.stdout = buf
    summary_lines = []
    try:
        _run_brief(a, summary_lines)
    finally:
        sys.stdout = real_stdout
    full_text = buf.getvalue()
    card = red_card(a, full_text, summary_lines)
    full_text = card + "\n" + full_text
    real_stdout.reconfigure(encoding="utf-8")
    # ★L1225：收容處提醒（_discuss 檔頭 > @收容處：），終端一定印、也進簡報頂端
    shel = ["[收容處] %s（%s）：%s" % (x["name"], x["file"], x["note"]) for x in gm.shelters()]
    if shel:
        full_text = "\n".join(shel) + "\n" + full_text
    out_path = a.out
    auto_written = False
    if not out_path and not a.stdout and len(full_text.encode("utf-8")) > AUTO_FILE_BYTES:
        out_path = gm.path("_pending/brief.md")
        auto_written = True
    if out_path:
        if shel:
            print("\n".join(shel), file=real_stdout)
        try:
            os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
            with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(full_text)
        except OSError:
            if not auto_written:
                raise
            out_path = os.path.join(tempfile.gettempdir(), "hogwarts_brief.md")
            with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(full_text)
        kb = len(full_text.encode("utf-8")) / 1024.0
        try:
            rel_p = os.path.relpath(out_path, os.path.dirname(gm.DOC)).replace("\\", "/")
            if rel_p.startswith(".."):
                rel_p = out_path.replace("\\", "/")
        except ValueError:
            rel_p = out_path.replace("\\", "/")
        seen_p = os.path.join(os.path.dirname(out_path), SEEN_FILE)
        seen = set()
        if not a.full and os.path.exists(seen_p):
            seen = set(x.strip() for x in open(seen_p, encoding="utf-8") if x.strip())
        slim = slim_text(full_text, seen)
        try:
            with open(seen_p, "w", encoding="utf-8") as fh:
                fh.write("\n".join(sorted(seen | _printed_cards)))
        except OSError:
            pass
        slim_p = os.path.join(os.path.dirname(out_path), "brief_slim.md")
        try:
            with open(slim_p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(slim)
        except OSError:
            pass
        print("=== brief.py 瘦身簡報（%.1f KB；完整 %.1f KB 在 %s，給 agy 與查證用，Claude 不必再 Read）===" % (len(slim.encode("utf-8")) / 1024.0, kb, rel_p))
        print(slim)
    else:
        real_stdout.write(full_text)


# ★2026/12/13（玩家＋Claude×agy 共識）：終端直接印「瘦身簡報」(~10KB)，Claude 不再 Read 整份 brief.md；
# 完整版照舊寫 _pending/brief.md 給 agy 背景審稿與需要時查。只截長行、丟註腳，不丟段落。
# ★2026/12/14 玩家定「做減法」：動筆前不印配額與寫法指導（完整版 brief.md 照留給 agy／查證）
SLIM_DROP_SECS = ("語感調音叉", "防漏雷達", "近期看點素材")
SLIM_DROP_LINES = ("· ★討論草稿", "- 【他眼裡的她", "- 【她眼裡的他")
CARD_NEG = re.compile(r"不是|不要|不准|不冒失|別[寫讓用當]")
SCENE_Q = "· ★動筆前只答三件事（00_rules 一-1）：①這場的拉扯／火花點 ②誰帶著脾氣、嘴硬或誤會講話 ③演完什麼真的變了或付出代價"


def chat_gap():
    """玩家 2026/12/17：照標題標記數瞎聊回數。回傳給 GM 看的一行（brief 紅線卡、post 共用）。"""
    _, rs = gm.rounds(pending=True)
    last = rs[-1][0] if rs else 0
    marks = [(n, m.group(1), [x.strip() for x in re.split("[、,]", m.group(2) or "") if x.strip()])
             for n, h, _, _ in rs for m in [CHAT_RE.search(h)] if m]
    full = max([n for n, w, _ in marks if w] + [802])  # 802＝流星雨，標記開始前最後一場
    part = max([n for n, _, _ in marks] + [802])
    gap = last - full
    out = ["· %s瞎聊：整場純聊天上次 #%d（隔 %d 回，目標 3 回一場）｜有瞎聊的回合上次 #%d（隔 %d 回）%s" % (
        "★" if gap >= 3 else "", full, gap, part, last - part,
        "→ 這一回或下一回就排一場整場瞎聊" if gap >= 3 else "")]
    # 話題輪替：最近 CHAT_COOL 回用過的先不用；剩不到 5 種提醒補新的
    kinds = chat_kinds()
    recent = {}
    for n, _, ks in marks:
        if last - n < CHAT_COOL:
            for k in ks:
                recent.setdefault(k, []).append(n)
    paused = chat_paused()
    rare = chat_paused("【少用")
    free = [k for k in kinds if k not in recent and k not in paused and k not in rare]
    if paused:
        out.append("· 瞎聊話題暫停中（07_pools 標【暫停】）：" + "、".join(paused))
    if rare:
        out.append("· 瞎聊話題少用（07_pools 標【少用】，L2176）：有具體事情觸發才用，不寫成一問一答：" + "、".join(rare))
    if recent:
        out.append("· 瞎聊話題先別用：" + "、".join(recent) + ("｜★沒用過的只剩 %d 種，補新的進 07_pools〈瞎聊〉" % len(free) if len(free) < 5 else "｜還有 %d 種沒用" % len(free)))
    dup = sorted({k for k, ns in recent.items() if len(set(ns)) > 1})
    if dup:
        out.append("· 瞎聊★話題重複：%s（%d 回內用過，換一種）" % ("、".join(dup), CHAT_COOL))
    if marks and marks[-1][0] == last:
        bad = [k for k in marks[-1][2] if kinds and k not in kinds and not k.startswith("新：")]
        bad += ["%s（暫停中）" % k for k in marks[-1][2] if k in paused]
        if bad or not marks[-1][2]:
            out.append("· 瞎聊★標題沒寫話題或名稱跟 07_pools 不同：%s（格式〔瞎聊｜夢、翻舊帳〕，新話題寫「新：名稱」）" % ("、".join(bad) or "空白"))
    fu = chat_followups()
    if fu:
        out.append("· 瞎聊後續還沒收（合適就接，隔 5–10 回自然回來一次）：" + "；".join(gm.clip(x, 46) for x in fu[:4]) + ("；另 %d 件見 12_seeds" % (len(fu) - 4) if len(fu) > 4 else ""))
    return "\n".join(out)


ACT_RE = re.compile(r"〔活動：([^〕]+)〕")
ACT_COOL = 30


def activity_pool():
    """07_pools〈校園活動〉→ [(月份集合, 名稱)]。"""
    m = re.search(r"^- ★\*\*校園活動（[^\n]*\n((?:  - [^\n]*\n)+)", gm.read("07_pools.md"), re.M)
    out = []
    for l in (m.group(1).splitlines() if m else []):
        mm = re.match(r"  - \[(全年|\d+)(?:-(\d+))?\] ([^：]+)：", l)
        if not mm:
            continue
        if mm.group(1) == "全年":
            months = set(range(1, 13))
        else:
            a, b = int(mm.group(1)), int(mm.group(2) or mm.group(1))
            months = set(range(a, b + 1)) if a <= b else set(range(a, 13)) | set(range(1, b + 1))
        out.append((months, mm.group(3).strip()))
    return out


def activity_line(today=None):
    """玩家 2026/12/17：別繞圈。照季節列還沒用過的活動；太久沒辦、快用完就亮★。"""
    today = today or gm.game_date(gm.read("04_state.md"))
    _, rs = gm.rounds(pending=True)
    last = rs[-1][0] if rs else 0
    used = [(n, x.strip()) for n, h, _, _ in rs for x in ACT_RE.findall(h)]
    prev = max([n for n, _ in used] + [842])  # 842＝補船、大烏賊，標記開始前最後一場
    recent = {x for n, x in used if last - n < ACT_COOL}
    if not today or today.month in (7, 8):
        return ""
    pool = activity_pool()
    nxt = today.month % 12 + 1
    free = [k for ms, k in pool if today.month in ms and k not in recent]
    seasonal = [k for ms, k in pool if today.month in ms and len(ms) < 12 and k not in recent]
    later = [k for ms, k in pool if nxt in ms and len(ms) < 12 and k not in recent]
    gap = last - prev
    s = "· %s活動：上次 #%d（隔 %d 回，目標 3 回一次）｜當季 %s｜全年 %s" % (
        "★" if gap >= 3 else "", prev, gap, "、".join(seasonal) or "無", "、".join(k for k in free if k not in seasonal) or "無")
    if len(seasonal) < 2 or (nxt not in (7, 8) and len(later) < 2):
        s += "｜★當季或下個月快用完，這回補 3 個新的進 07_pools〈校園活動〉"
    return s


CHAT_RE = re.compile(r"〔(整場)?瞎聊(?:｜([^〕]*))?〕")
CHAT_COOL = 10


def chat_kinds():
    """07_pools〈瞎聊〉底下的話題名稱（縮排行冒號前面那段）。"""
    m = re.search(r"^- ★\*\*瞎聊（[^\n]*\n((?:  - [^\n]*\n)+)", gm.read("07_pools.md"), re.M)
    return [re.split("[：:]", l[4:], maxsplit=1)[0].strip() for l in m.group(1).splitlines()] if m else []


def chat_paused(tag="【暫停"):
    """07_pools〈瞎聊〉裡冒號後面標 tag 的話題。【暫停】＝不用；【少用】＝有觸發才用（L2176：夢、假設題、如果交換由暫停改少用）。"""
    m = re.search(r"^- ★\*\*瞎聊（[^\n]*\n((?:  - [^\n]*\n)+)", gm.read("07_pools.md"), re.M)
    if not m:
        return []
    out = []
    for l in m.group(1).splitlines():
        parts = re.split("[：:]", l[4:], maxsplit=1)
        if len(parts) == 2 and parts[1].lstrip().startswith(tag):
            out.append(parts[0].strip())
    return out


def chat_followups():
    """12_seeds＋未存 delta 裡標 [瞎聊後續] 的種子（收掉的種子會搬走，不會再印）。"""
    texts = [gm.read("12_seeds.md")]
    pend = gm.path(gm.PENDING)
    if os.path.isdir(pend):
        texts += [open(os.path.join(pend, f), encoding="utf-8").read() for f in sorted(os.listdir(pend)) if f.endswith(".delta.md")]
    out = []
    for l in "\n".join(texts).split("\n"):
        if "[瞎聊後續]" in l:
            s = re.sub(r"\[GM衍生\]|〔期限[^〕]*〕", "", l.split("[瞎聊後續]", 1)[1]).split("｜收：")[0].strip()
            if s and s not in out:
                out.append(s)
    return out


SLIM_ROW = {"現在（04_state）": 170, "排程": 150, "在場的人：近況": 160, "最近知情": 220,
            "長期知情表": 110, "人物卡與稱呼": 260, "語氣與對象切換": 220}


def _prefect_line():
    import re as _re
    try:
        reg = open(gm.path("02_registry.md"), encoding="utf-8").read()
    except OSError:
        return ""
    names = []
    for line in reg.splitlines():
        if not _re.match(r"\s*- \*\*[葛雷赫史]\*\*：", line):
            continue
        for m in _re.finditer(r"(?:★)?\**([A-Z][A-Za-z\.\-]+(?: [A-Z][A-Za-z\.\-]+)?)\**（([^）]*)）", line):
            if "級長" in m.group(2) or "主席" in m.group(2):
                names.append(m.group(1))
    return ("· 級長／主席名單（02 名冊）：%s｜★不在名單的學生（例：Roz）不准寫成級長、不戴徽章、不能扣分或巡場" % "、".join(dict.fromkeys(names))) if names else ""


_printed_cards = set()
SEEN_FILE = "brief_seen.txt"


def slim_text(full_text, seen=frozenset()):
    import re as _re
    global _printed_cards
    printed = _printed_cards = set()
    secs = _re.split(r"\n(?=======)", full_text)
    out = []
    for sec in secs:
        head = sec.split("\n", 1)[0]
        if any(k in head for k in SLIM_DROP_SECS):
            continue
        lim = next((v for k, v in SLIM_ROW.items() if k in head), 0)
        card_sec = ("人物卡與稱呼" in head) or ("語氣與對象切換" in head)  # 長期知情表、常駐限制也同樣「本對話印過就略」
        keep = []
        skipped = []
        for ln in sec.split("\n"):
            st = ln.strip()
            if st.startswith(SLIM_DROP_LINES):
                continue
            if card_sec and st.startswith("| **") and st.count(" | ") >= 2 and "（" not in st.split(" | ")[1][:3]:
                cells = ln.split(" | ")
                segs = [re.sub(r"（[^）]*(?:不是|不要)[^）]*）", "", x) for x in cells[2].split("｜")]
                cells[2] = "｜".join(x for x in segs if x.strip() and not CARD_NEG.match(x.strip("★ "))) or "—"
                ln = " | ".join(cells)
            nm = ""
            if card_sec and st.startswith("|"):
                m = _re.search(r"\*\*([^*（]+)", st)
                nm = m.group(1).strip() if m else ""
            elif "長期知情表" in head and st.startswith("|"):
                nm = "知:" + _re.sub(r"[★*| ]", "", st)[:16]
            elif "現在（04_state）" in head and st.startswith("- 【"):
                nm = "限:" + st[2:14]
            if nm:
                if nm in seen:
                    skipped.append(nm.split(":")[-1][:8])
                    continue
                printed.add(nm)
            if "排程" in head and (st.startswith("[註") or st.startswith("[參]")):
                continue
            if lim and len(ln) > lim and not st.startswith("- 他不知道"):
                ln = ln[:lim] + "…"
            keep.append(ln)
        if skipped:
            keep.append("（本對話已印過、略：%s｜對話被壓縮後 hook 會清紀錄重印；要強制整份加 --full）" % "、".join(dict.fromkeys(skipped)))
        out.append("\n".join(keep))
        if "本回紅線卡" in head:
            out.insert(len(out) - 1, SCENE_Q)
            od = _re.search(r"— ★過了日期還沒演[^\n]*\n((?:- \[C[^\n]*\n?)+)", full_text)
            if od:
                out.append("· ★過期沒演（軟超過 7 天、硬過期都會擋存檔；演、move，drop 先問玩家）：" + "；".join(x[2:60] for x in od.group(1).strip().split("\n")))
            pl = _prefect_line()
            if pl:
                out.append(pl)
    return "\n".join(out)



RED_CARD_MAX = 3072  # L1495：加瞎聊、活動提醒後放寬


def red_card(a, full_text, summary_lines):
    """★2026/12/07 Claude×agy：頂端「本回紅線卡」≤1.5 KB——這回一定要顧的事，只列異常與到期，不重抄全文。"""
    state = gm.read("04_state.md")
    today = gm.game_date(state)
    out = ["======== 本回紅線卡（這回一定要顧；全文在下面）========"]
    try:
        import agy as _agy_lock
        ob = _agy_lock.owner_banner()
        if ob:
            out.append(ob)
    except Exception:
        pass
    if summary_lines:
        out.append("· " + summary_lines[0])
    out.append(chat_gap())
    if activity_line():
        out.append(activity_line())
    # ★2026/12/07：@停 ≤14 天、@喚回 到期或 ≤14 天＝放最上面，紅線卡滿了也不砍
    for d, why in gm.stops(state):
        if today and (d - today).days <= 14:
            out.append("· ★停 %s（還有 %d 天）：%s" % (gm.fmt(d), (d - today).days, gm.clip(why, 70)))
    for trig, target, todo, _ in gm.recalls(state):
        if re.match(r"^\d{4}/", trig) and today:
            y, mo, dd = (int(x) for x in trig.split("/"))
            left = (dt.date(y, mo, dd) - today).days
            if left <= 14:
                out.append("· ★喚回 %s（%s）：%s→ %s" % (trig, "到期" if left <= 0 else "還有 %d 天" % left, gm.clip(target, 40), gm.clip(todo, 40)))
        elif trig.startswith("before:"):
            cid = trig.split(":", 1)[1]
            if re.search(r"^- \[%s\]" % cid, gm.read(gm.CAL_ACTIVE), re.M):
                out.append("· ★喚回（%s 快演了）：%s→ %s" % (cid, gm.clip(target, 40), gm.clip(todo, 40)))
        elif trig == "@每學年" and today and today.month in (7, 8):
            out.append("· ★喚回（開學前規劃）：%s" % gm.clip(target, 60))
    m = re.search(r"\n## 階段外顯[^\n]*\n(.*?)(?=\n## |\Z)", state, re.S)
    if m:
        for l in m.group(1).strip().split("\n"):
            if not l.startswith("- "):
                continue
            stale = ""
            for y, mo, d in re.findall(r"(\d{4})/(\d{1,2})/(\d{1,2})", l):
                if today and (today - dt.date(int(y), int(mo), int(d))).days > 14:
                    stale = "　★過期，存檔時用 edit 更新"
            out.append("· " + gm.clip(l[2:], 55) + stale)
    for l in full_text.split("\n"):
        if ("已累積" in l and "未存" in l) or (getattr(a, "v1", False) and "這回合該有了" in l):
            out.append("· ★" + gm.clip(l.strip(), 60))
    if a.v1:
        due = [l for l in full_text.split("\n") if "【日期到了】" in l]
        if due:
            out.append("· 時事到期 %d 條：%s" % (len(due), gm.clip(re.sub(r"^.*【日期到了】", "", due[0]).strip(), 36)))
        sec_roll = full_text.split("======== 抽（roll_round.py）", 1)
        if len(sec_roll) == 2:
            body = sec_roll[1].split("\n========", 1)[0]
            for head, label in (("== 隨機中大型變局", "變局"), ("== 意外", "意外"), ("== Ida 暗中出手", "Ida 出手")):
                part = body.split(head, 1)
                if len(part) == 2:
                    lines = [x for x in part[1].split("\n")[1:] if x.strip()]
                    pick = next((x for x in lines if x.startswith(("抽到", "冷卻中", "結果"))), lines[0] if lines else "")
                    if pick:
                        out.append("· %s：%s" % (label, gm.clip(pick.replace("抽到：", ""), 40)))
            mm = re.search(r"^收尾：(.*)$", body, re.M)
            if mm:
                out.append("· 收尾 " + gm.clip(mm.group(1), 60))
        cast = {gm.canon_name(x.strip()) for x in (a.cast or "").split(",") if x.strip()}
        if "Idalie" in cast or a.pov == "Idalie":
            try:
                import facets
                p = facets.Pool(gm.read(facets.FILE)).get("Idalie")
                for f in (p.facets if p else []):
                    if f.cls == "變" and not f.retired:
                        out.append("· Ida 這學年 " + gm.clip(f.desc, 90))
            except Exception:
                pass
            for l in full_text.split("\n"):
                if "日常缺點" in l and "★" in l:
                    out.append("· Ida" + gm.clip(l.strip(), 40))
                    break
            try:
                import facets
                hist = facets.conflict_history(facets.Pool(gm.read(facets.FILE)))
                if hist:
                    out.append("· 兩人衝突：上次 #%d %s／%s → 有吵就換收場，寫 conflict:" % hist[0])
            except Exception:
                pass
    dd = gm.path("_discuss")
    if os.path.isdir(dd):  # ★2026/12/07 玩家選 A：討論中只寫草稿，定了才一次落檔
        drafts = sorted(f[:-3] for f in os.listdir(dd) if f.endswith(".md"))
        if drafts:
            out.append("· ★討論草稿還沒收口：%s（玩家說定了才落檔，落完刪草稿）" % "、".join(drafts)[:80])
    hp = gm.path("_pending/.health")
    if os.path.exists(hp):
        out.append("· ★系統維護到期：" + gm.clip(open(hp, encoding="utf-8").read().strip().split("\n")[0], 80))
    # 超過 1.5 KB：照重要性從最不重要的砍（不是砍最後面——維護提醒、上次衝突在最後但很重要）
    drop_order = ("· 變局", "· 時事到期", "· 天候", "· Ida★日常", "· Ellery：", "· Ida 出手", "· 意外", "· Idalie：")
    text = "\n".join(out) + "\n"
    for pre in drop_order:
        if len(text.encode("utf-8")) <= RED_CARD_MAX:
            break
        out = [l for l in out if not l.startswith(pre)]
        text = "\n".join(out) + "\n（紅線卡滿了，部分見全文）\n"
    keep = ("· ★主筆", "· ★瞎聊", "· 瞎聊", "· ★活動", "· 活動", "· ★停", "· ★喚回", "· ★討論草稿", "· 狀態", "========")
    while len(text.encode("utf-8")) > RED_CARD_MAX and any(not l.startswith(keep) for l in out):
        k = max(i for i, l in enumerate(out) if not l.startswith(keep))  # 停／喚回永遠不砍
        out.pop(k)
        text = "\n".join(out) + "\n（紅線卡滿了，部分見全文）\n"
    return text


def postwar_day(today, near):
    """★L1062：戰後（1998/5/2 起）逐日定案散在 03 日期行與 cold/postwar_threads.md，10_calendar 只放硬提醒。
    演到某一天時把「今天、明天」在 03／threads 的定案行號列出來（只列行號＋開頭，GM 照行號 Read 全文），
    並在近期排程提到 cold/postwar_letters.md 時提醒照全文給。"""
    if today < dt.date(1998, 5, 2):
        return
    days = [today, today + dt.timedelta(days=1)]
    hits = []
    for name in ("03_design.md", "cold/03_y6_postwar.md", "cold/married_life.md", "cold/postwar_threads.md"):
        if not gm.exists(name):
            continue
        for ln, line in enumerate(gm.read(name).split("\n"), 1):
            for d in days:
                if re.search(r"(?<![\d/])%d/%d（" % (d.month, d.day), line):
                    hits.append((name, ln, d, line.strip()))
                    break
    sec("戰後當日定案（★L1062：今天＋明天在 03／threads 提到的行；動筆前照行號 Read 全文）")
    if not hits:
        print("（沒有找到 %s、%s 的日期行）" % (gm.fmt(days[0]), gm.fmt(days[1])))
    for name, ln, d, line in hits[:40]:
        print("- %s:%d [%s] %s" % (name, ln, gm.fmt(d), gm.clip(line, 80)))
    if len(hits) > 40:
        print("（另有 %d 行，用 q.py 搜日期）" % (len(hits) - 40))
    if any("cold/postwar_letters.md" in (c["text"] + c["refs"]) for c in near):
        print("★近期排程用到 cold/postwar_letters.md＝信照定稿全文給（玩家定，L1059）：動筆前 Read 整檔。")


def _run_brief(a, summary_lines):
    state = gm.read("04_state.md")
    cur_mode = gm.mode(state)
    DUE = DUE_SUMMER if cur_mode == "暑假" else DUE_TERM
    WATCH = WATCH_SUMMER if cur_mode == "暑假" else WATCH_TERM
    today = gm.game_date(state)
    if a.date:
        parts = [int(x) for x in a.date.split("/")]
        today = dt.date(parts[0], parts[1], parts[2]) if len(parts) == 3 else gm.mkdate(parts[0], parts[1])
    last = gm.last_saved(state)
    # 2026/11/20 玩家定：未存回合放 doc/_pending/，回合間不改遊戲檔 → brief 要自己把未存的補進來
    pend = [(n, f, dl) for n, f, dl in gm.pending_rounds() if n > last]
    pdelta = {n: (gm.read(dl) if dl else "") for n, f, dl in pend}

    sec("現在（04_state）")
    body = state.split("## 存檔點", 1)[1] if "## 存檔點" in state else state
    # 去重砍肥：## 梗暫停（已由 rhythm_check＋下方暫停提醒處理）與 ## 節奏（下方節奏提醒已附間隔重印）不重複傾倒
    body = re.sub(r"\n## 梗暫停\n.*?(?=\n## )", "\n", body, flags=re.S)
    body = re.sub(r"\n## 節奏[^\n]*\n.*?(?=\n## )", "\n", body, flags=re.S)
    body = re.sub(r"\n## 階段外顯[^\n]*\n.*?(?=\n## )", "\n", body, flags=re.S)  # ★2026/12/07 移到頂端紅線卡
    if a.cast and not a.last:
        # --cast 模式把〈待選〉與〈等玩家決定〉非 @停 的長清單摺疊（--last 仍印全清單）
        body = re.sub(r"\n## 待選[^\n]*\n.*?(?=\n## )", "\n", body, flags=re.S)
        m_w = re.search(r"\n## 等玩家決定[^\n]*\n(.*)$", body, re.S)
        if m_w:
            if not a.v1:
                kept_w = []
                for l in m_w.group(1).split("\n"):
                    ms = re.match(r"^@停\s+(\d{4}/\d{1,2}/\d{1,2})", l)
                    if ms and today:
                        y_, m_, d_ = (int(x) for x in ms.group(1).split("/"))
                        if (dt.date(y_, m_, d_) - today).days <= 30:
                            kept_w.append(l)
                rep_w = ("\n## 等玩家決定（30 天內 @停）\n" + "\n".join(kept_w)) if kept_w else ""
            else:
                kept_w = [l for l in m_w.group(1).split("\n") if l.startswith("@停")]
                cnt_w = sum(1 for l in m_w.group(1).split("\n") if l.startswith("- "))
                rep_w = "\n## 等玩家決定（摘要，全文見 --last）\n" + "\n".join(kept_w) + (f"\n（尚有 {cnt_w} 項待議項目）" if cnt_w else "")
            body = body[:m_w.start()] + rep_w
        if not a.v1:
            body = "\n".join(
                (gm.clip(l, 120) if l.startswith("- 【") else l)
                for l in body.split("\n")
                if not l.startswith("> ★")
            )
        else:
            body = "\n".join(
                l
                for l in body.split("\n")
                if not l.startswith("> ★")
            )
    if pend:
        # L614：有未存回合時，04_state 的舊〈現在〉與〈待選〉已被 _pending 取代，隱藏免干擾
        body = re.sub(r"\n## 現在\n.*?(?=\n## )", "\n（舊〈現在〉已由下方未存回合取代）\n", body, flags=re.S)
        body = re.sub(r"\n## 待選[^\n]*\n.*?(?=\n## )", "\n", body, flags=re.S)
    print("## 存檔點" + body.rstrip())
    summary_lines.append("狀態：@模式 %s｜日期 %s｜最後回合 #%d｜未存 %d 回" % (cur_mode, gm.fmt(today) if today else "?", last, len(pend)))
    if pend:
        sec("★未存回合（doc/_pending｜04 還停在 #%d，下面以未存回合為準）" % last)
        for n, f, dl in pend:
            head = gm.read(f).split("\n", 1)[0]
            print("- %s%s" % (gm.clip(head, 200), "" if dl else "　★缺 delta"))
        if len(pend) >= 4:
            print("★已累積 %d 回合未存：玩家說「繼續」或選選項 → 先跑 save.py --pending 存檔，再寫下一回合（00_rules〈存檔程序〉）" % len(pend))
        lt = gm.read(pend[-1][1])
        k = lt.find("▶待選")
        if k >= 0:
            print("\n【最新待選（#%d 結尾，取代 04〈待選〉）】" % pend[-1][0])
            opt_txt = re.split(r"\n+(?:\*\*已查\*\*|已查[：:])", lt[k:], maxsplit=1)[0]
            print(opt_txt.rstrip())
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
            msg = "★★★ 停！遊戲時間 %s 已到中斷點 %s：%s" % (gm.fmt(today), gm.fmt(d), gm.clip(why, 80))
            summary_lines.append(msg)
            print("\n" + "★" * 30 + "\n★★★ 停！遊戲時間 %s 已經到中斷點 %s：%s\n★★★ 不准寫下一回合。先停下來跟玩家討論，討論完把 04〈等玩家決定〉那行 @停 刪掉。\n" % (gm.fmt(today), gm.fmt(d), why) + "★" * 30 + "\n")
        elif (d - today).days <= 10:
            summary_lines.append("★中斷點快到：%s（還有 %d 天）：%s" % (gm.fmt(d), (d - today).days, gm.clip(why, 70)))
            print("\n★ 中斷點快到了：%s（還有 %d 天）：%s → 下一兩回合不要跳過這天，停在它前面\n" % (gm.fmt(d), (d - today).days, why))
    fm = gm.full_moon_near(today)
    if fm:
        fmd, diff = fm
        rel = "今天" if diff == 0 else ("還有 %d 天" % diff if diff > 0 else "剛過 %d 天" % (-diff))
        print("\n★ 滿月提醒（Lupin）：%s 滿月（%s）→ 氣色差／疲憊，當晚或隔天可能請假由 Snape 代課\n" % (gm.fmt(fmd), rel))
    for who, pd, diff in gm.period_near(today):
        rel = "今天開始" if diff == 0 else ("還有 %d 天開始" % diff if diff > 0 else "第 %d 天" % (1 - diff))
        summary_lines.append("經期提醒（不必演）：%s %s（%s）" % (who, gm.fmt(pd), rel))
        print("\n★ 經期提醒（L1077，不必演）：%s %s（%s）→ 撞上劇情（考試、比賽、要在人前撐場面）才寫；平常最多一句細節；Ellery 段只寫他看得到的\n" % (who, gm.fmt(pd), rel))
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
    # ---------- 時事池補貨與過期提醒（v1 才印）----------
    pools_t = gm.read("07_pools.md")
    sec10 = section_of(pools_t, "十之二、時事池")
    if a.v1:
        exp_news = ["%s（%d/%d）" % (no, b.month, b.day) for no, kind, a_, b, side, done, _ in news_items(sec10)
                    if kind == "時效" and not done and b + dt.timedelta(days=14) < today]
        stock = news_stock(sec10, today)
        short = [k for k in ("麻瓜", "巫師") if len(stock[k]) < 2]
        if short:
            print("\n★ 時事池補貨提醒：未來 30 天能用的時事 麻瓜 %d 條、巫師 %d 條（%s 少於 2 條）→ 請列下兩個月時事給玩家逐條討論補貨\n"
                  % (len(stock["麻瓜"]), len(stock["巫師"]), "、".join(short)))
        if stock["未分類"]:
            print("★ 時事池有條目沒放在 **麻瓜**／**巫師** 子標題底下（不算存量）：%s" % "、".join(stock["未分類"][:8]))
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
        if not a.v1 and a.cast:
            near_tt = " ".join(tt.get(gm.wd(today + dt.timedelta(days=k)), "") for k in range(0, 2))
            shown_l = [(s, w) for s, w in lessons if s[:2] in near_tt or (s == "奇獸飼育學" and "奇獸" in near_tt)]
            if shown_l:
                print("【今明有課科目進度】")
                for subj, what in shown_l:
                    print("  %s：%s" % (subj, gm.clip(what, 110)))
        else:
            print("【各科上次上到哪】（上課從這裡接、不要退回舊進度；演完在 delta 寫 lesson: 科目=這堂講到哪）")
            for subj, what in lessons:
                print("  %s：%s" % (subj, what))

    # ---------- 排程 ----------
    end = today + dt.timedelta(days=a.days)
    cal = gm.calendar(include_future=True)  # ★2026/12/07：連未來檔（照理範圍外，進範圍存檔會自動搬回；沒搬到的標〔待搬回〕）
    # 未存回合已經演掉／決定不演的排程：不再列成待演（存檔時才搬冷檔）；★L1186 未存的 beat:／cal_note: 也先套上
    pdone, pbeat, pnote = {}, {}, {}
    for n in sorted(pdelta):
        key = None
        for line in pdelta[n].split("\n"):
            if line.lstrip().startswith("#"):  # ★agy L1186 審：delta_stub 的提示註解不算
                continue
            m = re.match(r"^([a-z_]+[+\-]?):\s*(.*)$", line)
            if m:
                key, rest = m.group(1), re.sub(r"^\s*-\s+", "", m.group(2))
            elif key and line.strip():
                rest = re.sub(r"^\s*-\s+", "", line)
            else:
                continue
            if key in ("done", "drop"):
                for cid in re.findall(r"C\d+", rest):
                    pdone[cid] = "#%d %s" % (n, "已演" if key == "done" else "不演")
            elif key == "beat":
                mb = re.match(r"^(C\d+)[\s.]+(b\d+)", rest)
                if mb:
                    pbeat[(mb.group(1), mb.group(2))] = n
            elif key == "cal_note":
                mn = re.match(r"^(C\d+)\s*\|\s*(.+)$", rest)
                if mn:
                    pnote.setdefault(mn.group(1), []).append(("註 #%d 未存" % n, mn.group(2).strip()))
    cal = [c for c in cal if c["id"] not in pdone]
    done_beats = {}
    for cid, bid, l in gm.cal_beats_done():
        mm = re.search(r"\] (☑#\d+|不演)", l)
        done_beats.setdefault(cid, []).append("%s%s" % (bid, "(%s)" % mm.group(1).lstrip("☑") if mm else ""))
    for c in cal:
        c["beats"] = [(b, t) for b, t in c.get("beats", []) if (c["id"], b) not in pbeat]
        c["notes"] = c.get("notes", []) + pnote.get(c["id"], [])
        c["done_b"] = done_beats.get(c["id"], []) + ["%s(#%d 未存)" % (b, n) for (ci, b), n in pbeat.items() if ci == c["id"]]

    def block(c, full=True):
        """子行：full＝全展開（拍、註、守、參）；只印標題時給拍數；
        ★2026/12/07 Claude×agy：結束日還在兩週後的條目＝只印下一拍＋最近一條註＋守（另 N 拍用 cal.py show）。"""
        out = []
        if full and c.get("span") and (c["span"][1] - today).days > 14 and (len(c["beats"]) > 1 or len(c["notes"]) > 1):
            if c["beats"]:
                out.append("    [%s] %s" % c["beats"][0])
            if c["notes"]:
                out.append("    [%s] %s" % c["notes"][-1])
            out += ["    [守] %s" % t for t in c["guards"]]
            more = len(c["beats"]) - 1 + max(0, len(c["notes"]) - 1) + len(c["sees"])
            if more:
                out.append("    （另 %d 條拍／註／參，兩週內到期才全展開；cal.py show %s）" % (more, c["id"]))
            return out
        if not full:
            if c["beats"]:
                out.append("    （還有 %d 拍；cal.py show %s）" % (len(c["beats"]), c["id"]))
            return out
        if c["done_b"]:
            out.append("    已演：%s" % "、".join(c["done_b"]))
        out += ["    [%s] %s" % (b, t) for b, t in c["beats"]]
        out += ["    [%s] %s" % (tg, t) for tg, t in c["notes"]]
        out += ["    [守] %s" % t for t in c["guards"]]
        out += ["    [參] %s" % t for t in c["sees"]]
        return out
    near, longrun, month_wide, hard, overdue = [], [], [], [], []
    for c in cal:
        if not c["span"]:
            continue
        s, e, whole = c["span"]
        if e < today:
            overdue.append(c)
        elif whole and (s.year, s.month) in {(today.year, today.month), (end.year, end.month)}:
            month_wide.append(c)
        elif s <= end and (e - s).days > 14 and s < today:
            longrun.append(c)
        elif s <= end:
            near.append(c)
        elif c["kind"] == "硬" and s <= today + dt.timedelta(days=45):
            hard.append(c)
    sec("排程：%s～%s（10_calendar｜硬＝日期不動，軟＝方向；★預設每回最多推 1 條 C，不照表趕進度）" % (gm.fmt(today), gm.fmt(end)))
    print("（演完一拍：beat: C123 b1 | 摘要｜演到一半：cal_note: C123 | 進度｜全演完：done:；「已查」排程行提到卻沒記＝存檔擋，L1186）")
    if pdone:
        print("（未存回合已處理、不列：%s）" % "、".join("%s %s" % (k, v) for k, v in pdone.items()))
    for c in sorted(near, key=lambda c: c["span"][0]):
        s = c["span"][0]
        w = "（%s）" % gm.wd(s) if re.match(r"^(\d{4}/)?\d{1,2}/\d{1,2}$", c["when"]) else ""
        print("- [%s]%s %s%s | %s | %s | %s" % (c["id"], "〔待搬回〕" if c.get("source") == "future" else "", c["when"], w, c["kind"], c["text"], c["refs"]))
        if c["children"] or c["notes"] or c["done_b"]:
            print("\n".join(block(c)))
        try:
            import reaction_lint
            whole = "\n".join([c["text"]] + [t for _, t in c.get("beats", [])] + [t for _, t in c.get("notes", [])])
            for _, frag in reaction_lint.ellery_preset(whole)[:1]:
                print("    ★[玩家主權] 這條好像替 Ellery 寫死反應：「%s」→ 演時給玩家選（L1194）" % frag)
        except Exception:
            pass
    soon = gm.seed_deadlines_soon(gm.read("12_seeds.md"), today, [c["id"] for c in near + month_wide + longrun])
    if soon:
        if not a.v1:
            print("— ★種子期限快到（10 天內或綁近期排程；防漏提醒）—")
            # L1497：原本只印前 10 條、照檔案順序 → 新種子會被切掉。改成有日期的照日期先印，切掉幾條要講
            soon = sorted(soon, key=lambda x: (0, tuple(int(n) for n in re.findall(r"\d+", x[1])[-2:])) if re.match(r"^[\d/]+$", x[1]) else (1, ()))
            for sid, dl, s in soon[:16]:
                print("- 種%s〔%s〕%s" % (sid, dl, gm.clip(s, 72)))
            if len(soon) > 16:
                print("（還有 %d 條沒印：種%s）" % (len(soon) - 16, "、".join(x[0] for x in soon[16:])))
        else:
            print("— ★種子期限快到（10 天內，或綁的排程已在近期；演那場時一起帶）—")
            for sid, dl, s in soon:
                print("- 種%s〔期限：%s〕%s" % (sid, dl, s))
    big = [c["id"] for c in near if c["kind"] == "硬" or len(c.get("beats", [])) >= 3]
    if big:
        print("（重頭戲演前跑 `python3 -X utf8 -I doc/cal.py pack %s`）" % big[0])
    if longrun:
        print("— 進行中的長區間（要演該條再跑 cal.py show C###）—")
        for c in sorted(longrun, key=lambda c: c["span"][1]):
            left = (c["span"][1] - today).days
            tip = "｜★快到期（%s）" % gm.fmt(c["span"][1]) if left <= 14 else ""
            if not a.v1:
                nxt_b = (" → 下拍：" + gm.clip(c["beats"][0][1], 60)) if c["beats"] else ""
                print("- [%s] %s | %s%s%s" % (c["id"], c["when"], gm.clip(c["text"], 65), nxt_b, tip))
            else:
                print("- [%s] %s | %s | %s | %s%s" % (c["id"], c["when"], c["kind"], c["text"], c["refs"], tip))
                if c["children"] or c["notes"] or c["done_b"]:
                    print("\n".join(block(c)))
    if month_wide:
        print("— 這個月哪天都可以 —")
        for c in month_wide:
            if not a.v1:
                print("- [%s] %s | %s%s" % (c["id"], c["when"], gm.clip(c["text"], 75),
                                            (" → 下拍：" + gm.clip(c["beats"][0][1], 60)) if c["beats"] else ""))
            else:
                print("- [%s] %s | %s | %s | %s" % (c["id"], c["when"], c["kind"], c["text"], c["refs"]))
                if c["children"] or c["notes"] or c["done_b"]:
                    print("\n".join(block(c)))
    if overdue:
        print("— ★過了日期還沒演（軟的可補，drop 先問玩家）—")
        for c in overdue:
            print("- [%s] %s | %s | %s" % (c["id"], c["when"], c["kind"], gm.clip(c["text"], 90)))
            if a.v1 and (c["children"] or c["notes"] or c["done_b"]):
                print("\n".join(block(c)))
            elif c["beats"]:  # L2069：過了日期還有沒演的拍＝印出來（以前只剩標題，第二天的戲會不見）
                print("\n".join("    [%s] %s" % (b, gm.clip(t, 160)) for b, t in c["beats"]))
    if hard:
        print("— 之後 45 天內的硬節點 —")
        for c in sorted(hard, key=lambda c: c["span"][0]):
            w = "（%s）" % gm.wd(c["span"][0]) if re.match(r"^(\d{4}/)?\d{1,2}/\d{1,2}$", c["when"]) else ""
            print("- [%s] %s%s %s" % (c["id"], c["when"], w, gm.clip(c["text"], 60)))
            if a.v1 and c["beats"]:
                print("\n".join(block(c, full=False)))
    # 近三回合都在消排程 → 提醒留一點呼吸空間給排程外小插曲（L601）
    cdone_t = gm.read("cold/calendar_done.md") if gm.exists("cold/calendar_done.md") else ""
    recent_cal_rounds = set()
    for rnum in range(max(1, last - 2), last + 1):
        if re.search(r"☑[^\n]*#%d\b" % rnum, cdone_t) or any(v.startswith("#%d 已演" % rnum) for v in pdone.values()):
            recent_cal_rounds.add(rnum)
    if len(recent_cal_rounds) >= 2:
        print("★節奏留白提醒：最近三回合有 %d 回都在消必演排程 → 這回合可放心留半場給排程外的小插曲／即興日常（別讓硬節點過期即可）。" % len(recent_cal_rounds))
    postwar_day(today, near + longrun)
    # ★2.0：無劇透「近期看點」素材（可直接整理成 3–5 行貼在待選下方，防漏劇情兼輔助決定細演或快轉）
    def _clean_tag(txt):
        m_t = re.search(r"【([^】]+)】", txt)
        s = m_t.group(1) if m_t else txt.split("：", 1)[0].split("｜", 1)[0]
        s = re.sub(r"[（(][^）)]*(?:L\d+|C\d+|種\d+|#\d+|原\s*C\d+)[^）)]*[）)]", "", s)
        s = re.sub(r"\s*[｜|].*$", "", s).strip()
        return gm.clip(s, 40)
    prev_items = []
    for c in sorted(near, key=lambda x: x["span"][0])[:6]:
        tag = _clean_tag(c["text"])
        if not tag or tag in ("留白", "配角換寫法"):
            continue
        w = "（%s）" % gm.wd(c["span"][0]) if re.match(r"^(\d{4}/)?\d{1,2}/\d{1,2}$", c["when"]) else ""
        prev_items.append("· %s%s：%s（%s）" % (c["when"], w, tag, "硬" if c["kind"] == "硬" else "軟"))
    if longrun:
        ltgs = [_clean_tag(c["text"]) for c in longrun if _clean_tag(c["text"]) not in ("留白", "配角換寫法")]
        if ltgs:
            prev_items.append("· 進行中：" + "｜".join(ltgs[:4]))
    if prev_items:
        sec("近期看點素材（2.0｜去編號去劇透，交稿時挑 3–5 行附在待選下，過渡期可提供快轉出口）")
        print("\n".join(prev_items))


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

    # ---------- 防漏雷達（2.1 輕量版，~1 KB，不讓女寢／信件／長線空窗） ----------
    lines, rs = gm.rounds(pending=True)
    if not a.v1:
        radar = []
        recent30 = rs[-30:]
        def _last_hit(pat):
            for n_, h_, i_, j_ in reversed(recent30):
                if re.search(pat, h_ + "\n" + "\n".join(lines[i_+1:j_])):
                    return n_
            return None
        for label, pat, th in (
            ("史院女寢", r"史萊哲林[^。\n]{0,8}女(?:生)?寢室|史院女寢", 10),
            ("Solène／家書", r"Solène|真澄[^。\n]{0,12}信|家書", 16),
            ("Astoria", r"Astoria", 10),
        ):
            lh = _last_hit(pat)
            gap = (last - lh) if lh else 30
            if gap >= th:
                radar.append("· %s：已隔 %s 回（上次 %s）" % (label, "30+" if not lh else gap, ("#%d" % lh) if lh else "很久以前"))
        import threads as _thr
        _od = _thr.overdue(lines, rs, today=today)
        if _od:
            radar.append("· 到期長線（選用背景）：" + "、".join(x[0] for x in _od[:6]))
        if radar:
            sec("防漏雷達（2.1｜只列久未演的區塊與到期長線，不硬塞但別遺忘）")
            print("\n".join(radar))
    if a.v1:
        # L1121：長線鋪陳（14_threads）＋話題池多久沒用——沒日期的線不在排程裡，不提醒就會漏
        import threads as _thr
        _od = _thr.overdue(lines, rs, today=today)
        _tu, _tg = _thr.topic_gap(gm.read("07_pools.md"), pdelta, last)
        if _od or _tg is None or _tg >= _thr.TOPIC_GAP:
            sec("長線該鋪了（14_threads｜到期的讓它在背景出現一下，不必整場；話題池場景對到就用）")
            if _tg is None or _tg >= _thr.TOPIC_GAP:
                print("- 話題池（07_pools 二～七）：%s → 這回合場景對得上就用一條，delta 寫 topic:" % ("從沒用過" if _tu is None else "上次 #%d，隔 %d 回" % (_tu, _tg)))
            for name, every, h, gap, nxt in _od:
                print("- %s（每 %d 回）：%s｜%s" % (name, every, "還沒出現過" if h is None else "上次 #%d，隔 %d 回" % (h, gap), nxt))
            summary_lines.append("長線該鋪：%s" % "、".join(([] if (_tg is not None and _tg < _thr.TOPIC_GAP) else ["話題池"]) + [x[0] for x in _od][:6]))
        sec("節奏提醒（最後回合 #%d）" % last)
        lastval = dict(re.findall(r"^@上次 (.+?): (.*)$", state, re.M))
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
                elif not (m.group(1) == "ida" and m.group(2).strip().startswith("無")):
                    lastval["意外" if m.group(1) == "accident" else "Ida出手"] = "#%d %s（未存）" % (n, gm.clip(m.group(2), 40))
        due_hot = [pn for pn in (news_due(sec10, today, n=0) if today else [])]
        if due_hot:
            print("時事日期到了（過了就沒了；這幾天找空檔帶一句，寫「回收 C」的一定要用）：")
            for pn in due_hot:
                print("  · " + gm.clip(pn, 140 if "回收 C" in pn else 95))
        for key, val in lastval.items():
            m = re.search(r"#(\d+)", val)
            gap = last - int(m.group(1)) if m else None
            flag = ""
            if key in DUE and gap is not None and gap + 1 >= DUE[key]:
                flag = "  ← ★這回合該有了（門檻 %d 回合）" % DUE[key]
            print("%s：%s（隔 %s 回合）%s" % (key, val, gap, flag))
            if key == "時事" and gap is not None and gap + 1 >= DUE.get("時事", 4):
                news_cands, term_news, in_term_sec = [], [], False
                sy_lo, sy_hi = (gm.YEAR_START, 9), (gm.YEAR_START + 1, 6)
                for l in sec10.split("\n"):
                    if l.startswith("### "):
                        rg = news_sec_range(l)
                        in_term_sec = bool(rg) and not ((rg[2], rg[3]) < sy_lo or (rg[0], rg[1]) > sy_hi)
                    elif re.match(r"^\d+\.\s*〔", l.strip()) and "☑" not in l:
                        news_cands.append(l.strip())
                        if in_term_sec or "長線" in l:
                            term_news.append(l.strip())
                if cur_mode == "學期":
                    news_cands = term_news or news_cands
                ys = gm.YEAR_START
                grade = "一二三四五六七"[min(max(gm.CUR_YEAR, 1), 7) - 1] + "年級"
                soc_keys = tuple("%d/%d" % (ys, mo) for mo in (9, 10, 11, 12)) + ("%d/" % (ys + 1), grade)
                soc_sec = section_of(pools_t, "十之四、純血名門・社交版")
                soc_cands = [l.strip() for l in soc_sec.split("\n")
                             if l.startswith("|") and any(k in l for k in soc_keys) and "☑" not in l]
                picks_n = [pn for pn in (news_due(sec10, today) if today else []) if not pn.startswith("【日期到了】")]
                rest = [l for l in news_cands if not any(l in p for p in picks_n)]
                if len(picks_n) < 2 and rest:
                    picks_n += random.sample(rest, min(2 - len(picks_n), len(rest)))
                picks_s = random.sample(soc_cands, min(1, len(soc_cands))) if soc_cands else []
                if picks_n or picks_s:
                    print("  【隨機時事／社交參考（不硬塞，亦可現場自由發想）】")
                    for pn in picks_n:
                        print("    · " + gm.clip(pn, 95))
                    for ps in picks_s:
                        print("    · 社交：" + gm.clip(ps, 95))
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
            print(gm.clip(head, 160))
        try:
            import reaction_lint
            _txt = [(n, "\n".join(lines[i + 1:j])) for n, head, i, j in rs[-25:]]
            sec("反應標記（同一人這回換別類，L1027）")
            _cast = [x.strip() for x in a.cast.split(",") if x.strip()] or ["Idalie"]
            _rc = reaction_lint.recent_by_cast(_txt, _cast)
            print("最近兩次出場：" + ("｜".join(_rc) if _rc else "（無標記）"))
            _hot, _new = reaction_lint.health_report(_txt[-20:])
            if _hot:
                print("近 20 回合偏食（這人這類用太多，這回避開）：" + "｜".join(_hot))
            if _new:
                print("近 20 回合反覆出現、詞表沒收的短句（是套版就加進 reaction_lint.MARKERS）：" + "、".join(_new))
        except Exception as e:
            print("[反應標記] 讀取失敗：%s" % e)
        if a.cast.strip():
            try:
                import facets
                sec("面向輪替（13_facets｜挑「可用」的；delta 寫 facet:、shape:）")
                _fn = gm.last_saved() + 1 + len(gm.pending_rounds())
                _fl = facets.brief_lines([x.strip() for x in a.cast.split(",") if x.strip()], _fn, gm.game_date())
                _side = {gm.canon_name(x.strip()) for x in a.side.split(",") if x.strip()}
                if _side:
                    _keep, _cur_side = [], False
                    for _l in _fl:
                        if _l.startswith("■"):
                            _cur_side = gm.canon_name(_l[1:].strip().split("（")[0].strip()) in _side
                            _keep.append(_l)
                        elif not _cur_side:
                            _keep.append(_l)
                        elif _l.strip().startswith(("可用", "冷卻")):
                            _keep.append(gm.clip(_l, 140))
                    _fl = _keep
                print("\n".join(_fl))
            except Exception as e:
                print("[面向輪替] 讀取失敗：%s" % e)

    cast = list(dict.fromkeys(gm.canon_name(x) for x in a.cast.split(",") if x.strip()))
    side_set = {gm.canon_name(x.strip()) for x in a.side.split(",") if x.strip()}
    if near or overdue:
        summary_lines.append("近期排程：%s" % "、".join("[%s]%s" % (c["id"], c["when"]) for c in (overdue + near)[:6]))
    if not a.no_roll:
        sec("抽（roll_round.py）")
        need_ida = a.ida or ("Idalie" in cast) or (a.pov == "Idalie")
        cmd = [sys.executable, "-X", "utf8", "-I", gm.path("roll_round.py")] + (["--ida"] if need_ida else [])
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").stdout
        k = out.find("== 隨機中大型變局")
        if k < 0:
            k = out.find("== 意外")
        rolled = out[k:].rstrip() if k >= 0 else out.rstrip()
        print(rolled)
        # 讀取同回合已鎖定的變局收據（防重跑 brief 洗掉已觸發的 W#；--reroll 可強制重抽）
        target_r = last + 1
        prev_trig = None
        if not a.reroll:
            for rcp in gm.roll_receipt_paths():
                if os.path.isfile(rcp):
                    try:
                        mr = re.search(r"target_round=(\d+)\|status=TRIGGERED:(W\d+)", open(rcp, encoding="utf-8").read())
                        if mr and int(mr.group(1)) == target_r:
                            prev_trig = mr.group(2)
                            break
                    except OSError:
                        pass
        m_wc = re.search(r"★★★ 觸發隨機變局[^\n]*：(W\d+)", rolled)
        if prev_trig:
            print("★沿用本回（#%d）已觸發鎖定之隨機變局（防重跑洗掉；加 --reroll 才重抽）：%s（見 07_pools 八之二）" % (target_r, prev_trig))
            summary_lines.append("變局（沿用鎖定）：%s" % prev_trig)
            wc_status = "TRIGGERED:" + prev_trig
        elif m_wc:
            summary_lines.append("變局：" + gm.clip(m_wc.group(0), 90))
            wc_status = "TRIGGERED:" + m_wc.group(1)
        elif "冷卻中（上次變局" in rolled:
            wc_status = "COOLDOWN"
        else:
            wc_status = "MISS"
        # --last 純查進度（未帶 --cast）不覆寫既有收據，避免查核時洗掉本回抽籤結果
        if not (a.last and not a.cast and prev_trig):
            for rcp in gm.roll_receipt_paths():
                try:
                    os.makedirs(os.path.dirname(os.path.abspath(rcp)), exist_ok=True)
                    with open(rcp, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write("target_round=%d|status=%s\n" % (target_r, wc_status))
                except OSError:
                    pass
        m_acc = re.search(r"抽到：([^\n]+)", rolled)
        if m_acc:
            summary_lines.append("意外：" + gm.clip(m_acc.group(1), 80))

    # ---------- 在場的人 ----------
    if cast:
        summary_lines.append("在場人（POV=%s）：%s" % (a.pov, "、".join(cast)))
        now = gm.read("11_now.md")
        reg = gm.read("02_registry.md")
        sec("在場的人：近況（11_now）")
        m = re.search(r"^## 一、.*?\n(.*?)^## 二", now, re.M | re.S)
        if m and ("Idalie" in cast):
            for l in m.group(1).strip().split("\n"):
                print(l)  # 11_now〈一〉整行（原截 240）
        cast_set = set(cast)
        found_now = set()
        for line in section_of(now, "二、這陣子").split("\n"):
            hm = re.match(r"^- \*\*(.+?)\*\*", line)
            if not hm:
                continue
            rname = hm.group(1).strip()
            rcanon = gm.canon_name(rname)
            if rcanon in cast_set or any(c == rname or (len(c) >= 2 and c in rname) for c in cast) or "想做的" in rname:
                if rcanon in side_set:
                    line = gm.clip(re.sub(r"｜（更早：.*$", "", line), 150)
                elif a.lean:
                    line = re.sub(r"｜（更早：.*$", "", line)
                print(line)  # 11_now〈二〉整行（原截 200＝38 列被切；人物卡寫「這一場怎麼反應看這裡」）
                found_now.add(rcanon)
        # 2026/12/20：11_now 沒有列的人 → 去 cold/now_log〈休眠列〉撈（超過 45 天沒新近況的人搬過去了）
        nl_txt = gm.read("cold/now_log.md") if gm.exists("cold/now_log.md") else ""
        if "\n## 休眠列" in nl_txt:
            dseg = nl_txt.split("\n## 休眠列", 1)[1].split("\n## 擠出紀錄", 1)[0]
            for c in cast:
                cc = gm.canon_name(c)
                if cc in found_now:
                    continue
                for dl in dseg.split("\n"):
                    dm = re.match(r"^- \*\*(.+?)\*\*（休眠｜最後 (\d{1,2}/\d{1,2})｜.*?搬）[：:](.*)$", dl)
                    if dm and (dm.group(1).strip() == cc or gm.canon_name(dm.group(1).strip()) == cc):
                        body = dm.group(3)
                        if cc in side_set:
                            body = gm.clip(re.sub(r"｜（更早：.*$", "", body), 150)
                        elif a.lean:
                            body = re.sub(r"｜（更早：.*$", "", body)
                        print("- **%s**（休眠，最後 %s｜久沒出場，接著寫要交代這段時間）：%s" % (dm.group(1).strip(), dm.group(2), body))
                        found_now.add(cc)
                        break
        sec("在場的人：最近知情（最近 %d 回合）" % (2 if not a.v1 else 4))
        kn_lines = [l for l in section_of(now, "三、最近知情").split("\n") if l.startswith("- **#")][:(2 if not a.v1 else 4)]
        for line in kn_lines:
            tag = line.split("：", 1)[0]
            frs = [f for f in line.split("｜") if any(c in f or (c == "Idalie" and "Ida" in f) for c in cast) or "Ellery" in f]
            if frs:
                print(tag + "：" + "｜".join(f.split("：", 1)[-1] if f.startswith("- **#") else f for f in frs))  # 原截 200
        sec("在場的人：長期知情表（主視角：%s｜所有在場人的盲區＋未公開私密列）" % a.pov)
        pov_name = gm.canon_name(a.pov)
        pov_blind, other_blind, cast_rows = [], [], []
        all_cast_keys = []
        for c in cast + [pov_name]:
            all_cast_keys.extend(gm.REGISTRY_KEYS.get(c, [c]))
            if c == "Idalie":
                all_cast_keys.append("Ida")
        all_cast_keys = list(dict.fromkeys(all_cast_keys))
        pov_keys = list(dict.fromkeys(gm.REGISTRY_KEYS.get(pov_name, [pov_name]) + (["Ida"] if pov_name == "Idalie" else [])))
        for line in section_of(now, "四、長期知情表").split("\n"):
            if not line.startswith("|") or line.startswith("|---") or line.startswith("| 事實"):
                continue
            cells = line.split("|")
            if len(cells) < 4:
                continue
            c_know, c_unk = cells[2].strip(), cells[3].strip()
            no_blind_left = c_unk in ("—", "-", "無", "")
            is_pov_blind = any(k in c_unk for k in pov_keys)
            # ★L1412：只印跟在場「其他人」有關的 POV 盲區（只提到 POV 自己的列＝在場沒人能說溜，不印）
            touches_cast = any(k in line for k in all_cast_keys if k not in pov_keys)
            if is_pov_blind and touches_cast:
                pov_blind.append(line)
                continue
            other_keys = [k for k in all_cast_keys if k not in pov_keys]
            if any(k in c_unk for k in other_keys):
                other_blind.append(line)
                continue
            # 已無盲區或全校皆知之舊年列不重複傾倒，只留仍在場相關且仍有盲區的私密列
            if not no_blind_left and "全校" not in c_know and any(k in line for k in other_keys):
                cast_rows.append(line)
        def _know_row(row):
            cs = row.split("|")
            if len(cs) < 4:
                return row
            if not a.v1:
                return "| %s | 知：%s | ★不知：%s |" % (gm.clip(cs[1].strip(), 55), gm.clip(cs[2].strip(), 40), cs[3].strip())
            return "| %s | 知道：%s | ★不知道：%s |" % (gm.clip(cs[1].strip(), 90), gm.clip(cs[2].strip(), 70), cs[3].strip())

        def _know_block(rows, cap):
            for row in rows[:cap]:
                print(_know_row(row))
            if len(rows) > cap:  # 不默默丟：沒印全文的也列出事實名稱，要用就 q.py 查
                print("  （另有 %d 列只列名稱，要用先 q.py 查：%s）" % (
                    len(rows) - cap, "；".join(gm.clip(r.split("|")[1].strip(), 30) for r in rows[cap:])))

        if pov_blind:
            print("【POV 護欄｜%s 不知道（玩家看過也不能露口風）】" % pov_name)
            _know_block(pov_blind, 6 if not a.v1 else 8)
        if other_blind:
            print("【同場其他人不知道（別讓他們脫口講出或假裝知道）】")
            _know_block(other_blind, 5 if not a.v1 else 8)
        if cast_rows and a.v1:
            _know_block(cast_rows, 2)
        sec("在場的人：人物卡與稱呼（02_registry｜自動換算 %d–%d 學年年級）" % (gm.YEAR_START, gm.YEAR_START + 1))
        def _grade_hint(line):
            m_en = re.search(r"(19[89]\d)\s*入學", line)
            return (" 〔今年：%s〕" % gm.cohort_grade(int(m_en.group(1)))) if m_en else ""
        card_keys = []
        base_cast = cast + (["Ellery"] if (pov_name == "Ellery" and "Ellery" not in cast) else [])
        for c in base_cast:
            card_keys.extend(gm.REGISTRY_KEYS.get(c, [c]))
        card_keys = list(dict.fromkeys(card_keys))
        core_keys = []
        for c in base_cast:
            if c not in side_set:
                core_keys.extend(gm.REGISTRY_KEYS.get(c, [c]))
        def _is_side_label(label):
            return bool(side_set) and not any((len(k) >= 2 and (k == label or k in label or label in k)) for k in core_keys)
        NON_PERSON = {"外型", "杖", "頭髮", "香味", "經痛", "隨身", "身高", "房子", "人情", "立場",
                      "家裡", "鉤子", "寒假", "睡覺會打呼", "喃喃自語＝法文", "代理行的人（用法）", "群眾", "其他"}
        voice_sec = section_of(reg, "〇之四、人設語氣與對象切換表")
        # 預設僅印 〇人物卡＋〇之二稱呼＋〇之三升一年＋配角條列卡（加 --lore 才展開 一～七 長背景表），大幅瘦身防截斷
        core_card_text = "\n".join([
            section_of(reg, "〇、人物卡"),
            section_of(reg, "〇之二、稱呼表"),
            section_of(reg, "〇之三、升一年"),
        ])
        lore_text = reg.replace(voice_sec, "") if voice_sec else reg
        scan_tbl = lore_text if a.lore else core_card_text
        adult_keys = {"麥教授", "McGonagall", "Flitwick", "Snape", "Lupin", "海格", "Hagrid", "鄧不利多", "Dumbledore",
                      "媽", "Cordelia", "爸", "Julian", "Molly", "Arthur", "Pince", "Pomfrey", "Sprout"}
        want_adult_row = bool(set(card_keys) & adult_keys)
        # 〈〇、人物卡〉〈〇之二〉〈〇之三〉的列整列印（「事實（不能違反）」「他也會」「聲音」欄在 300 字後，截掉＝看不到）；
        # 只有 --lore 展開的一～七長背景表才截 300。簡報超過 7.5 KB 本來就自動寫進 _pending/brief.md，不會被終端截斷。
        core_rows = set(core_card_text.split("\n"))
        printed_labels = set()
        for line in scan_tbl.split("\n"):
            hm = re.match(r"^\| ★*\*\*?(.+?)\*\*?\s*\|", line)
            if not hm:
                continue
            label = hm.group(1).strip()
            if label in NON_PERSON or label in ("人", "叫 →", "欄"):
                continue
            shown = line if line in core_rows else gm.clip(line, 220 if not a.v1 else 300)  # 2026/12/29：2.0 曾截 240＝Idalie 的事實、聲音欄看不到（玩家 11/30 定整列印）
            if label == "大人":
                if want_adult_row:
                    print(shown)
                    printed_labels.add("大人")
                continue
            if any((len(k) >= 2 and (k == label or k in label or label in k)) for k in card_keys):
                print((gm.clip(shown, 200) if _is_side_label(label) else shown) + _grade_hint(line))
                printed_labels.add(label)
        # 若有主要配角在 〇、人物卡 沒有列（如家族／歐陸／代理行角色：Astoria, Hélène, Edmund, Sam, Graham, Linda, Solène, 真澄, Aurélien, Odile, Hollis, Garnier, Pipeau 等），補印其在 一～七 的核心列（限長 300 字）
        missing_cards = [c for c in cast if c not in ("Ellery", "Idalie") and not any(
            any(k in pl or pl in k for k in gm.REGISTRY_KEYS.get(c, [c]) if len(k) >= 2)
            for pl in printed_labels if pl != "大人"
        )]
        if missing_cards and not a.lore:
            m_keys = [k for c in missing_cards for k in gm.REGISTRY_KEYS.get(c, [c])]
            got_m = {}
            for line in lore_text.split("\n"):
                hm = re.match(r"^\| ★*\*\*(.+?)\*\*", line)
                if not hm:
                    continue
                label = hm.group(1).strip()
                if label in NON_PERSON or label == "大人":
                    continue
                for k in m_keys:
                    if len(k) >= 2 and (k == label or k in label):
                        if got_m.get(k, 0) < 1:
                            # 不在〈〇、人物卡〉的人（Julian、Cordelia、真澄、Aurélien…）這列就是他的人物卡 → 整列印（原截 300，真澄 1989 字只剩 15%）
                            print((gm.clip(line, 200) if _is_side_label(label) else line) + _grade_hint(line))
                            got_m[k] = 1
                        break
        # 配角條列格式（- ★**Lisa Turpin**：… 或 〇之三／九 名冊裡的 Agnes／Lupin 等）
        minor = [c for c in cast if c not in ("Ellery", "Idalie")]
        got = {}
        for line in lore_text.split("\n"):
            hm = re.match(r"^- ★*\*\*(.+?)\*\*", line)
            if not hm:
                continue
            for c in minor:
                keys_c = gm.REGISTRY_KEYS.get(c, [c])
                if any(k in hm.group(1) for k in keys_c if len(k) >= 2) or any(
                    k in line for k in keys_c if c in ("Lupin", "Agnes", "Wood", "Hilliard") and len(k) >= 2
                ):
                    if got.get(c, 0) < 2:
                        got[c] = got.get(c, 0) + 1
                        print((gm.clip(line, 200) if c in side_set else line) + _grade_hint(line))  # 配角條列＝只有條列卡的配角（Lisa 等）的人物卡 → 整列印（原截 340）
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
                hit = any((len(k) >= 2 and (k == label or k in label or label in k)) for k in (core_keys if side_set else card_keys))
                if not hit and label == "師長與級長" and (set(core_keys if side_set else card_keys) & staff_keys):
                    hit = True
                if hit:
                    v_rows.append(line)
            if v_rows:
                sec("在場的人：語氣與對象切換（02_registry 〇之四｜按人設×年紀×對象切，不混為一談）")
                for r in v_rows:
                    print(r)
        # L2140：〈〇之五、動作舉止〉每回輪兩個（整列印會每回都用、也會被瘦身截掉）
        mv = []
        for line in section_of(reg, "〇之五、動作舉止").split("\n"):
            hm = re.match(r"^\| \*\*(.+?)\*\* \| (.+) \|\s*$", line)
            if not hm or hm.group(1) not in cast or hm.group(1) in side_set:
                continue
            items = [x.strip() for x in hm.group(2).split("｜") if x.strip()]
            k = 2 * (last + len(gm.pending_rounds()))
            mv += ["- %s：%s" % (hm.group(1), items[(k + i) % len(items)]) for i in range(min(2, len(items)))]
        if mv:
            sec("在場的人：動作舉止（02_registry 〇之五｜輪到這兩個；大約五回用一個，不合就不用）")
            print("\n".join(mv))
        # L2143：〈〇之六、各人記得什麼〉只印在場的人
        mem = []
        for line in section_of(reg, "〇之六、各人記得什麼").split("\n"):
            hm = re.match(r"^\| \*\*(.+?)\*\* \| (.+?) \| (.+?) \|\s*$", line)
            if hm and hm.group(1) in cast and hm.group(1) not in side_set:
                mem.append("- %s：一定記得＝%s｜只有大概＝%s" % hm.groups())
        if mem:
            sec("在場的人：記得什麼（02_registry 〇之六；看這件事對他重不重要，是傾向不是規定，不故意演記錯）")
            print("\n".join(mem))
        # L619：依在場人自動附帶 1–3 行「出身與場域常識提醒」（單一來源見 01_world 七之二），不膨脹規則、不排擠他項
        c_all = set(card_keys)
        bg_hints = []
        if c_all & {"Idalie", "Daphne", "Astoria", "真澄", "東雲真澄", "Aurélien", "Hélène", "Edmund",
                    "Draco", "Pansy", "Lucius", "Narcissa", "Odile", "Hollis", "Garnier", "Solène", "Armand", "Ernie"}:
            bg_hints.append("- 【純血宅／純血巫師】小精靈與魔法家務、油燈蠟燭、貓頭鷹呼嚕網；無電器耗材／開關插頭／麻瓜郵局公車與名牌衣價直覺（Ida 僅知卡帶幾鎊）。")
        if c_all & {"Julian", "Cordelia", "爸", "媽", "Roz", "Rosalind", "Pemberton"}:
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
        if a.v1 and (c_all & {"Idalie", "Ida"}):
            print("\n【Idalie 交往半年後本性與冷靜實利暗面守門（02 二｜L643｜忌寫成永遠討喜的完美女友，亦忌說教／嘴賤小氣／灑狗血）】")
            print("- 核心：她可以當不灑狗血的壞人——為達目的可不動聲色放棄原則或籌碼（拿軟肋交易、先斬後奏調度身邊人、對摯友面不改色撒完美謊），且不覺得自己錯。日常低調滲出 0–1 條：極淡冷抽離與雙標、平靜潑冷水評分、只露手段結果不炫耀、很少道歉（只為小事、一學期一兩次、講得很短不解釋；大事用做的代替，L1414、L1416）；不急著同回合發糖圓場。")
        if a.v1:
            sec("在場的人：最近出場（同樣的動作／說法／互動類型別再用）")
            lines_l, rs_l = gm.rounds(pending=True)
            for c in minor:
                keys = list(dict.fromkeys(gm.REGISTRY_KEYS.get(c, [c]) + [k for k in re.split(r"[、／]", c) if k]))
                hits = []
                for n, head, i, j in reversed(rs_l):
                    body = lines_l[i + 1:j]
                    cut = next((x for x, l in enumerate(body) if l.startswith("▶待選")), len(body))
                    found = [l.strip() for l in body[:cut] if any(k in l for k in keys) and l.strip()]
                    if found:
                        hits.append("#%d：%s" % (n, gm.clip(found[0], 55)))
                    if len(hits) >= 2:
                        break
                print("- %s｜%s" % (c, "｜".join(hits) if hits else "（最近沒出場）"))
            sec("玩家回饋裡提到他們的話（cold/feedback_log，最新在前，最多 3 句）")
            fb = gm.read("cold/feedback_log.md").split("\n")
            hits = []
            for line in reversed(fb):
                if not line.startswith("- "):
                    continue
                tag = line[2:].split("：", 1)[0]
                for f in line.split("｜"):
                    if any(c in f or (c == "Idalie" and "Ida" in f) for c in cast if c != "Ellery"):
                        hits.append("%s｜%s" % (gm.clip(tag, 20), f.split("：", 1)[-1] if f.startswith("- ") else f))
            for h in hits[:3]:
                print("- " + h)
            topics = suggest_topics(pools_t, pdelta, cur_mode, cast, pov_name)
            if topics:
                sec("順手話題參考（07_pools 未演｜氣氛合就融進聊天，不合略過、絕不硬塞；演了在 delta 寫 topic: 唯一關鍵字）")
                for label, mode_tag, done_cnt, tot_cnt, picks in topics:
                    print("【%s｜%s已演 %d/%d 條】" % (label, mode_tag, done_cnt, tot_cnt))
                    if picks:
                        for p in picks:
                            print("  - " + gm.clip(p, 200))
                    else:
                        print("  （本池未演條目已全部消化，可補新素材）")

    if a.last:
        n, head, i, j = rs[-1]
        sec("最後一回合全文 #%d" % n)
        print("\n".join(lines[i:j]).rstrip())
    if a.sample != "none" and (a.sample != "auto" or cast):
        print_voice_sample(a.sample, cast, a.pov, cur_mode, has_mail=bool(mails))
    elif not a.v1 and cast:
        st_txt = gm.read("style.md")
        ms = re.findall(r"### 範文[一二三四].*?(?=\n### 範文|\n---|\Z)", st_txt, re.S)
        if ms:
            pick = random.choice(ms).strip().splitlines()
            sec("語感調音叉（動筆前瞄 10 秒：抓這種乾淨台灣白話，別滑回簡中網文／陸劇說話語構）")
            print("\n".join(pick[:14]))
            m_syn = re.search(r"-\s+\*\*去陸劇／中國網文「說話語構」.*?(?=\n   -\s+人名|\Z)", st_txt, re.S)
            if m_syn:
                print("\n" + m_syn.group(0).strip())
    print("\n（查證：python -X utf8 -I doc/q.py 關鍵字 ／ L428 ／ 種433 ／ C045 ／ #498｜Idalie 側簡報加 --pov Idalie）")
    if a.rules:
        print_core_rules()
    if a.v1:
        import secrets
        print("\n[BRIEF_END: %s]（讀到這行才算整檔讀完；已查必抄此碼）" % secrets.token_hex(2).upper())


SAMPLES = {
    "letter": ("05_log_y2.md", 27138, 27160, "#404 Idalie 書信原聲範本"),
    "family": ("05_log_y2.md", 22830, 22890, "#395 劍橋家庭與鄰居白描"),
    "greengrass": ("05_log_y2.md", 1790, 1845, "#235 Greengrass 家與騎馬白描"),
    "london_home": ("05_log_y2.md", 28028, 28103, "#408 倫敦 de Valombre 家平實白描"),
    "school": ("05_log_y2.md", 118456, 118514, "#649 群戲短對白與平實口氣"),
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
        elif cset & {"爸", "媽", "Roz"}:
            kind = "family"
        elif cur_mode == "暑假":
            kind = "letter"
        else:
            kind = "school"
    picks = [kind]
    if not explicit and kind != "letter" and (has_mail or (cur_mode == "暑假" and ("Idalie" in set(cast) or pov == "Idalie"))):
        picks.append("letter")
    for k in picks:
        if k == "school" and not explicit:
            # ★2026/12/07 Claude×agy：重開時已整檔讀 style，每回重印範文一～五＋七（6 KB）＝雜訊 → 只留一行指路
            sec("語感對照（style 範文一～五：人在做事、講自己的事，回話接內容不拆台｜範文七＝#716 鋪陳）")
            print("（重開時已整檔讀過 style；這回要對照全文就加 --sample school）")
            continue
        if k == "school":
            # 2026/12/03 玩家：對白彼此反駁、離範文越來越遠 → 學期預設改印 style 範文一～五（人在講自己的事、不互相拆台），不再印 #649 搶話群戲
            st = gm.read("style.md")
            m = re.search(r"\*\*範文一.*?(?=\*\*範文六)", st, re.S)
            if m:
                sec("語感對照範本（style 範文一～五｜人在做事、講自己的事，回話是接內容不是拆台；抓手感、不抄句子）")
                print(m.group(0).strip())
                # 2026/12/03 玩家：#716 寫得非常好、以後參考這版鋪陳 → 一併印 style 範文七
                m7 = re.search(r"\*\*範文七.*?(?=\n---)", st, re.S)
                if m7:
                    sec("劇情鋪陳範本（style 範文七｜#716：意外從埋好的東西長出來、計畫講清楚、兩人多話、最後一句浪漫）")
                    print(m7.group(0).strip())
                continue
        fname, s_ln, e_ln, label = SAMPLES[k]
        if not gm.exists(fname):
            continue
        ls = gm.read(fname).split("\n")
        excerpt = "\n".join(ls[s_ln - 1:min(e_ln, len(ls))]).strip()
        if excerpt:
            sec("語感對照範本（%s｜動筆前掃一遍，抓平實白描、不抄句子）" % label)
            print(excerpt)


def core_rules_text():
    """2.0 精簡核心規則摘錄（給 rules_inject.py hook 用，單一來源：style.md 與 00_rules.md）。"""
    st = gm.read("style.md")
    rules = gm.read("00_rules.md")
    parts = []
    for head in ("一、核心文風", "二、對白火花與真實衝突"):
        body = section_of(st, head).strip()
        if body:
            parts.append("## " + head + "\n" + body)
    for head in ("一、戲劇核心與雙檔節奏", "二、不可妥協的硬紅線"):
        body = section_of(rules, head).strip()
        if body:
            parts.append("## " + head + "\n" + body)
    return "\n\n".join(parts)


def brief_rules_reminder():
    """精簡操作提醒（~1.5KB）：保留每回合關鍵守門防止長對話忘記，同時避免重複灌入 13KB 原文造成截斷；完整規則見 style.md 與 hook。"""
    return """- **動筆前兩問**：①在場每人的身分／職業／關係碰到當前局勢會有什麼真實第一反應？②有沒有「第一次／以前／誰做過」沒查證？
- **文風白描（L611/L622）**：皇冠譯本短句骨幹（旁白均句長 20–26 字、單段 ≤120 字、主詞優先是人、普通動詞看走說拿放坐）；行為先於台詞、放 1–2 筆短五感錨點；禁中國用語／譯製管家腔／網路詞／言情貴族腔／「直」字／數數報時／「不是X是Y」。
- **對白與書信（L612/L617/L620/L623）**：依人設×年紀×對象切口氣；排程引號句禁原樣硬塞；書信只抓 1–2 焦點、講完事實就停、不發誓不週報；不寫反駁三拍與字幕短句。
- **不死板與立體（L424/L447）**：抽到意外必演、骨架跟前三回至少兩項不同；配角有自己的事、會撲空拒答不太順；GM 自創動物不出貓優先用狗（L617）。
- **反應不套公式（L1027 硬規則，全文 00_rules 最優先② 7）**：先答三件（剛遇到什麼／手上身體在做什麼／這一刻想要什麼）；看上面〈反應標記〉換別類；「已查」寫反應：行（save.py 守門）。
- **面向輪替（2026/12/02 硬規則，00_rules 最優先② 9）**：看上面〈面向輪替〉挑可用的面向（優先「建議」）；delta 寫 facet:、shape:（save.py 守門）。
- **節奏彈性與去劇透（L647）**：節奏絕不鎖死（慢時一天可演數回、快時可一回跳數天，依場面密度伸縮）；待選只寫當下可做行動，禁洩露 C###／L###／種### 或未演結果；若 roll_round 觸發隱藏變局（W1–W4）優先演變局、絕不預告，且「已查」必附「變局：未觸發／冷卻中／已演 W#」供 check_draft 跨檔對帳。
- **場域與雙視角（L524/L608）**：純血宅無麻瓜電器與地址、Marlowe 家日常不用魔法（L605）；Ellery 段「她」＝Ida（首提寫名）、Idalie 段多女同場明確寫名；家書真澄末行日文、法文翻中文放〈〉。"""


def print_core_rules():
    sec("每回合必看：精煉守門提醒（完整條文與範文見 00_rules.md、style.md 與 hook）")
    print(brief_rules_reminder())


if __name__ == "__main__":
    main()
