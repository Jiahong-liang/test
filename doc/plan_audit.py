#!/usr/bin/env python3
"""開學前盤點（2026/12/07 玩家「劇情實際上根本沒被安排進去」；Claude×agy）：每學年開學前規劃時跑，逐條打勾。

用法：python3 -X utf8 -I doc/plan_audit.py --year 1994     （＝1994/9–1995/8 這一學年）

列三種「定了、但演前不會被讀到」的東西：
  ① 帳本「定案」列，日期落在這學年、任何排程（活檔／未來檔／已演）都沒引用這個 L
  ② 帳本「定案」列，日期寫「—」但內容提到這學年（年份或年級），排程也沒引用 → 候選（人工判斷：排進排程、掛 14_threads，或標「設定免排」）
  ③ 種子期限落在這學年、沒有任何排程引用這顆種
處置：排進排程（cal.py add，出處欄寫 L／種）、掛 14_threads、或在帳本落地欄補「設定免排」。不是每條都要演——是每條都要有「演前看得到的歸宿」。
"""
import argparse
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

GRADE = {1991: "一年級", 1992: "二年級", 1993: "三年級", 1994: "四年級", 1995: "五年級", 1996: "六年級", 1997: "七年級"}


def audit(year, ledger_text, cal_text, seeds_text):
    lo, hi = dt.date(year, 9, 1), dt.date(year + 1, 8, 31)
    out = {"dated": [], "undated": [], "seeds": []}
    words = [str(year) + "/", str(year + 1) + "/", GRADE.get(year, "@@")]
    for line in ledger_text.split("\n"):
        m = re.match(r"^\| (L\d+) \|", line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7 or not cells[4].startswith("定案"):
            continue
        lid = m.group(1)
        if re.search(r"(?<![\w])%s(?!\d)" % lid, cal_text) or "免排" in cells[6]:
            continue
        try:
            d = dt.date.fromisoformat(cells[2])
        except ValueError:
            d = None
        if d and lo <= d <= hi:
            out["dated"].append((lid, cells[2], gm.clip(cells[1], 90)))
        elif d is None and any(w in cells[1] for w in words):
            out["undated"].append((lid, gm.clip(cells[1], 90)))
    for line in seeds_text.split("\n"):
        m = re.match(r"^(\d+)\. ", line)
        dl = re.search(r"〔期限：([^〕]+)〕", line)
        if not (m and dl) or re.search(r"種\s?%s(?!\d)" % m.group(1), cal_text):
            continue
        for tok in re.split(r"[、／，,]", dl.group(1)):
            span = gm.parse_when(tok.strip()) if re.match(r"^(?:\d{4}/)?\d{1,2}", tok.strip()) else None
            if span and lo <= span[1] <= hi:
                out["seeds"].append((m.group(1), dl.group(1), gm.clip(line, 90)))
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, required=True, help="學年開始那年（1994＝1994/9–1995/8）")
    a = ap.parse_args()
    cal = "\n".join(gm.read(n) for n in (gm.CAL_ACTIVE, gm.CAL_FUTURE, gm.CAL_DONE) if gm.exists(n))
    r = audit(a.year, gm.read("09_ledger.md"), cal, gm.read("12_seeds.md"))
    print("==== %d–%d 學年開學前盤點（每條要有演前看得到的歸宿）====" % (a.year, a.year + 1))
    print("① 有日期、排程沒引用的定案 %d 條" % len(r["dated"]))
    for x in r["dated"]:
        print("  - %s %s %s" % x)
    print("② 日期寫「—」、提到這學年、排程沒引用的定案 %d 條（候選，人工判斷）" % len(r["undated"]))
    for x in r["undated"]:
        print("  - %s %s" % x)
    print("③ 期限在這學年、排程沒引用的種子 %d 顆" % len(r["seeds"]))
    for x in r["seeds"]:
        print("  - 種%s〔期限：%s〕%s" % x)


if __name__ == "__main__":
    main()
