# 存檔：把未存回合＋delta 一次寫進所有遊戲檔，寫完自己驗收。
# ★audit 兩行怎麼寫（原 00_rules〈每回合〉5，2026/12/07 搬來）：
#   `種子：` 逐段掃本回新承諾／約定、人情、得罪吃虧、謠言（走樣版進 `know`「【謠言】」）、換手物件、未完事件、初登場人 → 記成種子／排程／`edit` 或說明「不記，因為…」。新種子必附 `〔期限：C###／M/D／暑假／長線〕`，一次性小事寫 `11_now` 不開種子（L567）。
#   `手改：` 交代 `save.py` 未涵蓋的異動（無則寫「無」）：`02_registry`、`03_design`、`07_pools`（時事／社交版打 ☑）、`04_state`（`@模式`、`## 階段外顯`、常駐限制、`@梗`、等決定）、`11_now`〈四〉長期知情表（長期有效知情必進〈四〉，〈三〉僅留八回）、`10_calendar` 半程註記、`style`／`00_rules`。寄收信用 `mail+:`／`mail-:`；其餘改動一律寫成 `edit:`／`insert:` 隨存檔落地。
#
#   python -X utf8 -I doc/save.py --pending [--dry]       ★主要用法：存 doc/_pending/ 裡全部未存回合（每回合 N.md＋N.delta.md）
#   python -X utf8 -I doc/save.py --clear                 push 成功後：刪掉 _pending 裡已經存進 log 的回合
#   python -X utf8 -I doc/save.py <草稿.md> <delta.md> [--dry]   舊用法：一份草稿（可放好幾回合）＋一份 delta
#
# 回合全文：第一行是 `### #N ｜ M/D（週）時段・地點（摘要）…`，後面接 ▶玩家選、正文、▶待選、已查（跟 log 裡的樣子一樣）。
# delta（每一項都可省，除非另外註明；`key:` 後面接同一行，或下面幾行 `- `）：
#   state:        - 遊戲時間：1993/3/29（一）晚上 ／- 地點：… ／- 手上的事：… ／- 明天：… ／- 口袋：… ／- 他不知道：…  → 整段取代 04〈現在〉（★--pending 時最後一回合必填）
#   options:      1. … 2. …     → 取代 04〈待選〉；省略就從最後一回合的「▶待選」自動取；有寫就要跟正文一字不差
#   done: C002, C003          演完的排程（搬到 cold/calendar_done，標 ☑#N）
#   drop: C016                決定不演的排程（搬走，標「不演」）
#   move: C011 -> 4/5~        改日期（一行一個，用 `- `）
#   cal:          - 4/3 | 軟 | 內容 | 出處         新排程（自動編號）
#   beat:         - C948 b1 | 演了什麼（一句）     ★L1186 排程的一拍演完（子行 [b1] 搬 cold/calendar_done 記 [C948.b1] ☑#N）；只演一半別消，用 cal_note
#   cal_note:     - C215 | 內容                   ★L1186 演中長出的約定／進度 → 該條底下加子行「  [註 #N] 內容」（取代舊的 edit 接 ｜★#N）
#   now:          - Ellery：這回合的事（★只寫這回合；舊的由 save.py 自動接成「｜（更早：…）」、逐段去重、限長 650 字）
#                 （名字結尾是「想做的」或以「（」開頭的行＝清單，整行換掉、不接更早；★不准自己寫「（更早：」）
#   lesson:       - 魔法史=這堂講到哪（★2026/11/22，L567：回合標題提到某科上課，就一定要寫；沒上課寫「魔法史=無」）
#                 → 10_calendar〈各科進度〉的「@上課 科目: M/D（#N）內容」，brief.py 會印
#   rel: Ellery × Idalie 現在那一行的新內容
#   know: Ellery 不知道：…｜Ida 新知道：…          這回合的知情 → 11_now〈三〉（只留最近八回合，舊的進冷檔）
#                                                   ★會長期有效的知情，另外用 edit／insert 改 11_now〈四〉長期知情表
#   seeds:        - 新種子（自動編號）   close: 種432, 種440（收掉的種子）
#                 ★（L567）每條新種子要有〔期限：C192〕／〔期限：6/25〕／〔期限：暑假〕／〔期限：長線〕之類；一次性的事不開種子
#   ledger:       - 內容 | 1993-03-29 | 定案（未演） | 出處      新定案（自動給 L 編號、算星期）
#   ledger_done: L426, L371   演完的帳本列（搬到 cold/09_ledger_done）
#   count: 時事, 同時別處, 配角整場=雷院寢室, Idalie段, 琴房整場, 法文, 熄燈收尾      這回合有的就列
#   accident: 2 打岔（誰插了什麼；籽：種443）      ida: 用了哪一招（怎麼用）     news: 106, 117（時事池自動 ☑ #N）  topic: 唯一關鍵字（話題庫自動 ☑ #N）
#   pause+: 梗: 到何時      pause-: 梗            limit-: 常駐限制裡要刪掉的那一條的開頭幾個字（例：【冷戰】）
#   mail+: 寄出日｜寄→收｜管道｜預計M/D到｜摘要   mail-: 關鍵字（刪掉已寄達的 @在途信 那行）
#   feedback: 這段期間玩家的回饋（一行；通則另外手改 style.md／00_rules.md）
#   ★（2026/11/20）save.py 管不到的檔，一律用下面兩個鍵改，跟存檔一起落地（不要存完再手改）：
#   edit:   - 檔名 | 那一行裡唯一的一段字 => 接在行尾的字          （例：10_calendar.md | [C115] => ｜★#597 她托 Tracey 押了）
#           - 檔名 | 那一行裡唯一的一段字 ==> 整行換成這個
#   insert: - 檔名 | 錨點那一行裡唯一的一段字 => 插在錨點下一行的新行   （加表格列、常駐限制、@梗、等玩家決定、02 稱呼…）
#   tablecut: - 檔名 | 那一列裡唯一的一段字 => 小節名   ★L879：表格列超過 2000 字（表格不能換行）→ 最長那格搬到表格正下方〈小節名〉
#           （存檔若會新造成拆不掉的超長行＝不准存，錯誤訊息會直接給這行怎麼寫；帳本列則改開新 L）
#   facet:  - Michael=魔藥學, 迷信兆頭｜Ron=家裡     ★2026/12/02：這回合每個人用了 13_facets 的哪條面向（核心的人必填；冷卻中要用就寫「鍵!理由」）
#   facet+: - Michael=自｜長高｜袍子短了、膝蓋痛｜依據#698     新面向（當場加進池子、算用過）
#   conflict: 核心=A｜收場=講破藉口不講開      ★L1194 兩人有衝突才寫（13_facets〈衝突收場〉；同收場連兩次、核心連三次 A 擋）
#   shape:  收尾=動作, 出場=路過, 意外=他人衝突·事後被追問   結構輪替（13_facets〈結構〉；#697 起必填，無意外不寫意外）
#   audit:  - 種子：逐段掃過的結果（記成哪幾條；沒記的寫「不記，因為…」）
#           - 手改：02_registry／03_design／07_pools 時事／04 常駐限制、等玩家決定／11_now〈四〉／style、00_rules 各改了什麼，沒有就寫「無」
#           （--pending 時每回合的 delta 都要有這兩行，沒有就不存）
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

KNOWN = {"state", "options", "done", "drop", "move", "cal", "now", "rel", "know", "seeds", "close", "ledger",
         "ledger_done", "count", "accident", "wildcard", "ida", "news", "topic", "pause+", "pause-", "limit-", "mail+", "mail-", "feedback",
         "edit", "insert", "audit", "lesson", "tablecut", "facet", "facet+", "shape", "beat", "cal_note", "conflict", "lag"}
NO_EDIT = set(gm.LOGS)  # log 只能由回合全文接上去（★L877：所有年級的 log，從檔名推）
MOVED_TO = {"10_calendar.md": "cold/calendar_done.md", "12_seeds.md": "cold/seeds_done.md", "09_ledger.md": "cold/09_ledger_done.md"}


def parse_delta(text, where):
    d, key = {}, None
    for line in text.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([a-z_]+[+\-]?):\s*(.*)$", line)
        if m:
            key = m.group(1)
            if key not in KNOWN:
                raise SystemExit("%s：看不懂的鍵「%s:」（打錯字？可用：%s）" % (where, key, "、".join(sorted(KNOWN))))
            d.setdefault(key, [])
            if m.group(2).strip():
                v = m.group(2).strip()
                d[key].append(v if key == "options" else re.sub(r"^-\s+", "", v))  # ★agy L1186 審：單行「beat: - C123 b1 | …」
        elif key:
            d[key].append(re.sub(r"^\s*-\s+", "", line).rstrip() if key != "options" else line.strip())
    return d


def ids(items, pat):
    return re.findall(pat, " ".join(items))


def replace_section(text, head, body):
    m = re.search(r"^## %s.*$" % re.escape(head), text, re.M)
    if not m:
        raise SystemExit("04_state 找不到「## %s」" % head)
    rest = text[m.end():]
    n = re.search(r"^## ", rest, re.M)
    tail = rest[n.start():] if n else ""
    return text[:m.end()] + "\n" + body.rstrip("\n") + "\n\n" + tail


SUBJECTS = {"魔法史": r"魔法史", "變形學": r"變形學", "符咒學": r"符咒學", "藥草學": r"藥草學|溫室",
            "魔藥學": r"魔藥學", "天文學": r"天文學|天文塔", "黑魔法防禦術": r"黑魔法防禦術",
            "奇獸飼育學": r"奇獸飼育學|奇獸課", "算命學": r"算命學", "占卜學": r"占卜學",
            "古代魔文": r"古代魔文", "麻瓜研究": r"麻瓜研究"}
NOW_CAP = 420  # 11_now 一行的目標長度（2026/12/20 650→420：最新＋一兩段完整舊段；check_consistency 超過 700 會 WARN）
DORMANT_DAYS = 45  # 2026/12/20：一列最新近況離遊戲日期超過 45 天 → 整列搬 cold/now_log〈休眠列〉，再出場自動接回
NOW_KEEP = ("Ellery", "Idalie")  # 永遠不休眠
NOW_PTR = "（更舊見 cold/now_log）"
NOWLOG = "cold/now_log.md"
NOWLOG_HEAD = "# now_log ｜ 11_now 被擠掉的舊近況（冷檔，q.py 查得到；2026/11/30 起，之前的只在 log）"
DORM_H = "## 休眠列（11_now 超過 %d 天沒新近況的整列，原樣搬來；再出場時 save.py 自動接回 11_now，brief.py 撈得到）" % DORMANT_DAYS
DROP_H = "## 擠出紀錄"
DORM_RE = re.compile(r"^- \*\*(.+?)\*\*（休眠｜最後 \d{1,2}/\d{1,2}｜.*?搬）[：:](.*)$")  # 標籤一定以「搬）」收


def lessons_of(d, where):
    """delta 的 lesson: → {科目: 內容}；內容「無」＝沒上課、不更新。"""
    out = {}
    for v in d.get("lesson", []):
        m = re.match(r"^(\S+?)\s*[=＝]\s*(.+)$", v)
        if not m or m.group(1) not in SUBJECTS:
            raise SystemExit("%s lesson 格式錯（科目=這堂講到哪；科目：%s）：%s" % (where, "、".join(SUBJECTS), v))
        out[m.group(1)] = m.group(2).strip()
    return out


def ida_last(st, n, vals, set_last):
    """★agy 2026/12/07：ida: 無（理由）不蓋掉 @上次 Ida出手（roll_round 也這樣算間隔）。"""
    v = " ".join(vals or []).strip()
    if not v or v.startswith("無"):
        return st
    return set_last(st, "Ida出手", "#%d %s" % (n, gm.clip(v, 40)))


def lesson_date(title, subj, week_tt, default):
    """★agy L1187 審：上課進度記哪天。跨夜回合（10/11 晚 → 10/12 上午符咒學）不能一律記標題第一個日期。
    ①標題裡科目名前面最近的日期 ②標題沒寫科目：課表那天有這科的最後一個日期 ③都沒有＝default。"""
    tdates = [(mm.start(), int(mm.group(1)), int(mm.group(2)), mm.group(3))
              for mm in re.finditer(r"(\d{1,2})/(\d{1,2})（([一二三四五六日])）", title)]
    kw = re.search(SUBJECTS[subj], title)
    before = [x for x in tdates if kw and x[0] < kw.start()]
    onday = [x for x in tdates if subj in week_tt.get(x[3], "")]
    pick = before[-1] if before else (onday[-1] if onday else None)
    return (pick[1], pick[2]) if pick else default


NOW_DROPPED = []  # merge_now 擠掉的 (名字, 舊近況)；寫進 cold/now_log.md


def _now_segs(text):
    """11_now 一列（不含名字）→ 逐段清單：攤平所有「（更早：…）」、拿掉指路字、去空段。"""
    k = text.count("（更早：")
    flat = text.replace("…" + NOW_PTR, "").replace(NOW_PTR, "")
    flat = flat.replace("｜（更早：", "｜").replace("（更早：", "｜")
    for _ in range(k):
        if flat.endswith("）"):
            flat = flat[:-1]
    return [x.strip() for x in flat.strip("｜").split("｜") if x.strip() and x.strip() != "見 cold/now_log"]


def merge_now(name, old, new):
    """11_now 一個人的行：新的在前，舊的接成「｜（更早：…）」；攤平舊的更早、逐段去重、限長。
    ★2026/12/20：整段整段留，放不下的整段搬 cold/now_log（不再攔腰切半句）。"""
    if "（更早：" in new:
        raise SystemExit("now「%s」：只寫這回合的事，「更早」由 save.py 自動接（不要自己寫「（更早：」）" % name)
    if name.endswith("想做的") or name.startswith("（") or not old:
        return new
    seen = {x.strip() for x in new.split("｜") if x.strip()}
    segs = []
    for x in _now_segs(old):
        if x not in seen:
            seen.add(x)
            segs.append(x)
    if not segs:
        return new
    budget = max(0, NOW_CAP - len(new) - 8)
    kept, used = [], 0
    for x in segs:
        add = len(x) + (1 if kept else 0)
        if used + add > budget:
            break
        kept.append(x)
        used += add
    rest = segs[len(kept):]
    if rest:
        # 2026/11/30：擠掉的舊近況不默默丟（玩家：刪減不能掉資訊）→ 存檔時搬進 cold/now_log.md
        NOW_DROPPED.append((name, "｜".join(rest)))
        if kept:
            return "%s｜（更早：%s…%s）" % (new, "｜".join(kept), NOW_PTR)
        return "%s｜（更早：見 cold/now_log）" % new
    return "%s｜（更早：%s）" % (new, "｜".join(kept))


def now_row_date(body, today):
    """一列最新那段的日期（只看第一段開頭附近，跳過〔同時・別處〕／★；取不晚於遊戲日期的那一年）。沒有日期＝None（不休眠）。"""
    first = body.split("｜", 1)[0]
    first = re.sub(r"^(?:〔[^〕]*〕|★+|\s)+", "", first)
    m = re.match(r"^(\d{1,2})/(\d{1,2})", first)
    if not m or today is None:
        return None
    mo, da = int(m.group(1)), int(m.group(2))
    for y in (today.year, today.year - 1):
        try:
            d = dt.date(y, mo, da)
        except ValueError:
            continue
        if d <= today + dt.timedelta(days=3):
            return d
    return None


def retire_dormant(now, i2, i3, today):
    """〈二〉裡最新近況超過 DORMANT_DAYS 天的整列拿出來（回傳 [(名字, 日期, 內容)]；now 原地刪列）。"""
    moved = []
    for i in range(i3 - 1, i2, -1):
        m = re.match(r"^- \*\*(.+?)\*\*[：:]\s*(.*)$", now[i])
        if not m:
            continue
        nm, body = m.group(1).strip(), m.group(2)
        if "想做的" in nm or nm.startswith("（") or gm.canon_name(nm) in NOW_KEEP:
            continue
        d = now_row_date(body, today)
        if d and (today - d).days > DORMANT_DAYS:
            moved.insert(0, (nm, d, body))
            now.pop(i)
    return moved


def nowlog_sections(text):
    """cold/now_log.md 確保有〈休眠列〉在上、〈擠出紀錄〉在下（擠出的照舊接檔尾＝擠出紀錄）。"""
    text = (text or NOWLOG_HEAD + "\n").replace("\r\n", "\n")
    if "\n## 休眠列" in text and "\n" + DROP_H + "\n" in text + "\n":
        return text
    lines = text.rstrip("\n").split("\n")
    rest = [l for l in lines[1:] if l.strip()]
    return lines[0] + "\n\n" + DORM_H + "\n\n" + DROP_H + "\n" + "\n".join(rest) + ("\n" if rest else "")


def nowlog_put_dormant(text, rows, label):
    text = nowlog_sections(text)
    k = text.index("\n" + DROP_H)
    add = "".join("- **%s**（休眠｜最後 %d/%d｜%s）：%s\n" % (nm, d.month, d.day, label, body) for nm, d, body in rows)
    return text[:k].rstrip("\n") + "\n" + add + "\n" + text[k + 1:]


def nowlog_dormant_rows(text):
    """[(名字, 整行)]：now_log〈休眠列〉裡的列。"""
    if not text or "\n## 休眠列" not in text:
        return []
    a = text.index("\n## 休眠列")
    b = text.find("\n" + DROP_H, a)
    seg = text[a:b if b > 0 else len(text)].split("\n")
    return [(DORM_RE.match(l).group(1).strip(), l) for l in seg if DORM_RE.match(l)]


def nowlog_take_dormant(text, canon):
    """從〈休眠列〉拿出那個人（規範名比對）→ (新 text, (列名, 內容)) 或 (text, None)。"""
    for nm, line in nowlog_dormant_rows(text):
        if nm == canon or gm.canon_name(nm) == canon:
            body = DORM_RE.match(line).group(2)
            k = text.index(line + "\n") if line + "\n" in text else text.index(line)
            return text[:k] + text[k + len(line) + 1:], (nm, body)
    return text, None


def options_of(text):
    """回合全文最後一個「▶待選」底下的選項行。"""
    k = text.rfind("▶待選")
    if k < 0:
        return []
    out = []
    for line in text[k:].split("\n")[1:]:
        if re.match(r"^\d+\. ", line.strip()):
            out.append(line.strip())
        elif out and line.strip():
            break
    return out


class Files:
    """所有要改的檔先在記憶體裡改，最後一次寫；寫完逐檔讀回來比對。"""

    def __init__(self):
        self.orig, self.cur = {}, {}

    def get(self, name):
        if name not in self.cur:
            self.orig[name] = gm.read(name) if gm.exists(name) else None
            self.cur[name] = self.orig[name] if self.orig[name] is not None else ""
        return self.cur[name]

    def put(self, name, text):
        self.get(name)
        self.cur[name] = text if text.endswith("\n") else text + "\n"

    def changed(self):
        return [f for f in self.cur if self.cur[f] != self.orig[f]]


def one_line(fs, name, key, what):
    if name in NO_EDIT or not name.endswith(".md") or not (gm.exists(name) or (fs.cur.get(name) or "").strip()):
        raise SystemExit("%s：不能改或沒有這個檔「%s」" % (what, name))
    lines = fs.get(name).split("\n")
    hit = [i for i, l in enumerate(lines) if key in l]
    if len(hit) != 1:
        raise SystemExit("%s：「%s」在 %s 裡找到 %d 行（要剛好一行）" % (what, key, name, len(hit)))
    return lines, hit[0]


def apply_edits(fs, items, kind, msgs):
    for it in items:
        m = re.match(r"^([^|]+?)\s*\|\s*(.+?)\s*(==>|=>)\s*(.*)$", it)
        if not m:
            raise SystemExit("%s 格式錯（檔名 | 唯一的一段字 => 內容）：%s" % (kind, it))
        name, key, op, val = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
        # 排程：寫 10_calendar.md 但條目在 cold/calendar_future（或反過來）→ 改那裡
        def _has(f):
            return gm.exists(f) or bool((fs.cur.get(f) or "").strip())
        alt = {gm.CAL_ACTIVE: gm.CAL_FUTURE, gm.CAL_FUTURE: gm.CAL_ACTIVE}.get(name)
        cur_lines = fs.get(name).split("\n") if _has(name) else []
        if alt and not any(key in l for l in cur_lines) and _has(alt) \
                and sum(key in l for l in fs.get(alt).split("\n")) == 1:
            msgs.append("%s：「%s」在 %s，改那裡" % (kind, gm.clip(key, 30), alt))
            name = alt
            cur_lines = fs.get(name).split("\n")
        # 同一次存檔裡那一行已經被搬去冷檔（排程 done、種子 close、帳本 ledger_done）→ 註記跟著去冷檔
        moved = MOVED_TO.get(name) or (MOVED_TO.get(gm.CAL_ACTIVE) if name == gm.CAL_FUTURE else None)
        if moved and not any(key in l for l in cur_lines) and _has(moved) \
                and sum(key in l for l in fs.get(moved).split("\n")) == 1:
            msgs.append("%s：「%s」這次存檔已搬到 %s，改那裡" % (kind, gm.clip(key, 30), moved))
            name = moved
        lines, i = one_line(fs, name, key, kind)
        if name in (gm.CAL_ACTIVE, gm.CAL_FUTURE) and (lines[i].startswith("- [C") or lines[i].startswith("  [")):
            # ★L1186：排程不再用行尾接（以前接進了「出處」欄，brief 過期提醒看不到）
            if kind == "edit" and op == "=>":
                raise SystemExit("edit 不能在排程行尾接字（%s）→ 演了一拍用 beat: C123 b1 | 摘要；演中約定／進度用 cal_note: C123 | 內容；"
                                 "要改整行用 ==>" % gm.clip(it, 60))
            # ★agy L1186 審：「==>」「=>」後面的空白被格式正規式吃掉 → 子行補回兩個空格
            if re.match(r"^\[(b\d+|註[^\]]*|守|參)\] ", val):
                val = "  " + val
            newl = val if kind == "edit" else None
            if kind == "insert":
                newl = val
                # ★agy L1186 審：插的是新的標題行 → 放到這條整塊（子行）後面，不要插進別人的子行中間
                if gm.CAL_RE.match(val):
                    while i + 1 < len(lines) and lines[i + 1].startswith("  ["):
                        i += 1
            if newl is not None and not (gm.CAL_RE.match(newl) or gm.CHILD_RE.match(newl)):
                raise SystemExit("%s 寫進排程的那一行格式不對：標題行＝「- [C123] 日期 | 硬／軟 | 內容 | 出處」，"
                                 "子行＝兩個空格＋[b1]／[註 #N]／[守]／[參]＋空格＋內容：%s" % (kind, gm.clip(val, 60)))
        if kind == "insert":
            if op != "=>":
                raise SystemExit("insert 只用 =>：" + it)
            lines.insert(i + 1, val)
            msgs.append("insert %s：在「%s」下一行加：%s" % (name, gm.clip(key, 30), gm.clip(val, 60)))
        elif op == "==>":
            lines[i] = val
            msgs.append("edit %s：整行換掉「%s」" % (name, gm.clip(key, 30)))
        elif gm.is_table_row(lines[i]) and lines[i].rstrip().endswith("|"):
            # ★L879：表格列的「行尾」＝最後一格裡面（接在收尾的 | 前面）；接在 | 外面 Markdown 不顯示、搬格也搬不到
            s = lines[i].rstrip()
            lines[i] = s[:-1].rstrip() + val + " |"
            msgs.append("edit %s：「%s」表格列最後一格尾巴接：%s" % (name, gm.clip(key, 30), gm.clip(val, 60)))
        else:
            lines[i] = lines[i] + val
            msgs.append("edit %s：「%s」行尾接：%s" % (name, gm.clip(key, 30), gm.clip(val, 60)))
        fs.put(name, "\n".join(lines))


def load_pending(last):
    pend = gm.pending_rounds()
    if not pend:
        raise SystemExit("doc/_pending 沒有未存回合")
    old = [n for n, _, _ in pend if n <= last]
    if old:
        raise SystemExit("_pending 裡 #%s 已經存過（04 最後存檔 #%d）→ 先確認、再跑 save.py --clear" % ("、#".join(map(str, old)), last))
    groups = []
    for k, (n, f, dl) in enumerate(pend):
        if n != last + 1 + k:
            raise SystemExit("_pending 回合號不連續：有 #%d，應該是 #%d" % (n, last + 1 + k))
        if not dl:
            raise SystemExit("_pending 缺 #%d 的 delta（%d.delta.md）" % (n, n))
        text = gm.read(f).replace("\r\n", "\n").strip("\n") + "\n"
        hs = [int(x) for x in re.findall(r"^### #(\d+) ｜", text, re.M)]
        if hs != [n]:
            raise SystemExit("%s 裡的回合標題要剛好一個 #%d（現在：%s）" % (f, n, hs))
        if "▶待選" not in text:
            raise SystemExit("#%d 沒有「▶待選」" % n)
        if "TODO" in gm.read(dl) or "TODO" in text.split("▶待選", 1)[-1]:
            raise SystemExit("#%d 的 delta 或「已查」還有 TODO（delta_stub.py 骨架沒填完）" % n)
        d = parse_delta(gm.read(dl).replace("\r\n", "\n"), dl)
        if "--strict-v1" in sys.argv:
            au = " ".join(d.get("audit", []))
            miss = [t for t in ("種子", "手改") if not re.search(r"(^|\s)%s[：:]" % t, " " + au)]
            if miss:
                raise SystemExit("#%d 的 delta 缺 audit：%s（每回合都要交代，沒有就寫「無」）" % (n, "、".join(miss)))
        groups.append(("#%d" % n, n, text, d))
    return groups


def sync_memory_backup(msgs):
    """doc/memory_backup 只備份遊戲相關的記憶（公司的不進個人 repo）：已經在備份裡的檔，本機版本變了就更新。"""
    root = os.path.dirname(gm.DOC)
    mem = os.path.join(os.path.expanduser("~"), ".claude", "projects", re.sub(r"[:\\/]", "-", root), "memory")
    bk = gm.path("memory_backup")
    if not (os.path.isdir(mem) and os.path.isdir(bk)):
        msgs.append("memory_backup：這台電腦沒有本機記憶資料夾，略過")
        return
    for f in sorted(os.listdir(bk)):
        src = os.path.join(mem, f)
        if f == "INDEX.md" or not os.path.isfile(src):
            continue
        dst = os.path.join(bk, f)
        if open(src, encoding="utf-8").read() != open(dst, encoding="utf-8").read():
            shutil.copyfile(src, dst)
            msgs.append("memory_backup：更新 %s" % f)


def clear(last):
    log = gm.log_text(False)
    n_del = 0
    for n, f, dl in gm.pending_rounds():
        if n > last:
            continue
        if gm.read(f).strip("\n") not in log:
            raise SystemExit("#%d 在 04 算已存，可是 _pending 的全文跟 log 不一樣 → 不刪，先人工比對" % n)
        os.remove(gm.path(f))
        if dl:
            os.remove(gm.path(dl))
        n_del += 1
    print("清掉 _pending 裡已存的 %d 回合；剩下：%s" % (n_del, "、".join("#%d" % n for n, _, _ in gm.pending_rounds()) or "無"))


def tidy_now(dry):
    """一次性／隨時可跑：11_now〈二〉照現在的規則重整（2026/12/20，Claude×agy）。
    ①同一規範名的多列歸併 ②每列照 NOW_CAP 重新留段（放不下的整段進 now_log〈擠出紀錄〉）③超過 DORMANT_DAYS 天的列搬〈休眠列〉。
    一個字都不丟：前後逐段比對（11_now＋now_log 新增的段＝原本的段）才寫檔。"""
    fs = Files()
    now = fs.get("11_now.md").split("\n")
    today = gm.game_date(fs.get("04_state.md"))
    label = "11_now 整理 %s" % ("%d/%d/%d" % (today.year, today.month, today.day) if today else "")
    i2 = next(i for i, l in enumerate(now) if l.startswith("## 二、這陣子"))
    i3 = next(i for i, l in enumerate(now) if l.startswith("## 三、最近知情"))
    row_re = re.compile(r"^- \*\*(.+?)\*\*[：:]\s*(.*)$")
    before = {}
    for i in range(i2 + 1, i3):
        m = row_re.match(now[i])
        if m:
            before.setdefault(m.group(1).strip(), []).extend(_now_segs(m.group(2)))
    # ① 歸併
    groups = {}
    for i in range(i2 + 1, i3):
        m = row_re.match(now[i])
        if m and "想做的" not in m.group(1) and not m.group(1).startswith("（"):
            groups.setdefault(gm.canon_name(m.group(1).strip()), []).append(i)
    merged_msgs, drop_idx = [], set()
    for cn, idx in groups.items():
        if len(idx) < 2:
            continue
        far = dt.date(1900, 1, 1)
        idx_sorted = sorted(idx, key=lambda i: now_row_date(row_re.match(now[i]).group(2), today) or far, reverse=True)
        names = [row_re.match(now[i]).group(1).strip() for i in idx_sorted]
        keep = cn if cn in names else names[0]
        top = row_re.match(now[idx_sorted[0]]).group(2)
        head_part = top.split("｜（更早：", 1)[0]
        segs = []
        for i in idx_sorted:
            for x in _now_segs(row_re.match(now[i]).group(2)):
                if x not in segs and x not in head_part.split("｜"):
                    segs.append(x)
        now[idx_sorted[0]] = "- **%s**：%s" % (keep, head_part + ("｜（更早：%s）" % "｜".join(segs) if segs else ""))
        drop_idx.update(idx_sorted[1:])
        merged_msgs.append("%s ← %s" % (keep, "、".join(names)))
    now = [l for k, l in enumerate(now) if k not in drop_idx]
    i3 = next(i for i, l in enumerate(now) if l.startswith("## 三、最近知情"))
    # ② 重新留段
    for i in range(i2 + 1, i3):
        m = row_re.match(now[i])
        if not m or "想做的" in m.group(1) or m.group(1).startswith("（"):
            continue
        nm, body = m.group(1).strip(), m.group(2)
        if "｜（更早：" not in body:
            continue
        newpart = body.split("｜（更早：", 1)[0]
        segs = [x for x in _now_segs(body) if x not in newpart.split("｜")]
        now[i] = "- **%s**：%s" % (nm, merge_now(nm, "｜".join(segs), newpart))
    # ③ 休眠
    moved = retire_dormant(now, i2, i3, today)
    nl = nowlog_sections(fs.get(NOWLOG))
    if moved:
        nl = nowlog_put_dormant(nl, moved, label + " 搬")
    if NOW_DROPPED:
        nl = nl.rstrip("\n") + "\n" + "\n".join("- **%s**（%s 擠出）：%s" % (n2, label, t) for n2, t in NOW_DROPPED if t.strip()) + "\n"
    # 逐段比對：原本每一段，要嘛還在 11_now，要嘛在 now_log 這次新增的字裡
    new_now = "\n".join(now)
    added = nl[len(nowlog_sections(fs.get(NOWLOG))):] if nl.startswith(nowlog_sections(fs.get(NOWLOG))) else nl
    lost = []
    for nm, segs in before.items():
        for x in segs:
            if x not in new_now and x not in nl:
                lost.append("%s：%s" % (nm, x[:40]))
    old_size = len(fs.get("11_now.md").encode("utf-8"))
    fs.put("11_now.md", new_now)
    fs.put(NOWLOG, nl)
    new_size = len(fs.cur["11_now.md"].encode("utf-8"))
    print("11_now：%.1f KB → %.1f KB" % (old_size / 1024, new_size / 1024))
    print("歸併 %d 組：%s" % (len(merged_msgs), "；".join(merged_msgs) or "無"))
    print("擠出 %d 段 → now_log〈擠出紀錄〉" % len([1 for _, t in NOW_DROPPED if t.strip()]))
    print("休眠 %d 列 → now_log〈休眠列〉：%s" % (len(moved), "、".join("%s(%d/%d)" % (n2, d.month, d.day) for n2, d, _ in moved)))
    if lost:
        print("★★有 %d 段找不到（沒寫檔）：\n  " % len(lost) + "\n  ".join(lost[:20]))
        sys.exit(1)
    print("逐段比對：原本 %d 段全部還在（11_now 或 now_log）" % sum(len(v) for v in before.values()))
    NOW_DROPPED.clear()
    if dry:
        print("（--dry：沒有寫檔）")
        return
    for f in fs.changed():
        gm.write(f, fs.cur[f])
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_consistency.py")], capture_output=True, text=True, encoding="utf-8")
    print((r.stdout.strip().split("\n") or [""])[-1])


def main():
    import agy as _agy_lock
    raw_argv, as_agent = _agy_lock.pop_as_arg(sys.argv[1:])
    args = [x for x in raw_argv if not x.startswith("--")]
    dry = "--dry" in raw_argv
    state0 = gm.read("04_state.md")
    last = gm.last_saved(state0)
    if "--clear" in raw_argv:
        _agy_lock.check_owner_gate("save.py --clear", explicit=as_agent)
        return clear(last)
    if "--now-tidy" in raw_argv:
        return tidy_now(dry)
    _, rs = gm.rounds()
    if last != rs[-1][0]:
        raise SystemExit("04 存檔點 #%d ≠ log 最大回合 #%d，先修好再存" % (last, rs[-1][0]))

    pending = "--pending" in raw_argv
    if pending or len(args) == 2:
        _agy_lock.check_owner_gate("save.py --pending" if pending else "save.py", explicit=as_agent)
    if pending or len(args) == 2:  # ★L2069 玩家「我也會忘記要提醒」：該分場還沒分＝兩種存檔都擋，lag: 認可無效
        import lag
        _sp = lag.split_gate(open(args[1], encoding="utf-8").read() if len(args) == 2 and os.path.exists(args[1]) else "")
        if _sp and not dry:
            raise SystemExit("【該分場】%d 條擋住存檔：%s\n→ 跟玩家定日子、照天分好、刪掉那行 [註 待分場] 再存" % (len(_sp), "、".join(_sp)))
        if _sp:
            print("（--dry 提醒）【該分場】%d 條：%s → 正式存檔前要處理" % (len(_sp), "、".join(_sp)))
    if pending:
        groups = load_pending(last)
        import num_check  # ★L2143 玩家「都太會數數了」：精確數字太多的回合不准存
        _num = [g[0] for g in groups if num_check.report(g[2])[0]]
        if _num and not dry:
            raise SystemExit("【數字】%s 精確數字太多 → 跑 num_check.py 看是哪幾個，改成大概再存" % "、".join(_num))
        if _num:
            print("（--dry 提醒）【數字】%s 太多 → 正式存檔前要改" % "、".join(_num))
        import lag  # ★2026/12/20 玩家「你這樣以後還是會忘」：落後的線沒處理就不准存
        _lag = lag.gate()
        if _lag and not dry:
            raise SystemExit("【落後】%d 條沒處理：%s\n→ cal.py note／add 定日子，或任一回 delta 寫 lag: 代號 | 為什麼、什麼時候再看（跑 lag.py 看詳細）" % (len(_lag), "、".join(_lag)))
        if _lag:
            print("（--dry 提醒）【落後】%d 條：%s → 正式存檔前要處理" % (len(_lag), "、".join(_lag)))
    elif len(args) == 2:
        draft = open(args[0], encoding="utf-8").read().replace("\r\n", "\n").strip("\n") + "\n"
        d = parse_delta(open(args[1], encoding="utf-8").read().replace("\r\n", "\n"), args[1])
        hs = [int(x) for x in re.findall(r"^### #(\d+) ｜", draft, re.M)]
        if not hs or not draft.startswith("### #"):
            raise SystemExit("草稿第一行要是「### #N ｜ M/D（週）…」")
        groups = [(None, hs[-1], draft, d)]
    else:
        print("用法：save.py --pending [--dry]｜save.py --clear｜save.py 草稿.md delta.md [--dry]")
        sys.exit(2)

    draft = "\n".join(g[2].rstrip("\n") + "\n" for g in groups)
    heads = [(int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(0)) for m in
             re.finditer(r"^### #(\d+) ｜ (\d{1,2})/(\d{1,2})[^\n]*", draft, re.M)]
    for k, (n, mo, da, line) in enumerate(heads):
        if n != last + 1 + k:
            raise SystemExit("回合號不連續：草稿 #%d，應該是 #%d" % (n, last + 1 + k))
        m = re.match(r"^### #\d+ ｜ \d{1,2}/\d{1,2}（(.)）", line)
        want = gm.wd(gm.near_date(mo, da))
        if m and m.group(1) in gm.WEEK and m.group(1) != want:
            raise SystemExit("#%d 標題星期錯：%d/%d 是禮拜%s，不是%s" % (n, mo, da, want, m.group(1)))
    for d, why in gm.stops():  # 強制中斷點（L583）
        late = [n for n, mo, da, _ in heads if gm.near_date(mo, da) >= d]
        if late:
            raise SystemExit("#%s 的日期已經到中斷點 %s（%s）→ 不准存，先跟玩家討論；討論完刪掉 04 的 @停 那行" % (late[0], gm.fmt(d), why))
    N = heads[-1][0]
    span = "#%d" % N if len(heads) == 1 else "#%d–#%d" % (heads[0][0], N)
    groups = [(g[0] or span, g[1], g[2], g[3]) for g in groups]
    if "▶待選" not in draft:
        print("WARN 草稿沒有「▶待選」")
    D = lambda key: [(tag, n, v) for tag, n, _, d in groups for v in d.get(key, [])]  # noqa: E731
    # ★（L567）上課進度：標題提到某科，delta 就要寫 lesson:（沒上課寫「科目=無」）
    hd_of = {h[0]: h for h in heads}
    for tag, n, text, d in groups:
        les = lessons_of(d, tag)
        title = text.split("\n", 1)[0]
        for subj, kw in SUBJECTS.items():
            if n in hd_of and re.search(kw, title) and subj not in les:
                raise SystemExit("#%d 標題提到「%s」→ delta 要寫 lesson: %s=這堂講到哪（沒上課就寫 %s=無）" % (n, subj, subj, subj))
    fs = Files()
    msgs = []
    # 引擎 2.0：預設解除 reaction_lint 與 facets 強制鎖死（保留 --strict-v1 切回舊嚴格守門；舊 delta 裡的 facet/shape/conflict 仍相容略過不報錯）
    if "--strict-v1" in sys.argv:
        import reaction_lint
        for tag, n, text, d in groups:
            bad = reaction_lint.save_gate(text)
            if bad:
                raise SystemExit("#%d 反應守門不過（00_rules 最優先② 7）：\n" % n + "\n".join(bad))
        import facets

        def _now_names(d):
            out = []
            for v in d.get("now", []):
                m = re.match(r"^(.+?)[：:]", v)
                if m and "想做的" not in m.group(1) and not m.group(1).startswith("（"):
                    out.append(gm.canon_name(m.group(1).strip()))
            return out
        facets.save_gate(groups, fs, msgs, reaction_lint.core_cast, _now_names,
                         lambda n: gm.near_date(hd_of[n][1], hd_of[n][2]) if n in hd_of else None)

    # ---------- log ----------
    log = fs.get(gm.CUR_LOG)
    fs.put(gm.CUR_LOG, log.rstrip("\n") + "\n\n" + draft)

    # ---------- 10_calendar（＋cold/calendar_future，★2026/12/07 排程拆兩檔）----------
    # done／drop／move 兩檔都找；move 改完日期照新日期決定放哪檔；cal: 新條目照日期分；編號三檔共用（gm.next_cal_id）。
    CA, CF = gm.CAL_ACTIVE, gm.CAL_FUTURE
    calf = {CA: fs.get(CA), CF: fs.get(CF) if gm.exists(CF) else ""}
    today_for_route = gm.game_date(fs.get("04_state.md")) or max(gm.header_dates().values())
    for tag, n, text, d in groups:
        for sv in d.get("state", []):
            if sv.startswith("遊戲時間："):
                gdx = gm.game_date("- " + sv)
                if gdx:
                    today_for_route = max(today_for_route, gdx)

    def _pop(cid):
        """整塊拿出（含附註行）；回 (原本在哪檔, [行])。"""
        for nm in (CA, CF):
            rest, blk = gm.cal_pop(calf[nm], cid)
            if blk:
                calf[nm] = rest
                return nm, blk
        return None, []

    def _put(nm, blk):
        base = calf[nm] if calf[nm].strip() else (gm.FUTURE_HEAD if nm == CF else "")
        calf[nm] = base.rstrip("\n") + "\n" + "\n".join(blk) + "\n"
    # ★L1186 防忘守門：「已查」的排程行提到還活著的 C，這次存檔卻沒有任何 done／drop／move／beat／cal_note 碰它 → 不准存
    #（忘了記＝下回 brief 照印、會重演）。那一段寫了鋪墊／背景／預告／只提／不推＝只是提到，不擋。
    live_c = set(re.findall(r"^- \[(C\d+)\]", calf[CA] + "\n" + calf[CF], re.M))
    # ★agy L1186 審：①move／beat／cal_note 只認開頭那個 C（摘要裡順口提到別條不算）②逐回合對：
    # 這回自己的 delta 有動作、或這回／之後的回合 done／drop 掉了才算 ③不用裸字「另」切段（「另外」「另約」會被切開）
    acted_n, gone_n = {}, {}
    for key in ("done", "drop", "move", "beat", "cal_note"):
        for _, n_, v in D(key):
            cs = set(re.findall(r"C\d+", v)) if key in ("done", "drop") else set(re.findall(r"^(C\d+)", v.strip()))
            acted_n.setdefault(n_, set()).update(cs)
            if key in ("done", "drop"):
                gone_n.setdefault(n_, set()).update(cs)
    forgot = []
    for tag, n, text, d in groups:
        later_gone = set().union(*[s for k, s in gone_n.items() if k >= n]) if gone_n else set()
        for line in re.findall(r"^- 排程：(.*)$", text, re.M):
            for seg in re.split(r"[；;｜]|(?<=）)\s*[＋+]\s*|[，,]\s*另", line):
                for cid in re.findall(r"C\d{3,}", seg):
                    if cid in live_c and cid not in acted_n.get(n, set()) and cid not in later_gone:
                        forgot.append("%s %s" % (tag, cid))
    if forgot:
        raise SystemExit("「已查」排程行提到、但 delta 沒有記演到哪裡：%s\n→ 演完一拍 beat: C123 b1 | 摘要／演到一半 cal_note: C123 | 進度／全演完 done: C123；"
                         "只是背景帶一句也寫 cal_note: C123 | 背景一句（成本一行；★2026/12/07 Claude×agy 拿掉「背景」豁免＝#728 把實演的 C954、C956 寫成背景繞過）" % "、".join(sorted(set(forgot))))
    gone = []
    beat_gone = []
    for tag, n, v in D("beat"):
        m = re.match(r"^(C\d+)[\s.]+(b\d+)\s*\|\s*(.{4,})$", v)
        if not m:
            raise SystemExit("beat 格式錯（C123 b1 | 演了什麼，至少四個字）：" + v)
        cid, bid, summ = m.group(1), m.group(2), m.group(3).strip()
        if any(c == cid and b == bid for c, b, _ in beat_gone):
            raise SystemExit("beat %s %s 出現兩次" % (cid, bid))
        for nm in (CA, CF):
            r = gm.cal_pop_beat(calf[nm], cid, bid)
            if r:
                calf[nm], body, left = r
                break
        else:
            raise SystemExit("beat 找不到 %s 底下的 [%s]（cal.py show %s 看有哪幾拍）" % (cid, bid, cid))
        beat_gone.append((cid, bid, "- [%s.%s] ☑%s | 原：%s | 實：%s" % (cid, bid, tag, body, summ)))
        msgs.append("%s %s 演完（%s）%s" % (cid, bid, tag, "｜★這條沒有剩下的拍了：演完就 done:" if left == 0 else "｜還剩 %d 拍" % left))
    for tag, n, v in D("cal_note"):
        m = re.match(r"^(C\d+)\s*\|\s*(.+)$", v)
        if not m:
            raise SystemExit("cal_note 格式錯（C123 | 內容）：" + v)
        for nm in (CA, CF):
            r = gm.cal_add_child(calf[nm], m.group(1), "[註 %s] %s" % (tag, m.group(2).strip()))
            if r is not None:
                calf[nm] = r
                break
        else:
            raise SystemExit("cal_note 找不到排程 %s" % m.group(1))
        msgs.append("%s 加註（%s）：%s" % (m.group(1), tag, gm.clip(m.group(2), 40)))
    for key in ("done", "drop"):
        for tag, n, v in D(key):
            for cid in re.findall(r"C\d+", v):
                if any(c == cid for c, _ in gone):
                    raise SystemExit("%s 在 done／drop 出現兩次" % cid)
                nm, blk = _pop(cid)
                if not blk:
                    raise SystemExit("排程沒有 %s（10_calendar、cold/calendar_future 都找不到）" % cid)
                # ★L1841 done: 那行順手提到的後面場次也會被當成演完（#921 誤搬 C997、C377）→ 日期晚兩週以上就擋
                if key == "done" and not re.search(cid + r"（提前", v):
                    w = gm.parse_when(blk[0].split("] ", 1)[1].split("|")[0].strip())
                    if w and (w[0] - today_for_route).days > 14:
                        raise SystemExit("done: %s 排在 %s，離現在（%s）還有兩週以上，不能標演完；真的提前演了寫 %s（提前），只是提到就從 done: 那行拿掉" % (cid, w[0], today_for_route, cid))
                mark = "☑" + tag if key == "done" else "不演（%s 存檔時定）" % tag
                gone.append((cid, "\n".join([blk[0] + " ｜ " + mark] + blk[1:])))  # 標記接在標題行（子行原樣跟著）
    for tag, n, mv in D("move"):
        m = re.match(r"^(C\d+)\s*->\s*(.+)$", mv)
        if not m:
            raise SystemExit("move 看不懂：" + mv)
        if not gm.parse_when(m.group(2)):
            raise SystemExit("move 的日期看不懂（不能有半形 |）：" + mv)
        nm, blk = _pop(m.group(1))
        if not blk:
            raise SystemExit("move 找不到：" + mv)
        blk[0] = re.sub(r"^(- \[C\d+\]) [^|]+\|", lambda x: "%s %s |" % (x.group(1), m.group(2).strip()), blk[0])
        to = gm.cal_route(blk[0], today_for_route)
        _put(to, blk)
        if to != nm:
            msgs.append("%s 改期到 %s → 搬到 %s" % (m.group(1), m.group(2).strip(), to))
    cold_cal = fs.get(gm.CAL_DONE) if gm.exists(gm.CAL_DONE) else ""
    for tag, n, c in D("cal"):
        parts = [p.strip() for p in c.split("|")]
        if len(parts) not in (3, 4) or not gm.parse_when(parts[0]) or parts[1] not in ("硬", "軟"):
            raise SystemExit("cal 格式錯（日期 | 硬／軟 | 內容 | 出處；內容裡要分段用全形｜）：" + c)
        cid = gm.next_cal_id(calf[CA], calf[CF], cold_cal, "\n".join(l for _, l in gone))
        line = "- [%s] %s | %s | %s | %s" % (cid, parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else tag)
        to = gm.cal_route(line, today_for_route)
        _put(to, [line])
        msgs.append("新排程 %s（%s）%s" % (cid, tag, "→ " + to if to == CF else ""))
    # 日期進範圍的遠期條目自動搬回活檔
    a_txt, f_txt = calf[CA], calf[CF]
    if f_txt.strip():
        a_txt, f_txt, promoted = gm.cal_promote(a_txt, f_txt, today_for_route)
        if promoted:
            msgs.append("遠期排程進範圍、搬回 10_calendar：%s" % "、".join(promoted))
    fs.put(CA, gm.cal_layout(a_txt))
    if gm.exists(CF) or f_txt.strip():
        fs.put(CF, gm.cal_layout(f_txt if f_txt.strip() else gm.FUTURE_HEAD, by_year=True))
    les_lines = fs.get("10_calendar.md").split("\n")
    week_tt = dict(re.findall(r"^@課表 (.): (.*)$", "\n".join(les_lines), re.M))
    for tag, n, text, d in groups:
        h = hd_of.get(n) or heads[-1]
        title = text.split("\n", 1)[0]
        for subj, what in lessons_of(d, tag).items():
            if what == "無":
                continue
            mo, da = lesson_date(title, subj, week_tt, (h[1], h[2]))
            line = "@上課 %s: %d/%d（#%d）%s" % (subj, mo, da, h[0], what)
            hit = [i for i, l in enumerate(les_lines) if l.startswith("@上課 %s:" % subj)]
            if hit:
                les_lines[hit[0]] = line
            else:
                anchors = [i for i, l in enumerate(les_lines) if l.startswith("@進度 ") or l.startswith("@上課 ")]
                if not anchors:
                    anchors = [i for i, l in enumerate(les_lines) if l.startswith("@課表 ") or l.startswith("## 週課表")]
                k = max(anchors) if anchors else len(les_lines) - 1
                les_lines.insert(k + 1, line)
            msgs.append("上課進度 %s → %s" % (subj, gm.clip(what, 40)))
    fs.put("10_calendar.md", "\n".join(les_lines))
    if gone or beat_gone:
        old = fs.get("cold/calendar_done.md") or "# calendar_done ｜ 演完或決定不演的排程（冷檔）\n\n"
        fs.put("cold/calendar_done.md", old.rstrip("\n") + "\n" + "\n".join([g for _, _, g in beat_gone] + [g for _, g in gone]) + "\n")

    # ---------- 11_now ----------
    now = fs.get("11_now.md").split("\n")
    i2 = next(i for i, l in enumerate(now) if l.startswith("## 二、這陣子"))
    i3 = next(i for i, l in enumerate(now) if l.startswith("## 三、最近知情"))
    i4 = next(i for i, l in enumerate(now) if l.startswith("## 四、長期知情表"))
    now[i2] = "## 二、這陣子（時間點：%s 後）" % span
    for tag, n, item in D("now"):
        m = re.match(r"^(.+?)[：:]\s*(.+)$", item)
        if not m:
            raise SystemExit("now 格式錯（名字：內容）：" + item)
        raw_name, txt = m.group(1).strip(), m.group(2).strip()
        name = raw_name if ("想做的" in raw_name or raw_name.startswith("（")) else gm.canon_name(raw_name)
        hit = [i for i in range(i2, i3) if re.match(r"^- \*\*(.+?)\*\*", now[i]) and
               (re.match(r"^- \*\*(.+?)\*\*", now[i]).group(1).strip() == name or
                gm.canon_name(re.match(r"^- \*\*(.+?)\*\*", now[i]).group(1).strip()) == name)]
        if hit:
            om = re.match(r"^- \*\*(.+?)\*\*[：:]\s*(.*)$", now[hit[0]])
            keep_name = om.group(1).strip() if om else name
            line = "- **%s**：%s" % (keep_name, merge_now(keep_name, om.group(2) if om else "", txt))
            now[hit[0]] = line
            if raw_name != keep_name:
                msgs.append("11_now 別名歸併：%s → %s" % (raw_name, keep_name))
        else:
            # 2026/12/20：休眠過的人再出場 → 從 cold/now_log〈休眠列〉接回來當「更早」
            nl0 = fs.get(NOWLOG) or ""
            nl1, got = nowlog_take_dormant(nl0, name) if "想做的" not in name else (nl0, None)
            if got:
                fs.put(NOWLOG, nl1)
                name = got[0]
                line = "- **%s**：%s" % (name, merge_now(name, got[1], txt))
                msgs.append("11_now 喚醒休眠列：%s" % name)
            else:
                line = "- **%s**：%s" % (name, merge_now(name, "", txt))
                msgs.append("11_now 新增列：%s" % name)
            now.insert(i3 - 1, line)
            i3 += 1
            i4 += 1
    rel = D("rel")
    if rel:
        last_tag = rel[-1][0]
        i1 = next(i for i, l in enumerate(now) if l.startswith("## 一、"))
        k = next(i for i in range(i1 + 1, i2) if now[i].startswith("- "))
        NOW_DROPPED.append(("〈一〉被換掉的舊「現在」", now[k][2:]))  # 整行換掉前先留底（2026/11/30）
        now[k] = "- ★**現在（%s 後）**：%s" % (span, " ".join(v for t, _, v in rel if t == last_tag))
        # ★L1412 習慣帳：rel 裡「這次多了什麼：X」接進〈一〉習慣帳行（留最近 8 條，舊的進 now_log）
        for t, _, v in rel:
            mh = re.search(r"這次多了什麼[：:]\s*([^｜]+)", v)
            item = mh.group(1).strip() if mh else ""
            if not item or item in ("無", "—", "-") or item.startswith("無"):
                continue
            hk = next((i for i in range(i1 + 1, i2) if now[i].startswith("- ★**習慣帳")), None)
            if hk is None:
                now.insert(k + 1, "- ★**習慣帳（最近 8 條｜L1412）**：")
                hk = k + 1
                i2 += 1
                i3 += 1
                i4 += 1
            head, _, body = now[hk].partition("：")
            items = [x for x in body.split("｜") if x.strip()] + ["%s %s" % (t, item)]
            for old in items[:-8]:
                NOW_DROPPED.append(("習慣帳", old))
            now[hk] = head + "：" + "｜".join(items[-8:])
            msgs.append("習慣帳 +%s %s" % (t, gm.clip(item, 40) if hasattr(gm, "clip") else item[:40]))
    overflow = []
    for tag, n, _, d in groups:
        if d.get("know"):
            now.insert(i3 + 2, "- **%s**：%s" % (tag, "｜".join(d["know"])))
            i4 += 1
    kn = [i for i in range(i3, i4) if now[i].startswith("- **#")]
    for i in reversed(kn[8:]):
        overflow.insert(0, now.pop(i))
    # 2026/12/20：超過 DORMANT_DAYS 天沒新近況的列 → 整列搬 now_log〈休眠列〉（再出場自動接回）
    j2 = next(i for i, l in enumerate(now) if l.startswith("## 二、這陣子"))
    j3 = next(i for i, l in enumerate(now) if l.startswith("## 三、最近知情"))
    moved = retire_dormant(now, j2, j3, today_for_route)
    if moved:
        fs.put(NOWLOG, nowlog_put_dormant(fs.get(NOWLOG), moved, "%s 存檔時搬" % span))
        msgs.append("11_now 休眠 %d 列（超過 %d 天沒新近況）→ cold/now_log〈休眠列〉：%s"
                    % (len(moved), DORMANT_DAYS, "、".join(nm for nm, _, _ in moved)))
    fs.put("11_now.md", "\n".join(now))
    if overflow:
        old = fs.get("cold/know_log.md") or "# know_log ｜ 逐回合知情（冷檔）\n\n"
        fs.put("cold/know_log.md", old.rstrip("\n") + "\n" + "\n".join(overflow) + "\n")
    if NOW_DROPPED:
        old = nowlog_sections(fs.get(NOWLOG))
        add = ["- **%s**（%s 存檔時擠出）：%s" % (nm, span, txt) for nm, txt in NOW_DROPPED if txt.strip()]
        fs.put("cold/now_log.md", old.rstrip("\n") + "\n" + "\n".join(add) + "\n")
        msgs.append("11_now 擠掉的舊近況 %d 段 → cold/now_log.md" % len(add))
        NOW_DROPPED.clear()

    # ---------- 12_seeds ----------
    sd = fs.get("12_seeds.md").split("\n")
    close = {}
    for tag, n, v in D("close"):
        cleaned = re.sub(r"（[^）]*）|\([^)]*\)|#\d+|[CL]\d+", " ", v)
        for c in re.findall(r"\d+", cleaned):
            close[c] = tag
    snum = [int(m.group(1)) for l in sd for m in [re.match(r"^(\d+)\. ", l)] if m]
    allnum = [int(k) for k in gm.seeds()]
    for c in close:
        if int(c) not in snum:
            raise SystemExit("種子 %s 不在 12_seeds（可能早就收了）" % c)
    closed_lines = [l for l in sd if re.match(r"^(\d+)\. ", l) and re.match(r"^(\d+)", l).group(1) in close]
    sd = [l for l in sd if l not in closed_lines]
    import newid  # ★2026/12/07 別的對話保留過的號碼也要跳過
    sn = max(allnum + [n for _, n, _ in newid.reserved("種")] + [0]) + 1
    new_seeds = []
    for tag, n, s in D("seeds"):
        if not re.search(r"〔期限：[^〕]+〕", s):
            raise SystemExit("新種子要寫〔期限：C192〕／〔期限：6/25〕／〔期限：暑假〕／〔期限：長線〕（L567）：%s" % gm.clip(s, 50))
        if "一次性" in s:
            raise SystemExit("一次性的事不開種子（寫進 11_now 就好；L567）：%s" % gm.clip(s, 50))
        new_seeds.append("%d. ★【新｜%s】%s" % (sn, tag, s))
        msgs.append("新種子 種%d（%s）%s" % (sn, tag, gm.clip(s, 40)))
        sn += 1
    if new_seeds:
        k = max(i for i, l in enumerate(sd) if re.match(r"^\d+\. ", l))
        sd[k + 1:k + 1] = new_seeds
    fs.put("12_seeds.md", "\n".join(sd))
    if closed_lines:
        old = fs.get("cold/seeds_done.md") or "# seeds_done ｜ 收掉的種子（冷檔）\n\n"
        fs.put("cold/seeds_done.md", old.rstrip("\n") + "\n" + "\n".join(
            re.sub(r"^(\d+)\. ", lambda m: "%s. ☑（%s）" % (m.group(1), close[m.group(1)]), l) for l in closed_lines) + "\n")

    # ---------- 09_ledger ----------
    led = fs.get("09_ledger.md").split("\n")
    rows = gm.ledger_rows()
    ln = max([int(k[1:]) for k in rows] + [n for _, n, _ in newid.reserved("L")]) + 1
    new_rows = []
    for tag, n, item in D("ledger"):
        p = [x.strip() for x in item.split("|")]
        if len(p) < 3:
            raise SystemExit("ledger 格式錯（內容 | 日期 | 狀態 | 出處）：" + item)
        w = "—"
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", p[1])
        if m:
            w = "週" + gm.wd(dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        elif p[1] not in ("—", "-", ""):
            raise SystemExit("ledger 日期要寫 YYYY-MM-DD 或 —：" + item)
        new_rows.append("| L%03d | %s | %s | %s | %s | 存檔 %s | %s |" % (ln, p[0], p[1] if m else "—", w, p[2], tag, p[3] if len(p) > 3 else ""))
        msgs.append("新帳本列 L%03d" % ln)
        ln += 1
    done_rows = []
    for tag, n, v in D("ledger_done"):
        for lid in re.findall(r"L\d{3,}", v):
            hit = [i for i, l in enumerate(led) if l.startswith("| %s |" % lid)]
            if not hit:
                raise SystemExit("09_ledger 沒有 %s（可能已經在冷檔）" % lid)
            p = led[hit[0]].split("|")
            p[5] = " 已演（☑%s） " % tag
            done_rows.append("|".join(p))
            led.pop(hit[0])
    while led and not led[-1].strip():
        led.pop()
    fs.put("09_ledger.md", "\n".join(led + new_rows) + "\n")
    if done_rows:
        old_led = fs.get("cold/09_ledger_done.md") or "# 09_ledger_done ｜ 已演完的帳本列（冷檔）\n\n| ID | 事實 | 日期 | 週 | 狀態 | 來源 | 指向／備註 |\n|---|---|---|---|---|---|---|\n"
        fs.put("cold/09_ledger_done.md", old_led.rstrip("\n") + "\n" + "\n".join(done_rows) + "\n")

    # ---------- 07 抽用紀錄（每回合各記各的回合號）＋時事池／話題庫自動打勾 ----------
    if D("accident") or D("wildcard") or D("ida") or D("news") or D("topic"):
        pools = fs.get("07_pools.md").split("\n")
        for tag, n, _, d in groups:
            for key, head in (("accident", "## 八、"), ("wildcard", "## 八之二"), ("ida", "## 九")):
                if not d.get(key):
                    continue
                h = next(i for i, l in enumerate(pools) if l.startswith(head))
                k = next(i for i in range(h, len(pools)) if pools[i].startswith("★**已用打勾**"))
                # 若該區塊已被 split_long_lines 拆成多行｜分段，一律接在最後一個｜延續行尾端（維持時間順序）
                while k + 1 < len(pools) and pools[k + 1].startswith(gm.SEG):
                    k += 1
                pools[k] += "｜#%d %s" % (n, " ".join(d[key]))
            if d.get("news"):
                h10 = next((i for i, l in enumerate(pools) if l.startswith("## 十之二")), 0)
                h11 = next((i for i in range(h10 + 1, len(pools)) if pools[i].startswith("## 十之三")), len(pools))
                for v in d["news"]:
                    cleaned = re.sub(r"（[^）]*）|\([^)]*\)|#\d+|[CL]\d+", " ", v)
                    for nid in re.findall(r"\d+", cleaned):
                        hit = [i for i in range(h10, h11) if re.match(r"^%s\. " % nid, pools[i])]
                        if not hit:
                            raise SystemExit("07_pools 時事池找不到編號 %s" % nid)
                        if "☑" not in pools[hit[0]]:
                            pools[hit[0]] = pools[hit[0]].rstrip() + "｜☑ #%d" % n
                            msgs.append("時事池打勾 #%s（#%d）" % (nid, n))
            if d.get("topic"):
                h2 = next((i for i, l in enumerate(pools) if l.startswith("## 二～七")), 0)
                h8 = next((i for i in range(h2 + 1, len(pools)) if pools[i].startswith("## 八")), len(pools))
                for kw in d["topic"]:
                    kw = kw.strip()
                    if not kw:
                        continue
                    hit = [i for i in range(h2, h8) if re.match(r"^\s*-\s+", pools[i]) and kw in pools[i]]
                    if len(hit) != 1:
                        raise SystemExit("07_pools 話題庫「%s」找到 %d 行（要剛好一行）" % (kw, len(hit)))
                    if "☑" not in pools[hit[0]]:
                        pools[hit[0]] = pools[hit[0]].rstrip() + "｜☑ #%d" % n
                        msgs.append("話題庫打勾「%s」（#%d）" % (gm.clip(kw, 24), n))
        fs.put("07_pools.md", "\n".join(pools))

    # ---------- 04_state ----------
    st = fs.get("04_state.md")
    gtime = ""
    last_d = groups[-1][3]
    if pending and not last_d.get("state"):
        raise SystemExit("最後一回合 #%d 的 delta 沒有 state:（04〈現在〉要以最後一回合結尾為準）" % N)
    states = [d["state"] for _, _, _, d in groups if d.get("state")]
    if states:
        stv = states[-1]
        st = replace_section(st, "現在", "\n".join("- " + s for s in stv))
        gtime = next((s.split("：", 1)[1] for s in stv if s.startswith("遊戲時間：")), "")
        if not gm.game_date(st):
            raise SystemExit("state 要有「遊戲時間：YYYY/M/D（週）…」")
        gd = gm.game_date(st)
        m = re.search(r"遊戲時間：\d{4}/\d{1,2}/\d{1,2}（(.)）", st)
        if m and m.group(1) in gm.WEEK and m.group(1) != gm.wd(gd):
            raise SystemExit("遊戲時間的星期錯：%s 是禮拜%s" % (gd, gm.wd(gd)))
        hd = gm.near_date(heads[-1][1], heads[-1][2])
        if gd < hd:
            raise SystemExit("state 的遊戲時間 %s 比最後一回合標題的日期 %s 還早" % (gd, hd))
    else:
        print("WARN delta 沒有 state:，04〈現在〉沒更新")
    want_opts = options_of(groups[-1][2])
    opts = [o for o in last_d.get("options", [])] if not pending or last_d.get("options") else []
    if opts and want_opts and [o.strip() for o in opts] != want_opts:
        raise SystemExit("options: 跟 #%d 正文的「▶待選」不一樣：\n%s\n—— 正文 ——\n%s" % (N, "\n".join(opts), "\n".join(want_opts)))
    opts = opts or want_opts
    if opts:
        st = replace_section(st, "待選", "\n".join(opts))
        st = re.sub(r"^## 待選.*$", "## 待選（唯一有效｜#%d 結尾）" % N, st, flags=re.M)
    else:
        print("WARN 沒有選項（delta 沒寫、正文也找不到「▶待選」），04〈待選〉沒更新")
    st = re.sub(r"^最後存檔：#\d+（.*）$", lambda _m: "最後存檔：#%d（%s｜%s｜%s）" % (N, dt.date.today().strftime("%Y/%m/%d"), gtime or "見〈現在〉", span), st, flags=re.M)

    def set_last(text, key, val):
        if re.search(r"^@上次 %s: .*$" % re.escape(key), text, re.M):
            return re.sub(r"^@上次 %s: .*$" % re.escape(key), lambda _m: "@上次 %s: %s" % (key, val), text, flags=re.M)
        return text.replace("\n\n## 等玩家決定", "\n@上次 %s: %s\n\n## 等玩家決定" % (key, val), 1)

    for tag, n, _, d in groups:
        for c in gm.split_top(" ".join(d.get("count", []))):
            if c.strip():
                k, _, note = c.strip().partition("=")
                st = set_last(st, k.strip(), ("#%d %s" % (n, note.strip())).strip())
        if d.get("accident"):
            st = set_last(st, "意外", "#%d %s" % (n, gm.clip(" ".join(d["accident"]), 40)))
        st = ida_last(st, n, d.get("ida"), set_last)
    for tag, n, p in D("pause+"):
        st = st.replace("\n\n## 節奏", "\n@暫停 %s\n\n## 節奏" % p, 1)
    for tag, n, p in D("pause-"):
        st, k = re.subn(r"^@暫停 %s.*\n" % re.escape(p), "", st, flags=re.M)
        if not k:
            raise SystemExit("找不到要解除的暫停：" + p)
    for tag, n, p in D("limit-"):
        st, k = re.subn(r"^- %s.*\n" % re.escape(p), "", st, flags=re.M)
        if not k:
            raise SystemExit("找不到要刪的常駐限制：" + p)
    for tag, n, mline in D("mail+"):
        if "## 在途信" not in st:
            raise SystemExit("04_state 找不到「## 在途信」")
        st = re.sub(r"^（目前無在途信[^\n]*\n", "", st, flags=re.M)
        m = re.search(r"^## 在途信.*$", st, re.M)
        rest_m = st[m.end():]
        nxt_m = re.search(r"^## ", rest_m, re.M)
        ins_pos = m.end() + (nxt_m.start() if nxt_m else len(rest_m))
        prefix = st[:ins_pos].rstrip("\n") + "\n@在途信 " + mline.strip() + "\n\n"
        st = prefix + st[ins_pos:].lstrip("\n")
        msgs.append("新在途信：%s" % gm.clip(mline, 50))
    for tag, n, mkey in D("mail-"):
        st, k = re.subn(r"^@在途信 [^\n]*%s[^\n]*\n" % re.escape(mkey), "", st, flags=re.M)
        if not k:
            raise SystemExit("找不到要收掉的在途信：" + mkey)
        msgs.append("收掉在途信：%s" % gm.clip(mkey, 40))
    fs.put("04_state.md", st)

    fb = D("feedback")
    if fb:
        old = fs.get("cold/feedback_log.md").rstrip("\n")
        fs.put("cold/feedback_log.md", old + "\n" + "\n".join(
            "- %s（%s）：%s" % (dt.date.today().strftime("%Y/%m/%d"), tag, v) for tag, n, v in fb) + "\n")

    # ---------- 手改的檔（edit／insert），跟存檔一起落地 ----------
    apply_edits(fs, [v for _, _, v in D("edit")], "edit", msgs)
    apply_edits(fs, [v for _, _, v in D("insert")], "insert", msgs)
    # ★L879：表格列太長 → 最長那格搬到表格正下方（gm.cut_table_cell，只搬不改字）
    for v in [v for _, _, v in D("tablecut")]:
        m = re.match(r"^([^|]+?)\s*\|\s*(.+?)\s*=>\s*(.+)$", v)
        if not m:
            raise SystemExit("tablecut 格式錯（檔名 | 那一列裡唯一的一段字 => 小節名）：%s" % v)
        name, key, title = m.group(1).strip(), m.group(2), m.group(3).strip()
        one_line(fs, name, key, "tablecut")  # 同 edit 的檢查：檔可改、key 唯一
        fs.cur[name] = gm.cut_table_cell(fs.cur[name], key, title)
        msgs.append("tablecut %s：「%s」那列最長的格搬到表格下方〈%s〉" % (name, gm.clip(key, 30), title))

    # ---------- 落檔 ----------
    # ★L877：edit／insert 把熱檔某行接得太長或把分段斷開 → 寫之前自動修（只插換行／拿掉空行，不改字）
    for f in fs.changed():
        if f in gm.HOT:
            fixed, n_fix = gm.split_long_lines(fs.cur[f])
            if n_fix:
                fs.cur[f] = fixed
                msgs.append("%s：超長行／斷開的分段自動修了 %d 處（只插換行）" % (f, n_fix))
    # ★L879：這次存檔讓某行變成「拆不掉的超長行」（表格列、沒有｜的行）→ 不准存，當場給改法。
    # 原本就超長的不擋（那是舊帳，check_consistency 會 WARN）；只擋這次新造成的，所以不會卡住正常存檔。
    new_long = []
    for f in fs.changed():
        if f in gm.HOT:
            before = set(gm.long_lines(fs.orig[f] or ""))
            new_long += [(f, l) for l in gm.long_lines(fs.cur[f]) if l not in before]
    if new_long:
        tips = []
        for f, l in new_long:
            head = l.strip()[:40]
            if f == "09_ledger.md" and gm.is_table_row(l):
                lid = re.match(r"^\|\s*(L\d+)", l.strip())
                tips.append("%s「%s…」%d 字：帳本列不搬格 → 這次的補充改開新的一列（ledger: - …｜引用 %s），原列不要再接"
                            % (f, head, len(l), lid.group(1) if lid else "原 L"))
            elif gm.is_table_row(l):
                key = next((l[k:k + 16] for k in range(2, len(l) - 16, 7)
                            if "|" not in l[k:k + 16] and "=>" not in l[k:k + 16]
                            and sum(l[k:k + 16] in x for x in fs.cur[f].split("\n")) == 1), None)
                tips.append("%s「%s…」%d 字：表格列不能換行 → delta 加\n    tablecut:\n    - %s | %s => %s細節\n  （那列最長的格會搬到表格正下方，格內留第一句＋指向；小節名可自己改）"
                            % (f, head, len(l), f, key or "那一列裡唯一的一段字",
                               re.sub(r"[★*]|（.*", "", l.split("|")[1]).strip()[:12] or "這格"))
            else:
                tips.append("%s「%s…」%d 字、沒有｜可拆 → 內容改用｜分段（每段一句一件事），或精簡" % (f, head, len(l)))
        raise SystemExit("★這次存檔會造成讀檔工具讀不完的超長行（上限 %d 字）→ 一個檔都沒寫。照下面改 delta 再存：\n  " % gm.LONG_LINE
                         + "\n  ".join(tips))
    changed = fs.changed()
    print("存檔 %s：會更新 %s" % (span, "、".join(changed)))
    for m in msgs:
        print("  " + m)
    # 先在暫存複本上寫、跑 check_consistency：有 ERROR 就不動真的檔（不會留下存一半的狀態）
    tmp = tempfile.mkdtemp(prefix="gm_save_")
    try:
        shutil.copytree(gm.DOC, os.path.join(tmp, "doc"), ignore=shutil.ignore_patterns("__pycache__", "~$*", "old3_y1_backup"))
        for f in changed:
            p = os.path.join(tmp, "doc", f)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(fs.cur[f].replace("\r\n", "\n").replace("\n", gm.newline_of(f)))
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(tmp, "doc", "check_consistency.py")],
                           capture_output=True, text=True, encoding="utf-8")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = r.stdout.strip()
    errs = [l for l in out.split("\n") if l.startswith("ERROR")]
    # ★L878：這次改到的檔有 WARN（例如表格列被 edit 接到超長）也印出來，不讓它藏在背景
    warns = [l for l in out.split("\n") if l.startswith("WARN") and ("_pending" in l or any(l[4:].lstrip().startswith(f) for f in changed))]
    print("\n".join(errs + warns)[-2000:])
    print(out.split("\n")[-1] if out else "check_consistency 沒有輸出")
    if errs or r.returncode not in (0, 1):
        print("\n★★存檔後會有 check_consistency ERROR（上面）→ 一個檔都沒寫。修 delta（可用 edit:）或資料後再跑。")
        sys.exit(1)
    if dry:
        print("（--dry：沒有寫檔；上面是存完會看到的 check_consistency）")
        return
    for f in changed:
        gm.write(f, fs.cur[f])

    # ---------- 驗收（2026/11/20 玩家定：一致、完整、正確、種子）----------
    bad = []
    for f in changed:
        if gm.read(f) != fs.cur[f].replace("\r\n", "\n"):
            bad.append("%s 讀回來跟要寫的不一樣" % f)
    logt = gm.read(gm.CUR_LOG)
    if not logt.rstrip("\n").endswith(draft.rstrip("\n")):
        bad.append("log 結尾跟這次存的回合全文不一樣")
    _, rs2 = gm.rounds()
    tail = [n for n, _, _, _ in rs2 if n > last]
    if tail != [h[0] for h in heads]:
        bad.append("log 裡新接的回合號 %s ≠ 這次存的 %s" % (tail, [h[0] for h in heads]))
    if len({n for n, _, _, _ in rs2}) != len(rs2):
        bad.append("log 有重複的回合號")
    st2 = gm.read("04_state.md")
    if gm.last_saved(st2) != N:
        bad.append("04 最後存檔不是 #%d" % N)
    if opts and options_of("▶待選\n" + st2.split("## 待選", 1)[1].split("\n", 1)[1].split("\n## ")[0]) != opts:
        bad.append("04〈待選〉跟 #%d 結尾的選項不一樣" % N)
    sync_memory_backup(msgs)
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_consistency.py")], capture_output=True, text=True, encoding="utf-8")
    out = r.stdout.strip()
    m = re.search(r"ERROR (\d+)", out.split("\n")[-1] if out else "")
    nerr = int(m.group(1)) if m else -1
    if nerr != 0:
        bad.append("寫完後 check_consistency ERROR %s：%s" % (nerr, "；".join(l for l in out.split("\n") if l.startswith("ERROR"))[:600]))

    print("\n==== 存檔驗收 %s ====" % span)
    print("回合：%s（%d 回合全文已接進 log）" % ("、".join("#%d" % h[0] for h in heads), len(heads)))
    print("改到的檔：%s" % "、".join(changed))
    for m2 in msgs:
        if m2.startswith("memory_backup"):
            print("  " + m2)
    for tag, n, _, d in groups:
        for a in d.get("audit", []):
            print("  %s audit｜%s" % (tag, a))
    if bad:
        print("\n★★驗收沒過（先修好，不要 commit）：")
        for b in bad:
            print("  ✗ " + b)
        sys.exit(1)
    stale = []
    for l in gm.read("12_seeds.md").split("\n"):
        m = re.match(r"^(\d+)\. ", l)
        refs = [int(x) for x in re.findall(r"#(\d{3,})", l)]
        if m and refs and "〔期限：" not in l and "長線" not in l and max(refs) <= N - 30:
            stale.append((max(refs), m.group(1), l))
    if stale:
        stale.sort()
        print("\n提醒：久沒碰的種子（最後提到 ≤ #%d、沒寫期限；%d 條，列最舊 5 條）→ 收掉（close）、推進，或用 edit 補〔期限：長線〕：" % (N - 30, len(stale)))
        for r_, sid, l in stale[:5]:
            print("  種%s（#%d）%s" % (sid, r_, gm.clip(re.sub(r"^\d+\. ", "", l), 70)))
    # ★2026/12/07 Claude×agy：每存到 10 的倍數回合自動跑健康報告（不擋；紅燈寫 _pending/.health，brief 紅線卡亮一行）
    if not dry and any(n % 10 == 0 for _, n, _, _ in groups):
        try:
            import health
            print()
            health.main(write=True)
        except Exception as ex:  # 健康報告壞掉不能讓存檔失敗
            print("（健康報告沒跑成：%s）" % ex)
    if not dry:
        _agy_lock.update_owner_round(N)
    print("\n驗收通過。在 repo 根目錄：git add doc && git commit -m \"存檔 %s（…）\" && git push" % span)
    if pending:
        print("push 成功後：python -X utf8 -I doc/save.py --clear（清掉 _pending 已存的回合）")


if __name__ == "__main__":
    main()
