# -*- coding: utf-8 -*-
"""每回合寫之前跑一次（00_rules〈最優先②〉、L424）。

用法：
  python -X utf8 -I doc/roll_round.py            # 抽意外＋骨架建議
  python -X utf8 -I doc/roll_round.py --ida      # Ida 在場：順便抽一招 07〈九〉
  python -X utf8 -I doc/roll_round.py --seed 5   # 固定亂數（重現用）

抽到不合就再跑一次。結果只是建議，不是作業：意外抽到就演出後果（L1430），骨架只要跟前三回合至少兩項不同。
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def section(text, start_pat, end_pat):
    m = re.search(start_pat, text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    e = re.search(end_pat, rest, re.M)
    return rest[: e.start()] if e else rest


def _used_block(sec):
    """取「★**已用打勾**」該行與其後連續以｜開頭的延續行（★防 07_pools 超過 2000 字自動拆行後漏讀）。"""
    if "★**已用打勾**" not in sec:
        return ""
    tail = sec.split("★**已用打勾**", 1)[1].split("\n")
    parts = [tail[0]]
    for line in tail[1:]:
        if line.startswith("｜"):
            parts.append(line)
        else:
            break
    return "".join(parts)


def roulette(pools):
    sec = section(pools, r"^## 八、意外輪盤", r"^## ")
    types = {}
    for m in re.finditer(r"^\|\s*(\d)\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|", sec, re.M):
        types[int(m.group(1))] = (m.group(2), m.group(3))
    used = re.findall(r"#(\d{3,})\s*(\d)(?!\d)", _used_block(sec) or sec)
    latest = max(used, key=lambda u: int(u[0])) if used else None
    last = int(latest[1]) if latest and int(latest[1]) != 0 else None
    last_round = latest[0] if last else None
    ex = ""
    m = re.search(r"[一二三四五六七]年級的樣子（舉例，不限）：(.+)", sec)  # ★L877：哪個年級的例子都抓
    if m:
        ex = m.group(1)
    return types, last, last_round, ex


def wildcard(pools):
    sec = section(pools, r"^## 八之二、隨機中大型變局", r"^## ")
    types = {}
    for m in re.finditer(r"^\|\s*\*\*(W\d+)\*\*\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|", sec, re.M):
        types[m.group(1)] = (m.group(2), m.group(3))
    used = re.findall(r"#(\d{3,})\s+(W\d+)", _used_block(sec) or sec)
    latest = max(used, key=lambda u: int(u[0])) if used else None
    last_round = int(latest[0]) if latest else None
    last_type = latest[1] if latest else None
    return types, last_round, last_type


def eval_wildcard(cur_round, cur_date, w_last_round, w_last_date):
    """L647 雙軌冷卻與彈性機率：同時看回合數與遊戲天數，不鎖死固定月分。
    慢節奏（一天好幾回）受 gap_days >= 2 保護不會同一天連爆；快節奏（一回好幾天）受 gap_rounds >= 4 與天數遞增兼顧。
    回傳 (eligible: bool, prob: float, gap_rounds: int, gap_days: int)。
    """
    if w_last_round is None:
        return True, 0.15, 0, 0
    gap_r = max(0, cur_round - w_last_round)
    gap_d = max(0, (cur_date - w_last_date).days) if (cur_date and w_last_date) else gap_r
    if gap_r < 4 or gap_d < 2:
        return False, 0.0, gap_r, gap_d
    prob_r = 0.15 if gap_r < 8 else min(0.55, 0.15 + (gap_r - 7) * 0.07)
    prob_d = 0.15 if gap_d < 25 else min(0.55, 0.15 + ((gap_d - 15) // 10) * 0.05)
    return True, max(prob_r, prob_d), gap_r, gap_d


def round_dates(log, gm_mod):
    """每回合對應的遊戲日期：已存回合直接用 gm.header_dates()（不漂年），未存回合從最後已存日往後推。"""
    import datetime as dt
    out = dict(gm_mod.header_dates())
    base = max(out.values()) if out else (gm_mod.game_date() or dt.date(gm_mod.YEAR_START, 9, 1))
    for m in re.finditer(r"^### #(\d+) ｜ (\d{1,2})/(\d{1,2})", log, re.M):
        n, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if n in out:
            continue
        cands = []
        for y in (base.year - 1, base.year, base.year + 1):
            try:
                cands.append(dt.date(y, mo, da))
            except ValueError:
                pass
        d = next((x for x in cands if x >= base - dt.timedelta(days=45)), cands[-1])
        out[n] = d
        base = max(base, d)
    return out


def ida_moves(pools):
    sec = section(pools, r"^## 九、Idalie 的主動出手池", r"^## ")
    body = sec.split("★**已用打勾**")[0]
    moves = []
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("★") and not line.startswith("★（") and not line.startswith("★**已用"):
            mv = re.sub(r"[★*]", "", line).strip()
            mv = re.sub(r"（.*?）", "", mv).strip()
            if mv:
                moves.append(mv)
    used_line = _used_block(sec)
    # L864：依回合號排（未存回合被插在最前面，原本取不到）；已存的本來就照順序＝結果不變
    recent = sorted(re.findall(r"｜#(\d{3,})\s+([^｜]+)", used_line), key=lambda u: int(u[0]))[-3:]
    return moves, recent


# L864（玩家 2026/11/28）：抽完招再抽一次結果；「有代價」從 07〈九之二〉抽一種缺陷
IDA_OUTCOMES = [
    (0.50, "成功", "照常；她不承認"),
    (0.70, "被看穿", "在場有人看出來（看懂多少照知情表）；她照樣不承認｜當面被講破就在 delta 寫〔戳破〕，這招以後不再抽"),
    (0.85, "遜", "弄巧成拙、出糗（02 二 L448）：先裝沒事，裝不住才認"),
    (1.00, "有代價", "這次真的傷到人或傷到關係，不是可愛的遜；後果留著，不當回合化解、不用道歉場收"),
]


def ending_hint():
    """★agy 2026/12/07：收尾唯一來源＝13_facets〈結構〉（含冷卻），不另抽。"""
    try:
        sys.path.insert(0, HERE)
        import facets
        import gm
        pool = facets.Pool(gm.read(facets.FILE))
        n = max([r[0] for r in gm.rounds(pending=True)[1]] or [0]) + 1
        ends = [f for f in pool.struct if f.cls == "收尾"]
        ok = [f.key for f in ends if not facets.blocked(pool, f, n, None)]
        no = [f.key for f in ends if facets.blocked(pool, f, n, None)]
        return "可用 " + "、".join(ok) + ("｜冷卻中 " + "、".join(no) if no else "")
    except Exception as ex:  # 13_facets 壞掉也不要讓抽籤整支掛掉
        return "（讀不到 13_facets：%s）" % ex


def ida_history(pools):
    """〈九〉已用打勾（含｜延續行）的全部紀錄 [(回合, 內容)]，含「無」；依回合號排。"""
    sec = section(pools, r"^## 九、Idalie 的主動出手池", r"^## ")
    used_line = _used_block(sec)
    if not used_line:
        return []
    rows = [(n, t.strip()) for n, t in re.findall(r"｜#(\d{3,})\s+([^｜]+)", used_line)]
    return sorted(rows, key=lambda u: int(u[0]))


def ida_flaws(pools):
    """07〈九之二〉的缺陷清單 [(名稱, 寫法)]。"""
    sec = section(pools, r"^## 九之二、", r"^## ")
    return re.findall(r"^- \*\*(.+?)\*\*：(.+)$", sec, re.M)


def busted_moves(moves, history):
    """被當面講破（紀錄裡有〔戳破〕）的招，自動抽籤以後不再抽（07〈九〉規矩；L2176：對戳破的人不再用，GM 可自己挑給不知情的人）。"""
    hit = [t for _, t in history if "〔戳破" in t]
    return [m for m in moves if any(m[:6] in t for t in hit)]


def ida_outcome(r, history):
    """r＝0～1 的亂數。上一次真的出手（不算「無」）已是有代價 → 這次改成功，不連續兩次。"""
    name, desc = next((nm, ds) for top, nm, ds in IDA_OUTCOMES if r < top)
    last = next((t for _, t in reversed(history) if t != "無" and not t.startswith("無（")), "")
    note = ""
    # L1123：最近兩次真的出手都「成功」→ 這次不准再成功（改被看穿）
    reals = [t for _, t in history if t != "無" and not t.startswith("無（")][-2:]
    if name == "成功" and len(reals) == 2 and all("〔成功" in t for t in reals):
        name, desc = IDA_OUTCOMES[1][1], IDA_OUTCOMES[1][2]
        note = "（最近兩次都成功 → 這次改被看穿，L1123）"
    if name == "有代價" and "〔有代價" in last:
        name, desc = IDA_OUTCOMES[0][1], IDA_OUTCOMES[0][2]
        note = "（上一次出手已是有代價 → 這次改成功，不連續兩次）"
    return name, desc, note


def pick_flaw(rng, flaws, history):
    """有代價時抽一種缺陷，避開上一次有代價用過的那種。"""
    if not flaws:
        return None
    last = next((t for _, t in reversed(history) if "〔有代價" in t), "")
    cand = [f for f in flaws if f[0] not in last] or flaws
    return rng.choice(cand)


def last_rounds(log, n=3):
    heads = re.findall(r"^### (#\d+) ｜ (.+)$", log, re.M)
    return heads[-n:]


OPENINGS = [
    "從對話中間開始（前面發生的事用一句帶過）",
    "從一個東西開始（信、作業、掉在地上的什麼）",
    "從別人的事開始（室友、Roz、雙胞胎、Penelope 自己的事）",
    "從課堂進行到一半開始",
    "從 Ida 那邊開始（Idalie 段先）",
    "從一個聲音或一句聽到的話開始",
    "直接跳到地點，不寫怎麼去的",
]
POV = [
    "整回合一場，不切視角",
    "Ellery 為主＋短的 Idalie 段（不放夜裡）",
    "Ida 為主（Idalie 段長），Ellery 只有開頭或結尾",
    "兩場不同地點，中間跳時間，不切視角",
    "Ellery 跟別人的戲為主（室友、Roz、老師），Ida 只出現一下",
    "〔同時・別處〕放中間，不放最後",
]
PLACES = [
    "大廳", "圖書館", "溫室", "天文塔", "琴房", "那個房間", "交誼廳",
    "走廊／樓梯", "教室（上課中）", "球場邊", "貓頭鷹棚", "廚房", "醫療廂房",
    "黑湖邊（天氣好的話）", "Flitwick 辦公室", "寢室（白天）",
]
OPENINGS_SUMMER = [
    "從餐桌或客廳聊到一半開始（前面用一句帶過）",
    "從一封剛到的信、報紙一角或收音機裡的一句話開始",
    "從家人的小事開始（爸、媽、Roz、真澄、Astoria 正在忙什麼）",
    "從剛出門或剛回來的門口開始（不寫整段交通）",
    "從 Ida 那邊開始（Idalie 段先，再切或整回都她）",
    "從手邊正在做的事開始（洗碗、練琴、翻舊書、餵馬、換電池）",
    "從身體或天氣的感覺開始（熱、聲音破掉、褲管短了、午後雷雨）",
]
POV_SUMMER = [
    "整回合 Ellery 側（家裡／外公家／球場／斜角巷），信穿插在其中",
    "整回合 Idalie 側（巴黎／南法／Greengrass 家／倫敦家／The Half Note）",
    "Ellery 側為主＋短的 Idalie 側（兩邊呼應同一件事或同一封信）",
    "Idalie 側為主＋短的 Ellery 側（或結尾一個對照）",
    "主視角＋〔同時・別處〕（原作線、Harry／Weasley 家、或大人圈一角）",
]
PLACES_SUMMER = [
    "劍橋家廚房／餐桌", "劍橋家客廳／後院", "劍橋街上／市場／車站", "外公家（Macmillan 宅）",
    "魁地奇球場", "斜角巷", "倫敦大宅琴房／房間", "倫敦大宅馬廄／餐桌",
    "巴黎訂製週會場／老宅", "南法祖母家院子", "Greengrass 家（琴房／馬廄）", "The Half Note 唱片行",
]
INTERLUDES_TERM = [
    "在場某個配角今天手上有件跟主角無關的小煩惱或小得意，順口聊兩句",
    "兩個人一起發呆、等人、躲雨或做一件沒意義的小事（無聊比做事更親近）",
    "天氣、樓梯、墨水、食物或衣服的小毛病帶出幾句自然鬥嘴",
    "一位最近久未出場的同學或老師順路經過，講兩句他自己的近況",
    "順手滲入半句長線背景色（收音機旋律、麻瓜與巫師生活落差、路人小反應），不必成場",
    "找人撲空或臨時改路線，意外看到別院同學正在忙自己的小事",
    "配角之間自己吵起來或互相吐槽，主角只在旁邊插一句看戲",
    "從一個隨手的小物件（紙條、借來的東西、零食、舊書頁）岔開聊三五句閒話",
]
INTERLUDES_SUMMER = [
    "家人或身邊大人今天有件自己的小煩惱／小習慣，主角只在旁邊看或搭一句",
    "天氣變化（午後雷雨、悶熱）或家務小事（洗碗、找東西、烤點心）自然岔出一段閒聊",
    "麻瓜世界與巫師世界的小落差（電視、收音機、郵票、硬幣、衣服、報紙）帶出兩句好笑反應",
    "貓頭鷹送信途中或拆信前的小插曲（信封皺掉、字寫歪、附帶奇怪小物）",
    "順手帶一句背景色（外面新聞半句、收音機歌聲、長輩客套話），點到就收",
    "突然發現一個小小的成長／身體變化（袖子短、破音、長高、練琴手感）順口帶過",
    "寫信寫到一半卡住／刪掉重寫，或跟身邊人聊起剛收到的遠方朋友八卦",
    "家裡或借住處的動物／小精靈（Brioche、Cassis、Pipeau、鄰居或街上的狗）順手冒出來干擾一下",
]


def main():
    args = sys.argv[1:]
    seed = None
    if "--seed" in args:
        seed = int(args[args.index("--seed") + 1])
    rng = random.Random(seed)
    pools = read("07_pools.md")
    # 2026/11/20：連 _pending 未存回合（前三回合骨架、上一回合的意外）
    sys.path.insert(0, HERE)
    import gm
    cur_mode = gm.mode()
    log = gm.log_text(pending=True)
    for n, f, dl in gm.pending_rounds():
        if n > gm.last_saved() and dl:
            dtxt = gm.read(dl)
            m = re.search(r"^accident:\s*(\d)", dtxt, re.M)
            if m:
                parts = pools.split("## 八、意外輪盤", 1)
                if len(parts) == 2:
                    parts[1] = parts[1].replace("★**已用打勾**", "★**已用打勾**｜#%d %s （未存）" % (n, m.group(1)), 1)
                    pools = "## 八、意外輪盤".join(parts)
            mi = re.search(r"^ida:\s*(.+)$", dtxt, re.M)
            if mi and not mi.group(1).strip().startswith("無"):
                parts = pools.split("## 九、Idalie 的主動出手池", 1)
                if len(parts) == 2:
                    parts[1] = parts[1].replace("★**已用打勾**", "★**已用打勾**｜#%d %s（未存）" % (n, mi.group(1).strip()), 1)
                    pools = "## 九、Idalie 的主動出手池".join(parts)
            mw = re.search(r"^wildcard:\s*(W\d+.*)$", dtxt, re.M)
            if mw:
                parts = pools.split("## 八之二、隨機中大型變局", 1)
                if len(parts) == 2:
                    parts[1] = parts[1].replace("★**已用打勾**", "★**已用打勾**｜#%d %s（未存）" % (n, mw.group(1).strip()), 1)
                    pools = "## 八之二、隨機中大型變局".join(parts)

    print("== 前三回合（模式：%s｜骨架要至少兩項不同）==" % cur_mode)
    for num, head in last_rounds(log):
        print(f"{num}: {head[:160]}")
    print()

    # 地點輪替（只在學期模式查課堂連用）
    if cur_mode != "暑假":
        recent = last_rounds(log, 4)
        cls = sum(1 for _, h in recent if re.search(r"教室|溫室|課", h.split("（")[0]))
        if cls >= 3:
            print(f"★地點：最近 {len(recent)} 回合有 {cls} 回合主場景在上課 → 這回合主場景換到課堂以外（交誼廳、大廳、寢室、圖書館、走廊）")
            print()

    # 隨機中大型變局（Wildcard｜L647：雙軌冷卻〔回合＋天數〕、不鎖死節奏、完全隱藏不預告）
    w_types, w_last_round, w_last_type = wildcard(pools)
    rdates = round_dates(log, gm)
    cur_round = max(rdates) if rdates else 0
    cur_date = rdates.get(cur_round)
    w_last_date = rdates.get(w_last_round) if w_last_round else None
    if w_types:
        print("== 隨機中大型變局（07 八之二｜L647 偏寫實・雙軌不鎖死節奏・完全隱藏不預告）==")
        elig, prob, gap_r, gap_d = eval_wildcard(cur_round, cur_date, w_last_round, w_last_date)
        if not elig:
            print(f"冷卻中（上次變局 #{w_last_round}，距今 {gap_r} 回合／{gap_d} 天；須至少隔 4 回合且跨 2 天，防慢節奏同日連爆）")
        elif rng.random() < prob:
            w_choices = [k for k in w_types if k != w_last_type] or list(w_types)
            wp = rng.choice(w_choices)
            print(f"★★★ 觸發隨機變局（絕不對玩家預告，直接爆入劇情！）：{wp} {w_types[wp][0]}（{w_types[wp][1]}）")
            print("★ 優先於軟排程，可延續 2–4 回合、後果真實留存；delta 請記 wildcard: %s（摘要）" % wp)
        else:
            since_txt = f"上次 #{w_last_round} 距今 {gap_r} 回合／{gap_d} 天" if w_last_round is not None else "尚無前次紀錄"
            print(f"未觸發（檢定機率 {int(prob * 100)}%｜{since_txt}）")
        print()

    types, last, last_round, ex = roulette(pools)
    choices = [k for k in types if k != last] or list(types)
    pick = rng.choice(choices)
    print("== 意外（07 八）==")
    # 玩家 2026/11/18（#570 後）：意外還是優先，但大約一半的回合抽到「沒意外」
    if rng.random() < 0.5:
        print("抽到：0 沒意外（這回合照選項演，不硬塞突發事件；「已查」寫「無意外」）")
        pool_il = INTERLUDES_SUMMER if cur_mode == "暑假" else INTERLUDES_TERM
        print("【生活小插曲靈感（選用，合氣氛就順手帶幾句、不合略過）】：%s" % rng.choice(pool_il))
        print()
        pick = None
    if pick is not None and last:
        print(f"上一回合（#{last_round}）是 {last} {types.get(last, ('?',))[0]} → 這回合排除")
    if pick is not None:
        print(f"抽到：{pick} {types[pick][0]}（{types[pick][1]}）")
        if pick == 8:
            print("★動物偏好（L617）：GM 自創動物一律不出貓、優先用狗（或貓頭鷹／馬等）；原作既有貓僅於必要時帶過。")
        if ex and cur_mode != "暑假":
            for part in ex.split("｜"):
                if part.startswith(str(pick)):
                    print(f"參考例子：{part}")
        print("不合就再跑一次；抽到就演出後果（L1430）。每三件至少一件有籽（存檔時寫進 delta 的 seeds）。")
        print()

    op = OPENINGS_SUMMER if cur_mode == "暑假" else OPENINGS
    pv = POV_SUMMER if cur_mode == "暑假" else POV
    pl = PLACES_SUMMER if cur_mode == "暑假" else PLACES
    print("== 骨架建議（%s）==" % cur_mode)
    print("開場：" + rng.choice(op))
    print("視角：" + rng.choice(pv))
    print("收尾：" + ending_hint())
    print("地點：" + "＋".join(rng.sample(pl, 2)))
    print()

    if "--ida" in args:
        moves, recent = ida_moves(pools)
        recent_txt = "｜".join(f"#{r[0]} {r[1].strip()}" for r in recent)
        history = ida_history(pools)
        busted = busted_moves(moves, history)
        live = [m for m in moves if m not in busted]
        cand = [m for m in live if not any(m[:6] in r[1] for r in recent)] or live or moves
        print("== Ida 暗中出手（07 九）==")
        if recent_txt:
            print("最近用過：" + recent_txt[:300])
        # L1123（玩家 2026/12/03「我一直在看她暗示我」）：間隔放寬到 6–8 回；未存回合的 ida: 也算
        real = [(int(n), t) for n, t in history if t != "無" and not t.startswith("無（")]
        for pn, _, dl in gm.pending_rounds():
            mm = re.search(r"^ida:\s*(.+)$", gm.read(dl), re.M) if dl else None
            if mm and not mm.group(1).startswith("無"):
                real.append((pn, mm.group(1)))
        real.sort()
        cur_n = max([r[0] for r in gm.rounds(pending=True)[1]] or [0]) + 1
        gap = cur_n - real[-1][0] if real else 99
        if gap < 6:
            print("冷卻中（上次真的出手 #%d，間隔要 6–8 回；這回 ida: 無）" % real[-1][0])
            print()
            return
        print("抽到：" + rng.choice(cand))
        print("她不承認；旁邊的人有時看到，看懂多少看他知道多少。")
        # L864：以上輸出與舊版完全相同（亂數順序不變）；結果與缺陷一律接在後面
        name, desc, note = ida_outcome(rng.random(), history)
        print("結果（07 九之二｜L864）：%s——%s%s" % (name, desc, note))
        tag = name
        if name == "有代價":
            fl = pick_flaw(rng, ida_flaws(pools), history)
            if fl:
                print("缺陷：%s——%s" % fl)
                tag = "有代價：%s" % fl[0]
            else:
                print("缺陷：（07〈九之二〉讀不到清單，自己挑一種）")
        if busted:
            print("已戳破、不再抽：" + "、".join(busted))
        print("delta 寫 ida: 招〔%s〕；這回合她沒出手就寫 ida: 無" % tag)


if __name__ == "__main__":
    main()
