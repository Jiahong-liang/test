#!/usr/bin/env python3
"""長線鋪陳追蹤（L1121，2026/12/03）。

起因：沒有日期的長線（Tracey 喜歡 Cedric、Terry 喜歡 Daphne…）只寫在知情表、種子裡，brief 不印 → GM 不會自己鋪，一漏就是好幾個月。
做法：doc/14_threads.md 每條線一行，自己定間隔與關鍵字；這裡掃 log（含 _pending）正文，算上次碰到是第幾回，超過間隔就提醒。
★不寫死：間隔、關鍵字、下一拍都寫在 14_threads.md，改那一檔就好；線收了把那行刪掉或在行尾寫「｜收」。
格式：@線 名稱｜每 N 回｜正規式｜下一拍：…
話題池（07_pools 二～七）另算：最近一次 ☑#N 或 _pending delta 的 topic:，連續 TOPIC_GAP 回沒用就提醒。
"""
import re

import gm

LINE_RE = re.compile(r"^@線\s*(.+?)｜每\s*(\d+)\s*回｜(.+?)｜(下一拍：.*?)(?:｜起：(\d{4})/(\d{1,2})/(\d{1,2}))?$")
TOPIC_GAP = 3


def prose(block):
    """一回合的正文：去掉標題、▶玩家選、待選與已查以後。"""
    body = block.split("▶待選")[0]
    return "\n".join(l for l in body.split("\n")[1:] if not l.startswith("▶"))


def parse(text=None):
    text = text if text is not None else (gm.read("14_threads.md") if gm.exists("14_threads.md") else "")
    out = []
    for line in text.split("\n"):
        if line.rstrip().endswith("｜收"):
            continue
        m = LINE_RE.match(line.strip())
        if m:
            start = gm.dt.date(int(m.group(5)), int(m.group(6)), int(m.group(7))) if m.group(5) else None
            out.append({"name": m.group(1).strip(), "every": int(m.group(2)), "pat": m.group(3).strip(),
                        "next": m.group(4).strip(), "start": start})
    return out


def last_hits(threads, lines, rs):
    """{名稱: 最後命中的回合號或 None}"""
    res = {t["name"]: None for t in threads}
    for n, _, i, j in rs:
        body = prose("\n".join(lines[i:j]))
        for t in threads:
            try:
                if re.search(t["pat"], body):
                    res[t["name"]] = n
            except re.error:
                pass
    return res


def overdue(lines, rs, text=None, today=None):
    """[(名稱, 間隔, 上次回合或 None, 隔幾回, 下一拍)]，只回到期的；照隔最久排。"""
    if not rs:
        return []
    last = rs[-1][0]
    threads = parse(text)
    hits = last_hits(threads, lines, rs)
    out = []
    for t in threads:
        if t["start"] and today and today < t["start"]:
            continue
        h = hits[t["name"]]
        gap = last - h if h else None
        if h is None or gap >= t["every"]:
            out.append((t["name"], t["every"], h, gap, t["next"]))
    out.sort(key=lambda x: -(x[3] if x[3] is not None else 9999))
    return out


def topic_gap(pools_text, pdelta, last):
    """話題池最近一次用到的回合與隔幾回（從沒用過回 (None, None)）。"""
    sec = pools_text.split("## 二～七、日常素材庫", 1)
    body = sec[1].split("\n## ", 1)[0] if len(sec) > 1 else ""
    used = [int(x) for x in re.findall(r"☑\s*#(\d+)", body)]
    for n, d in (pdelta or {}).items():
        if re.search(r"^topic:\s*\S", d, re.M):
            used.append(int(n))
    if not used:
        return None, None
    u = max(used)
    return u, last - u
