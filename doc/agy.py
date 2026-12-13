# -*- coding: utf-8 -*-
"""agy.py ｜ Claude × agy 合作（2026/12/13 玩家定：Claude 寫，agy 只當第二讀者挑錯）

用法：
  python3 -X utf8 -I doc/agy.py review N      草稿 N.md 過 post.py 後、交稿前跑：agy 挑【漏】【錯】【假】【加】
  python3 -X utf8 -I doc/agy.py plan C###     大節點（硬節點／每 4–5 回的大爆點）動筆前跑：agy 給三個演法
  加 --dry 只印要送的 prompt，不呼叫 agy
  加 --by claude：反過來，agy 當主筆時請 Claude 當第二讀者（claude -p 唯讀；Claude 沒額度就跳過）

設計（省 Claude token）：
  - agy 自己讀檔（唯讀 plan 模式），Claude 只付「讀報告」的錢；報告限 1200 字。
  - agy 只挑錯與給點子，不准改檔、不准寫正文；採不採由 Claude 判斷，劇情方向最後玩家拍板。
  - 輸出存 doc/_pending/agy_review_N.md／agy_plan_C###.md（不進 git），終端只印報告本身。
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEND = os.path.join(ROOT, "doc", "_pending")
PY = "python3 -X utf8 -I"

COMMON = (
    "你是這部霍格華茲共創小說的第二讀者（紅隊）。只讀檔，**不准修改任何檔案、不准寫正文**。繁體中文、直接、不客套、不稱讚、不總結。\n"
    "本局是 AU：凡是檔案寫的設定（人物命運、配對、年齡）以檔案為準，**不准拿原作推論**。\n"
    "**不要執行任何 shell 指令**（無人值守模式不能核准，會整個失敗）；只用讀檔與搜尋檔案的工具。要查證就搜 doc/ 底下的檔（05_log_y3.md、09_ledger.md、10_calendar.md、12_seeds.md、02_registry.md），查不到就不要寫。\n"
    "文風基準在 doc/style.md（台灣口語、不油、對白有脾氣）。\n"
)

REVIEW = COMMON + (
    "讀：doc/_pending/{n}.md（這回草稿）、doc/_pending/{n}.delta.md、doc/_pending/brief.md（排程、種子期限、人物卡、知情表）。\n"
    "只回下面四段，每段最多 5 條、每條一行、附原句或出處；全部 1200 字內：\n"
    "【漏】這回日期範圍內該演卻沒演、被跳過或只帶一句就打發的排程拍子／到期種子（看 brief 的〈排程〉〈種子期限〉）。\n"
    "【錯】跟 log／帳本／人物卡／知情表矛盾：POV 寫到他不該知道的事、日期課表年齡、稱呼、物件去向。附證據出處。\n"
    "【假】人物行為或對白不像真人：輪流報資訊、陸劇或網文腔、事情太順、NPC 沒脾氣、角色不像自己（對照 brief 人物卡與語氣表）。給原句＋一句改法。\n"
    "【加】最多兩個讓這場更豐富的點子（配角自己的盤算、真的代價、校園小意外），不擠掉排程、不碰硬節點結果、不捏造家世。\n"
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
    a = [x for x in sys.argv[1:] if x not in ("--dry", "--by", "claude", "agy")]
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
