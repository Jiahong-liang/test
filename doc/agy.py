# -*- coding: utf-8 -*-
"""agy.py ｜ Claude × agy 合作（單一主筆寫到底，另一邊只做事實校對與防漏）

用法：
  python3 -X utf8 -I doc/agy.py review N [--by claude|agy] [--dry]
      一般回：post.py 過就交稿，背景跑 review；快轉與硬節點：等 review 回來改好才交。
      支援未存草稿（doc/_pending/N.md）與已存回合補查（自動定址 05_log 行段，不讀會失真的 brief.md）。
  python3 -X utf8 -I doc/agy.py plan C### [--force] [--by claude|agy] [--dry]
      硬節點動筆前跑極簡版（≤500 字：【雷】附檔名與原句＋【配角動機】）；軟節點預設擋，卡住或多線舊帳加 --force。
  python3 -X utf8 -I doc/agy.py owner [status]
  python3 -X utf8 -I doc/agy.py owner claim <claude|agy> [--force] [--note "線往哪走／未揭露／玩家剛嫌過什麼"]
  python3 -X utf8 -I doc/agy.py owner release [--note "線往哪走／未揭露／玩家剛嫌過什麼"]

設計：
  - 主筆防撞鎖：doc/_pending/OWNER（不進 git），由 brief.py --cast／post.py／save.py --pending／save.py --clear 自動檢查。
  - 環境變數自動辨識：僅 ANTIGRAVITY_AGENT → agy；僅 CLAUDECODE → claude；兩者同時存在 → 必傳 --as claude|agy；皆無 → 人類終端不擋。
  - 呼叫對方 CLI 時自動清除己方環境變數、關 stdin；claude -p 強制 --safe-mode --no-session-persistence --tools Read,Grep,Glob，防觸發 SessionStart hook 洗掉 brief_seen.txt。
"""
import datetime as dt
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PEND = os.path.join(ROOT, "doc", "_pending")
OWNER_NAME = "OWNER"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gm  # noqa: E402

COMMON = (
    "你是這部霍格華茲共創小說的第二讀者（紅隊）。只讀檔，**不准修改任何檔案、不准寫正文**。繁體中文、直接、不客套、不稱讚、不總結。\n"
    "檔名直接寫純文字（例：`05_log_y3.md`），**不寫 Markdown 連結或完整本機路徑**。\n"
    "本局是 AU：凡是檔案寫的設定（人物命運、配對、年齡）以檔案為準，**不准拿原作推論**。\n"
    "**不要執行任何 shell 指令**；只用讀檔與搜尋檔案的工具。**不要開子代理或背景任務**，自己讀完直接回報告。要查證就搜 doc/ 底下的檔（05_log_y3.md、09_ledger.md、10_calendar.md、12_seeds.md、02_registry.md），查不到就不要寫。\n"
    "文風基準在 doc/style.md（台灣口語、不油、對白有脾氣）。\n"
)

REVIEW = COMMON + (
    "讀：doc/_pending/{n}.md（這回草稿）、doc/_pending/{n}.delta.md、doc/_pending/brief.md（排程、人物卡、知情表）。"
    "有疑點時**按疑點搜** doc/02_registry.md、doc/05_log_y3.md、doc/09_ledger.md、doc/10_calendar.md、doc/12_seeds.md（搜關鍵字，不要整檔通讀）。\n"
    "事實類硬錯（日期課表、譯名、級長、用語）程式已經擋過，你專心抓程式抓不到的。全部 500 字內，只回兩段：\n"
    "【錯】最多 3 條、每條一行，**每條必附檔名與原句出處**，查不到就不要寫：跟 log／帳本／人物卡／知情表矛盾、POV 寫到他不該知道的事、人物做了他身分或處境做不到的事。每條標〔影響選擇〕或〔文字〕（會改變玩家判斷誰知道什麼、事件結果、人物立場的標〔影響選擇〕）。沒有就寫「無」。\n"
    "【讀不下去】**最多 1 條**，沒大問題直接寫「無」。若草稿標題標了〔整場瞎聊〕→ **不查張力，直接寫「無」**。嚴禁為了湊衝突建議「配角撞門／當眾開嗆／硬製造對質」。真的讀不下去才給原句或段落＋一句改法。\n"
)

REVIEW_SAVED = COMMON + (
    "【已存回合補查】只讀 doc/{log_file} 第 {start_line}–{end_line} 行（#{n} 全文）。**不要讀 doc/_pending/brief.md**（它已是演完後的新狀態）。\n"
    "核對吃書時，引用 doc/{log_file} **只准引第 {start_line} 行以前的舊回合**，另可按疑點搜 doc/02_registry.md、doc/09_ledger.md、doc/10_calendar.md、doc/12_seeds.md。\n"
    "已存回合不重寫文風，只回【錯】（最多 3 條、每條一行、**每條必附檔名與原句出處**，查不到就不要寫；標〔影響選擇〕或〔文字〕，重點抓會影響後續判斷的〔影響選擇〕）。全部 400 字內；沒有就寫「無」。\n"
)

PLAN = COMMON + (
    "讀：doc/_pending/pack_{c}.md（這個節點的排程與相關設定包）、doc/_pending/brief.md。\n"
    "只回兩段，**嚴守全部 500 字內**（不寫三演法、不寫劇情大綱）：\n"
    "【雷】最多 4 條、每條 1 行，只列最容易吃書、漏拍、破知識牆或跟舊帳打架的地方；**每條必附純文字檔名與極短原句**，查不到就寫「無」。\n"
    "【配角動機】這場會出場的關鍵配角（最多 5 人），此刻「自己要什麼，所以會怎麼做」（各 1 行，供主筆參考，可不採用；不要為了反直覺硬寫怪人）。\n"
)


# ---------- 主筆防撞鎖（doc/_pending/OWNER）----------

def owner_path(pend_dir=None):
    return os.path.join(pend_dir or PEND, OWNER_NAME)


def pop_as_arg(argv):
    """從參數列抽出 --as <claude|agy>，回傳 (剩餘參數, as_val 或 None)。"""
    rest, val = [], None
    i = 0
    while i < len(argv):
        if argv[i] == "--as":
            if i + 1 >= len(argv) or argv[i + 1] not in ("claude", "agy"):
                raise SystemExit("--as 後面要接 claude 或 agy")
            val = argv[i + 1]
            i += 2
        elif argv[i].startswith("--as="):
            v = argv[i].split("=", 1)[1]
            if v not in ("claude", "agy"):
                raise SystemExit("--as 後面要接 claude 或 agy")
            val = v
            i += 1
        else:
            rest.append(argv[i])
            i += 1
    return rest, val


def detect_caller(env=None, explicit=None):
    """回傳 (caller, err_msg)。
    caller 為 'claude' / 'agy' / None（人類終端）。
    同時存在 ANTIGRAVITY_AGENT 與 CLAUDECODE 時回傳 (None, 錯誤訊息)，強制傳 --as。
    """
    if explicit:
        if explicit not in ("claude", "agy"):
            return None, "--as 只能是 claude 或 agy（收到：%s）" % explicit
        return explicit, None
    e = os.environ if env is None else env
    has_agy = bool(e.get("ANTIGRAVITY_AGENT"))
    has_claude = bool(e.get("CLAUDECODE"))
    if has_agy and has_claude:
        return None, "同時偵測到 ANTIGRAVITY_AGENT 與 CLAUDECODE（巢狀呼叫無法辨識呼叫者）→ 請明確傳 --as claude 或 --as agy"
    if has_agy:
        return "agy", None
    if has_claude:
        return "claude", None
    return None, None


def read_owner(pend_dir=None):
    p = owner_path(pend_dir)
    if not os.path.exists(p):
        return {}
    out = {}
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def write_owner(data, pend_dir=None):
    d = pend_dir or PEND
    os.makedirs(d, exist_ok=True)
    keys = ("owner", "prev_owner", "since", "last_round", "handoff_round", "handoff_author", "failed_review", "failed_author", "note")
    lines = ["# 主筆防撞鎖（doc/_pending/OWNER，不進 git；由 agy.py owner 管理）"]
    for k in keys:
        if data.get(k):
            lines.append("%s=%s" % (k, str(data[k]).replace("\n", " ").strip()))
    with open(owner_path(d), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def has_review_file(n, pend_dir=None, by=None):
    d = pend_dir or PEND
    if by in ("agy", "claude"):
        return os.path.exists(os.path.join(d, f"{by}_review_{n}.md"))
    return any(os.path.exists(os.path.join(d, f"{who}_review_{n}.md")) for who in ("agy", "claude"))


def _reviewer_for(info, kind):
    """回傳該由誰來補查（永遠是作者的另一邊），讓 owner_banner 與 owner_claim 同源不打架。"""
    ow = info.get("owner", "")
    prev = info.get("prev_owner", "")
    if kind == "handoff":
        ha = info.get("handoff_author", "")
        author = ha if ha in ("claude", "agy") else (prev if prev in ("claude", "agy") else ow)
    else:
        fa = info.get("failed_author", "")
        author = fa if fa in ("claude", "agy") else (ow if ow in ("claude", "agy") else prev)
    return "claude" if author == "agy" else "agy"


def unreviewed_info(pend_dir=None):
    """回傳 (回合號, 應補查方 'claude'|'agy') 或 None；只認對應那一方的審稿檔。"""
    info = read_owner(pend_dir)
    for k, kind in (("failed_review", "failed"), ("handoff_round", "handoff")):
        v = info.get(k, "")
        if v.isdigit():
            by = _reviewer_for(info, kind)
            if not has_review_file(int(v), pend_dir, by=by):
                return int(v), by
    return None


def unreviewed_round(pend_dir=None):
    """自動比對交接／失敗回合是否已有 *_review_N.md；不需手動 mark，也不掃歷史舊回合。"""
    hit = unreviewed_info(pend_dir)
    return hit[0] if hit else None


def owner_banner(pend_dir=None):
    """給 brief.py 頂端紅線卡用的一行主筆鎖狀態（無 OWNER 檔回傳空字串）。"""
    info = read_owner(pend_dir)
    if not info:
        return ""
    ow = info.get("owner", "free")
    parts = []
    if ow == "free":
        prev = info.get("prev_owner", "?")
        parts.append("待接手（上任 %s｜#%s）→ 跑 agy.py owner claim <claude|agy>" % (prev, info.get("last_round", "?")))
    else:
        parts.append("%s（自 %s｜#%s）" % (ow, info.get("since", "?"), info.get("last_round", "?")))
    hit = unreviewed_info(pend_dir)
    if hit is not None:
        unrev, by = hit
        parts.append("待補查 #%d（agy.py review %d --by %s）" % (unrev, unrev, by))
    if info.get("note"):
        parts.append("交接：%s" % gm.clip(info["note"], 90))
    return "· ★主筆：" + "｜".join(parts)


def check_owner_gate(action, env=None, explicit=None, pend_dir=None):
    """在 brief --cast／post.py／save.py --pending／save.py --clear 入口檢查主筆鎖。"""
    e = os.environ if env is None else env
    if e.get("HOGWARTS_SKIP_OWNER_LOCK") == "1" and not explicit:
        return
    info = read_owner(pend_dir)
    ow = info.get("owner", "")
    if not ow or ow == "free":
        return
    caller, err = detect_caller(e, explicit)
    if err:
        raise SystemExit("★主筆鎖檢查失敗（%s）：%s" % (action, err))
    if caller is None:
        return
    if caller != ow:
        raise SystemExit(
            "★主筆鎖擋下（%s）：目前主筆是 %s（自 %s），偵測到呼叫者是 %s。\n"
            "→ 同一時間只開一個主筆對話；確認與玩家交接後再跑：python -X utf8 -I doc/agy.py owner claim %s"
            % (action, ow, info.get("since", "?"), caller, caller)
        )


def update_owner_round(last_round, pend_dir=None):
    """存檔完成後同步更新 OWNER 的 last_round（有鎖才更新，不憑空建檔）。"""
    info = read_owner(pend_dir)
    if not info:
        return
    info["last_round"] = str(last_round)
    write_owner(info, pend_dir)


def _dirty_doc_files(root=None):
    r = subprocess.run(
        ["git", "status", "--porcelain", "--", "doc/"],
        cwd=root or ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        stdin=subprocess.DEVNULL,
    )
    if r.returncode != 0:
        return []
    dirty = []
    for line in r.stdout.splitlines():
        if len(line) >= 4 and not line.startswith("??"):
            dirty.append(line.strip())
    return dirty


def _latest_round_num():
    pend = gm.pending_rounds()
    if pend:
        return pend[-1][0]
    try:
        return gm.last_saved()
    except Exception:
        return 0


def owner_claim(who, force=False, note="", pend_dir=None, root=None):
    if who not in ("claude", "agy"):
        raise SystemExit("claim 對象只能是 claude 或 agy")
    info = read_owner(pend_dir)
    cur = info.get("owner", "")
    last_saved = gm.last_saved()
    unsaved = [n for n, _, _ in gm.pending_rounds() if n > last_saved]
    dirty = _dirty_doc_files(root)
    # 僅在「跨邊接手或未放手」或有未存／未提交檔時擋下（同一主筆重申不擋，除非有別的異常）
    if not force:
        reasons = []
        if unsaved:
            reasons.append("doc/_pending/ 還有未存回合 #%s" % "、#".join(map(str, unsaved)))
        if dirty:
            reasons.append("doc/ 有未提交的追蹤檔（%s）" % "；".join(dirty[:5]))
        if reasons:
            raise SystemExit(
                "★拒絕交接（owner claim %s）：%s。\n"
                "→ 正常換手必先存檔＋git commit＋git push；若是上任沒額度中斷需強行接手，確認玩家同意後加 --force。"
                % (who, "；".join(reasons))
            )
    now_s = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    prev = cur if (cur and cur not in ("free", who)) else info.get("prev_owner", "")
    latest = _latest_round_num()
    handoff = info.get("handoff_round", "")
    handoff_author = info.get("handoff_author", "")
    # 沒跑 release 直接跨邊強接（例：上任沒額度中斷）→ 自動把最後一回標為待補查，鎖死原寫手（中間沒寫新回就不改原寫手）
    if cur and cur not in ("free", who) and latest:
        if handoff != str(latest):
            exp_by = "claude" if cur == "agy" else "agy"
            if not has_review_file(latest, pend_dir, by=exp_by):
                handoff = str(latest)
                handoff_author = cur
    new_info = {
        "owner": who,
        "prev_owner": prev,
        "since": now_s,
        "last_round": str(latest),
        "handoff_round": handoff,
        "handoff_author": handoff_author,
        "failed_review": info.get("failed_review", ""),
        "failed_author": info.get("failed_author", ""),
        "note": note if note else info.get("note", ""),
    }
    # 清理已經有「對應審稿方」審稿檔的待補查欄位
    for k, kind in (("handoff_round", "handoff"), ("failed_review", "failed")):
        v = new_info.get(k, "")
        if v.isdigit() and has_review_file(int(v), pend_dir, by=_reviewer_for(new_info, kind)):
            new_info[k] = ""
            new_info["handoff_author" if k == "handoff_round" else "failed_author"] = ""
    write_owner(new_info, pend_dir)
    print("主筆鎖已切換為：%s（#%s%s）" % (who, new_info["last_round"], "｜--force 接手未存檔" if (force and (unsaved or dirty)) else ""))
    hit = unreviewed_info(pend_dir)
    if hit is not None:
        unrev, by = hit
        print("★提醒：換手前最後一回 #%d 還沒補查 → 建議先跑 agy.py review %d --by %s" % (unrev, unrev, by))
    if new_info.get("note"):
        print("交接備註：%s" % new_info["note"])


def owner_release(note="", pend_dir=None):
    info = read_owner(pend_dir)
    cur = info.get("owner", "")
    latest = _latest_round_num()
    now_s = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    prev = cur if cur and cur != "free" else info.get("prev_owner", "")
    # 鎖定原寫手：若這輪沒寫新回（latest == 舊 handoff_round），沿用原本的 handoff_author
    if latest and info.get("handoff_round") == str(latest) and info.get("handoff_author"):
        handoff_author = info["handoff_author"]
    else:
        handoff_author = prev if prev in ("claude", "agy") else ""
    exp_by = ("claude" if handoff_author == "agy" else "agy") if handoff_author else None
    handoff = str(latest) if (latest and handoff_author and not has_review_file(latest, pend_dir, by=exp_by)) else ""
    if not handoff:
        handoff_author = ""
    new_info = {
        "owner": "free",
        "prev_owner": prev,
        "since": now_s,
        "last_round": str(latest),
        "handoff_round": handoff,
        "handoff_author": handoff_author,
        "failed_review": info.get("failed_review", ""),
        "failed_author": info.get("failed_author", ""),
        "note": note if note else info.get("note", ""),
    }
    write_owner(new_info, pend_dir)
    print("主筆鎖已釋放（待接手｜上任：%s｜最後回合：#%s）" % (new_info["prev_owner"] or "無", latest))
    if handoff:
        print("（#%s 尚無審稿檔，已標記待下任補查）" % handoff)
    if not new_info.get("note"):
        print("（提醒：交接備註建議用 --note 寫三項：這條線往哪走／什麼還沒揭露／玩家剛嫌過什麼）")


def owner_status(pend_dir=None, root=None):
    info = read_owner(pend_dir)
    if not info:
        print("主筆鎖：未啟用（doc/_pending/OWNER 不存在）")
    else:
        for k in ("owner", "prev_owner", "since", "last_round", "handoff_round", "handoff_author", "failed_review", "failed_author", "note"):
            if info.get(k):
                print("%s: %s" % (k, info[k]))
    caller, err = detect_caller()
    print("目前偵測呼叫者：%s" % (err if err else (caller or "人類終端（無 agent 環境變數）")))
    unrev = unreviewed_round(pend_dir)
    if unrev is not None:
        print("待補查回合：#%d" % unrev)
    pend = [n for n, _, _ in gm.pending_rounds() if n > gm.last_saved()]
    if pend:
        print("未存回合：#%s" % "、#".join(map(str, pend)))
    dirty = _dirty_doc_files(root)
    if dirty:
        print("doc/ 未提交追蹤檔：%s" % "；".join(dirty[:8]))


# ---------- 已存回合定址與子進程環境清理 ----------

def find_saved_round(n):
    """在 doc/05_log_y*.md 中找 #n 的精確 (檔名, 1-based 起始行, 1-based 結束行)；找不到回 None。"""
    target = int(n)
    pat = re.compile(r"^### #(\d+) ｜")
    for fname in reversed(gm.LOGS):
        if not gm.exists(fname):
            continue
        lines = gm.read(fname).split("\n")
        start = None
        for idx, line in enumerate(lines, 1):
            m = pat.match(line)
            if not m:
                continue
            num = int(m.group(1))
            if start is not None:
                return fname, start, idx - 1
            if num == target:
                start = idx
        if start is not None:
            return fname, start, len(lines)
    return None


def child_env(by, base_env=None):
    """呼叫另一邊 CLI 前清掉己方環境變數，避免巢狀呼叫讓兩邊變數同時存在。"""
    env = dict(os.environ if base_env is None else base_env)
    if by == "claude":
        for k in list(env):
            if k.startswith("ANTIGRAVITY_"):
                env.pop(k, None)
    else:
        for k in list(env):
            if k == "CLAUDECODE" or k.startswith("CLAUDE_CODE_"):
                env.pop(k, None)
    return env


def build_cmd(by, prompt):
    if by == "claude":
        return [
            "claude", "-p", prompt,
            "--permission-mode", "plan",
            "--safe-mode",
            "--no-session-persistence",
            "--tools", "Read,Grep,Glob",
        ]
    return [
        "agy", "-p", prompt,
        "--mode", "plan",
        "--disable-slash-commands",
        "--print-timeout", "600s",
    ]


def record_review_result(n, ok, pend_dir=None, by=None):
    """review 失敗時在 OWNER 記下 failed_review＋failed_author；成功時只清「該審稿方負責的」待補查紀錄。"""
    info = read_owner(pend_dir)
    if not info:
        return
    sn = str(n)
    changed = False
    if ok:
        for k, kind in (("failed_review", "failed"), ("handoff_round", "handoff")):
            if info.get(k) == sn and (by is None or by == _reviewer_for(info, kind)):
                info[k] = ""
                info["failed_author" if k == "failed_review" else "handoff_author"] = ""
                changed = True
    else:
        author = ("agy" if by == "claude" else "claude") if by in ("claude", "agy") else info.get("owner", "")
        if info.get("failed_review") != sn or info.get("failed_author") != author:
            info["failed_review"] = sn
            if author in ("claude", "agy"):
                info["failed_author"] = author
            changed = True
    if changed:
        write_owner(info, pend_dir)


def run(by, prompt, out, dry, review_n=None, pend_dir=None):
    if dry:
        print(prompt)
        return
    cmd = build_cmd(by, prompt)
    r = subprocess.run(
        cmd, cwd=ROOT, env=child_env(by), stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    text = (r.stdout or "").strip()
    if r.returncode != 0 or not text:
        if review_n is not None:
            record_review_result(review_n, False, pend_dir, by=by)
        print(by, "失敗（額度或網路？）→ 跳過這步照常交稿：", (r.stderr or "").strip()[-400:])
        sys.exit(1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")
    if review_n is not None:
        record_review_result(review_n, True, pend_dir, by=by)
    print(text[:3000])
    print(f"\n（全文：{os.path.relpath(out, ROOT)}）")


def _parse_flag_val(argv, flag):
    rest, val = [], ""
    i = 0
    while i < len(argv):
        if argv[i] == flag and i + 1 < len(argv):
            val = argv[i + 1]
            i += 2
        elif argv[i].startswith(flag + "="):
            val = argv[i].split("=", 1)[1]
            i += 1
        else:
            rest.append(argv[i])
            i += 1
    return rest, val


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:]
    argv, by = _parse_flag_val(argv, "--by")
    by = by or "agy"
    if by not in ("agy", "claude"):
        sys.exit("--by 只能是 agy 或 claude")
    argv, note = _parse_flag_val(argv, "--note")
    dry = "--dry" in argv
    force = "--force" in argv
    pos = [x for x in argv if not x.startswith("--")]
    if not pos:
        print(__doc__)
        sys.exit(1)

    if pos[0] == "owner":
        sub = pos[1] if len(pos) >= 2 else "status"
        if sub == "status":
            return owner_status()
        if sub == "claim" and len(pos) >= 3:
            return owner_claim(pos[2], force=force, note=note)
        if sub == "release":
            return owner_release(note=note)
        print(__doc__)
        sys.exit(1)

    if len(pos) != 2 or pos[0] not in ("review", "plan"):
        print(__doc__)
        sys.exit(1)

    mode, key = pos
    if mode == "review":
        if not key.isdigit():
            sys.exit("review 後面要接回合號（數字）")
        n_int = int(key)
        pend_draft = os.path.join(PEND, f"{key}.md")
        out = os.path.join(PEND, f"{by}_review_{key}.md")
        # 先比 last_saved()：已存回合（即使 --clear 前 _pending/N.md 還在）一律走 REVIEW_SAVED，不讀會失真的 brief.md
        if n_int <= gm.last_saved():
            loc = find_saved_round(n_int)
            if not loc:
                sys.exit(f"找不到已存 log 裡的 #{key}")
            log_file, s_ln, e_ln = loc
            prompt = REVIEW_SAVED.format(n=key, log_file=log_file, start_line=s_ln, end_line=e_ln)
        elif os.path.exists(pend_draft):
            prompt = REVIEW.format(n=key)
        else:
            sys.exit(f"找不到 doc/_pending/{key}.md（最後已存回合為 #{gm.last_saved()}）")
        run(by, prompt, out, dry, review_n=n_int)
    else:
        cal = open(os.path.join(ROOT, "doc", "10_calendar.md"), encoding="utf-8").read()
        m = re.search(r"^- \[%s\][^\n]*?\| (硬|軟) \|" % re.escape(key), cal, re.M)
        if not (m and m.group(1) == "硬") and not force:
            sys.exit(f"{key} 不是硬節點（或不在 10_calendar）→ 照共識不跑 plan；卡住或牽涉多線舊帳才加 --force")
        pack = os.path.join(PEND, f"pack_{key}.md")
        if not dry:
            r = subprocess.run(
                [sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "cal.py"), "pack", key],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                stdin=subprocess.DEVNULL,
            )
            if not os.path.exists(pack):
                os.makedirs(PEND, exist_ok=True)
                with open(pack, "w", encoding="utf-8", newline="\n") as f:
                    f.write(r.stdout)
        run(by, PLAN.format(c=key), os.path.join(PEND, f"{by}_plan_{key}.md"), dry)


if __name__ == "__main__":
    main()
