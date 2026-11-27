#!/usr/bin/env python3
"""霍格華茲文字模擬器引擎自動化回歸測試套件（2026/11/25 建立）。

用法：
    python3 -X utf8 -I doc/test_engine.py

覆蓋 5 組核心契約，防止「改 A 壞 B／補一塊少一塊」：
  1. 場景解析、rhythm_check、world_check、oil_check、guard、register_check、pronoun_check、check_facts 回歸測試
  2. fact_probe 自動歷史碰撞反查實測（#655/#661/#663 真實吃書地雷句）
  3. 真實歷史正負樣本回測（#668/#669 零誤報、#664/#667 壞特徵必抓）
  4. brief.py 體積、防終端截斷寫檔、SAMPLES 完整性與主要角色覆蓋率
  5. 資料契約（PERSON_ALIAS 零循環、q.py L1000、save.py 別名歸併、check_consistency ERROR 0 / WARN 0）
  6. 長條目一個｜分段一行、超長行守門、議程進帳本引用檢查與 q.py 熱檔（L876）
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brief  # noqa: E402
import check_draft  # noqa: E402
import check_facts  # noqa: E402
import gm  # noqa: E402
import rhythm_check  # noqa: E402

PASS, FAIL = 0, 0


def check(cond, name, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name}" + (f" -> {detail}" if detail else ""))


def test_1_scenes_and_guards():
    print("\n=== 1. 場景解析與守門回歸（必抓＋零誤報） ===")
    # 1a. 05_log_y3 全回合 gm.parse_scenes 覆蓋率（不再丟棄開頭無標頭段）
    lines, rs = gm.rounds("05_log_y3.md")
    dropped = []
    for n, head, i, j in rs:
        txt = "\n".join(lines[i:j])
        full_p = re.sub(r"\s+", "", check_draft.prose_only(txt))
        seen_p = re.sub(r"\s+", "", "\n".join(s["body"] for s in gm.parse_scenes(txt, "暑假")))
        # 允許極小標頭差異（如 ── 標頭被抽離），覆蓋率必 >= 92%
        ratio = len(seen_p) / max(len(full_p), 1)
        if ratio < 0.92:
            dropped.append(f"#{n}({ratio:.0%})")
    check(not dropped, "05_log_y3 全 18 回合 parse_scenes 覆蓋率 ≥92%", str(dropped))

    # 1b. 無 〔...〕 開頭場景內藏 @暫停 臉紅耳朵紅 → rhythm_check 必抓（領帶已於 #674 合法解禁）
    draft_nohdr = (
        "### #670 ｜ 8/14（六）上午・劍橋家廚房\n"
        "▶玩家選：1\n\n"
        "早上起來他臉紅著低頭喝茶，連耳朵紅到脖子。\n\n"
        "▶待選（#670 結尾）：\n1. 吃早餐\n"
    )
    f = rhythm_check.features(670, "### #670 ｜ 8/14（六）上午・劍橋家廚房", draft_nohdr)
    ws = rhythm_check.check(f, [])
    check(any("「臉紅耳朵紅」暫停中" in w for w in ws), "無標頭開頭段藏 @暫停 臉紅耳朵紅 → rhythm_check 必抓", str(ws))

    # 1c. Idalie 段後接 〔8/13 劍橋・Marlowe 家廚房〕 出現揮魔杖 → world_check 必抓 L605；劍橋電風扇 → 0 誤報
    draft_world = (
        "### #670 ｜ 8/14（六）倫敦大宅 → 劍橋家\n\n"
        "── Idalie｜倫敦郊區 de Valombre 大宅｜8/14（六）上午 ──\n"
        "Idalie 走進客廳，吹著電風扇看報紙。\n\n"
        "〔8/14（六）下午・劍橋・Marlowe 家廚房〕\n"
        "廚房裡的舊電風扇喀喀轉著。媽順手揮魔杖把盤子洗乾淨。\n\n"
        "〔8/14（六）傍晚・外公家・Macmillan 宅〕\n"
        "外公家客廳也開著電風扇。\n\n"
        "── Idalie｜Greengrass 家 → The Half Note｜8/14（六）晚間 ──\n"
        "牆角放了一台冷氣。\n\n"
        "▶待選（#670 結尾）：\n1. 繼續\n"
    )
    ww = check_draft.world_check(draft_world)
    check(any("倫敦郊區 de Valombre 大宅" in x and "電風扇" in x for x in ww), "純血大宅電風扇 → world_check 必抓", str(ww))
    check(any("L605" in x and "揮魔杖" in x for x in ww), "Idalie 段後接劍橋家揮魔杖 → world_check 必抓 L605", str(ww))
    check(not any("「電風扇」" in x and "劍橋" in x for x in ww), "劍橋麻瓜家出現電風扇 → world_check 0 誤報", str(ww))
    check(any("外公家" in x and "電風扇" in x for x in ww), "暑假外公家（純血宅）出現電風扇 → world_check 必抓", str(ww))
    check(any("混場" in x and "冷氣" in x for x in ww), "混場標頭出現麻瓜電器 → world_check 標混場不靜默跳過", str(ww))

    # 1d. 降噪與精準守門契約
    draft_clean = (
        "### #670 ｜ 8/14（六）上午・劍橋家廚房\n\n"
        "〔8/14（六）上午・劍橋・Marlowe 家廚房〕\n"
        "「等開學帶你去蜂蜜公爵。」Roz 說，「Eli，快吃吐司。」\n"
        "「我覺得是培根啦。」爸笑著說。\n\n"
        "── Idalie｜倫敦郊區 de Valombre 大宅｜8/14（六）下午 ──\n"
        "「Daphne 明天會來嗎？」Tracey 問。\n"
        "Idalie 把茶杯放下。她坐回椅子上翻書。\n\n"
        "▶待選（#670 結尾）：\n1. 繼續\n"
    )
    check(len(check_draft.oil_check(draft_clean)) == 0, "「蜂蜜公爵」→ oil_check 0 誤報")
    check(len(check_draft.guard(draft_clean)) == 0, "劍橋家人叫 Eli ＋ Idalie 段叫 Daphne → guard 0 誤報", str(check_draft.guard(draft_clean)))
    check(len(check_draft.register_check(draft_clean)) == 0, "爸講「啦」→ register_check 0 誤報", str(check_draft.register_check(draft_clean)))
    check(len(check_draft.pronoun_check(draft_clean)) == 0, "Idalie 獨處段用「她」→ pronoun_check 0 誤報", str(check_draft.pronoun_check(draft_clean)))

    draft_bad = (
        "### #670 ｜ 8/14（六）上午・劍橋家廚房\n\n"
        "〔8/14（六）上午・劍橋・Marlowe 家廚房〕\n"
        "「等一下啦，不要急。」媽說。\n"
        "「我今天在街上看到 Daphne。」我說。\n"
        "他不想一個人扛，背挺得筆直，只講了幾句漂亮話。\n\n"
        "── Idalie｜倫敦郊區 de Valombre 大宅｜8/14（六）下午 ──\n"
        "「Eli，你最近好嗎？」Idalie 小聲說。\n"
        "Idalie 看著 Daphne 把信放下，她轉頭看了一眼窗外。\n\n"
        "▶待選（#670 結尾）：\n1. 繼續\n"
    )
    gb = check_draft.guard(draft_bad)
    rb = check_draft.register_check(draft_bad)
    pb = check_draft.pronoun_check(draft_bad)
    check(any("Ellery 段對白叫 Daphne" in x for x in gb), "Ellery 段對白叫 Daphne → guard 必抓", str(gb))
    check(any("Idalie 段對話出現 Eli" in x for x in gb), "暑假 Idalie 段叫 Eli → guard 必抓", str(gb))
    check(any("媽" in x and "輕浮語氣詞" in x for x in rb), "媽對白出現「啦」→ register_check 必抓", str(rb))
    check(any("Ida段歧義" in x for x in pb), "Idalie 段同段前 40 字接他女後用「她」→ pronoun_check 必抓", str(pb))
    for bw in ("一個人扛", "背挺得筆直", "漂亮話"):
        check(bw in check_draft.BANNED, f"BANNED 包含「{bw}」")
    subj_w = check_facts.check_subjects("今天上古代魔文的時候 Snape 教授走進來講課。")
    check(any("古代魔文" in w and "Babbling" in w for w in subj_w), "check_facts 抓古代魔文錯老師（Babbling）", str(subj_w))
    draft_cn_nob = "### #670 ｜ 8/15（日）傍晚・倫敦\n\n「可不是嗎，令嬡果然有魄力，請便，失禮了。」\n"
    g_cn = check_draft.guard(draft_cn_nob)
    o_cn = check_draft.oil_check(draft_cn_nob)
    check(any("可不是嗎" in x for x in g_cn) and any("令嬡" in x for x in g_cn) and any("果然有魄力" in x for x in o_cn),
          "大陸貴族譯製腔（可不是嗎／令嬡／果然有魄力）→ guard＋oil 必抓", str(g_cn + o_cn))
    draft_oil_struct = (
        "### #670 ｜ 8/15（日）傍晚・倫敦\n\n"
        "A 穿著淺綠長袍，B 穿著藍禮服，C 穿著黑外衣，D 穿著深藍套裝。\n"
        "她淡淡說了一句，淡淡看了他一眼，又淡淡補了一句，露出一種果然如此的神情，語氣冷硬。\n"
        "「這樣真的沒問題嗎？」他問。\n"
    )
    o_st = check_draft.oil_check(draft_oil_struct)
    da_st = check_draft.dialogue_audit(draft_oil_struct)
    check(any("穿搭目錄" in x for x in o_st) and any("副詞偷懶" in x for x in o_st) and any("露出一種" in x for x in o_st) and len(da_st) == 1,
          "結構油膩（穿搭目錄／淡淡過量／情緒標籤）＋對白獨立抽檢 → oil＋dialogue_audit 必抓", str(o_st))


def test_2_fact_probe():
    print("\n=== 2. fact_probe 真實歷史碰撞實測（#655/#661/#663 地雷句） ===")
    draft_traps = (
        "### #670 ｜ 8/14（六）測試\n\n"
        "Astoria 盯著黑色隨身聽，好像第一次看到這種麻瓜東西。\n"
        "我在信裡寫：謝謝妳二月幫我買譜。\n"
        "Roz 看到報紙說：「這不是你朋友 Weasley 他們家嗎？」\n\n"
        "▶待選（#670 結尾）：\n1. 繼續\n"
    )
    fp = check_draft.fact_probe(draft_traps)
    joined = "\n".join(fp)
    check("Astoria" in joined and "隨身聽" in joined, "fact_probe 命中 Astoria × 隨身聽歷史原文", joined[:200])
    check("二月" in joined and "譜" in joined, "fact_probe 命中 二月 × 譜 歷史原文", joined[:200])
    check("Roz" in joined and ("Weasley" in joined or "Percy" in joined or "Fred" in joined),
          "fact_probe 命中 Roz × Weasley 歷史原文", joined[:200])


def test_3_historical_samples():
    print("\n=== 3. 真實歷史正負樣本回測 ===")
    lines, rs = gm.rounds("05_log_y3.md")
    by_n = {n: "\n".join(lines[i:j]) for n, _, i, j in rs}
    for good_n in (668, 669):
        t = by_n[good_n]
        errs = (check_draft.guard(t) + check_draft.world_check(t) + check_draft.oil_check(t) +
                check_draft.prose_metrics(t) + check_draft.register_check(t) + check_draft.pronoun_check(t))
        check(len(errs) == 0, f"正樣本 #{good_n} 核心守門 0 誤報", str(errs))
        jj = check_draft.judgment_check(t)
        self_hits = [x for x in jj if x.startswith("[舊原話]")]
        # #669 只有 1 處合法回扣「一筆從里昂來的貨」；絕不該出現大量自我碰撞
        check(len(self_hits) <= 2, f"正樣本 #{good_n} [舊原話] 無自我碰撞（實際 {len(self_hits)}）", str(self_hits[:3]))

    # 負樣本特徵必抓
    check(any("頷首" in x for x in check_draft.oil_check(by_n[667])), "負樣本 #667 必抓「頷首」")
    check(len(check_draft.prose_metrics(by_n[667])) >= 5, "負樣本 #667 必抓長句／長段結構超標")
    check(any("早飯" in x for x in check_draft.guard(by_n[664])), "負樣本 #664 必抓中國用語「早飯」")


def test_4_brief_contract():
    print("\n=== 4. brief.py 容量、防截斷與角色覆蓋契約 ===")
    cmd_full = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Idalie,Daphne,Tracey,Astoria,Sam,Hélène", "--pov", "Idalie", "--no-roll", "--stdout"]
    r_full = subprocess.run(cmd_full, capture_output=True, text=True, encoding="utf-8")
    check(r_full.returncode == 0, "brief.py --cast --stdout 執行成功", r_full.stderr)
    kb = len(r_full.stdout.encode("utf-8")) / 1024.0
    check(kb < 45.0, f"6 人大場簡報體積 {kb:.1f} KB < 45 KB（Read 單次 46080B 零截斷）")
    check("同場其他人不知道" in r_full.stdout or "POV 護欄" in r_full.stdout, "長期知情表含盲區護欄")

    # 帶 roll 時 brief.py 必帶出 L647 隨機中大型變局檢定區塊，且 Idalie 在場自動抽〈九〉Ida 出手池
    cmd_roll = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Ellery,Idalie", "--stdout"]
    r_roll = subprocess.run(cmd_roll, capture_output=True, text=True, encoding="utf-8")
    check(r_roll.returncode == 0 and "隨機中大型變局" in r_roll.stdout,
          "brief.py 預設帶出 roll_round 隨機中大型變局區塊", r_roll.stderr)
    check("Ida 暗中出手" in r_roll.stdout,
          "brief.py 只要 Idalie 在場即自動帶 --ida 抽〈九〉出手池", r_roll.stderr)
    check("結果（07 九之二｜L864）" in r_roll.stdout and "delta 寫 ida: 招〔" in r_roll.stdout,
          "brief.py 的 Ida 出手區塊帶出結果與 delta 寫法（L864）", r_roll.stderr)

    # 預設模式自動寫檔防終端截斷
    cmd_auto = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Idalie,Daphne,Tracey,Astoria,Sam,Hélène", "--pov", "Idalie", "--no-roll"]
    r_auto = subprocess.run(cmd_auto, capture_output=True, text=True, encoding="utf-8")
    check(r_auto.returncode == 0, "brief.py 預設自動防截斷模式執行成功", r_auto.stderr)
    check(len(r_auto.stdout.encode("utf-8")) < 4500, f"預設終端摘要僅 {len(r_auto.stdout.encode('utf-8'))} bytes < 4.5 KB")
    m_p = re.search(r"已存至：(\S+)", r_auto.stdout)
    check(bool(m_p), "終端明確印出完整簡報檔路徑", r_auto.stdout[:300])
    if m_p:
        fp = m_p.group(1)
        abs_p = fp if os.path.isabs(fp) else os.path.join(os.path.dirname(HERE), fp)
        check(os.path.isfile(abs_p) and os.path.getsize(abs_p) > 8000, f"寫出的完整簡報檔存在且完整：{fp}")

    # 兩人獨處 Ellery POV 必印 Idalie 的盲區
    cmd_pair = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Ellery,Idalie", "--pov", "Ellery", "--no-roll", "--stdout"]
    r_pair = subprocess.run(cmd_pair, capture_output=True, text=True, encoding="utf-8")
    check("同場其他人不知道" in r_pair.stdout, "兩人獨處（Ellery POV）必印 Idalie 盲區")

    # SAMPLES 完整不截斷在半句逗號
    for k, (fn, s_ln, e_ln, lab) in brief.SAMPLES.items():
        ls = gm.read(fn).split("\n")
        ex = "\n".join(ls[s_ln - 1:min(e_ln, len(ls))]).strip()
        check(bool(ex) and not ex.endswith(("，", "、", "：")), f"SAMPLES[{k}] 結尾完整（不截斷半句）", ex[-25:])

    # 35+ 主要角色在 11_now 與 02_registry 均撈得到
    now2 = brief.section_of(gm.read("11_now.md"), "二、這陣子")
    now_keys = {gm.canon_name(m.group(1).strip()) for l in now2.split("\n") for m in [re.match(r"^- \*\*(.+?)\*\*", l)] if m}
    must_now = ["Ellery", "Idalie", "Daphne", "Tracey", "Astoria", "爸", "媽", "Roz", "真澄", "Aurélien",
                "Solène", "Hélène", "Edmund", "Graham", "Linda", "Sam", "Pipeau", "Odile", "Hollis",
                "Garnier", "Draco", "Pansy", "Millicent", "Harry", "Ron", "Hermione", "Ginny", "Percy",
                "Fred、George", "Ernie", "Michael", "Terry", "Anthony", "Lupin", "麥教授", "Snape", "Flitwick", "Agnes"]
    miss_now = [c for c in must_now if c not in now_keys]
    check(not miss_now, f"38 位主要角色在 11_now〈二〉100% 撈得到", str(miss_now))

    # 檢查原本漏撈的 Lupin / 麥教授 / Agnes
    cmd_spec = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Lupin,麥教授,Agnes", "--no-roll", "--no-rules", "--sample", "none", "--stdout"]
    r_spec = subprocess.run(cmd_spec, capture_output=True, text=True, encoding="utf-8")
    sec_card = r_spec.stdout.split("人物卡與稱呼")[1].split("\n========")[0] if "人物卡與稱呼" in r_spec.stdout else ""
    check("Lupin" in sec_card and "麥教授" in sec_card and "Agnes" in sec_card,
          "brief.py --cast 撈得到 Lupin、麥教授、Agnes 的 02_registry 卡片", sec_card[:240])


def test_5_data_and_consistency():
    print("\n=== 5. 資料契約、別名歸併與 check_consistency ===")
    # PERSON_ALIAS 無循環、全部對應到終端規範名
    bad_al = [f"{k}->{v}" for k, v in gm.PERSON_ALIAS.items() if v in gm.PERSON_ALIAS and gm.PERSON_ALIAS[v] != v]
    check(not bad_al, "gm.PERSON_ALIAS 無循環／鏈式衝突", str(bad_al))

    # 別名正規化驗證（save.py 依賴）
    for raw, want in [("東雲真澄", "真澄"), ("Malfoy", "Draco"), ("McGonagall", "麥教授"),
                      ("Remus Lupin", "Lupin"), ("Julian", "爸"), ("Cordelia", "媽"), ("Fred", "Fred、George")]:
        check(gm.canon_name(raw) == want, f"canon_name({raw}) == {want}")

    # q.py 支援 L628 與 L1000 格式
    rq = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("q.py"), "L628"], capture_output=True, text=True, encoding="utf-8")
    check("L628" in rq.stdout and "Tracey" in rq.stdout, "q.py L628 查詢正常")
    qsrc = gm.read("q.py")
    check(r'L\d{3,4}' in qsrc, "q.py 支援四位數帳本編號 L1000+")

    # check_draft 帶輸出檔時終端印出全模組儀表板
    fd, dpath = tempfile.mkstemp(suffix=".md")
    os.close(fd)
    fd2, opath = tempfile.mkstemp(suffix=".out")
    os.close(fd2)
    try:
        open(dpath, "w", encoding="utf-8").write("### #670 ｜ 8/14（六）上午・劍橋家\n\n早上喝茶。\n\n▶待選（#670 結尾）：\n1. 繼續\n")
        rc = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_draft.py"), dpath, opath],
                            capture_output=True, text=True, encoding="utf-8")
        check("全模組儀表板" in rc.stdout and "fact_probe" in rc.stdout and "world" in rc.stdout and "rhythm" in rc.stdout,
              "check_draft.py 輸出檔模式終端顯示全模組儀表板", rc.stdout)
    finally:
        for p in (dpath, opath):
            if os.path.exists(p):
                os.remove(p)

    # L647 隨機變局（雙軌冷卻：慢節奏／快節奏／未存偵測）＋待選去劇透機械守門
    import datetime as _dt
    import roll_round as _rr
    # 慢節奏：同一天演 6 回合（gap_r=6, gap_d=0）→ 必在冷卻中，絕不同日連爆
    el1, pr1, _, _ = _rr.eval_wildcard(686, _dt.date(1993, 9, 2), 680, _dt.date(1993, 9, 2))
    check(not el1 and pr1 == 0.0, "Wildcard 慢節奏同日 6 回合 → 強制冷卻不連爆", f"{el1},{pr1}")
    # 慢節奏：跨 2 天且隔 9 回合 → 出冷卻並觸發回合保底遞增（>15%）
    el2, pr2, _, _ = _rr.eval_wildcard(689, _dt.date(1993, 9, 4), 680, _dt.date(1993, 9, 2))
    check(el2 and pr2 > 0.15, "Wildcard 慢節奏跨 2 天且隔 9 回合 → 出冷卻並遞增保底", f"{el2},{pr2}")
    # 快節奏：隔 4 回合跨 35 天 → 出冷卻並觸發天數保底遞增（>15%）
    el3, pr3, _, _ = _rr.eval_wildcard(684, _dt.date(1993, 10, 7), 680, _dt.date(1993, 9, 2))
    check(el3 and pr3 > 0.15, "Wildcard 快節奏隔 4 回合跨 35 天 → 出冷卻並遞增保底", f"{el3},{pr3}")
    # 快節奏但僅隔 2 回合跨 20 天 → 仍在最低 4 回合冷卻內
    el4, pr4, _, _ = _rr.eval_wildcard(682, _dt.date(1993, 9, 22), 680, _dt.date(1993, 9, 2))
    check(not el4, "Wildcard 僅隔 2 回合（即使跨 20 天）→ 仍守最低 4 回合冷卻", f"{el4},{pr4}")
    # L864 Ida 出手結果＋缺陷（07 九之二）：解析不互相汙染、分界、不連續有代價、缺陷輪替、戳破不再抽
    _pools = _rr.read("07_pools.md")
    _mv, _ = _rr.ida_moves(_pools)
    _fl = _rr.ida_flaws(_pools)
    check(len(_fl) == 5 and not any(f[0] in " ".join(_mv) for f in _fl),
          "07 九之二 缺陷 5 種、且沒混進〈九〉招數清單", f"{len(_fl)}")
    _oc = [_rr.ida_outcome(r, [("700", "x")])[0] for r in (0.1, 0.6, 0.8, 0.9)]
    check(_oc == ["成功", "被看穿", "遜", "有代價"], "Ida 出手結果四段分界正確", f"{_oc}")
    check(_rr.ida_outcome(0.9, [("700", "x〔有代價：品味傲慢〕"), ("701", "無")])[0] == "成功",
          "上一次真的出手是有代價 → 這次不再有代價（跳過「無」）")
    _rng = __import__("random").Random(3)
    check(all(_rr.pick_flaw(_rng, _fl, [("700", "x〔有代價：品味傲慢〕")])[0] != "品味傲慢" for _ in range(50)),
          "有代價的缺陷不跟上一次同種")
    check(_rr.busted_moves(_mv, [("710", _mv[0] + "〔戳破〕")]) != [] and _rr.busted_moves(_mv, [("710", _mv[0] + "〔被看穿〕")]) == [],
          "〔戳破〕的招不再抽、只被看穿不擋")
    check([n for n, _ in _rr.ida_history("## 九、Idalie 的主動出手池\n★**已用打勾**｜#702 b（未存）｜#700 a｜#701 無\n## 十")] == ["700", "701", "702"],
          "已用紀錄依回合號排（未存回合插在最前面也取得到）")
    # 待選去劇透機械守門：含 C224/L639/種851 必抓，乾淨選項 0 誤報
    sp_bad = check_draft.option_spoiler_check("▶待選（#678 結尾）：\n1. 去密室走 C224 與 L639\n2. 自由行動\n\n已查：ok")
    sp_ok = check_draft.option_spoiler_check("▶待選（#678 結尾）：\n1. 明天早上陪 Michael 去借掃帚保養組\n2. 自由行動\n\n已查：收 C224")
    check(len(sp_bad) == 1 and len(sp_ok) == 0, "check_draft 待選去劇透（L647）必抓內部編號且不誤報已查", f"bad={sp_bad}, ok={sp_ok}")
    # brief_rules_reminder 含 L647 節奏彈性與去劇透提醒
    check("L647" in brief.brief_rules_reminder() and "不鎖死" in brief.brief_rules_reminder(),
          "brief.py 尾端守門必印 L647 節奏彈性與去劇透提醒")
    # L647 變局事後驗證＋跨檔防謊報抓包（#679 起生效）
    wc_miss = check_draft.wildcard_audit_check("### #679 ｜ 9/2（四）上午\n\n吃早餐。\n\n已查：\n- 無意外", receipt="")
    wc_lie = check_draft.wildcard_audit_check(
        "### #679 ｜ 9/2（四）上午\n\n吃早餐。\n\n已查：\n- 變局：未觸發（15%）",
        receipt="target_round=679|status=TRIGGERED:W2",
    )
    wc_ok = check_draft.wildcard_audit_check(
        "### #679 ｜ 9/2（四）上午\n\n出事了。\n\n已查：\n- 變局：已演 W2（課堂意外）",
        receipt="target_round=679|status=TRIGGERED:W2",
    )
    wc_old = check_draft.wildcard_audit_check("### #668 ｜ 8/11（三）上午\n\n寫信。\n\n已查：\n- 無意外", receipt="")
    check(any("變局紀錄" in x for x in wc_miss), "check_draft #679 缺「變局：…」事後驗證必抓", str(wc_miss))
    check(any("變局謊報抓包" in x for x in wc_lie), "check_draft brief 抽中 W2 卻寫未觸發 → 跨檔抓包必抓", str(wc_lie))
    check(len(wc_ok) == 0 and len(wc_old) == 0, "check_draft 如實寫已演 W2 與舊回合 #668 → 0 誤報", f"ok={wc_ok}, old={wc_old}")
    rcp_p = os.path.join(tempfile.gettempdir(), "hogwarts_last_roll.txt")
    check(os.path.isfile(rcp_p) and "target_round=" in open(rcp_p, encoding="utf-8").read(),
          "brief.py 執行後自動寫出 hogwarts_last_roll.txt 供跨檔對帳")

    # check_consistency.py 必須 ERROR 0 / WARN 0
    r_con = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_consistency.py")],
                           capture_output=True, text=True, encoding="utf-8")
    check(r_con.returncode == 0 and "ERROR 0｜WARN 0" in r_con.stdout,
          "check_consistency.py 回傳 ERROR 0｜WARN 0", r_con.stdout[-400:])


def test_6_long_entries_and_sweep():
    """L876：長條目一個｜分段一行、超長行守門、議程進檢查與搜尋。"""
    print("\n=== 6. 長條目分段、超長行守門、議程覆蓋（L876） ===")
    import check_consistency as cc

    # 6a 真實檔案：沒有超長行、沒有斷開的｜分段
    real = [m for n in cc.LINE_FILES if os.path.exists(gm.path(n)) for m in cc.line_issues(n, cc.read(n))]
    check(not real, "熱檔＋議程＋帳本沒有超過 2000 字的非表格行、沒有斷開的｜分段", str(real[:3]))

    # 6b 守門必抓／零誤報（邊界值）
    L = cc.LONG_LINE
    cases = [
        (["10. 開頭" + "字" * (L - len("10. 開頭"))], 0, "剛好 2000 字不抓"),
        (["10. 開頭" + "字" * (L - len("10. 開頭") + 1)], 1, "2001 字必抓"),
        (["| L999 | " + "字" * 4000 + " |"], 0, "表格列不抓"),
        (["   | L999 | " + "字" * 4000 + " |"], 0, "縮排的表格列不抓"),
        (["10. 開頭", "｜第二段", "｜第三段"], 0, "緊接的分段不抓"),
        (["10. 開頭", "", "｜斷開的分段"], 1, "空行斷開必抓"),
        (["10. 開頭", "   ", "｜斷開的分段"], 1, "只有空白的行也算斷開"),
        (["｜檔案第一行就是分段"], 1, "檔案開頭就是分段必抓"),
        (["這行中間有｜不是行首"], 0, "行中間的｜不抓"),
    ]
    for lines, want, name in cases:
        got = cc.line_issues("x.md", lines)
        check(len(got) == want, f"line_issues：{name}", str(got))

    # 6c 03 六-10 已拆成一段一行，戰後各塊都在這一條裡
    lines03 = gm.read("03_design.md").split("\n")
    starts = [i for i, l in enumerate(lines03) if l.startswith("10. ★**七年級線怎麼收尾**")]
    check(len(starts) == 1, "03 六-10 開頭那一行只有一行", str(starts))
    k = starts[0] if starts else 0
    j = k + 1
    while j < len(lines03) and lines03[j].startswith("｜"):
        j += 1
    region = "\n".join(lines03[k:j])
    check(j - k > 1000, f"03 六-10 一段一行（{j - k} 行）")
    check(all(t in region for t in ("定案（L648", "★（L818", "★（L873", "★（L875")), "戰後各塊（L648／L818／L873／L875）都在六-10 這一條裡")
    check(max(len(l) for l in lines03) <= L, "03 最長一行不超過上限", str(max(len(l) for l in lines03)))

    # 6d 03 換行一律 CRLF（沒有混到單獨的 LF 或 CR）
    raw = open(gm.path("03_design.md"), encoding="utf-8", newline="").read()
    check(raw.count("\r\n") == raw.count("\n") == raw.count("\r"), "03 換行全是 CRLF")

    # 6e q.py 給得出戰後段落的精確行號（以前整條一行只回報第 112 行、每行最多印三段）
    def q(*terms):
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("q.py")] + list(terms) + ["--hot", "--max", "300"],
                           capture_output=True, text=True, encoding="utf-8")
        return r.stdout
    out = q("上一次，是我說的")
    ln = sorted({int(m.group(1)) for m in re.finditer(r"^03_design\.md:(\d+)  ", out, re.M)})
    check(len(ln) >= 3 and all(k < x <= j for x in ln), "q.py「上一次，是我說的」在 03 回報 3 個以上不同行號、都在六-10 裡", str(ln))
    out2 = q("Daphne", "七月")
    n2 = len(re.findall(r"^03_design\.md:\d+  ", out2, re.M))
    check(n2 > 3, "q.py 多詞搜尋在 03 不再被「每行最多三段」卡住", str(n2))

    # 6f q.py 熱檔搜得到議程
    check("cold/postwar_agenda.md" in gm.HOT and gm.exists("cold/postwar_agenda.md"), "gm.HOT 含議程、檔案存在")
    check("cold/postwar_agenda.md:" in q("我記得她追出來"), "q.py --hot 搜得到議程內容")

    # 6g 帳本 ID 引用檢查涵蓋議程（假資料注入，檢查完還原）
    orig_read, orig_err = cc.read, list(cc.ERR)
    try:
        cc.ERR.clear()
        cc.read = lambda name: ["議程引用 L9999 與 L0001、log L1526 不算"] if name == "cold/postwar_agenda.md" else []
        cc.check_ledger_refs({"L0001"})
        bad = list(cc.ERR)
    finally:
        cc.read = orig_read
        cc.ERR[:] = orig_err
    check(len(bad) == 1 and "postwar_agenda" in bad[0] and "L9999" in bad[0], "check_ledger_refs 抓得到議程裡不存在的 L 編號（log 行號不誤報）", str(bad))

    # 6h 清單裡的檔不在也不會壞（換年度搬檔時）
    orig_ref = list(cc.REF_FILES)
    try:
        cc.REF_FILES.append("cold/__不存在__.md")
        cc.read = lambda name: (_ for _ in ()).throw(AssertionError(name)) if "不存在" in name else []
        ok = True
        try:
            cc.check_ledger_refs(set())
        except AssertionError:
            ok = False
    finally:
        cc.REF_FILES[:] = orig_ref
        cc.read = orig_read
        cc.ERR[:] = orig_err
    check(ok, "REF_FILES 裡的檔不存在就跳過、不讀")

    # 6i 規則寫在 00_rules（換模型也照得到）
    rules = gm.read("00_rules.md")
    check("一個｜分段一行" in rules and "--hot --max 300" in rules and "L876" in rules, "00_rules〈討論劇情〉5 寫了分段格式與全檔掃描")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    test_1_scenes_and_guards()
    test_2_fact_probe()
    test_3_historical_samples()
    test_4_brief_contract()
    test_5_data_and_consistency()
    test_6_long_entries_and_sweep()
    print(f"\n========== TEST SUMMARY: PASS {PASS} / FAIL {FAIL} ==========")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
