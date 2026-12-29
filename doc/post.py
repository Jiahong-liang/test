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


# L1616（玩家 2026/12/19「那你真的要認真盯喔」）：GM 最常犯＝話講一半就停住、太工整
HALF_RE = re.compile(r"停了(?:一下|一拍|半拍|兩秒)|頓了一下|停住了|[講說]到一半|張(?:了張|開)嘴|沒有?[講說]完|又閉上|吞回去")


def watch_lines(n, text):
    """交稿盯稿：回傳要印的幾行。只數正文（▶待選、已查以後不算）。"""
    body = re.split(r"\n(?:\*\*)?(?:▶待選|已查：)", text)[0]
    hits = [body[max(0, m.start() - 12):m.end() + 4].replace("\n", " ") for m in HALF_RE.finditer(body)]
    out = []
    if len(hits) >= 4:
        out.append("· 盯★停住、話講一半 %d 次（平常 0–3）→ 挑幾處讓人講完、吵起來、笑出來或做一件事：%s" % (len(hits), "／".join(hits)))
    if HALF_RE.search(body.rstrip()[-120:]):
        out.append("· 盯★結尾又停在沒講出口 → 換成有結果的收尾")
    out.append("· 盯：這一回哪裡太剛好、太工整？（首尾呼應、金句、旁白替人解釋）有就改掉，交稿附一句改了哪裡；沒有就不寫")
    if n % 10 == 0:
        out.append("· 盯★每十回：#%d–#%d 裡 Idalie 有沒有做過一件讓人意外、但讓人信的事？寫回數＋動作＋照標籤會猜她怎麼做；說不出回數＝沒有，連續兩次沒有 → 下一回替她排一個" % (n - 9, n))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    import agy as _agy_lock
    raw_argv, as_agent = _agy_lock.pop_as_arg(sys.argv[1:])
    args = [a for a in raw_argv if not a.startswith("--")]
    flags = [a for a in raw_argv if a.startswith("--")]
    if not args or not args[0].isdigit():
        print(__doc__)
        sys.exit(2)
    _agy_lock.check_owner_gate("post.py", explicit=as_agent)
    n = int(args[0])
    draft = os.path.join(HERE, "_pending", "%d.md" % n)
    delta = os.path.join(HERE, "_pending", "%d.delta.md" % n)
    if not os.path.exists(draft):
        print("找不到 %s" % draft)
        sys.exit(2)
    chk_cmd = [os.path.join(HERE, "check_draft.py"), draft] + (["--v1"] if "--v1" in flags else [])
    print(run(chk_cmd))
    print()
    print("\n".join(watch_lines(n, open(draft, encoding="utf-8").read())) + "\n")
    import num_check  # ★L2143 玩家 2026/12/29「都太會數數了」：超過上限要改完才交稿，存檔也擋
    print("\n".join(num_check.report(open(draft, encoding="utf-8").read())[1]) + "\n")
    import brief
    try:
        import lag  # ★玩家 2026/12/20「你這樣以後還是會忘」：落後清單每回印、交稿照抄，存檔擋
        print("\n".join(lag.lines()))
    except Exception as e:
        print("【落後】lag.py 出錯：%s" % e)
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
    save_cmd = [os.path.join(HERE, "save.py"), "--pending", "--dry"] + (["--as", as_agent] if as_agent else [])
    res = run(save_cmd)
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
