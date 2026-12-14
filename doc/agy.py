# -*- coding: utf-8 -*-
"""agy.py ｜ Claude × agy 合作（2026/12/13 玩家定：Claude 寫，agy 只當第二讀者挑錯）

用法：
  python3 -X utf8 -I doc/agy.py review N      post.py 過了就交稿，同時「背景」跑這支：agy 只回【錯】【讀不下去】各 ≤3 條（≤600 字）
  python3 -X utf8 -I doc/agy.py plan C###     只有硬節點動筆前跑（軟節點會被擋，--force 強制）：agy 給三個演法
  ★分級補釘（2026/12/13 Claude×agy 共識）：【錯】〔影響選擇〕→ 下一回回覆第一行告訴玩家並改；〔文字〕與【讀不下去】→ 存檔前行級修，不重寫、不打擾玩家
  加 --dry 只印要送的 prompt，不呼叫 agy
  加 --by claude：反過來，agy 當主筆時請 Claude 當第二讀者（claude -p 唯讀；Claude 沒額度就跳過）

設計（省 Claude token）：
  - agy 自己讀檔（唯讀 plan 模式），Claude 只付「讀報告」的錢；報告限 1200 字。
  - agy 只挑錯與給點子，不准改檔、不准寫正文；採不採由 Claude 判斷，劇情方向最後玩家拍板。
  - 輸出存 doc/_pending/agy_review_N.md／agy_plan_C###.md（不進 git），終端只印報告本身。
"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEND = os.path.join(ROOT, "doc", "_pending")
PY = "python3 -X utf8 -I"

COMMON = (
    "你是這部霍格華茲共創小說的第二讀者（紅隊）。只讀檔，**不准修改任何檔案、不准寫正文**。繁體中文、直接、不客套、不稱讚、不總結。\n"
    "本局是 AU：凡是檔案寫的設定（人物命運、配對、年齡）以檔案為準，**不准拿原作推論**。\n"
    "**不要執行任何 shell 指令**（無人值守模式不能核准，會整個失敗）；只用讀檔與搜尋檔案的工具。**不要開子代理或背景任務**（列印模式不會等它們回來，報告會是空的），自己讀完直接回報告。要查證就搜 doc/ 底下的檔（05_log_y3.md、09_ledger.md、10_calendar.md、12_seeds.md、02_registry.md），查不到就不要寫。\n"
    "文風基準在 doc/style.md（台灣口語、不油、對白有脾氣）。\n"
)

REVIEW = COMMON + (
    "讀：doc/_pending/{n}.md（這回草稿）、doc/_pending/{n}.delta.md、doc/_pending/brief.md（排程、人物卡、知情表）。"
    "有疑點時**按疑點搜** doc/02_registry.md、doc/05_log_y3.md、doc/10_calendar.md（搜關鍵字，不要整檔通讀）。\n"
    "事實類硬錯（日期課表、譯名、級長、用語）程式已經擋過，你專心抓程式抓不到的。只回兩段，每段最多 3 條、每條一行、附原句或出處；全部 600 字內：\n"
    "【錯】臨場吃書：跟 log／帳本／人物卡／知情表矛盾、POV 寫到他不該知道的事、人物做了他身分或處境做不到的事。每條標〔影響選擇〕或〔文字〕：會改變玩家判斷（誰知道什麼、事件結果、人物立場）的標〔影響選擇〕。\n"
    "【讀不下去】讀者會想跳過的地方：沒人想要什麼、只在處理上一場的後續、又用沉默或沒講完收尾、配角沒脾氣、選項全是小事。給原句或段落＋一句改法（往有事發生的方向改，不要加限制）。\n"
    "沒有就寫「無」。"
)

PLAN = COMMON + (
    "讀：doc/_pending/pack_{c}.md（這個節點的排程與相關設定包）、doc/_pending/brief.md。\n"
    "給三個演法，每個 4 行內：①這場的拉扯點 ②誰吃虧、付什麼代價 ③哪個配角帶著自己的盤算 ④演完什麼東西真的變了。\n"
    "再列【雷】：這個節點最容易吃書或漏拍的地方（附出處）。最後一行【推】你選哪個、一句理由。全部 1000 字內。"
)


BY = sys.argv[sys.argv.index("--by") + 1] if "--by" in sys.argv[:-1] else "agy"


def run(prompt, out, dry):
    if dry:
        print(prompt)
        return
    if BY == "claude":
        cmd = ["claude", "-p", prompt, "--permission-mode", "plan",
               "--allowedTools", "Read", "Grep", "Glob", "Bash(python3:*)"]
    else:
        cmd = ["agy", "-p", prompt, "--mode", "plan", "--print-timeout", "600s"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = (r.stdout or "").strip()
    if r.returncode != 0 or not text:
        print(BY, "失敗（額度或網路？）→ 跳過這步照常交稿：", (r.stderr or "").strip()[-400:])
        sys.exit(1)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text[:3000])
    print(f"\n（全文：{os.path.relpath(out, ROOT)}）")


def main():
    a = [x for x in sys.argv[1:] if x not in ("--dry", "--force", "--by", "claude", "agy")]
    dry = "--dry" in sys.argv
    if len(a) != 2 or a[0] not in ("review", "plan"):
        print(__doc__)
        sys.exit(1)
    mode, key = a
    if mode == "review":
        if not os.path.exists(os.path.join(PEND, f"{key}.md")):
            sys.exit(f"找不到 doc/_pending/{key}.md")
        run(REVIEW.format(n=key), os.path.join(PEND, f"{BY}_review_{key}.md"), dry)
    else:
        cal = open(os.path.join(ROOT, "doc", "10_calendar.md"), encoding="utf-8").read()
        m = re.search(r"^- \[%s\][^\n]*?\| (硬|軟) \|" % re.escape(key), cal, re.M)
        if not (m and m.group(1) == "硬") and "--force" not in sys.argv:
            sys.exit(f"{key} 不是硬節點（或不在 10_calendar）→ 照共識不跑 plan；真的要跑加 --force")
        pack = os.path.join(PEND, f"pack_{key}.md")
        if not dry:
            r = subprocess.run(PY.split() + ["doc/cal.py", "pack", key], cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if not os.path.exists(pack):  # cal.py pack 沒自己寫檔就存它的輸出
                with open(pack, "w", encoding="utf-8") as f:
                    f.write(r.stdout)
        run(PLAN.format(c=key), os.path.join(PEND, f"{BY}_plan_{key}.md"), dry)


if __name__ == "__main__":
    main()
