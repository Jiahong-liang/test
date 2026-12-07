# 查證：寫到一件事之前，用這支查「有沒有演過／設定是什麼／排了什麼」，不用整檔讀。
#
#   python -X utf8 -I doc/q.py L428            帳本那一列（熱檔、冷檔都找）
#   python -X utf8 -I doc/q.py 種433 / C045     種子／排程那一條
#   python -X utf8 -I doc/q.py "#498"          那一回合的標題、待選、已查（加 --full 印全文）
#   python -X utf8 -I doc/q.py 太妃糖 Michael   同一句（｜分段）裡同時出現這些詞的片段；先熱檔，再冷檔與 log
#   選項：--hot 只查熱檔  --log 只查 log（看有沒有演過、原話怎麼講）  --max N（預設 25）  --ctx N（每段最多幾字，預設 220）
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

# 2026/11/20：_pending 的未存回合也查得到（標「未存」）
PEND = [f for n, f, _ in gm.pending_rounds() if n > gm.last_saved()]


def show_round(n, full):
    for name in gm.LOGS + PEND:
        lines, rs = gm.rounds(name)
        for num, head, i, j in rs:
            if num == n:
                body = lines[i:j]
                if full:
                    print("\n".join(body).rstrip())
                    return True
                print(head)
                text = "\n".join(body)
                k = text.find("▶待選")
                if k >= 0:
                    print(text[k:].rstrip())
                return True
    return False


def search(terms, files, mx, ctx, is_log=False):
    n = 0
    for name in files:
        if not gm.exists(name):
            continue
        cur = ""
        for ln, line in enumerate(gm.read(name).split("\n"), 1):
            if is_log:
                m = gm.HEAD_RE.match(line)
                if m:
                    cur = "#" + m.group(1)
                    line = gm.clip(line, 400)
            if not all(t in line for t in terms):
                continue
            frs = [f for f in re.split(r"｜", line) if all(t in f for t in terms)] or \
                  [f for f in re.split(r"｜", line) if any(t in f for t in terms)]
            for f in frs[:3]:
                print("%s:%d%s  %s" % (name, ln, (" " + cur) if cur else "", gm.clip(f.strip(), ctx)))
                n += 1
                if n >= mx:
                    print("…（超過 %d 筆，加關鍵字縮小，或用 --max）" % mx)
                    return n
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terms", nargs="+")
    ap.add_argument("--hot", action="store_true")
    ap.add_argument("--log", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--max", type=int, default=25)
    ap.add_argument("--ctx", type=int, default=220)
    a = ap.parse_args()

    if len(a.terms) == 1:
        t = a.terms[0]
        if re.fullmatch(r"L\d{3,4}", t):
            rows = gm.ledger_rows()
            print("%s\n%s" % rows[t] if t in rows else "找不到 " + t)
            return
        m = re.fullmatch(r"種子?(\d+)", t)
        if m:
            sd = gm.seeds()
            print("%s\n%s" % sd[m.group(1)] if m.group(1) in sd else "找不到種子 " + m.group(1))
            return
        if re.fullmatch(r"C\d+", t):
            hit = False
            for name in ["10_calendar.md", "cold/calendar_future.md", "cold/calendar_done.md"]:
                if gm.exists(name):
                    _, blk = gm.cal_pop(gm.read(name), t)  # ★L1186 整塊（含子行）
                    if blk:
                        print(name + "\n" + "\n".join(blk))
                        hit = True
                        break
            beats = gm.cal_beats_done(t)
            if beats:
                print("── 已演／不演的拍（cold/calendar_done）──\n" + "\n".join(l for _, _, l in beats))
            if hit or beats:
                return
            print("找不到 " + t)
            return
        m = re.fullmatch(r"#(\d+)", t)
        if m:
            if not show_round(int(m.group(1)), a.full):
                print("找不到回合 " + t)
            return

    n = 0
    if not a.log:
        print("—— 熱檔 ——")
        n = search(a.terms, gm.HOT, a.max, a.ctx)
    if not a.hot:
        if not a.log and n < a.max:
            print("—— 冷檔 ——")
            n += search(a.terms, gm.COLD, max(5, a.max - n), a.ctx)
        if n < a.max or a.log:
            print("—— log（演過的原文）——")
            search(a.terms, gm.LOGS + PEND, a.max if a.log else max(5, a.max - n), a.ctx, is_log=True)


if __name__ == "__main__":
    main()
