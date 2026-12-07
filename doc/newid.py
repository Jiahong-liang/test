#!/usr/bin/env python3
"""開新編號（L 帳本／C 排程／種 種子）不撞號——多個對話同時在改也一樣（玩家 2026/12/07「有可能會開多對話」）。

用法：python3 -X utf8 -I doc/newid.py L|C|種 [說明]
  → git pull → 取「檔內最大號＋保留表最大號」＋1 → 寫進 doc/_ids.md → commit＋push「保留」。
    push 被拒（別的對話剛推了）→ 再 pull、重取號，最多 5 次。印出保留到的號碼。
  不是 git 目錄、或設了 HOGWARTS_NO_RESERVE=1（測試）→ 只算號碼、不保留。

原理：號碼要「先推上去才算數」，推得上去的那一個對話才拿到；別的對話 pull 後自然往下一個。
cal.py add 會自動用這支；save.py 開新 L／種時也把保留表算進最大號。check_consistency 對保留表撞號報 ERROR、保留兩天還沒用 WARN。
"""
import datetime as dt
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

IDS = "_ids.md"
HEAD = "# _ids ｜ 開新編號的保留表（newid.py 寫；一行一號，先推上去的算數）\n\n"


def reserved(kind=None, text=None):
    """保留表裡的 [(種類, 號碼, 原行)]。"""
    text = text if text is not None else (gm.read(IDS) if gm.exists(IDS) else "")
    out = []
    for line in text.split("\n"):
        m = re.match(r"^- (L|C|種)(\d+)｜", line)
        if m and (kind is None or m.group(1) == kind):
            out.append((m.group(1), int(m.group(2)), line))
    return out


def next_number(kind):
    res = [n for _, n, _ in reserved(kind)]
    if kind == "L":
        nums = [int(k[1:]) for k in gm.ledger_rows()]
        return "L%d" % (max(nums + res + [0]) + 1)
    if kind == "C":
        texts = tuple(gm.read(n) for n in (gm.CAL_ACTIVE, gm.CAL_FUTURE, gm.CAL_DONE) if gm.exists(n))
        return gm.next_cal_id(*(texts + ("\n".join("- [C%03d]" % n for n in res),)))
    if kind == "種":
        nums = []
        for name in ("12_seeds.md", "cold/seeds_done.md"):
            if gm.exists(name):
                nums += [int(x) for x in re.findall(r"(?m)^(\d+)\. ", gm.read(name))]
        return "種%d" % (max(nums + res + [0]) + 1)
    raise SystemExit("種類只能是 L、C、種")


def _git(*args):
    return subprocess.run(["git", "-C", gm.DOC] + list(args), capture_output=True, text=True, encoding="utf-8")


def can_reserve():
    return os.environ.get("HOGWARTS_NO_RESERVE") != "1" and _git("rev-parse", "--is-inside-work-tree").returncode == 0


def reserve(kind, note=""):
    """保留一個號碼並推上去；回傳號碼字串（L1196／C247／種935）。不能保留時只回算出來的號碼。"""
    if not can_reserve():
        return next_number(kind)
    for _ in range(5):
        _git("pull", "-q", "--no-rebase")
        nid = next_number(kind)
        text = gm.read(IDS) if gm.exists(IDS) else HEAD
        line = "- %s｜%s｜%s" % (nid, dt.datetime.now().strftime("%Y-%m-%d %H:%M"), (note or "").replace("\n", " ")[:80])
        gm.write(IDS, text.rstrip("\n") + "\n" + line + "\n")
        _git("add", IDS)
        c = _git("commit", "-q", "-m", "保留編號 %s %s" % (nid, note[:40]), "--", IDS)  # 只提交保留表，不帶走別的暫存
        if c.returncode != 0:
            raise SystemExit("保留表 commit 失敗：%s" % (c.stderr or c.stdout).strip()[:200])
        if _git("push", "-q").returncode == 0:
            return nid
        # 推不上去＝別人先拿了 → 只撤回「剛剛這一個保留 commit」與這個檔（不碰工作區其他修改），再 pull 重取號
        if nid in _git("log", "-1", "--format=%s").stdout:
            _git("reset", "-q", "HEAD~1")
            _git("checkout", "-q", "--", IDS)
    raise SystemExit("保留編號一直推不上去（網路？）：先 git pull 看看，或手動處理")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    print(reserve(sys.argv[1], " ".join(sys.argv[2:])))


if __name__ == "__main__":
    main()
