#!/usr/bin/env python3
"""草稿寫完後一次跑完（2026/12/13 玩家同意：省呼叫次數，品質不降）。

用法：python -X utf8 -I doc/post.py N
  1. check_draft（安靜模式：終端只印要處理清單＋CHECK_END；全文寫在暫存檔）
  2. 草稿「已查」裡已有 [CHECK_END: …] → 自動換成這次的碼（改稿後重跑不必再手改）
  3. 還沒有 N.delta.md → 跑 delta_stub 產 delta 骨架＋印「已查」骨架
     已有 N.delta.md 且沒有 TODO → 跑 save.py --pending --dry（存檔試跑，看守門過不過）
一回合的標準流程：brief（1）→ Read 簡報（1–2）→ 批次查證（1）→ Write 草稿（1）→ post（1）
→ 一次改完＋Write delta（1–2）→ post 再跑（1，含試存）。目標 ≤12 次工具呼叫。
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gm  # noqa: E402


def run(args):
    r = subprocess.run([sys.executable, "-X", "utf8", "-I"] + args, capture_output=True,
                       encoding="utf-8", errors="replace", cwd=os.path.dirname(HERE))
    return (r.stdout + r.stderr).rstrip()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or not sys.argv[1].isdigit():
        print(__doc__)
        sys.exit(2)
    n = int(sys.argv[1])
    draft = os.path.join(HERE, "_pending", "%d.md" % n)
    delta = os.path.join(HERE, "_pending", "%d.delta.md" % n)
    if not os.path.exists(draft):
        print("找不到 %s" % draft)
        sys.exit(2)
    out = os.path.join(tempfile.gettempdir(), "hogwarts_check_%d.out" % n)
    chk = run([os.path.join(HERE, "check_draft.py"), draft, out])
    print(chk)
    m = re.search(r"\[CHECK_END: (\w+)\]", chk)
    if m:
        text = open(draft, encoding="utf-8").read()
        new = re.sub(r"\[CHECK_END: (?:\w+)\]", "[CHECK_END: %s]" % m.group(1), text)
        if new != text:
            open(draft, "w", encoding="utf-8", newline="\n").write(new)
            print("（草稿「已查」的 CHECK_END 已自動換成 %s）" % m.group(1))
    print()
    if not os.path.exists(delta):
        print("=== delta_stub ===")
        print(run([os.path.join(HERE, "delta_stub.py"), str(n)]))
        return
    dtxt = open(delta, encoding="utf-8").read()
    if "TODO" in dtxt or "TODO" in open(draft, encoding="utf-8").read():
        print("（delta 或已查還有 TODO → 補完再跑 post.py %d，會順便試存）" % n)
        return
    print("=== save.py --pending --dry ===")
    res = run([os.path.join(HERE, "save.py"), "--pending", "--dry"])
    lines = res.splitlines()
    print("\n".join(lines[-30:]) if len(lines) > 30 else res)


if __name__ == "__main__":
    main()
