#!/usr/bin/env python3
"""機制健康報告（2026/12/07 Claude×agy 機制審查）：每 10 回合由 save.py 自動跑，也可以手動跑。

只報異常、不擋存檔。紅燈寫進 doc/_pending/.health（brief 紅線卡會亮一行「系統維護到期」，清掉就消失）；
黃燈只印在報告裡。

用法：python3 -X utf8 -I doc/health.py [--write]
  --write：把紅燈寫進 _pending/.health（沒有紅燈就刪掉它）；save.py 每存到 10 的倍數回合自動帶這個參數跑。

紅燈：①規則檔超預算、13_facets 壞行 ②04_state 過期狀態（外顯日期 >14 天、@暫停寫了期限又過很久、一次性 @上次 >30 回）
     ③資料檔該清（04_state >10 KB、11_now >120 KB）
黃燈：④逃生口偏高（近 20 回「反應略過」>15%）⑤沉睡池（Idalie 暗池 ≥15 回沒用）⑥上一份 brief >60 KB
     ⑦反應標籤（L2171：近 20 回 Idalie 偏食某一類＋旁白反覆短句 ≥6 回；接 reaction_lint.health_report，不加 @梗）
門檻改這裡的常數就好；新指標先問「它能不能被修掉」，修不掉的不要加（只會變成新的雜訊）。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gm  # noqa: E402

BUDGET = {"00_rules.md": 25 * 1024, "style.md": 26 * 1024}  # UTF-8 bytes，跟 check_consistency.RULE_BUDGETS 同一把尺
STATE_MAX, NOW_MAX, BRIEF_MAX = 10 * 1024, 120 * 1024, 60 * 1024
SKIP_RATE, DARK_IDLE, ONE_OFF_AGE, STAGE_STALE_DAYS = 0.15, 15, 30, 14
TAG_ROUNDS = 6  # ⑦ 反覆短句：近 20 回有幾回出現才亮
DUE_KEYS = {"時事", "同時別處", "配角整場", "Idalie段", "不談兩人", "琴房整場", "法文", "熄燈收尾", "意外", "Ida出手",
            "寢室"}


def _rounds():
    return gm.rounds(pending=False)  # (lines, [(n, 標題, i, j)])


def report():
    red, yellow = [], []
    for name, lim in BUDGET.items():
        n = len(gm.read(name).encode("utf-8"))
        if n > lim:
            red.append("%s %d bytes，超過預算 %d → 合併或搬冷檔（新規則先刪舊的）" % (name, n, lim))
    try:
        import facets
        for name in (facets.FILE, facets.COLD):
            if gm.exists(name):
                bad = facets.lint_text(gm.read(name))
                if bad:
                    red.append("%s 有 %d 行壞掉（%s）" % (name, len(bad), bad[0]))
    except Exception as ex:
        red.append("13_facets 讀不了：%s" % ex)
    state = gm.read("04_state.md")
    today = gm.game_date(state)
    last = gm.last_saved(state)
    m = re.search(r"\n## 階段外顯[^\n]*\n(.*?)(?=\n## |\Z)", state, re.S)
    if m and today:
        import datetime as dt
        for y, mo, d in re.findall(r"(\d{4})/(\d{1,2})/(\d{1,2})", m.group(1)):
            if (today - dt.date(int(y), int(mo), int(d))).days > STAGE_STALE_DAYS:
                red.append("04 階段外顯還寫著 %s/%s/%s（過了 %d 天以上）→ edit 更新" % (y, mo, d, STAGE_STALE_DAYS))
                break
    for l in state.split("\n"):
        mp = re.match(r"^@暫停 ([^:]+):.*?#(\d+).*?至少到", l)
        if mp and last and last - int(mp.group(2)) > 60:
            red.append("@暫停 %s 寫了「至少到…」、已過 %d 回 → 問玩家要不要解除或改成永久" % (mp.group(1), last - int(mp.group(2))))
        mu = re.match(r"^@上次 ([^:]+): #(\d+)", l)
        if mu and mu.group(1) not in DUE_KEYS and last and last - int(mu.group(2)) > ONE_OFF_AGE:
            red.append("@上次 %s 停在 #%s（一次性紀錄、>%d 回）→ 刪掉" % (mu.group(1), mu.group(2), ONE_OFF_AGE))
    if len(state.encode("utf-8")) > STATE_MAX:
        red.append("04_state %.1f KB > %d KB → 遠期待辦搬 cold/far_agenda（每段在 04 留 @停／@喚回 錨點）" % (len(state.encode("utf-8")) / 1024, STATE_MAX // 1024))
    if gm.exists("11_now.md") and len(gm.read("11_now.md").encode("utf-8")) > NOW_MAX:
        red.append("11_now > %d KB → 久沒出場的近況搬 cold/now_log" % (NOW_MAX // 1024))
    # 黃燈
    lines, rs = _rounds()
    recent = rs[-20:]
    if recent:
        texts = ["\n".join(lines[i:j]) for _, _, i, j in recent]
        if texts:
            k = sum(1 for t in texts if re.search(r"反應略過[：:]\s*(?!無)", t))
            if k / len(texts) > SKIP_RATE:
                yellow.append("近 %d 回有 %d 回用「反應略過」（>%d%%）→ 先查是不是 reaction_lint 誤報" % (len(texts), k, SKIP_RATE * 100))
        try:  # ⑦ L2171：玩家不要再一條一條加 @梗；亮了看例句判斷，是標籤就從她手上在做的事改寫
            import reaction_lint
            hot, new = reaction_lint.health_report([(n, "\n".join(lines[i + 1:j])) for n, _, i, j in recent],
                                                   new_min=TAG_ROUNDS, new_top=3)
            hot = [h for h in hot if h.startswith("Idalie")]
            if hot or new:
                yellow.append("近 %d 回反應標籤：%s → 到 05_log 搜這幾句看例句，判斷是不是標籤；是就從當下在做的事改寫，不加 @梗"
                              % (len(recent), "；".join(hot + (["反覆短句 " + "、".join(new)] if new else []))))
        except Exception as ex:
            yellow.append("反應標籤讀不了：%s" % ex)
    try:
        import facets
        p = facets.Pool(gm.read(facets.FILE)).get("Idalie")
        if p and last:
            used = [f.last for f in p.facets if f.cls == "暗" and f.last is not None]
            if not used or last - max(used) >= DARK_IDLE:
                yellow.append("Idalie 日常缺點（暗池）%s → 氣氛合時從當下帶一條" % ("一次都沒用過" if not used else "已 %d 回沒用" % (last - max(used))))
    except Exception:
        pass
    dd = gm.path("_discuss")  # ★L1196：討論草稿放太久沒收口＝資訊又要散了
    if os.path.isdir(dd):
        import time
        old = [f[:-3] for f in os.listdir(dd) if f.endswith(".md") and time.time() - os.path.getmtime(os.path.join(dd, f)) > 3 * 86400]
        if old:
            yellow.append("討論草稿 %s 三天沒動、還沒收口 → 跟玩家確認定了沒，定了就落檔刪草稿" % "、".join(old))
    bp = gm.path("_pending/brief.md")
    if os.path.exists(bp) and os.path.getsize(bp) > BRIEF_MAX:
        yellow.append("上一份 brief %.0f KB（>%d KB）→ 看哪段又長胖" % (os.path.getsize(bp) / 1024, BRIEF_MAX // 1024))
    return red, yellow


def main(write=None):
    write = ("--write" in sys.argv) if write is None else write
    red, yellow = report()
    print("==== 機制健康報告（每 10 回自動；只報異常）====")
    for r in red:
        print("🔴 " + r)
    for y in yellow:
        print("🟡 " + y)
    if not red and not yellow:
        print("全部正常")
    if write:
        hp = gm.path("_pending/.health")
        if red:
            os.makedirs(os.path.dirname(hp), exist_ok=True)
            open(hp, "w", encoding="utf-8").write("%d 項紅燈（跑 doc/health.py 看）：%s\n" % (len(red), red[0]))
        elif os.path.exists(hp):
            os.remove(hp)


if __name__ == "__main__":
    main()
