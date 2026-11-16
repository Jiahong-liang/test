# 存檔：玩家說「存檔」時，GM 寫一份很短的 delta，這支把所有檔一次更新好。
#
#   python -X utf8 -I doc/save.py <回合草稿.md> <delta.md> [--dry]
#
# 回合草稿：第一行是 `### #N ｜ M/D（週）地點（摘要）…`，後面接 ▶玩家選、正文、▶待選、已查（跟 log 裡的樣子一樣）。
#          一次存好幾回合：草稿裡放好幾個 `### #N ｜` 標題就好。
# delta（每一項都可省；`key:` 後面接同一行，或下面幾行 `- `）：
#   state:        - 遊戲時間：1993/3/29（一）晚上 ／- 地點：… ／- 手上的事：… ／- 他不知道：…   → 整段取代 04〈現在〉
#   options:      1. … 2. …                                                                   → 取代 04〈待選〉
#   done: C002, C003          演完的排程（搬到 cold/calendar_done，標 ☑#N）
#   drop: C016                決定不演的排程（搬走，標「不演」）
#   move: C011 -> 4/5~        改日期（一行一個，用 `- `）
#   cal:          - 4/3 | 軟 | 內容 | 出處         新排程（自動編號）
#   now:          - Ellery：這陣子那一行的新內容    覆寫 11_now 那個人的整行（沒有就新增）
#   rel: Ellery × Idalie 現在那一行的新內容
#   know: Ellery 不知道：…｜Ida 新知道：…          這回合的知情（11_now 只留最近八回合）
#   seeds:        - 新種子（自動編號）   close: 種432, 種440（收掉的種子）
#   ledger:       - 內容 | 1993-03-29 | 定案（未演） | 出處      新定案（自動給 L 編號、算星期）
#   ledger_done: L426, L371   演完的帳本列（搬到 cold/09_ledger_done）
#   count: 時事, 同時別處, 配角整場=雷院寢室, Idalie段, 琴房整場, 法文, 熄燈收尾      這回合有的就列
#   accident: 2 打岔（誰插了什麼；籽：種443）      ida: 用了哪一招（怎麼用）
#   pause+: 梗: 到何時      pause-: 梗            limit-: 常駐限制裡要刪掉的那一條的開頭幾個字（例：【冷戰】）
#   feedback: 這段期間玩家的回饋（一行；通則另外手改 style.md／00_rules.md）
import datetime as dt
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402


def parse_delta(text):
    d, key = {}, None
    for line in text.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([a-z_]+[+\-]?):\s*(.*)$", line)
        if m:
            key = m.group(1)
            d.setdefault(key, [])
            if m.group(2).strip():
                d[key].append(m.group(2).strip())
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


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    dry = "--dry" in sys.argv
    if len(args) != 2:
        print(__doc__ or "用法：save.py 草稿.md delta.md [--dry]")
        sys.exit(2)
    draft = open(args[0], encoding="utf-8").read().replace("\r\n", "\n").strip("\n") + "\n"
    d = parse_delta(open(args[1], encoding="utf-8").read().replace("\r\n", "\n"))
    todo = []  # (檔名, 新內容)
    log_msgs = []

    # ---------- 檢查草稿 ----------
    heads = [(int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(0)) for m in
             re.finditer(r"^### #(\d+) ｜ (\d{1,2})/(\d{1,2})[^\n]*", draft, re.M)]
    if not heads or not draft.startswith("### #"):
        raise SystemExit("草稿第一行要是「### #N ｜ M/D（週）…」")
    state = gm.read("04_state.md")
    last = gm.last_saved(state)
    _, rs = gm.rounds()
    logmax = rs[-1][0]
    if last != logmax:
        raise SystemExit("04 存檔點 #%d ≠ log 最大回合 #%d，先修好再存" % (last, logmax))
    for k, (n, mo, da, line) in enumerate(heads):
        if n != last + 1 + k:
            raise SystemExit("回合號不連續：草稿 #%d，應該是 #%d" % (n, last + 1 + k))
        m = re.match(r"^### #\d+ ｜ \d{1,2}/\d{1,2}（(.)）", line)
        want = gm.wd(gm.mkdate(mo, da))
        if m and m.group(1) in gm.WEEK and m.group(1) != want:
            raise SystemExit("#%d 標題星期錯：%d/%d 是禮拜%s，不是%s" % (n, mo, da, want, m.group(1)))
    N = heads[-1][0]
    span = "#%d" % N if len(heads) == 1 else "#%d–#%d" % (heads[0][0], N)
    if "▶待選" not in draft:
        print("WARN 草稿沒有「▶待選」")

    # ---------- log ----------
    log = gm.read("05_log_y2.md")
    todo.append(("05_log_y2.md", log.rstrip("\n") + "\n\n" + draft))

    # ---------- 10_calendar ----------
    cal = gm.read("10_calendar.md").split("\n")
    cal_ids = {m.group(1): i for i, l in enumerate(cal) for m in [re.match(r"^- \[(C\d+)\]", l)] if m}
    gone = []
    for key, mark in (("done", "☑" + span), ("drop", "不演（%s 存檔時定）" % span)):
        for cid in ids(d.get(key, []), r"C\d+"):
            if cid not in cal_ids:
                raise SystemExit("排程沒有 %s" % cid)
            gone.append((cid, cal[cal_ids[cid]] + " ｜ " + mark))
    for mv in d.get("move", []):
        m = re.match(r"^(C\d+)\s*->\s*(.+)$", mv)
        if not m or m.group(1) not in cal_ids:
            raise SystemExit("move 看不懂或找不到：" + mv)
        if not gm.parse_when(m.group(2)):
            raise SystemExit("move 的日期看不懂：" + mv)
        i = cal_ids[m.group(1)]
        cal[i] = re.sub(r"^(- \[C\d+\]) [^|]+\|", lambda x: "%s %s |" % (x.group(1), m.group(2).strip()), cal[i])
    drop_idx = {cal_ids[c] for c, _ in gone}
    cal = [l for i, l in enumerate(cal) if i not in drop_idx]
    nums = [int(x[1:]) for x in cal_ids if int(x[1:]) < 900]
    nxt = max(nums + [0]) + 1
    new_cal = []
    for c in d.get("cal", []):
        parts = [p.strip() for p in c.split("|")]
        if len(parts) < 3 or not gm.parse_when(parts[0]) or parts[1] not in ("硬", "軟"):
            raise SystemExit("cal 格式錯（日期 | 硬／軟 | 內容 | 出處）：" + c)
        new_cal.append("- [C%03d] %s | %s | %s | %s" % (nxt, parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else ""))
        nxt += 1
    if new_cal:
        k = max(i for i, l in enumerate(cal) if re.match(r"^- \[C\d+\]", l) and int(re.match(r"^- \[C(\d+)\]", l).group(1)) < 900)
        cal[k + 1:k + 1] = new_cal
    # 依日期重排（900 以後的長線不動）
    head_end = min(i for i, l in enumerate(cal) if re.match(r"^- \[C\d+\]", l))
    body = [l for l in cal[head_end:] if re.match(r"^- \[C(\d+)\]", l) and int(l[4:7]) < 900]
    rest = [l for l in cal[head_end:] if l not in body]
    keyf = lambda l: (gm.parse_when(l.split("|")[0].split("]")[1]) or (dt.date(2099, 1, 1),))[0]
    body.sort(key=keyf)
    todo.append(("10_calendar.md", "\n".join(cal[:head_end] + body + rest)))
    if gone:
        old = gm.read("cold/calendar_done.md") if gm.exists("cold/calendar_done.md") else "# calendar_done ｜ 演完或決定不演的排程（冷檔）\n\n"
        todo.append(("cold/calendar_done.md", old.rstrip("\n") + "\n" + "\n".join(g for _, g in gone) + "\n"))

    # ---------- 11_now ----------
    now = gm.read("11_now.md").split("\n")
    i2 = next(i for i, l in enumerate(now) if l.startswith("## 二、這陣子"))
    i3 = next(i for i, l in enumerate(now) if l.startswith("## 三、最近知情"))
    i4 = next(i for i, l in enumerate(now) if l.startswith("## 四、長期知情表"))
    now[i2] = "## 二、這陣子（時間點：%s 後）" % span
    for item in d.get("now", []):
        m = re.match(r"^(.+?)[：:]\s*(.+)$", item)
        if not m:
            raise SystemExit("now 格式錯（名字：內容）：" + item)
        name, txt = m.group(1).strip(), m.group(2).strip()
        hit = [i for i in range(i2, i3) if re.match(r"^- \*\*%s\*\*" % re.escape(name), now[i])]
        line = "- **%s**：%s" % (name, txt)
        if hit:
            now[hit[0]] = line
        else:
            now.insert(i3 - 1, line)
            i3 += 1
            i4 += 1
    if d.get("rel"):
        i1 = next(i for i, l in enumerate(now) if l.startswith("## 一、"))
        k = next(i for i in range(i1 + 1, i2) if now[i].startswith("- "))
        now[k] = "- ★**現在（%s 後）**：%s" % (span, " ".join(d["rel"]))
    overflow = []
    if d.get("know"):
        now.insert(i3 + 2, "- **%s**：%s" % (span, "｜".join(d["know"])))
        i4 += 1
        kn = [i for i in range(i3, i4) if now[i].startswith("- **#")]
        for i in reversed(kn[8:]):
            overflow.insert(0, now.pop(i))
    todo.append(("11_now.md", "\n".join(now)))
    if overflow:
        old = gm.read("cold/know_log.md") if gm.exists("cold/know_log.md") else "# know_log ｜ 逐回合知情（冷檔；更早的在 cold/04_state_v1〈知情提醒〉）\n\n"
        todo.append(("cold/know_log.md", old.rstrip("\n") + "\n" + "\n".join(overflow) + "\n"))

    # ---------- 12_seeds ----------
    sd = gm.read("12_seeds.md").split("\n")
    close = set(ids(d.get("close", []), r"\d+"))
    snum = [int(m.group(1)) for l in sd for m in [re.match(r"^(\d+)\. ", l)] if m]
    allnum = [int(k) for k in gm.seeds()]
    for c in close:
        if int(c) not in snum:
            raise SystemExit("種子 %s 不在 12_seeds（可能早就收了）" % c)
    closed_lines = [l for l in sd if re.match(r"^(\d+)\. ", l) and re.match(r"^(\d+)", l).group(1) in close]
    sd = [l for l in sd if l not in closed_lines]
    sn = max(allnum + [0]) + 1
    new_seeds = []
    for s in d.get("seeds", []):
        new_seeds.append("%d. ★【新｜%s】%s" % (sn, span, s))
        sn += 1
    if new_seeds:
        k = max(i for i, l in enumerate(sd) if re.match(r"^\d+\. ", l))
        sd[k + 1:k + 1] = new_seeds
    todo.append(("12_seeds.md", "\n".join(sd)))
    if closed_lines:
        old = gm.read("cold/seeds_done.md") if gm.exists("cold/seeds_done.md") else "# seeds_done ｜ 收掉的種子（冷檔）\n\n"
        todo.append(("cold/seeds_done.md", old.rstrip("\n") + "\n" + "\n".join(re.sub(r"^(\d+)\. ", r"\1. ☑（%s）" % span, l) for l in closed_lines) + "\n"))

    # ---------- 09_ledger ----------
    led = gm.read("09_ledger.md").split("\n")
    rows = gm.ledger_rows()
    ln = max(int(k[1:]) for k in rows) + 1
    new_rows = []
    for item in d.get("ledger", []):
        p = [x.strip() for x in item.split("|")]
        if len(p) < 3:
            raise SystemExit("ledger 格式錯（內容 | 日期 | 狀態 | 出處）：" + item)
        w = "—"
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", p[1])
        if m:
            w = "週" + gm.wd(dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        elif p[1] not in ("—", "-", ""):
            raise SystemExit("ledger 日期要寫 YYYY-MM-DD 或 —：" + item)
        new_rows.append("| L%03d | %s | %s | %s | %s | 存檔 %s | %s |" % (ln, p[0], p[1] if m else "—", w, p[2], span, p[3] if len(p) > 3 else ""))
        log_msgs.append("新帳本列 L%03d" % ln)
        ln += 1
    done_rows = []
    for lid in ids(d.get("ledger_done", []), r"L\d{3}"):
        hit = [i for i, l in enumerate(led) if l.startswith("| %s |" % lid)]
        if not hit:
            raise SystemExit("09_ledger 沒有 %s（可能已經在冷檔）" % lid)
        p = led[hit[0]].split("|")
        p[5] = " 已演（☑%s） " % span
        done_rows.append("|".join(p))
        led.pop(hit[0])
    while led and not led[-1].strip():
        led.pop()
    todo.append(("09_ledger.md", "\n".join(led + new_rows) + "\n"))
    if done_rows:
        todo.append(("cold/09_ledger_done.md", gm.read("cold/09_ledger_done.md").rstrip("\n") + "\n" + "\n".join(done_rows) + "\n"))

    # ---------- 07 抽用紀錄 ----------
    if d.get("accident") or d.get("ida"):
        pools = gm.read("07_pools.md").split("\n")
        for key, head in (("accident", "## 八"), ("ida", "## 九")):
            if not d.get(key):
                continue
            h = next(i for i, l in enumerate(pools) if l.startswith(head))
            k = next(i for i in range(h, len(pools)) if pools[i].startswith("★**已用打勾**"))
            pools[k] += "｜#%d %s" % (N, " ".join(d[key]))
        todo.append(("07_pools.md", "\n".join(pools)))

    # ---------- 04_state ----------
    st = state
    gtime = ""
    if d.get("state"):
        st = replace_section(st, "現在", "\n".join("- " + s for s in d["state"]))
        gtime = next((s.split("：", 1)[1] for s in d["state"] if s.startswith("遊戲時間：")), "")
        if not gm.game_date(st):
            raise SystemExit("state 要有「遊戲時間：YYYY/M/D（週）…」")
        gd = gm.game_date(st)
        m = re.search(r"遊戲時間：\d{4}/\d{1,2}/\d{1,2}（(.)）", st)
        if m and m.group(1) in gm.WEEK and m.group(1) != gm.wd(gd):
            raise SystemExit("遊戲時間的星期錯：%s 是禮拜%s" % (gd, gm.wd(gd)))
    else:
        print("WARN delta 沒有 state:，04〈現在〉沒更新")
    if d.get("options"):
        st = replace_section(st, "待選", "\n".join(d["options"]))
        st = re.sub(r"^## 待選.*$", "## 待選（唯一有效｜#%d 結尾）" % N, st, flags=re.M)
    else:
        print("WARN delta 沒有 options:，04〈待選〉沒更新")
    st = re.sub(r"^最後存檔：#\d+（.*）$", lambda _m: "最後存檔：#%d（%s｜%s｜%s）" % (N, dt.date.today().strftime("%Y/%m/%d"), gtime or "見〈現在〉", span), st, flags=re.M)

    def set_last(text, key, val):
        if re.search(r"^@上次 %s: .*$" % re.escape(key), text, re.M):
            return re.sub(r"^@上次 %s: .*$" % re.escape(key), "@上次 %s: %s" % (key, val), text, flags=re.M)
        return text.replace("\n## 等玩家決定", "@上次 %s: %s\n\n## 等玩家決定" % (key, val), 1) if "\n\n## 等玩家決定" not in text else text.replace("\n\n## 等玩家決定", "\n@上次 %s: %s\n\n## 等玩家決定" % (key, val), 1)

    for c in re.split(r"[,，、]\s*", " ".join(d.get("count", []))):
        if c.strip():
            k, _, note = c.strip().partition("=")
            st = set_last(st, k.strip(), ("#%d %s" % (N, note.strip())).strip())
    if d.get("accident"):
        st = set_last(st, "意外", "#%d %s" % (N, gm.clip(" ".join(d["accident"]), 40)))
    if d.get("ida"):
        st = set_last(st, "Ida出手", "#%d %s" % (N, gm.clip(" ".join(d["ida"]), 40)))
    for p in d.get("pause+", []):
        st = st.replace("\n\n## 節奏", "\n@暫停 %s\n\n## 節奏" % p, 1)
    for p in d.get("pause-", []):
        st, n = re.subn(r"^@暫停 %s.*\n" % re.escape(p), "", st, flags=re.M)
        if not n:
            print("WARN 找不到要解除的暫停：" + p)
    for p in d.get("limit-", []):
        st, n = re.subn(r"^- %s.*\n" % re.escape(p), "", st, flags=re.M)
        if not n:
            print("WARN 找不到要刪的常駐限制：" + p)
    todo.append(("04_state.md", st))

    if d.get("feedback"):
        fb = gm.read("cold/feedback_log.md").rstrip("\n")
        todo.append(("cold/feedback_log.md", fb + "\n- %s（%s）：%s\n" % (dt.date.today().strftime("%Y/%m/%d"), span, "｜".join(d["feedback"]))))

    # ---------- 落檔 ----------
    print("存檔 %s：會更新 %s" % (span, "、".join(f for f, _ in todo)))
    for m in log_msgs:
        print("  " + m)
    if dry:
        print("（--dry：沒有寫檔）")
        return
    for f, text in todo:
        gm.write(f, text if text.endswith("\n") else text + "\n")
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_consistency.py")], capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip()[-1500:])
    print("\n檔案已落地。確認上面 ERROR 0 之後，在 repo 根目錄：git add doc && git commit -m \"存檔 %s（…）\" && git push" % span)


if __name__ == "__main__":
    main()
