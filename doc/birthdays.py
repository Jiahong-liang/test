# birthdays.py｜生日總表 → 10_calendar（L1128，玩家 2026/12/03「這些規劃應該每年都要先寫進去 calendar 吧」）
#
# 單一來源：03_design 六-59〈生日總表〉的 `@生日 名字｜月/日｜等級｜從哪年｜到哪年｜提示` 行。
#
#   python3 -X utf8 -I doc/birthdays.py                 列出目前學年每個生日有沒有排進 10_calendar（含已演 cold/calendar_done）
#   python3 -X utf8 -I doc/birthdays.py --year 1994     指定學年（1994＝1994/9–1995/8）
#   python3 -X utf8 -I doc/birthdays.py --year 1994 --write   把沒排的寫進 10_calendar（骨架；內容演前再補）
#
# 每學年開學前規劃時跑一次 --write（00_rules〈最優先②〉8之二）；check_consistency 會用 missing() 抓本學年還沒排的。
import argparse
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

ROW_RE = re.compile(r"@生日\s+([^｜]+)｜(\d{1,2})/(\d{1,2}|\?)｜([^｜]+)｜(\d{4})｜([^｜]+)｜(.*)$")
TIER_HINT = {"最重": "一整回", "中重": "整場", "中": "半場／一小段", "輕": "一兩句或順帶"}


def table():
    rows = []
    for line in gm.read("03_design.md").split("\n"):
        m = ROW_RE.search(line)
        if not m:
            continue
        name, mo, day, tier, since, until, hint = m.groups()
        rows.append({"name": name.strip(), "m": int(mo), "d": None if day == "?" else int(day),
                     "tier": tier.strip(), "since": int(since),
                     "until": None if until.strip() in ("—", "-", "") else int(until), "hint": hint.strip()})
    return rows


def date_in(year, r):
    """year＝學年開始的西元年（9 月那年）；9–12 月在 year，1–8 月在 year+1。"""
    y = year if r["m"] >= 9 else year + 1
    return y


def calendar_text():
    txt = gm.read("10_calendar.md")
    done = os.path.join(gm.DOC, "cold", "calendar_done.md")
    if os.path.exists(done):
        txt += "\n" + open(done, encoding="utf-8").read()
    return txt


def scheduled(r, y, cal):
    if r["d"] is None:
        pat = re.compile(r"%d/%d(?!\d)[^\n]*生日[^\n]*%s|%d/%d(?!\d)[^\n]*%s[^\n]*生日" % (y, r["m"], re.escape(r["name"]), y, r["m"], re.escape(r["name"])))
    else:
        pat = re.compile(r"%d/%d/%d(?!\d)[^\n]*生日" % (y, r["m"], r["d"]))
    return bool(pat.search(cal))


def active(r, year):
    y = date_in(year, r)
    return r["since"] <= y and (r["until"] is None or y <= r["until"])


def missing(year, after=None):
    """回傳這學年還沒排進 10_calendar 的生日（after＝只看這天以後的）。"""
    cal = calendar_text()
    out = []
    for r in table():
        if not active(r, year):
            continue
        y = date_in(year, r)
        if after is not None and r["d"] is not None and dt.date(y, r["m"], r["d"]) < after:
            continue
        if not scheduled(r, y, cal):
            out.append((r, y))
    return out


def current_school_year():
    n = int(gm.LOG_RE.match(os.path.basename(gm.CUR_LOG)).group(1)) if hasattr(gm, "CUR_LOG") else 3
    return gm.school_year_start(n)


def next_c():
    nums = [int(x) for x in re.findall(r"\[C(\d+)\]", calendar_text())]
    return max(nums) + 1


def write(year):
    miss = missing(year)
    if not miss:
        print("這學年的生日都排好了。")
        return
    p = os.path.join(gm.DOC, "10_calendar.md")
    lines = open(p, encoding="utf-8").read().split("\n")
    n = next_c()
    new = []
    for r, y in miss:
        if r["d"] is None:
            when = "%d/%d" % (y, r["m"])
        else:
            when = "%d/%d/%d（%s）" % (y, r["m"], r["d"], gm.WEEK[dt.date(y, r["m"], r["d"]).weekday()])
        kind = "硬" if r["tier"] in ("最重", "中重", "中") and r["d"] is not None else "軟"
        new.append("- [C%d] %s | %s | 【生日｜%s（L1128 認真程度：%s・%s）】%s｜★內容演前定（這一年他／她在幹嘛、誰記得、送什麼）| 03 六-59 生日總表、L1128"
                   % (n, when, kind, r["name"], r["tier"], TIER_HINT.get(r["tier"], ""), r["hint"]))
        n += 1
    anchor = [i for i, l in enumerate(lines) if l.startswith("- [C")]
    at = anchor[-1] + 1 if anchor else len(lines)
    lines[at:at] = new
    open(p, "w", encoding="utf-8").write("\n".join(lines))
    print("寫進 10_calendar %d 條：" % len(new))
    for l in new:
        print("  " + l[:90])
    print("（save.py 存檔時會照日期排序；記得 git add doc 並記一列 09_ledger）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, help="學年開始的西元年（9 月那年）")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    year = a.year or current_school_year()
    if a.write:
        write(year)
        return
    cal = calendar_text()
    print("== %d–%d 學年生日（03 六-59 生日總表）==" % (year, year + 1))
    for r in sorted(table(), key=lambda r: (r["m"] < 9, r["m"], r["d"] or 0)):
        if not active(r, year):
            continue
        y = date_in(year, r)
        ok = scheduled(r, y, cal)
        print("  %s %d/%d/%s %-10s %s｜%s" % ("✓" if ok else "✗ 沒排", y, r["m"], r["d"] or "?", r["name"], r["tier"], r["hint"]))


if __name__ == "__main__":
    main()
