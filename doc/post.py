#!/usr/bin/env python3
"""草稿寫完後一次跑完（引擎 2.0：四條硬紅線守門＋極簡 delta 骨架／試存）。

用法：python3 -X utf8 -I doc/post.py N [--v1]
  1. check_draft（預設 2.0 四條硬紅線：事實課表／台灣口語去油／世界觀／去劇透）
  2. 還沒有 N.delta.md → 跑 delta_stub 產極簡 delta 骨架
     已有 N.delta.md 且沒有 TODO → 直接跑 save.py --pending --dry 試存驗收
"""
import os, re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def run(args):
    r = subprocess.run([sys.executable, "-X", "utf8", "-I"] + args, capture_output=True,
                       encoding="utf-8", errors="replace", cwd=os.path.dirname(HERE))
    return (r.stdout + r.stderr).rstrip()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    if not args or not args[0].isdigit():
        print(__doc__)
        sys.exit(2)
    n = int(args[0])
    draft = os.path.join(HERE, "_pending", "%d.md" % n)
    delta = os.path.join(HERE, "_pending", "%d.delta.md" % n)
    if not os.path.exists(draft):
        print("找不到 %s" % draft)
        sys.exit(2)
    chk_cmd = [os.path.join(HERE, "check_draft.py"), draft] + (["--v1"] if "--v1" in flags else [])
    print(run(chk_cmd))
    print()
    import brief
    print(brief.chat_gap() + "\n" + brief.activity_line() + "\n（交稿時把上面幾行照抄給玩家；有★就先改；有瞎聊沒標就補進標題；聊天長出的約定開種子、開頭寫 [瞎聊後續]）\n")
    if not os.path.exists(delta):
        print("=== delta_stub（2.0 極簡骨架）===")
        print(run([os.path.join(HERE, "delta_stub.py"), str(n)]))
        return
    dtxt = open(delta, encoding="utf-8").read()
    if "TODO" in dtxt:
        print("（%d.delta.md 還有 TODO → 補完再跑 post.py %d，會自動試存）" % (n, n))
        return
    print("=== save.py --pending --dry ===")
    res = run([os.path.join(HERE, "save.py"), "--pending", "--dry"])
    lines = res.splitlines()
    print("\n".join(lines[-30:]) if len(lines) > 30 else res)
    # ★2026/12/14 玩家定減法：防漏雷達不在動筆前印，寫完設計待選時才看（不硬塞）
    try:
        full = open(os.path.join(HERE, "_pending", "brief.md"), encoding="utf-8").read()
        m = re.search(r"======== 防漏雷達[^\n]*\n(.*?)(?=\n========|\Z)", full, re.S)
        if m and m.group(1).strip():
            print("\n=== 選項靈感（防漏雷達｜久沒演的區塊，合適才放進待選，不硬塞）===")
            print(m.group(1).strip())
    except OSError:
        pass


if __name__ == "__main__":
    main()
