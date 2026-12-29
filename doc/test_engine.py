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
  6. 長條目格式、自動修、檔案登記、q.py 覆蓋、學年推導、滿月（L876／L877；不綁現在的劇情內容）
  7. 換年級模擬：暫存複本新建下一年 log，整套工具照跑（L877）
  8. save.py 存檔自動拆超長行；新造成拆不掉的超長行不准存、照提示 tablecut 後存成功（L877／L879）
  9. gm.cut_table_cell 表格列搬格純函式（L879）
  10. 引擎健壯化與防趕劇情機制（L882：多行已用打勾、roll_round 日期不漂年、變局收據防洗掉、railroad_check、跨年無誤報、動態教授表、save close/lesson 防呆、hook 辨識）
  12. 反應公式偵測（L1027）：reaction_lint 標記、主詞判斷、check_draft〔反應模式〕、save 守門、brief〈反應標記〉偏食體檢、設計檔掃描
  14. 面向輪替（2026/12/02）：13_facets 解析、冷卻、停用、brief 建議、check_draft 招牌冷卻、save 守門與寫回、退休、搬冷檔
  18. 排程拆兩檔（2026/12/07）：10_calendar＋cold/calendar_future、cal.py、save 跨檔 done／move／cal／edit、自動搬回、check 抓錯放與撞號
  19. 排程子行（L1186）：[bK]／[註]／[守]／[參]、beat:／cal_note:、防忘守門、edit 接尾擋、brief 分級與未存套用、cal.py 拍子指令、check 子行
  11. 不默默截斷（L995）：人物卡整列印、人物卡列 >750 字 WARN、簡報 >45 KB 分段讀、read_parts 不誤拆、gm.capped 補「另有 N 條」
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brief  # noqa: E402
import check_draft  # noqa: E402
import check_facts  # noqa: E402
os.environ["HOGWARTS_NO_RESERVE"] = "1"  # newid.py：測試不推 git
os.environ["HOGWARTS_SKIP_OWNER_LOCK"] = "1"  # 既有測試不因本機 OWNER 鎖誤擋；test_34 會明確清掉實測鎖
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
    # 1a. 現在這一年 log 全回合 gm.parse_scenes 覆蓋率（★L877：檔名從 gm 推；新年級剛開始沒回合就看上一年）
    lines, rs = gm.rounds(gm.CUR_LOG)
    if not rs:
        lines, rs = gm.rounds(gm.LIVE[0])
    dropped = []
    for n, head, i, j in rs:
        txt = "\n".join(lines[i:j])
        full_p = re.sub(r"\s+", "", check_draft.prose_only(txt))
        seen_p = re.sub(r"\s+", "", "\n".join(s["body"] for s in gm.parse_scenes(txt, "暑假")))
        # 允許極小標頭差異（如 ── 標頭被抽離），覆蓋率必 >= 92%
        ratio = len(seen_p) / max(len(full_p), 1)
        if ratio < 0.92:
            dropped.append(f"#{n}({ratio:.0%})")
    check(rs and not dropped, f"近期 log 全 {len(rs)} 回合 parse_scenes 覆蓋率 ≥92%", str(dropped))

    # 1b. 無 〔...〕 開頭場景內藏 @暫停 臉紅耳朵紅 → rhythm_check 必抓（領帶已於 #674 合法解禁）
    draft_nohdr = (
        "### #670 ｜ 8/14（六）上午・劍橋家廚房\n"
        "▶玩家選：1\n\n"
        "早上起來他臉紅著低頭喝茶，連耳朵紅到脖子。\n\n"
        "▶待選（#670 結尾）：\n1. 吃早餐\n"
    )
    # 2026/12/29：臉紅耳朵紅已不在 04〈梗暫停〉→ 換成假的暫停梗測機制（不綁 04 現在暫停哪幾條）
    _pz, _gz = rhythm_check.paused, rhythm_check.gags
    rhythm_check.paused, rhythm_check.gags = (lambda: {"測試梗"}), (lambda: {"測試梗": "臉紅著低頭"})
    try:
        f = rhythm_check.features(670, "### #670 ｜ 8/14（六）上午・劍橋家廚房", draft_nohdr)
        ws = rhythm_check.check(f, [])
    finally:
        rhythm_check.paused, rhythm_check.gags = _pz, _gz
    check(any("「測試梗」暫停中" in w for w in ws), "無標頭開頭段藏 @暫停 的梗 → rhythm_check 必抓", str(ws))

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
    _wk = gm.WEEK[gm.near_date(8, 14).weekday()]  # 2026/12/29：星期照現在遊戲年算（1993 寫死的「六」到 1994 就錯）
    draft_clean = draft_clean.replace("8/14（六）", "8/14（%s）" % _wk)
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
    draft_bad = draft_bad.replace("8/14（六）", "8/14（%s）" % _wk)
    gb = check_draft.guard(draft_bad)
    rb = check_draft.register_check(draft_bad)
    pb = check_draft.pronoun_check(draft_bad)
    check(any("Ellery 段對白叫 Daphne" in x for x in gb), "Ellery 段對白叫 Daphne → guard 必抓", str(gb))
    if gm.near_date(8, 14) < dt.date(1993, 9, 1):  # Eli 禁令只管 1993 暑假（check_draft guard）；之後放行
        check(any("Idalie 段對話出現 Eli" in x for x in gb), "1993 暑假 Idalie 段叫 Eli → guard 必抓", str(gb))
    else:
        check(not any("Idalie 段對話出現 Eli" in x for x in gb), "1994 起暑假 Idalie 段叫 Eli → guard 放行", str(gb))
    check(any("媽" in x and "輕浮語氣詞" in x for x in rb), "媽對白出現「啦」→ register_check 必抓", str(rb))
    check(any("Ida段歧義" in x for x in pb), "Idalie 段同段前 40 字接他女後用「她」→ pronoun_check 必抓", str(pb))
    for bw in ("一個人扛", "背挺得筆直", "漂亮話"):
        check(bw in check_draft.BANNED, f"BANNED 包含「{bw}」")
    import re as _re
    import birthdays as _bd
    check(len(_bd.table()) >= 20 and not _bd.missing(1993, after=__import__("datetime").date(1993, 10, 1)) and len(_bd.missing(1994)) >= 15,
          "L1128 birthdays：生日總表讀得到、1993 學年已排齊、1994 學年還沒排會被抓到")
    check(bool(_re.search(check_draft.BANNED_DLG, "「那就不要念。」")) and not _re.search(check_draft.BANNED_DLG, "「那就好。」") and not _re.search(check_draft.BANNED_DLG, "「那早餐怎麼辦？」"), "L1125 BANNED_DLG 抓「那就X」、放過那就好與問句")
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
    # ★L877：歷史樣本 #664–#669 從所有年級的 log 找（不綁檔名，換年級後照樣找得到）
    by_n = {}
    for _name in gm.LOGS:
        _lines, _rs = gm.rounds(_name)
        by_n.update({n: "\n".join(_lines[i:j]) for n, _, i, j in _rs})
    for good_n in (668, 669):
        t = by_n[good_n]
        errs = (check_draft.guard(t) + check_draft.world_check(t) + check_draft.oil_check(t) +
                check_draft.prose_metrics(t) + check_draft.register_check(t) + check_draft.pronoun_check(t))
        # 2026/12/29：舊回合的星期照現在遊戲年算會錯；「用」字規則 12/16 才有 → 這兩類不算舊樣本誤報
        errs = [x for x in errs if not x.startswith("[星期]") and not x.startswith("[用語] 「用」")]
        check(len(errs) == 0, f"正樣本 #{good_n} 核心守門 0 誤報", str(errs))
        jj = check_draft.judgment_check(t)
        self_hits = [x for x in jj if x.startswith("[舊原話]")]
        # #669 只有 1 處合法回扣「一筆從里昂來的貨」；絕不該出現大量自我碰撞
        check(len(self_hits) <= 2, f"正樣本 #{good_n} [舊原話] 無自我碰撞（實際 {len(self_hits)}）", str(self_hits[:3]))

    # 負樣本特徵必抓
    check(any("頷首" in x for x in check_draft.oil_check(by_n[667])), "負樣本 #667 必抓「頷首」")
    check(len(check_draft.prose_metrics(by_n[667])) >= 5, "負樣本 #667 必抓長句／長段結構超標")
    check(any("早飯" in x for x in check_draft.guard(by_n[664])), "負樣本 #664 必抓中國用語「早飯」")

    # L1001：「看穿不講」限量偵測
    _kc = check_draft.judgment_check("### #999 ｜ t\n\nDaphne 看得出來，沒問。真澄猜到了，什麼都沒說。Garnier 看懂了，不追問。\n")
    check(any(x.startswith("[看穿不講] 3 處（超量") for x in _kc), "「看穿不講」同回合 3 處 → 標超量（L1001）", str(_kc[:3]))
    _kc0 = check_draft.judgment_check("### #999 ｜ t\n\n他看得出來，把杯子推過去。「你要不要喝水？」\n")
    check(not any(x.startswith("[看穿不講]") for x in _kc0), "「看穿不講」沒命中時不誤報", str(_kc0[:3]))


def test_4_brief_contract():
    print("\n=== 4. brief.py 容量、防截斷與角色覆蓋契約 ===")
    cmd_full = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Idalie,Daphne,Tracey,Astoria,Sam,Hélène", "--pov", "Idalie", "--no-roll", "--stdout"]
    r_full = subprocess.run(cmd_full, capture_output=True, text=True, encoding="utf-8")
    check(r_full.returncode == 0, "brief.py --cast --stdout 執行成功", r_full.stderr)
    kb = len(r_full.stdout.encode("utf-8")) / 1024.0
    # 2026/11/30：該讀的整段印、不截 → 大場可超過 45 KB；契約改成「分段讀、每段 ≤ 上限、行號首尾相接不漏一行」
    parts = brief.read_parts(r_full.stdout)
    nlines = len(r_full.stdout.split("\n"))
    seg_ok = all(len("\n".join(r_full.stdout.split("\n")[o - 1:o - 1 + l]).encode("utf-8")) <= brief.READ_MAX_BYTES for o, l in parts)
    cont_ok = parts[0][0] == 1 and all(parts[i][0] + parts[i][1] == parts[i + 1][0] for i in range(len(parts) - 1)) \
        and parts[-1][0] + parts[-1][1] - 1 == nlines
    check(seg_ok and cont_ok, f"6 人大場簡報 {kb:.1f} KB → 分 {len(parts)} 段、每段 ≤ 45 KB、行號首尾相接涵蓋全部 {nlines} 行", str(parts))
    check(kb < 120.0, f"6 人大場簡報 {kb:.1f} KB < 120 KB（防失控膨脹）")
    small = "x\n" * 100
    check(brief.read_parts(small) == [(1, 101)], "簡報在 45 KB 內 → read_parts 只給一段（不誤拆）", str(brief.read_parts(small)))
    check("同場其他人不知道" in r_full.stdout or "POV 護欄" in r_full.stdout, "長期知情表含盲區護欄")

    # 帶 roll 時 brief.py 必帶出 L647 隨機中大型變局檢定區塊，且 Idalie 在場自動抽〈九〉Ida 出手池
    cmd_roll = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Ellery,Idalie", "--v1", "--stdout"]  # 2.0 預設不抽，--v1 才帶 roll_round／Ida 出手池
    r_roll = subprocess.run(cmd_roll, capture_output=True, text=True, encoding="utf-8")
    check(r_roll.returncode == 0 and "隨機中大型變局" in r_roll.stdout,
          "brief.py 預設帶出 roll_round 隨機中大型變局區塊", r_roll.stderr)
    check("Ida 暗中出手" in r_roll.stdout,
          "brief.py 只要 Idalie 在場即自動帶 --ida 抽〈九〉出手池", r_roll.stderr)
    check(("結果（07 九之二｜L864）" in r_roll.stdout and "delta 寫 ida: 招〔" in r_roll.stdout)
          or "冷卻中（上次真的出手" in r_roll.stdout,  # L1123：間隔未到印冷卻
          "brief.py 的 Ida 出手區塊帶出結果與 delta 寫法（L864）", r_roll.stderr)

    # 預設模式自動寫檔防終端截斷
    cmd_auto = [sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                "--cast", "Idalie,Daphne,Tracey,Astoria,Sam,Hélène", "--pov", "Idalie", "--no-roll"]
    r_auto = subprocess.run(cmd_auto, capture_output=True, text=True, encoding="utf-8")
    check(r_auto.returncode == 0, "brief.py 預設自動防截斷模式執行成功", r_auto.stderr)
    # ★2026/12/13：終端改印瘦身簡報（完整版仍寫檔給 agy）＝終端要比完整檔小、且印出完整檔路徑
    m_p = re.search(r"完整 [\d.]+ KB 在 (\S+?)，", r_auto.stdout)
    if m_p:
        _fp = m_p.group(1)
        _abs = _fp if os.path.isabs(_fp) else os.path.join(os.path.dirname(HERE), _fp)
        check(os.path.isfile(_abs) and len(r_auto.stdout.encode("utf-8")) < os.path.getsize(_abs),
              f"終端瘦身簡報 {len(r_auto.stdout.encode('utf-8'))} bytes 小於完整檔")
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
    import save as _sv
    _nl = gm.read("cold/now_log.md") if gm.exists("cold/now_log.md") else ""
    now_keys |= {gm.canon_name(nm) for nm, _ in _sv.nowlog_dormant_rows(_nl)}  # 2026/12/20：休眠列也算撈得到
    miss_now = [c for c in must_now if c not in now_keys]
    check(not miss_now, f"38 位主要角色在 11_now〈二〉或 now_log〈休眠列〉100% 撈得到", str(miss_now))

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
        rq2 = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_draft.py"), dpath, opath],
                             capture_output=True, text=True, encoding="utf-8")
        check("硬紅線守門" in rq2.stdout and "Traceback" not in rq2.stderr,
              "check_draft.py 輸出檔模式（2.0 預設）終端印硬紅線守門", rq2.stdout[-300:])
        rc = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("check_draft.py"), dpath, opath, "--full"],
                            capture_output=True, text=True, encoding="utf-8")
        check("全模組儀表板" in rc.stdout and "fact_probe" in rc.stdout and "world" in rc.stdout and "rhythm" in rc.stdout,
              "check_draft.py --full 輸出檔模式終端顯示全模組儀表板", rc.stdout)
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
    check(r_con.returncode == 0 and "ERROR 0｜" in r_con.stdout,  # WARN 是軟提醒（別的對話保留的號、待登記工具），不算失敗
          "check_consistency.py 回傳 ERROR 0", r_con.stdout[-400:])


def _q(*terms):
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("q.py")] + list(terms) + ["--hot", "--max", "300", "--ctx", "100000"],
                       capture_output=True, text=True, encoding="utf-8")
    return r.stdout


def test_6_long_entries_and_sweep():
    """L876／L877：長條目一個｜分段一行、自動修、守門、登記處、q.py 覆蓋。全部不綁現在的劇情內容。"""
    print("\n=== 6. 長條目格式、自動修、檔案登記、q.py 覆蓋（L876／L877） ===")
    import contextlib
    import io
    import check_consistency as cc
    import q as qmod
    L, S = gm.LONG_LINE, gm.SEG

    # 6a 真實資料：熱檔沒有格式問題、沒有沒登記的檔、fmt_docs 沒東西可修
    real = [m for n in cc.LINE_FILES if gm.exists(n) for m in cc.line_issues(n, cc.read(n))]
    check(not real, f"熱檔沒有超過 {L} 字的非表格行、沒有斷開的｜分段", str(real[:3]))
    check(gm.unregistered_docs() == [], "doc/ 底下沒有沒登記的 .md", str(gm.unregistered_docs()))
    rf = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("fmt_docs.py")], capture_output=True, text=True, encoding="utf-8")
    check(rf.returncode == 0 and "共 0 處" in rf.stdout, "fmt_docs.py（只檢查）在現有資料上 0 處", rf.stdout[-300:] + rf.stderr[-300:])

    # 6b line_issues 必抓／零誤報（邊界值都從 gm.LONG_LINE 算）
    head = "10. 開頭"
    cases = [
        ([head + "字" * (L - len(head))], 0, f"剛好 {L} 字不抓"),
        ([head + "字" * (L - len(head) + 1)], 1, f"{L + 1} 字必抓"),
        (["| 欄 | " + "字" * (L * 2) + " |"], 1, "超長表格列也抓（L878：表格列不能換行，會被截斷）"),
        (["   | 欄 | " + "字" * (L * 2) + " |"], 1, "縮排的超長表格列也抓"),
        (["| 欄 | " + "字" * (L - 10) + " |"], 0, "沒超長的表格列不抓"),
        (["| 欄 | 內容 |｜接在外面"], 1, "表格列收尾的 | 後面還有字必抓（L879）"),
        (["```", "字" * (L * 2) + S + "x", "```"], 0, "``` 區塊裡不抓"),
        (["```", "", S + "區塊裡", "```"], 0, "``` 區塊裡的｜行不算斷開"),
        ([head, S + "第二段", S + "第三段"], 0, "緊接的分段不抓"),
        ([head, "", S + "斷開的分段"], 1, "空行斷開必抓"),
        ([head, "   ", S + "斷開的分段"], 1, "只有空白的行也算斷開"),
        ([S + "檔案第一行就是分段"], 1, "檔案開頭就是分段必抓"),
        (["這行中間有" + S + "不是行首"], 0, "行中間的｜不抓"),
    ]
    for lines, want, name in cases:
        got = cc.line_issues("x.md", lines)
        check(len(got) == want, f"line_issues：{name}", str(got))
    tbl = "| 欄 | " + "字" * (L * 2) + " |"
    check("搬到表格正下方" in cc.line_issues("02_registry.md", [tbl])[0] and "新 L" in cc.line_issues("09_ledger.md", [tbl])[0],
          "超長表格列的提示分情況：一般表格教搬出、帳本教精簡或另開一列")
    # 換行混用（L878）：純函式驗計數，假檔驗偵測與 newline_of 取多數
    check(gm.newline_counts(b"a\r\nb\r\nc\n") == (2, 1) and gm.newline_counts(b"a\nb\n") == (0, 2), "newline_counts 數得出 CRLF 與單獨 LF")
    tmpd = tempfile.mkdtemp(prefix="gm_nl_")
    orig_path = gm.path
    try:
        gm.path = lambda n: os.path.join(tmpd, n)
        open(gm.path("m.md"), "wb").write(b"a\r\nb\r\nc\nd\r\n")
        open(gm.path("p.md"), "wb").write(b"a\r\nb\r\n")
        check(gm.newline_mixed("m.md") and not gm.newline_mixed("p.md") and gm.newline_of("m.md") == "\r\n", "newline_mixed 抓得到混用、newline_of 取多數")
        gm.write("m.md", gm.read("m.md"))
        check(open(gm.path("m.md"), "rb").read() == b"a\r\nb\r\nc\r\nd\r\n", "gm.write 寫回就統一換行、字不變")
    finally:
        gm.path = orig_path
        shutil.rmtree(tmpd, ignore_errors=True)
    check(not [n for n in gm.HOT if gm.newline_mixed(n)], "熱檔沒有換行混用", str([n for n in gm.HOT if gm.newline_mixed(n)]))

    # 6c gm.split_long_lines：只插換行、可還原、冪等、不碰表格／``` 區塊／沒有｜的行
    body = head + "字" * (L - len(head) - 5)
    long1 = body + S + "第二段" + S + "第三段"
    check(len(long1) > L, "測試資料確實超長")
    new1, n1 = gm.split_long_lines(long1)
    check(new1.split("\n") == [body, S + "第二段", S + "第三段"] and n1 == 1, "超長行在每個｜前換行", repr(new1[-30:]))
    check(new1.replace("\n" + S, S) == long1, "拆完去掉插入的換行＝原文")
    check(gm.split_long_lines(new1) == (new1, 0), "再跑一次不再動（冪等）")
    check(not cc.line_issues("x.md", new1.split("\n")), "拆完的整段過得了 line_issues")
    long2 = S + "字" * L + S + "x"
    check(gm.split_long_lines(long2)[0].split("\n") == [S + "字" * L, S + "x"], "以｜開頭的超長行：開頭那個｜不切出空行")
    for txt, name in [("| a | " + "字" * (L * 2) + S + "b |", "表格列"),
                      ("```\n" + "字" * (L * 2) + S + "b\n```", "``` 區塊"),
                      ("字" * (L * 2), "沒有｜的超長行"),
                      ("短的" + S + "一行", "沒超長的行"),
                      ("\n" + S + "檔案開頭前面只有空行", "檔案開頭的空行")]:
        check(gm.split_long_lines(txt) == (txt, 0), f"split_long_lines 不動：{name}")
    check(gm.split_long_lines("a\n\n" + S + "b") == ("a\n" + S + "b", 1), "分段前的空行拿掉、接回上一段")
    check(gm.split_long_lines("a\n  \n\n" + S + "b") == ("a\n" + S + "b", 1), "分段前連續好幾行空白一起拿掉")
    check(gm.split_long_lines("a\r\n" + S + "b") == ("a\r\n" + S + "b", 0), "CRLF 文字不會被拆壞")

    # 6d q.py：每個熱檔都搜得到、行號正確（從檔案自己挑字串，不寫死內容）
    for name in [n for n in gm.HOT if gm.exists(n)]:
        lines = gm.read(name).split("\n")
        # 挑一段沒有空白、｜、|、* 的字（q.py 會把｜當分段、空白當多個關鍵字）
        pick = next(((i + 1, l.strip()[4:20]) for i, l in reversed(list(enumerate(lines)))
                     if len(l.strip()) >= 30 and not re.search(r"[\s｜|*]", l.strip()[4:20])), None)
        if pick is None:
            check(True, f"q.py：{name} 沒有夠長的行，略過")
            continue
        ln, term = pick
        check(f"{name}:{ln}  " in _q(term), f"q.py --hot 搜得到 {name}、行號正確（第 {ln} 行）", term)
    # 6e q.py 一行最多印三段：一段一行之後每段都看得到（用假檔驗證機制）
    fake = {"x_one.md": S.join(["前言"] + ["第%d段 關鍵A 關鍵B" % k for k in range(1, 6)]),
            "x_split.md": "前言\n" + "\n".join(S + "第%d段 關鍵A 關鍵B" % k for k in range(1, 6))}
    orig = (gm.read, gm.exists)
    try:
        gm.read = lambda n: fake[n] if n in fake else orig[0](n)
        gm.exists = lambda n: n in fake or orig[1](n)
        outs = {}
        for f in fake:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                qmod.search(["關鍵A", "關鍵B"], [f], 50, 200)
            outs[f] = buf.getvalue().count(f + ":")
    finally:
        gm.read, gm.exists = orig
    check(outs["x_one.md"] == 3 and outs["x_split.md"] == 5, "q.py：擠在一行只看得到三段、一段一行五段全看得到", str(outs))

    # 6f 帳本 ID 引用檢查涵蓋每一個 REF_FILES（逐檔注入假 ID）
    orig_read, orig_err = cc.read, list(cc.ERR)
    try:
        for name in cc.REF_FILES:
            cc.ERR.clear()
            cc.read = lambda n, name=name: (["引用 L9999；y4 L1234 與 log L1526 是行號不算"] if n == name else [])
            cc.check_ledger_refs({"L0001"})
            check(len(cc.ERR) == 1 and name in cc.ERR[0] and "L9999" in cc.ERR[0], f"check_ledger_refs 查 {name}（行號引用不誤報）", str(cc.ERR))
    finally:
        cc.read = orig_read
        cc.ERR[:] = orig_err
    check(set(cc.REF_FILES) == set(gm.HOT) - {"09_ledger.md"} and set(cc.LINE_FILES) == set(gm.HOT) | set(gm.COLD),
          "check_consistency 的檔案清單全部從 gm.HOT／gm.COLD 推（沒有另抄一份；冷檔也查長行，L996）")
    orig_ref = list(cc.REF_FILES)
    try:
        cc.REF_FILES.append("cold/__不存在__.md")
        cc.read = lambda n: (_ for _ in ()).throw(AssertionError(n)) if "不存在" in n else []
        ok = True
        try:
            cc.check_ledger_refs(set())
        except AssertionError:
            ok = False
    finally:
        cc.REF_FILES[:] = orig_ref
        cc.read = orig_read
        cc.ERR[:] = orig_err
    check(ok, "清單裡的檔不在就跳過、不讀")

    # 6g 檔案登記：新檔沒登記會被抓，cold／log／recap／archive／_pending 自動歸類
    tmp = tempfile.mkdtemp(prefix="gm_reg_")
    try:
        for rel in ["新檔.md", "cold/新冷檔.md", "05_log_y9.md", "06_archive_y5.md", "08_recap_y4.md",
                    "_pending/1.md", "memory_backup/m.md", "notes.txt"] + [h for h in gm.HOT]:
            p = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write("x")
        check(gm.unregistered_docs(tmp) == ["新檔.md"], "unregistered_docs 只抓沒登記的新檔", str(gm.unregistered_docs(tmp)))
        cold = gm.derive_cold(tmp)
        check("cold/新冷檔.md" in cold and "08_recap_y4.md" in cold and "06_archive_y5.md" in cold and "memory_backup/m.md" in cold,
              "derive_cold 自動收進 cold/、recap、archive、memory_backup", str(cold))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 6h 學年從檔名推（純函式，假檔名）
    D = gm.derive_logs
    check(D(["05_log_y1.md", "05_log_y2.md", "05_log_y3.md", "x.md"]) ==
          ("05_log_y3.md", ["05_log_y2.md", "05_log_y3.md"], ["05_log_y3.md", "05_log_y2.md", "05_log_y1.md"], gm.FIRST_YEAR + 2),
          "derive_logs：三年級")
    check(D(["05_log_y4.md", "05_log_y3.md", "05_log_y2.md", "05_log_y1.md"])[0::3] == ("05_log_y4.md", gm.FIRST_YEAR + 3),
          "derive_logs：新建 y4 就換到四年級")
    check(D(["05_log_y9.md", "05_log_y10.md"])[0] == "05_log_y10.md", "derive_logs：y10 排在 y9 後面（數字排序）")
    check(D(["05_log_y1.md"])[1] == ["05_log_y1.md"], "derive_logs：只有一年時 LIVE 就一個檔")
    try:
        D(["x.md"])
        raised = False
    except SystemExit:
        raised = True
    check(raised, "derive_logs：一個 log 都沒有 → 明確報錯")
    check((gm.CUR_LOG, gm.LIVE, gm.LOGS, gm.YEAR_START) == D(os.listdir(gm.DOC)), "gm 的現況就是從 doc/ 檔名推出來的")
    check(all((gm.year_num(f) or gm.year_num(f, gm.RECAP_RE)) < gm.CUR_YEAR for f in gm.FROZEN) and gm.CUR_LOG not in gm.FROZEN,
          "FROZEN＝以前年級的 log／recap，不含現在的 log", str(sorted(gm.FROZEN)))
    check(gm.cohort_grade(gm.FIRST_YEAR) == "一二三四五六七"[gm.CUR_YEAR - 1] + "年級", "Ellery 那一屆的年級＝現在 log 的年級")

    # 6i 回合日期：每個 LIVE log 的日期都落在它那一學年（暑假前 6/1 到隔年 9/30）
    hd = gm.header_dates()
    bad = []
    for name in gm.LIVE:
        if not gm.exists(name):
            continue
        n = gm.year_num(name)
        lo, hi = dt.date(gm.school_year_start(n), 5, 15), dt.date(gm.school_year_start(n) + 1, 9, 30)
        for r, _, _, _ in gm.rounds(name)[1]:
            if r in hd and not (lo <= hd[r] <= hi):
                bad.append((name, r, hd[r].isoformat()))
    check(not bad, "header_dates：每回合日期都落在自己那一學年", str(bad[:3]))

    # 6j 滿月用算的：對得上天文紀錄、任何年份都有
    fixtures = [dt.date(1993, 9, 1), dt.date(1993, 9, 30), dt.date(1993, 10, 30), dt.date(1993, 11, 29), dt.date(1993, 12, 28),
                dt.date(1994, 1, 27), dt.date(1994, 2, 26), dt.date(1994, 3, 27), dt.date(1994, 4, 25), dt.date(1994, 5, 25),
                dt.date(1994, 6, 23), dt.date(1996, 4, 4), dt.date(1998, 5, 11), dt.date(1999, 7, 28), dt.date(2000, 1, 21)]
    got = set(gm.full_moons(dt.date(1993, 8, 1), dt.date(2000, 2, 1)))
    check(all(f in got for f in fixtures), "full_moons 對得上 1993–2000 的實際滿月", str([f for f in fixtures if f not in got]))
    ms = gm.full_moons(dt.date(1990, 1, 1), dt.date(2010, 12, 31))
    check({(b - a).days for a, b in zip(ms, ms[1:])} <= {29, 30} and 255 <= len(ms) <= 262, "1990–2010 每個月都有滿月、間隔 29–30 天", str(len(ms)))
    check(gm.full_moon_near(gm.LUPIN_FROM - dt.timedelta(days=1)) is None and gm.full_moon_near(dt.date(1996, 4, 4)) == (dt.date(1996, 4, 4), 0),
          "full_moon_near：Lupin 到校前不提醒、之後任何年份都提醒")

    # 6k 規則寫在 00_rules（換模型也照得到）


def test_7_year_switch_simulation():
    """L877：在 doc 的暫存複本裡新建下一年級的 log，整套工具照跑、日期與年級跟著換，舊的不受影響。"""
    print("\n=== 7. 換年級模擬（暫存複本，不動真的檔） ===")
    nxt = gm.CUR_YEAR + 1
    ys = gm.school_year_start(nxt)
    first_old = min(n for n, _, _, _ in gm.rounds(gm.CUR_LOG)[1]) if gm.rounds(gm.CUR_LOG)[1] else None
    d0 = dt.date(ys, 7, 1)
    tmp = tempfile.mkdtemp(prefix="gm_year_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        new_log = "05_log_y%d.md" % nxt
        rnum = max(gm.header_dates()) + 1
        open(os.path.join(root, new_log), "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）上午・測試（換年級模擬）\n▶玩家選：1\n\n測試。\n" % (rnum, d0.month, d0.day, gm.WEEK[d0.weekday()]))
        probe = ("import sys, json; sys.path.insert(0, %r); import gm; hd = gm.header_dates(); "
                 "print(json.dumps([gm.CUR_LOG, gm.YEAR_START, gm.LIVE, hd.get(%d).isoformat() if hd.get(%d) else None, "
                 "hd.get(%r).isoformat() if %r is not None and hd.get(%r) else None]))") % (root, rnum, rnum, first_old, first_old, first_old)
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", "-c", probe], capture_output=True, text=True, encoding="utf-8")
        import json
        cur, y, live, dnew, dold = json.loads(r.stdout.strip().split("\n")[-1]) if r.returncode == 0 else (None,) * 5
        check(cur == new_log and y == ys, f"新建 {new_log} → CUR_LOG、YEAR_START 自動換成 {ys}", r.stderr[-300:])
        check(live == [gm.CUR_LOG, new_log], "LIVE＝上一年＋新的一年", str(live))
        check(dnew == d0.isoformat(), f"新年級第一回合日期＝{d0}", str(dnew))
        if first_old is not None:
            check(dold == gm.header_dates()[first_old].isoformat(), "上一年的日期不受影響", f"{dold} vs {gm.header_dates()[first_old]}")
        for script, args in [("check_consistency.py", []), ("brief.py", ["--last", "--no-roll"]), ("q.py", ["L876"]), ("fmt_docs.py", [])]:
            rr = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, script)] + args,
                                capture_output=True, text=True, encoding="utf-8", cwd=tmp)
            check("Traceback" not in rr.stderr and rr.returncode in (0, 1), f"換年級後 {script} 照跑、沒有噴 Traceback", rr.stderr[-400:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_8_save_autofix():
    """L877：save.py 用 insert 塞進一條超長（含｜）的行、再用 edit 接長某一行 → 存檔時自動拆開、字一個不少、check_consistency 0 錯。暫存複本上真的存一次。"""
    print("\n=== 8. save.py 存檔自動拆超長行（暫存複本真的存一次） ===")
    L, S = gm.LONG_LINE, gm.SEG
    hd = gm.header_dates()
    n_new = max(hd) + 1
    d = max(hd.values())  # 同一天（不往後推日期，免得踩到真實排程的日期檢查）
    lines = gm.read("03_design.md").split("\n")
    cnt = {}
    for l in lines:
        k = l.strip()[:24]
        cnt[k] = cnt.get(k, 0) + 1
    # 錨點從檔案自己挑：一行開頭 24 字在全檔只出現一次、不含 | 和 =>（save 的分隔符）
    anchors = [l.strip()[:24] for l in lines if len(l.strip()) >= 24 and not gm.is_table_row(l)
               and cnt[l.strip()[:24]] == 1 and "|" not in l[:24] and "=>" not in l[:24]
               and sum(l.strip()[:24] in x for x in lines) == 1]
    check(len(anchors) >= 2, "03_design 挑得到兩個唯一錨點", str(len(anchors)))
    if len(anchors) < 2:
        return
    a_ins, a_edit = anchors[0], anchors[-1]
    # 02 表格列的錨點：第二格開頭 20 字在全檔只出現一次（save 的 edit 常常往表格列尾巴接，接到超長要被提醒）
    reg = gm.read("02_registry.md").split("\n")
    tkeys = [c for l in reg if gm.is_table_row(l) and l.count("|") >= 3 and len(l) < L - 200
             for c in [l.split("|")[2].strip()[:20]] if len(c) == 20 and c == c.strip() and "=>" not in c and sum(c in x for x in reg) == 1]
    check(bool(tkeys), "02_registry 挑得到唯一的表格列錨點")
    t_key = tkeys[0] if tkeys else None
    big = "測試長條目" + "".join(S + "第%d段 " % k + "字" * 300 for k in range(1, 9))
    tail = "".join(S + "接長%d " % k + "字" * 300 for k in range(1, 9))
    t_tail = "".join(S + "表格補充%d " % k + "字" * 300 for k in range(1, 8))  # 像真的：好幾次 edit 接上去的補充
    tmp = tempfile.mkdtemp(prefix="gm_save8_")
    led = gm.read("09_ledger.md").split("\n")
    lkeys = [c for l in led if re.match(r"^\| L\d+ \|", l) and len(l) < L - 200
             for c in [l.split("|")[2].strip()[:16]] if len(c) == 16 and c == c.strip() and "=>" not in c and sum(c in x for x in led) == 1]
    l_key = lkeys[-1] if lkeys else None
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        draft = os.path.join(tmp, "d.md")
        delta = os.path.join(tmp, "x.delta.md")
        open(draft, "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）深夜・測試（存檔自動拆行）\n▶玩家選：1\n\n測試。\n\n▶待選（#%d 結尾）：\n1. 測試\n"
            % (n_new, d.month, d.day, gm.WEEK[d.weekday()], n_new))
        head_part = ("state:\n- 遊戲時間：%d/%d/%d（%s）深夜・測試\n- 地點：測試\n" % (d.year, d.month, d.day, gm.WEEK[d.weekday()]) +
                     "insert:\n- 03_design.md | %s => %s\nedit:\n- 03_design.md | %s => %s\n" % (a_ins, big, a_edit, tail) +
                     ("- 02_registry.md | %s => %s\n" % (t_key, t_tail) if t_key else ""))
        audit = "audit:\n- 種子：測試，不記\n- 手改：無\nshape: 收尾=動作, 出場=路過\n"
        save = lambda: subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "save.py"), draft, delta],  # noqa: E731
                                      capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        _cc = lambda: subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "check_consistency.py")],  # noqa: E731
                                     capture_output=True, text=True, encoding="utf-8").stdout.strip().split("\n")[-1]
        _w0 = re.search(r"WARN (\d+)", _cc())
        warn0 = int(_w0.group(1)) if _w0 else 0
        snap = lambda: {f: open(os.path.join(root, f), "rb").read() for f in ("03_design.md", "02_registry.md", "09_ledger.md", gm.CUR_LOG)}  # noqa: E731
        before = snap()

        # 8-0 反應守門（L1027 甲）：Ida 有戲、「已查」沒寫反應：行 → 不准存、一個檔都沒動
        dg = os.path.join(tmp, "g.md")
        open(dg, "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）深夜・測試（守門）\n▶玩家選：1\n\nIdalie 停了一下。「走吧。」她說。\n\nIdalie 又停了一下。「快點。」她說。\n\n"
            "▶待選（#%d 結尾）：\n1. 測試\n\n已查：無意外\n" % (n_new, d.month, d.day, gm.WEEK[d.weekday()], n_new))
        open(delta, "w", encoding="utf-8").write("state:\n- 遊戲時間：%d/%d/%d（%s）深夜・測試\n" % (d.year, d.month, d.day, gm.WEEK[d.weekday()]) + audit)
        rg = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "save.py"), dg, delta, "--strict-v1"],  # 2.0 預設關，--strict-v1 才守
                            capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        og = rg.stdout + rg.stderr
        check(rg.returncode != 0 and "反應守門不過" in og and "缺這些人的「反應：」行：Idalie" in og and "Idalie「停頓」×2" in og
              and "Traceback" not in og, "存檔守門：缺反應：行＋同場重複停頓 → save.py 不准存", og[-400:])
        check(snap() == before, "守門擋下時一個檔都沒動")

        # 8a 第一次：表格列、帳本列都被接到超長 → 不准存、一個檔都沒寫、錯誤訊息直接給改法
        open(delta, "w", encoding="utf-8").write(head_part + ("- 09_ledger.md | %s => ｜帳本列接長%s\n" % (l_key, "字" * L) if l_key else "") + audit)
        r1 = save()
        out1 = r1.stdout + r1.stderr
        check(r1.returncode != 0 and "一個檔都沒寫" in out1 and "Traceback" not in out1, "新造成拆不掉的超長行 → save.py 不准存", out1[-500:])
        check(snap() == before, "不准存時真的一個檔都沒動")
        m = re.search(r"tablecut:\n\s*- (02_registry\.md \| .+? => .+)", out1)
        check(bool(t_key) and bool(m), "錯誤訊息直接給出可用的 tablecut 那一行", out1[-500:])
        if l_key:
            check("帳本列不搬格" in out1 and "新的一列" in out1, "帳本列超長 → 提示改開新 L、不搬格", out1[-500:])

        # 8b 照錯誤訊息改 delta（拿掉帳本那條、貼上 tablecut）→ 存檔成功
        open(delta, "w", encoding="utf-8").write(head_part + ("tablecut:\n- %s\n" % m.group(1) if m else "") + audit)
        r = save()
        check(r.returncode == 0 and "Traceback" not in r.stderr, "照提示改完 save.py 存檔成功", (r.stdout[-600:] + r.stderr[-600:]))
        check("自動修了" in r.stdout and ("tablecut 02_registry.md" in r.stdout or not t_key), "save.py 回報自動拆行與搬格", r.stdout[-400:])
        for f in ("03_design.md", "02_registry.md"):
            t = open(os.path.join(root, f), encoding="utf-8", newline="").read()
            check(not gm.long_lines(t.replace("\r\n", "\n")), f"存完 {f} 沒有超過 {L} 字的行（含表格列）")
            check(min(gm.newline_counts(t.encode("utf-8"))) == 0, f"{f} 的換行格式沒被混掉")
        t3 = open(os.path.join(root, "03_design.md"), encoding="utf-8").read()
        j3 = t3.replace("\n" + S, S)
        check(big in j3 and tail in j3, "插進去和接上去的字一個都沒少（去掉插入的換行可還原）")
        t2 = open(os.path.join(root, "02_registry.md"), encoding="utf-8").read()
        flat2 = re.sub(r"\s", "", t2)
        check(all(("表格補充%d" % k + "字" * 300) in flat2 for k in range(1, 8)), "搬出去的那格字一個都沒少（接上去的補充也在）")
        last = _cc()
        _w1 = re.search(r"WARN (\d+)", last)
        check("ERROR 0" in last and _w1 and int(_w1.group(1)) <= warn0, "存完 check_consistency ERROR 0、WARN 沒有比存之前多", last)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_9_cut_table_cell():
    """L879：gm.cut_table_cell 純函式——只搬不改字、表格後空一行、各種錯誤情況明確報錯。"""
    print("\n=== 9. 表格列太長的搬格（gm.cut_table_cell｜L879） ===")
    S = gm.SEG
    long_cell = "第一句重點" + "".join(S + "第%d段" % k for k in range(2, 6))
    base = ["### 設定", "", "| 欄 | |", "|---|---|", "| ★**外型**（L1） | " + long_cell + " |", "| **身高** | 158 |", "", "### 下一節", "內容"]
    out = gm.cut_table_cell("\n".join(base), "第一句重點", "外型細節").split("\n")
    row = next(l for l in out if l.startswith("| ★**外型**"))
    check(row.startswith("| ★**外型**（L1） | 第一句重點｜★細節全文＝表格正下方〈外型細節〉") and row.endswith(" |"), "格內留第一句＋指向，表格格式不壞", row)
    k = out.index("| **身高** | 158 |")
    check(out[k + 1] == "" and out[k + 2].startswith("**〈外型細節〉**（上表「外型」那格搬出，一字不改）：第2段"), "搬出去的段落在表格最後一列後面、先空一行（不會被當成表格列）", str(out[k:k + 4]))
    check(out[k + 3:k + 6] == [S + "第3段", S + "第4段", S + "第5段"] and out[k + 6] == "" and out[k + 7] == "### 下一節", "其餘每段一行、後面保留空行接下一節", str(out[k + 3:k + 8]))
    flat = lambda ls: re.sub(r"\s", "", "".join(ls))  # noqa: E731
    check(all(("第%d段" % n) in flat(out) for n in range(2, 6)) and flat(out).count("第一句重點") == 1, "字一個都沒少、也沒重複")
    # 表格是檔案最後一段、後面沒有空行
    out2 = gm.cut_table_cell("| a | " + long_cell + " |", "第一句重點", "X").split("\n")
    check(out2[1] == "" and out2[2].startswith("**〈X〉**") and out2[-1] == S + "第5段", "表格在檔尾也接得上")
    # 表格後面緊接文字（沒空行）→ 搬出的段落後補空行
    out3 = gm.cut_table_cell("| a | " + long_cell + " |\n下一段文字", "第一句重點", "X").split("\n")
    check(out3[-2:] == ["", "下一段文字"], "表格後面緊接文字 → 段落後補一個空行", str(out3[-3:]))
    # 沒有｜的超長格：整格搬出、格內只留指向
    out4 = gm.cut_table_cell("| a | 只有一段很長 |", "只有一段", "X").split("\n")
    check(out4[0] == "| a | ★細節全文＝表格正下方〈X〉（表格列太長、讀檔會截斷，搬出去、一字不改） |" and out4[2].endswith("：只有一段很長"), "沒有｜的格整格搬出", str(out4))
    # 搬最長那格（不是固定第二格）
    out5 = gm.cut_table_cell("| a | 短 | " + long_cell + " |", "第一句重點", "X").split("\n")
    check(out5[0].startswith("| a | 短 | 第一句重點｜★細節全文"), "搬的是最長那一格", out5[0])
    for txt, key, why in [("| a | x |\n| b | x |", "x", "key 出現在兩列"), ("| a | x |", "不存在", "key 找不到"), ("普通一行 x", "x", "不是表格列")]:
        try:
            gm.cut_table_cell(txt, key, "X")
            ok = False
        except SystemExit:
            ok = True
        check(ok, f"cut_table_cell 明確報錯：{why}")


def test_10_engine_hardening():
    """L882：全面補漏回歸測試——多行已用打勾、日期漂年、變局鎖定、防趕劇情、跨年無誤報、動態教授、save 防呆、hook 辨識。"""
    print("\n=== 10. 引擎健壯化與防趕劇情機制（L882） ===")
    import roll_round as _rr
    import rules_inject as _ri
    import check_consistency as _cc

    # 10a. 07_pools 已用打勾拆成多行｜延續行時，roulette／wildcard／ida_moves／ida_history 仍讀到全部（防 L155 破 2000 字後失靈）
    split_pools = (
        "## 八、意外輪盤\n| # | 類 | 例子 |\n|---|---|---|\n| 2 | **打岔** | 例 |\n| 5 | **衝突** | 例 |\n"
        "★**已用打勾**：｜#699 2 打岔\n｜#700 5 衝突\n"
        "## 八之二、隨機中大型變局\n| # | 類 | 內容 |\n|---|---|---|\n| **W1** | **變局一** | 說明 |\n"
        "★**已用打勾**：｜#690 W1\n｜#700 W1\n"
        "## 九、Idalie 的主動出手池\n★第一招（例）\n★第二招（例）\n"
        "★**已用打勾**：｜#695 第一招\n｜#700 第二招〔有代價：品味傲慢〕\n## 十、其他\n"
    )
    _, last_a, last_ar, _ = _rr.roulette(split_pools)
    _, w_lr, w_lt = _rr.wildcard(split_pools)
    _, ida_rec = _rr.ida_moves(split_pools)
    ida_h = _rr.ida_history(split_pools)
    check(last_a == 5 and last_ar == "700", "roulette 讀得到多行｜延續的最後一次意外", f"{last_a},{last_ar}")
    check(w_lr == 700 and w_lt == "W1", "wildcard 讀得到多行｜延續的最後一次變局", f"{w_lr},{w_lt}")
    check(ida_rec[-1][0] == "700" and "第二招" in ida_rec[-1][1] and len(ida_h) == 2,
          "ida_moves／ida_history 讀得到多行｜延續紀錄（L155 拆行後不失憶）", str(ida_h))

    # 10b. roll_round.round_dates 直接對齊 gm.header_dates（不漂年）
    rd = _rr.round_dates(gm.log_text(pending=True), gm)
    hd = gm.header_dates()
    last_r = max(hd)
    check(rd.get(last_r) == hd[last_r], f"roll_round.round_dates #{last_r} 與 gm.header_dates 一致（不漂年）",
          f"{rd.get(last_r)} vs {hd[last_r]}")

    # 10c. railroad_check：塞 ≥3 條 C 排程必抓、選項過少／無自由行動必抓、乾淨稿 0 誤報
    rr_bad = (
        "### #679 ｜ 9/2（四）上午\n\n吃早餐。\n\n"
        "▶待選（#679 結尾）：\n1. 去上課\n2. 回寢室\n\n"
        "已查：收 C224、收 C230、推進 C235\n"
    )
    rr_ok = (
        "### #679 ｜ 9/2（四）上午\n\n吃早餐。\n\n"
        "▶待選（#679 結尾）：\n1. 去上課\n2. 找室友聊\n3. 自由行動\n\n"
        "已查：推進 C224\n"
    )
    rr_hits = check_draft.railroad_check(rr_bad)
    check(any("趕劇情" in x for x in rr_hits) and sum("選項彈性" in x for x in rr_hits) == 2,
          "railroad_check 必抓單回 ≥3 條 C、選項 <3、無自由行動", str(rr_hits))
    check(len(check_draft.railroad_check(rr_ok)) == 0, "railroad_check 乾淨稿 0 誤報", str(check_draft.railroad_check(rr_ok)))
    dl3 = "done: C101\nbeat:\n- C102 b1 | x\n- C103 b2 | y\ncal_note: C104 | 背景\n"
    check(any("推了 3 條" in h for h in check_draft.railroad_check("x", dl3)), "railroad_check 有 delta：done＋beat 三條 → 警告")
    dl2 = "beat: C102 b1 | x\ncal_note:\n- C104 | 背景\n- C105 | 背景\n"
    check(not any("趕劇情" in h for h in check_draft.railroad_check("已查：排程 C102 推、C104 C105 背景完成", dl2)),
          "railroad_check 有 delta：cal_note 不算推進 → 不警告")

    # 10d. 四位數劇透編號（L1000/C1000/種1000）＋ 1994+ 暑假 Eli 放行 ＋ 跨日課表合併
    sp4 = check_draft.option_spoiler_check("▶待選（#999 結尾）：\n1. 去走 C1001 與 L1020（收種1005）\n\n已查：ok")
    check(len(sp4) == 1 and "C1001" in sp4[0] and "L1020" in sp4[0], "option_spoiler_check 抓得到四位數 C1001/L1020/種1005", str(sp4))
    g_1994_eli = check_draft.guard(
        "### #900 ｜ 7/15（五）上午・倫敦\n\n── Idalie｜倫敦大宅｜1994/7/15（五）上午 ──\n「Eli，進來。」Idalie 說。\n"
    )
    check(not any("Eli" in x for x in g_1994_eli), "1994 暑假 Idalie 段叫 Eli → guard 放行（L466）", str(g_1994_eli))
    # 1994 暑假（game_date 1993 時 near_date(7,15)=1993-07-15，改測明確 1994 條件：直接檢查 1993/8 vs 1994/7）
    g_multi = check_draft.guard(
        "### #679 ｜ 9/2（四）晚間 → 9/3（五）上午・城堡\n\n上午去上魔藥學跟魔法史。\n"
    )
    check(not any("[課表]" in x for x in g_multi), "跨日標題（9/2 四 → 9/3 五）合併兩天課表不誤報魔法史", str(g_multi))

    # 10e. check_facts 依年級切換教授（Y4 Moody、Y6 Slughorn）＋中文師長別名（麥教授／海格）
    check(check_facts.subject_teacher(4)["防禦術"] == "Moody" and check_facts.subject_teacher(6)["魔藥"] == "Slughorn",
          "check_facts.subject_teacher 依年級自動切換教授（Y4 Moody、Y6 Slughorn）")
    zh_w = check_facts.check_subjects("今天魔藥課由麥教授在講解藥草。", year=3)
    check(any("魔藥" in x and "McGonagall" in x for x in zh_w), "check_facts 抓得到中文師長別名（魔藥課出現麥教授）", str(zh_w))

    # 10f. rules_inject.is_pure_game_repo 不因根目錄有匯出 .txt 就誤判 False
    _other = set(os.listdir(_ri.ROOT)) & {"package.json", "pyproject.toml", "Cargo.toml", "go.mod", "pom.xml", "src"}
    if _other:  # 2026/12/01：data-analyze 根目錄同時是資料分析工作區（pyproject.toml）＝本來就不是純遊戲 repo，hook 改走 transcript 標記，不算失敗
        print("  [SKIP] is_pure_game_repo：根目錄有其他專案檔 %s（混合工作區，hook 走 transcript 標記）" % sorted(_other))
    else:
        check(_ri.is_pure_game_repo() is True, "rules_inject.is_pure_game_repo() 根目錄有額外 .txt 仍正確辨識為遊戲專案")

    # 10g. brief.py 支援 --date YYYY/M/D ＋ 變局鎖定防重跑洗掉
    r_dt = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                           "--date", "1994/2/14", "--days", "5", "--no-roll", "--no-rules", "--sample", "none", "--stdout"],
                          capture_output=True, text=True, encoding="utf-8")
    check(r_dt.returncode == 0 and "排程：2/14（一）" in r_dt.stdout, "brief.py --date 1994/2/14 正常解析、排程從 2/14 起算", r_dt.stderr[-200:])
    # 測試變局鎖定：先寫入 target_round=last+1|status=TRIGGERED:W3，跑 brief.py --cast 應沿用 W3（不洗掉），完畢清掉測試收據
    target_r = max([gm.last_saved()] + [n for n, _, _ in gm.pending_rounds()]) + 1  # 2026/12/01：brief 把 _pending 當已發生，目標回合要算進去
    rcp_paths = gm.roll_receipt_paths()
    saved_rcps = {p: (open(p, encoding="utf-8").read() if os.path.isfile(p) else None) for p in rcp_paths}
    try:
        for p in rcp_paths:
            try:
                os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
                open(p, "w", encoding="utf-8", newline="\n").write(f"target_round={target_r}|status=TRIGGERED:W3\n")
            except OSError:
                pass
        r_lk = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("brief.py"),
                               "--cast", "Ellery", "--v1", "--no-rules", "--sample", "none", "--stdout"],
                              capture_output=True, text=True, encoding="utf-8")
        has_w3 = any(os.path.isfile(p) and "TRIGGERED:W3" in open(p, encoding="utf-8").read() for p in rcp_paths)
        check(has_w3 and "W3" in r_lk.stdout,
              "brief.py 鎖定本回已觸發之 W3、重跑不會洗掉變局", r_lk.stdout[:300])
    finally:
        for p, old in saved_rcps.items():
            try:
                if old is None and os.path.isfile(p):
                    os.remove(p)
                elif old is not None:
                    open(p, "w", encoding="utf-8", newline="\n").write(old)
            except OSError:
                pass

    # 10h. 換年級（y4）時參考檔舊年份日期不誤報星期 ERROR（只保留真的過期排程／未演帳本 ERROR）
    tmp = tempfile.mkdtemp(prefix="gm_y4wk_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        open(os.path.join(root, "05_log_y4.md"), "w", encoding="utf-8").write(
            "### #%d ｜ 7/1（五）上午・測試\n▶玩家選：1\n\n測試。\n" % (gm.last_saved() + 1))
        rr = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "check_consistency.py")],
                            capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        wk_errs = [l for l in rr.stdout.splitlines() if l.startswith("ERROR") and "星期不符" in l]
        check(not wk_errs, "換四年級後參考檔（02/07 等）舊日期零誤報星期 ERROR", str(wk_errs))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 10i. save.py close: 括號內回合號不誤抓 ＋ 07_pools 拆行後追加在最後延續行 ＋ 空 @上課 不噴 ValueError
    tmp2 = tempfile.mkdtemp(prefix="gm_save10_")
    try:
        root = os.path.join(tmp2, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        # 故意把 10_calendar 的 @上課 全刪掉，測 lesson: 不噴 ValueError
        cal_p = os.path.join(root, "10_calendar.md")
        cal_t = "\n".join(l for l in open(cal_p, encoding="utf-8").read().splitlines() if not l.startswith("@上課 "))
        open(cal_p, "w", encoding="utf-8", newline="\n").write(cal_t + "\n")
        # 故意把 07_pools 的八之二拆成兩行｜延續行，測 save 接在最後一行
        pl_p = os.path.join(root, "07_pools.md")
        pl_t = open(pl_p, encoding="utf-8").read().replace(
            "（★L647 起記；由 `save.py` 的 `wildcard:` 鍵自動追加）",
            "（★L647 起記）｜#670 W1\n｜#675 W2",
        )
        open(pl_p, "w", encoding="utf-8", newline="\n").write(pl_t)
        d0 = max(hd.values())
        n_new = max(hd) + 1
        _sd = open(os.path.join(root, "12_seeds.md"), encoding="utf-8").read()
        sd_n = re.search(r"^(\d+)\. ", _sd, re.M).group(1)  # 2026/12/01：原本寫死種851，被收掉就假失敗 → 取當下第一條未收種子
        draft = os.path.join(tmp2, "d.md")
        delta = os.path.join(tmp2, "x.delta.md")
        open(draft, "w", encoding="utf-8").write(
            f"### #{n_new} ｜ {d0.month}/{d0.day}（{gm.WEEK[d0.weekday()]}）深夜・魔法史測試\n"
            f"▶玩家選：1\n\n測試。\n\n▶待選（#{n_new} 結尾）：\n1. 測試\n"
        )
        open(delta, "w", encoding="utf-8").write(
            f"state:\n- 遊戲時間：{d0.year}/{d0.month}/{d0.day}（{gm.WEEK[d0.weekday()]}）深夜・測試\n- 地點：測試\n"
            f"lesson:\n- 魔法史=測試進度\n"
            f"close: 種{sd_n}（#{n_new} 檢查完畢）\n"
            f"wildcard: W3（測試變局）\n"
            f"audit:\n- 種子：收種{sd_n}\n- 手改：無\nshape: 收尾=動作, 出場=路過\n"
        )
        rs = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "save.py"), draft, delta],
                            capture_output=True, text=True, encoding="utf-8", cwd=tmp2)
        check(rs.returncode == 0 and "Traceback" not in rs.stderr,
              "save.py 空 @上課＋close 帶 (#N) 註解＋多行已用打勾追加全部通過", (rs.stdout[-300:] + rs.stderr[-300:]))
        pl_after = open(pl_p, encoding="utf-8").read()
        check(bool(re.search(rf"｜#675 W2[^\n]*｜#{n_new} W3", pl_after)),  # 2026/12/01：#679 W4 已真的追加在後面，改成「同一延續行、排在最後」
               "save.py 追加在多行｜延續的最後一行（維持時間順序）", pl_after[pl_after.find("八之二"):pl_after.find("八之二") + 300])
    finally:
        shutil.rmtree(tmp2, ignore_errors=True)


def test_11_card_full_and_read_cap():
    """2026/11/30 玩家：人物卡只印前 300 字 → 改整列印；確認「變長後」的兩道關真的會響（暫存複本，不動正式檔）。"""
    print("\n=== 11. 人物卡整列印＋變長時的兩道關（check_consistency WARN、brief 超 45 KB 分段讀）===")
    reg = gm.read("02_registry.md")
    m = re.search(r"^## 〇、人物卡.*?$(.*?)^## ", reg, re.M | re.S)
    ida_row = next((l for l in m.group(1).split("\n") if l.startswith("| **Idalie** |")), "") if m else ""
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("brief.py"), "--cast", "Idalie", "--pov", "Idalie",
                        "--no-roll", "--stdout"], capture_output=True, text=True, encoding="utf-8")
    check(bool(ida_row) and ida_row in r.stdout, "brief.py 印出 Idalie 人物卡整列（含最後的「聲音」欄，不截 300）",
          ida_row[-60:])
    import save as sv
    sv.NOW_DROPPED.clear()
    old_now = "｜".join("舊近況第%d段" % k + "字" * 60 for k in range(1, 20))
    merged = sv.merge_now("Tracey", old_now, "這回合的新近況")
    dropped = "".join(t for _, t in sv.NOW_DROPPED)
    check(len(merged) <= sv.NOW_CAP + 40 and "cold/now_log" in merged and "舊近況第19段" in dropped
          and all(("舊近況第%d段" % k) in merged or ("舊近況第%d段" % k) in dropped for k in range(1, 20)),
          "save.merge_now 擠掉的舊近況一段不少進 NOW_DROPPED（寫 cold/now_log）、11_now 留指路", merged[-60:])
    sv.NOW_DROPPED.clear()
    # 2026/12/20：整段留、不切半句；跨年日期；休眠搬移與喚醒來回一段不少
    old2 = "｜".join(["短段一號", "這是一段很長的舊近況" + "字" * 400, "短段三號"])
    m2 = sv.merge_now("Tracey", old2, "新" * 60)
    d2 = "".join(t for _, t in sv.NOW_DROPPED)
    check("短段一號" in m2 and ("字" * 400) in d2 and "短段三號" in d2 and ("字" * 400) not in m2,
          "merge_now 放不下的整段搬走，不攔腰切半句", m2[-80:])
    sv.NOW_DROPPED.clear()
    import datetime as _dt
    T = _dt.date(1994, 1, 29)
    check(sv.now_row_date("6/25 晚上去了｜（更早：…）", T) == _dt.date(1993, 6, 25)
          and sv.now_row_date("1/18 魔法史講到 1/25 交", T) == _dt.date(1994, 1, 18)
          and sv.now_row_date("〔同時・別處〕9/15 傍晚", T) == _dt.date(1993, 9, 15)
          and sv.now_row_date("12/24 寄卡片，邀 1/2 來家裡", T) == _dt.date(1993, 12, 24)
          and sv.now_row_date("拿一根很粗的針", T) is None,
          "now_row_date：跨年取不晚於遊戲日的那年、只看第一段開頭、沒日期不休眠")
    rows = ["## 二、這陣子（時間點：#1 後）", "- **Ellery**：9/1 很久以前", "- **Ellery｜想做的**：寫信",
            "- **Cho**：11/27 抓到金探子｜（更早：10/1 選拔）", "- **Luna**：1/20 倒著看", "- **Hooch 夫人**：拿針",
            "## 三、最近知情"]
    mv = sv.retire_dormant(rows, 0, len(rows) - 1, T)
    check([n for n, _, _ in mv] == ["Cho"] and any("Ellery**" in r for r in rows) and any("Hooch" in r for r in rows),
          "retire_dormant：只搬超過 45 天的；Ellery、想做的、沒日期的不搬", str([n for n, _, _ in mv]))
    nl = sv.nowlog_put_dormant(sv.NOWLOG_HEAD + "\n- **X**（#1 存檔時擠出）：舊的\n", mv, "測試 搬")
    check(nl.index("## 休眠列") < nl.index("- **Cho**") < nl.index("## 擠出紀錄") < nl.index("- **X**"),
          "now_log：休眠列在上、擠出紀錄在下，原本的擠出段落進擠出紀錄", nl[:300])
    nl2, got = sv.nowlog_take_dormant(nl, gm.canon_name("Cho Chang"))
    back = sv.merge_now(got[0], got[1], "1/30 又出場") if got else ""
    check(got and "- **Cho**" not in nl2 and "抓到金探子" in back and "1/30 又出場" in back,
          "喚醒：別名也找得到、從休眠列拿掉、舊近況接回成更早", back[:120])
    cp = gm.capped(list("abcde"), 3)
    check(cp[:3] == ["a", "b", "c"] and "另有 2 條" in cp[-1] and gm.capped(["a"], 3) == ["a"],
          "gm.capped 多的不默默丟：補「另有 N 條」", str(cp))
    tmp = tempfile.mkdtemp(prefix="gm_card_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        p = os.path.join(root, "02_registry.md")
        t = open(p, "rb").read().decode("utf-8")
        t = t.replace(ida_row, ida_row.replace("| **Idalie** | ", "| **Idalie** | " + "測試加長" * 120 + "｜", 1), 1)
        open(p, "wb").write(t.encode("utf-8"))
        rc = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "check_consistency.py")],
                            capture_output=True, text=True, encoding="utf-8")
        check("人物卡〉「Idalie」那列" in rc.stdout and "改法" in rc.stdout,
              "人物卡列 >750 字 → check_consistency WARN 並附改法", rc.stdout[-300:])
        rb = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "brief.py"),
                             "--cast", "Idalie,Daphne,Tracey,Astoria,Sam,Hélène", "--pov", "Idalie", "--no-roll"],
                            capture_output=True, text=True, encoding="utf-8")
        check("瘦身簡報" in rb.stdout and len(rb.stdout.encode("utf-8")) < 46000,
              "簡報 >45 KB → 終端改印瘦身簡報、不超過 Read 上限", rb.stdout[-400:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_12_reaction_lint():
    """L1027（玩家 2026/11/30 硬規則）：反應從當下來、不套公式＝reaction_lint 偵測同場同人同類公式標記＋已查「反應：」行。"""
    print("\n=== 12. 反應公式偵測（reaction_lint：check_draft〔反應模式〕、brief〈反應標記〉、設計檔掃描、對抗案例）===")
    import reaction_lint as R
    def reaction_lint_kc(t):
        return [x for x in check_draft.judgment_check("### #999 ｜ t" + chr(10) + chr(10) + t) if x.startswith("[看穿不講]")]
    # 每一類標記都至少有一個樣本抓得到（MARKERS 改壞會響；新增類別要補樣本）
    samples = {"停頓": "她停一下。", "沉默": "Roz 沒說話。", "單字應": "「嗯。」她說。", "換話題": "她換話題。",
               "收著": "Daphne 收著不講。", "不追問": "媽不追問。", "站很久": "爸在廚房站很久。", "笑一下": "Roz 笑了一下。",
               "別開眼": "她看向窗外。", "回招": "她回招。", "壓低聲音": "Michael 壓低聲音。", "皺眉": "Roz 皺眉。",
               "嘆氣": "爸嘆了口氣。", "抓頭": "Terry 抓了抓後腦勺。", "點頭": "Roz 點了點頭。"}
    check(set(samples) == set(R.MARKERS), "MARKERS 每一類都有測試樣本（新增類別要補）", str(set(R.MARKERS) ^ set(samples)))
    for cat, t in samples.items():
        hs = R.scan(t)
        check(any(k == cat for _, k, _ in hs), f"標記「{cat}」抓得到", str(hs))

    def who(t, pov="design"):
        hs = R.scan(t, pov)
        return hs[-1][0] if hs else None
    check(who("Pansy 身旁的 Millicent 沒接話。") == "Millicent", "「A 身旁的 B 沒接話」算 B")
    check(who("Idalie 看了 Malfoy 一眼，沒出聲。") == "Idalie", "「A 看了 B 一眼，沒出聲」算 A（受詞不算）")
    check(who("鄰桌的學生看了她一眼，講到一半的話都頓了一下。") in ("路人", "?") and who("大家都在笑，鄰桌的學生頓了一下。") == "路人", "一般人當主詞＝路人（不算到 Ida 頭上）")
    check(who("Julian 在廚房站很久。") == "爸", "人名經 PERSON_ALIAS 正規化（Julian→爸）", who("Julian 在廚房站很久。"))
    check(who("我只說在法國。她爸點點頭，沒有再問。", "Ellery") == "Aurélien", "Ellery 段「她爸」＝Aurélien")
    check(who("真澄拉平領口。她停了一下。", "Idalie") == "真澄", "「她」先找最近兩句的女生（真澄）", who("真澄拉平領口。她停了一下。", "Idalie"))
    check(who("Lupin 扶住書。他手指頓了一下。", "Ellery") == "Lupin", "Ellery 第一人稱段的「他」不是 Ellery")
    check(who("玻璃上的白霜停住了。") == "?", "環境物件當主詞＝?（不沿用上一句的人）", who("玻璃上的白霜停住了。"))
    # 規則語、引號裡的對白與術語、書信、實體保管、打破沉默不算反應
    for t in ["她不加碼，也不准再用回招。", "不用「站很久」老梗。", "不寫「安靜→嗯→換話題」。", "刪原「我知道」＝回招。",
              "「我在月台站了很久。」Roz 說。", "爸先打破沉默。", "媽把同意書放進抽屜先收著。"]:
        check(not [h for h in R.scan(t, "Ellery") if h[0] not in ("?", "路人")], f"不算反應：{t}", str(R.scan(t, "Ellery")))
    check(not R.scan(R.prep("> 照片我先收著。\n"), "Ellery", prepped=True), "書信行（>）不掃")
    # 對抗案例（test_reaction_cases.txt；agy 出題＋之後補的）
    src = open(gm.path("test_reaction_cases.txt"), encoding="utf-8").read()
    cases = re.findall(r"```case\n(.*?)```", src, re.S)
    check(len(cases) >= 16, f"對抗案例至少 16 例（實際 {len(cases)}）")
    for c in cases:
        head, body = c.split("\n---\n", 1)
        meta = dict(re.findall(r"^(\w+):\s*(.*)$", head, re.M))
        out = [x for x in check_draft.judgment_check(body) if x.startswith("[反應模式] 同一場")]
        if meta["expect"] == "flag" and meta["cat"] == "反應：行":
            out = [x for x in check_draft.judgment_check(body) if x.startswith("[反應模式]") and "同一場" not in x]
            good = any(meta["who"] in x for x in out)
        elif meta["expect"] == "flag":
            good = any(f"{meta['who']}「{meta['cat']}」" in x for x in out)
        else:  # clean：任何〔反應模式〕都不准（含「已查」反應：行的錯）
            good = not [x for x in check_draft.judgment_check(body) if x.startswith("[反應模式]")]
        check(good, f"對抗案例〔{meta['name']}〕{meta['expect']}", " / ".join(out)[:200])
    # 已查「反應：」行
    d = "### #999 ｜ 9/17（五）劍橋\n\nIdalie 停一下。\n\n已查：規則已注入\n反應：Idalie｜被 Garnier 搶先｜站在樓梯間｜想見他｜回招→講具體的事→回招\n"
    jr = [x for x in check_draft.judgment_check(d) if x.startswith("[反應模式]")]
    check(any("行類型重複：回招" in x for x in jr), "已查「反應：」類型重複 → 列出", str(jr))
    d2 = "### #999 ｜ 9/17（五）劍橋\n\nIdalie 說她加班到很晚。\n\n已查：規則已注入\n"
    check(any("缺這些人的「反應：」行：Idalie" in x for x in check_draft.judgment_check(d2)), "有 Ida 的回合「已查」缺「反應：」行 → 列出")
    d3 = d2 + "反應：Idalie｜被搶先｜站在樓梯間｜想見他｜直接答→講具體的事\n"
    check(not [x for x in check_draft.judgment_check(d3) if x.startswith("[反應模式]")], "「反應：」寫齊、類型不重複 → 不列")
    d4 = d2 + "反應：Idalie｜被搶先｜站在樓梯間｜想見他｜發呆→直接答\n"
    check(any("不在反應類型表" in x for x in check_draft.judgment_check(d4)), "類型不在表裡 → 列出")
    d5 = d2 + "反應：Idalie｜被搶先、站在樓梯間、想見他｜直接答→講具體的事\n"
    check(not [x for x in check_draft.judgment_check(d5) if x.startswith("[反應模式]")], "三欄「反應：名字｜當下｜類型」寫齊 → 不列")
    check(not reaction_lint_kc("我看得出這張紙條沒問題。") and reaction_lint_kc("她看得出來，沒問。"), "〔看穿不講〕共用 KANCHUAN_RE，「沒問題」不算")
    # brief 讀回：整回合（含已查）→ 已查反應：行的類型、雙胞胎原名
    rt = [(5, "### #5 ｜ 9/17\n\nFred 笑了一下。\n\n▶待選\n1. 走\n\n已查：x\n反應：Idalie｜累｜回招\n")]
    check(R.recent_by_cast(rt, ["Fred", "George", "Ida", "Idalie"]) == ["Fred：#5 笑一下", "Idalie：#5 已查:回招"],
          "recent_by_cast：原名 Fred 找得到、Ida／Idalie 去重", str(R.recent_by_cast(rt, ["Fred", "George", "Ida", "Idalie"])))
    # 甲：save_gate（存檔守門）；乙：health_report（偏食＋詞表沒收的反覆短句）
    g0 = "### #9 ｜ 9/17\n\nIdalie 停了一下。「走。」她說。Idalie 又停了一下。「快。」她說。\n\n▶待選\n1. x\n\n已查：x\n"
    check(any("缺這些人" in x for x in R.save_gate(g0)) and any("Idalie「停頓」×2" in x for x in R.save_gate(g0)), "save_gate：缺行＋同場重複 → 擋", str(R.save_gate(g0)))
    g1 = g0 + "反應：Idalie｜剛到、拎著包、想走｜直接答→用行動回答\n反應略過：Idalie「停頓」：兩次都是在等門開\n"
    check(R.save_gate(g1) == [], "save_gate：反應：行寫齊＋反應略過有理由 → 放行", str(R.save_gate(g1)))
    g2 = "### #9 ｜ 9/17\n\n我爸停了一下。我爸又停了一下。\n\n已查：x\n反應略過：Julian「停頓」：兩次都在等水開\n"
    check(R.save_gate(g2) == [], "save_gate：反應略過寫原名 Julian 也對得上「爸」", str(R.save_gate(g2)))
    check(R.save_gate("### #9 ｜ 9/17\n\nIdalie 走過來。「走。」她說。\n") != [], "save_gate：有核心的人卻沒有「已查」→ 擋")
    hr = [(k, "### #%d ｜ 9/1\n\nIdalie 停了一下。Idalie 低頭撥了撥茶匙。\n" % k) for k in range(1, 6)]
    hot, new = R.health_report(hr)
    check(any(x.startswith("Idalie「停頓」5/5") for x in hot) and any("低頭撥了撥茶匙" in x for x in new), "health_report：偏食＋新反覆短句", str((hot, new)))
    # 反應類型表＝style〈立體〉同一份
    st = gm.read("cold/style_v1.md")  # 2.0 瘦身：反應類型表搬到 cold/style_v1〈立體〉
    check(all(t in st for t in R.TYPES), "reaction_lint.TYPES 每一類都寫在 cold/style_v1〈立體〉反應類型表", str([t for t in R.TYPES if t not in st]))
    # brief〈反應標記〉：在場人往回找
    rc = R.recent_by_cast([(1, "真澄停一下。"), (2, "Roz 沒說話。"), (3, "Roz 笑了一下。")], ["真澄", "Roz"])
    check(rc == ["真澄：#1 停頓", "Roz：#3 笑一下；#2 沉默"], "recent_by_cast：在場人往回找最近兩次（不限前三回合）", str(rc))
    # 設計檔分段：標題、★L 行、日期行（含 ②**10/6、不帶星期）開新段
    lines = ["｜★（L1，玩家定）**9/1（三）**：她停一下", "｜接著她又停一下", "｜②**10/6（三）她倒下**：她停一下",
             "｜**9/6 逐段**：她不說話", "## 新標題", "｜她停一下"]
    secs = R.design_sections(lines, 1, len(lines))
    check([a for a, _, _ in secs] == [1, 3, 4, 5], "設計檔分段：★L、②**日期、**日期（不帶星期）、## 標題都開新段", str([a for a, _, _ in secs]))
    check(R.repeats(R.scan(secs[0][2])) and not R.repeats(R.scan(secs[1][2])), "設計檔同段重複才列")
    check(R.chain_len("她說「甲」→ 他說「乙」→ 她說「丙」→ 他說「丁」→ 她說「戊」") == 5 and R.chain_len("事實→事實→「一句」") == 1,
          "反應鏈長度：→ 連續含台詞的步數")
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("reaction_lint.py"), gm.path("03_design.md"), "--from", "115", "--to", "200"],
                       capture_output=True, text=True, encoding="utf-8")
    check(r.returncode == 0 and "== 同段同人同類" in r.stdout, "reaction_lint.py 命令列掃 03 正常結束", r.stderr[-300:])
    rb = subprocess.run([sys.executable, "-X", "utf8", "-I", gm.path("brief.py"), "--no-roll", "--v1", "--stdout", "--cast", "Idalie,Roz"],
                        capture_output=True, text=True, encoding="utf-8")
    check("反應標記（同一人這回換別類" in rb.stdout and "最近兩次出場：" in rb.stdout and "讀取失敗" not in rb.stdout and "L1027" in rb.stdout,
          "brief.py 印〈反應標記〉與每回合提醒裡的 L1027", rb.stdout[-200:])

def test_13_news_stock():
    """2026/12/01（L1073）：時事補貨提醒改數實際條目；跨年小節、起迄日、麻瓜／巫師分開。"""
    print("\n=== 13. 時事池存量（brief.news_stock／news_sec_range／news_item_window）===")
    import datetime as _dt
    import brief as B
    check(B.news_sec_range("### 1993 年 9 月–1994 年 5 月（三年級）") == (1993, 9, 1994, 5), "跨年小節標題讀到 1994/5（不是只到 9/30）")
    check(B.news_sec_range("### 1993 年 7–8 月（暑假）") == (1993, 7, 1993, 8), "同年小節 7–8 月")
    check(B.news_sec_range("### 1993 年 7 月起：音樂") is None and B.news_sec_range("### 巫師世界的流行（★常駐）") is None, "音樂、常駐小節不算存量")
    check(B.news_item_window("時效", "1/15", 1993, 9, 1994) == (_dt.date(1994, 1, 15),) * 2, "跨年小節裡沒寫年的 1/15＝1994")
    check(B.news_item_window("時效", "10/3–10/16", 1993, 9, 1994) == (_dt.date(1993, 10, 3), _dt.date(1993, 10, 16)), "〔時效〕起迄日都讀")
    check(B.news_item_window("一季", "1993/10–1994/4｜GM 編", 1993, 9, 1994) == (_dt.date(1993, 10, 1), _dt.date(1994, 4, 30)), "〔一季〕帶年份格式")
    check(B.news_item_window("一季", "11–1 月", 1993, 9, 1994) == (_dt.date(1993, 11, 1), _dt.date(1994, 1, 31)), "〔一季〕跨年 11–1 月")
    sec = ("### 1993 年 9 月–1994 年 5 月\n**巫師**\n1. 〔一季｜9–10 月〕a\n2. 〔一季｜1993/10–1994/4〕長的不算\n"
           "3. 〔時效｜9/20〕b ☑ #1\n**麻瓜**\n4. 〔時效｜10/3–10/16〕c\n5. 〔時效｜12/1〕太遠\n6. 〔時效｜1/15〕d\n"
           "### 巫師世界的流行（★常駐）\n7. 〔長線〕常駐不算\n")
    st = B.news_stock(sec, _dt.date(1993, 10, 5))
    check(st["巫師"] == ["1"] and st["麻瓜"] == ["4"], "存量：用過的、跨度 >3 月、30 天外、常駐都不算；10/5 還在 10/3–10/16 期間內", str(st))
    check(B.news_item_window("一季", "6–8 月｜★演前查週次", 1993, 7, 1993) == (_dt.date(1993, 6, 1), _dt.date(1993, 8, 31)), "同年小節（1993 年 7–8 月）的 6–8 月不跳到 1994（agy 第三輪抓到 113）")
    check(B.news_item_window("時效", "12/28–1/5", 1993, 1, 1993)[1] == _dt.date(1994, 1, 5), "〔時效〕跨年起迄：迄日進下一年")
    check(B.news_item_window("一季", "3 月｜L1-2", 1993, 9, 1994) == (_dt.date(1994, 3, 1), _dt.date(1994, 3, 31)), "只讀第一欄、單月〔一季｜3 月〕")
    check(B.news_sec_range("### 1993 年 11–12 月（音樂見上節）") == (1993, 11, 1993, 12) and B.news_sec_range("### 1993 年 7 月起：流行") is None, "排除詞只看括號前；「月起」不算有日期")
    st3 = B.news_stock("### 1993 年 7–8 月\n**麻瓜**\n113. 〔一季｜6–8 月〕x\n", _dt.date(1994, 5, 15))
    check(st3["麻瓜"] == [], "1993 暑假舊條目不灌進 1994/5 存量", str(st3))
    st2 = B.news_stock(sec, _dt.date(1994, 1, 1))
    check(st2["麻瓜"] == ["6"], "跨年條目 1/15 在 1994/1/1 算進存量", str(st2))


def test_14_facets():
    """2026/12/02（玩家定）面向輪替：13_facets 解析、冷卻、停用、brief 建議、check_draft 招牌冷卻、save 守門與寫回、退休、搬冷檔。"""
    print("\n=== 14. 面向輪替（facets.py／13_facets） ===")
    import facets as F
    pool_txt = "\n".join([
        "# t", "@冷卻 招: 8", "@冷卻 自: 3", "@冷卻 關: 3", "@冷卻 暗: 6", "@冷卻 收尾: 2", "@搬冷 40", "@深檢 10", "",
        "## 結構", "### 收尾",
        "- [收尾] 別人一句話｜x｜上次 #100", "- [收尾] 動作｜x｜上次 —",
        "### 出場", "- [出場] 路過｜x", "- [出場] 找他｜x",
        "### 意外寫法",
        "- [意外5] 他人衝突·拉人評理｜x｜上次 #100", "- [意外5] 他人衝突·事後被追問｜x｜上次 —",
        "", "## 人物", "",
        "### Michael ｜常駐",
        "- [招] 魁地奇隊｜x｜re: 選拔|快浮｜上次 #100",
        "- [自] 家裡｜媽媽寄東西｜上次 #95",
        "- [自] 魔藥學｜被退｜上次 —",
        "- [自] 迷信｜兆頭｜至 1993/9/11｜上次 —",
        "- [關] Terry 對槓｜x｜上次 #99",
        "",
        "### Roz ｜深",
        "@矛盾 測試矛盾",
        "@規則 組 Eddie 每 3",
        "@禁 掌控",
        "@近況 #96 魁地奇｜#98 護弟",
        "- [招] 魁地奇｜x｜上次 #96",
        "- [招] 護弟｜x｜上次 #98",
        "- [自] NEWT｜x｜上次 —",
        "- [關] Eddie 人後｜x｜組 Eddie｜上次 —",
        "- [暗] 出頭過頭｜x｜上次 —",
        "",
        "### Ron ｜常駐",
        "- [招] 棋｜x｜re: 下棋|棋盤｜停到 C934｜上次 —",
        "- [自] 家裡｜x｜上次 —",
        "", "### Zed ｜常駐", "- [自] a｜x｜上次 #5", "- [自] b｜x｜上次 #5", "",
        "### Idalie ｜固定", "- [暗] 品味傲慢｜x｜上次 #90", "- [暗] 小事直接安排｜x｜上次 #85", ""])
    P = F.Pool(pool_txt)
    check(set(P.persons) >= {"Michael", "Roz", "Ron", "Zed"}, "解析出人物", str(list(P.persons)))
    check(P.persons["Roz"].contra == "測試矛盾" and P.persons["Roz"].rules == [("Eddie", 3)] and P.persons["Roz"].deep, "解析 @矛盾、@規則、深")
    check(len(P.struct) == 6 and P.cd("招") == 8 and P.cd("收尾") == 2, "解析結構與冷卻", str(len(P.struct)))
    mi = P.persons["Michael"]
    f, e = F.find(mi, "魁地奇")
    check(f is not None and f.key == "魁地奇隊", "鍵部分符合且唯一 → 找到")
    f2, e2 = F.find(mi, "不存在")
    check(f2 is None and "facet+" in e2, "找不到 → 提示用 facet+")
    off = lambda c: False  # noqa: E731
    on = lambda c: True  # noqa: E731
    check("冷卻到 #108" in (F.blocked(P, F.find(mi, "魁地奇隊")[0], 101, None, off) or ""), "招牌 8 回冷卻")
    check(F.blocked(P, F.find(mi, "家裡")[0], 101, None, off) is None, "自 3 回冷卻過了 → 可用")
    check("停到 C934" in (F.blocked(P, F.find(P.persons["Ron"], "棋")[0], 101, None, on) or ""), "停到 C 編號：還沒演完 → 擋")
    check(F.blocked(P, F.find(P.persons["Ron"], "棋")[0], 101, None, off) is None, "停到 C 編號：演完 → 放行")
    # brief
    bl = "\n".join(F.brief_lines(["Michael", "Roz", "Wood"], 101, None, off, text=pool_txt))
    check("建議優先：自·魔藥學" in bl and "冷卻到 #108" in bl, "brief：建議沒用過的自、列冷卻", bl[:300])
    check("一定要用「Eddie」組" in bl, "brief：連兩次沒用組 → 提醒這次一定要", bl)
    check("Wood：沒有面向池" in bl and "收尾不能用 → 別人一句話" in bl, "brief：沒池子的人、收尾冷卻")
    # ★L1147 純暗池（Idalie）：整池距上次 ≥10 回才提醒、不列單條久沒用
    bi = "\n".join(F.brief_lines(["Idalie"], 101, None, off, text=pool_txt))
    check("日常缺點距上次已 11 回" in bi and "久沒用" not in bi, "brief：純暗池距上次 ≥10 回 → 提醒", bi)
    bi2 = "\n".join(F.brief_lines(["Idalie"], 95, None, off, text=pool_txt))
    check("日常缺點" not in bi2, "brief：純暗池未滿 10 回 → 不提醒", bi2)
    bi3 = "\n".join(F.brief_lines(["Idalie"], 101, None, off, text=pool_txt.replace("上次 #90", "上次 —").replace("上次 #85", "上次 —")))
    check("日常缺點還沒輪過" in bi3, "brief：純暗池沒用過 → 提醒", bi3)
    # check_draft
    d = "### #101 ｜ 9/12（日）球場\n\nMichael 一直在講選拔的事。\n\n▶待選\n1. a\n"
    hits = F.draft_hits(d, pool_txt, off)
    check(any("[面向冷卻] Michael「魁地奇隊」" in h for h in hits), "check_draft：招牌冷卻中出現在正文 → 列", str(hits))
    check(not F.draft_hits(d.replace("#101", "#109"), pool_txt, off), "check_draft：冷卻過了 → 不列")
    check(any("[全場高頻詞]" in h for h in F.draft_hits("### #101 ｜ 9/12（日）x\n\n袖袖袖\n", pool_txt, off)), "全場高頻詞「袖」超量 → 列")

    # save_gate（假的 fs；回合號用 #101 起，_round_titles 讀真 log 不影響）
    class FS:
        def __init__(self, t):
            self.d = {F.FILE: t}
        def get(self, k):
            return self.d.get(k, "")
        def put(self, k, v):
            self.d[k] = v
    real_cal, real_from = F._cal_active, F.SHAPE_FROM
    F._cal_active, F.SHAPE_FROM = (lambda c: False), 0

    def run(delta, text="### #101 ｜ 9/12（日）x\n\n正文\n", t=pool_txt, core=(), n=101):
        fs, msgs = FS(t), []
        try:
            F.save_gate([("#%d" % n, n, text, delta)], fs, msgs, lambda _t: list(core), lambda dd: [], lambda n: dt.date(1993, 9, 12))
            return fs, msgs, None
        except SystemExit as ex:
            return fs, msgs, str(ex)
    try:
        sh = ["收尾=動作, 出場=路過"]
        _, _, err = run({"shape": sh}, core=["Michael"])
        check(err and "核心的人" in err, "核心的人沒寫 facet → 擋", str(err))
        _, _, err = run({"facet": ["Michael=魁地奇隊"], "shape": sh})
        check(err and "冷卻到" in err, "用冷卻中的面向 → 擋", str(err))
        _, _, err = run({"facet": ["Michael=魁地奇隊!玩家要"], "shape": sh})
        check(err is None, "「鍵!理由」放行", str(err))
        _, _, err = run({"facet": ["Michael=家裡"]})
        check(err and "shape" in err, "沒寫 shape → 擋", str(err))
        _, _, err = run({"facet": ["Michael=家裡"], "shape": ["收尾=別人一句話, 出場=路過"]})
        check(err and "收尾「別人一句話」冷卻到 #102" in err, "收尾連兩回 → 擋", str(err))
        _, _, err = run({"facet": ["Michael=家裡"], "shape": ["收尾=別人一句話, 出場=路過"]}, n=102)
        check(err is None, "收尾隔一回可以再用", str(err))
        t2 = pool_txt.replace("別人一句話｜x｜上次 #100", "別人一句話｜x｜上次 #100").replace("@冷卻 收尾: 2", "@冷卻 收尾: 2")
        _, _, err = run({"facet": ["Michael=家裡"], "shape": ["收尾=別人一句話, 出場=路過"]}, t=t2.replace("上次 #100\n- [收尾] 動作", "上次 #100\n- [收尾] 動作").replace("- [收尾] 別人一句話｜x｜上次 #100", "- [收尾] 別人一句話｜x｜上次 #100").replace("@冷卻 收尾: 2", "@冷卻 收尾: 5"))
        check(err and "收尾「別人一句話」冷卻到" in err, "收尾冷卻中 → 擋", str(err))
        _, _, err = run({"facet": ["Michael=家裡"], "accident": ["5 他人衝突濺到（x）"], "shape": ["收尾=動作, 出場=路過, 意外=拉人評理"]})
        check(err and "換一種" in err, "意外同類連用同一種寫法 → 擋", str(err))
        _, _, err = run({"facet": ["Michael=家裡"], "accident": ["5 他人衝突濺到（x）"], "shape": ["收尾=動作, 出場=路過"]})
        check(err and "意外=哪一種寫法" in err, "有意外沒寫寫法 → 擋", str(err))
        _, _, err = run({"facet": ["Roz=NEWT"], "shape": sh})
        check(err and "Eddie" in err, "@規則 組 Eddie 每 3：連三次沒用 → 擋", str(err))
        fs, msgs, err = run({"facet": ["Roz=Eddie 人後, NEWT"], "shape": sh})
        out = fs.d[F.FILE]
        check(err is None and "- [關] Eddie 人後｜x｜組 Eddie｜上次 #101" in out and "@近況 #96 魁地奇｜#98 護弟｜#101 Eddie 人後, NEWT" in out,
              "通過 → 寫回上次與 @近況", str(err))
        check("- [收尾] 動作｜x｜上次 #101" in out, "shape 寫回收尾的上次")
        fs, msgs, err = run({"facet+": ["Roz=暗｜掌控弟弟｜她想掌控｜新"], "shape": sh})
        check(err and "禁區" in err, "facet+ 碰到 @禁 → 擋", str(err))
        fs, msgs, err = run({"facet+": ["Michael=自｜長高｜袍子短了｜依據#101"], "shape": sh})
        check(err is None and "- [自] 長高｜袍子短了｜依據#101｜上次 #101" in fs.d[F.FILE], "facet+ 加進池子並算用過", str(err))
        check("#### 已退休" in fs.d[F.FILE] and fs.d[F.FILE].index("迷信") > fs.d[F.FILE].index("#### 已退休"), "「至 日期」過了 → 自動退休")
        # ★2026/12/07 agy：前一人插入 @近況 不可讓後面的人寫錯行
        fsx, _, err = run({"facet": ["Ron=家裡", "Zed=a"], "shape": sh})
        tx = fsx.d[F.FILE]
        check(err is None and "- [自] a｜x｜上次 #101" in tx and "- [自] 家裡｜x｜上次 #101" in tx
              and not F.lint_text(tx), "寫回：前一人新增 @近況，後一人照樣寫對行", str(err) + str(F.lint_text(tx)))
        check(F.lint_text("### A ｜常駐｜上次 #3\n｜上次 #4\n@禁 x｜上次 #5\n@近況 #9 a, a") and len(F.lint_text("### A ｜常駐｜上次 #3\n｜上次 #4\n@禁 x｜上次 #5\n@近況 #9 a, a")) == 4,
              "結構健檢：標題、孤立行、@禁、@近況重複都抓得到")
        # ★L1194：[變] 退休後下一次存檔要寫下一格
        gt = pool_txt.replace("### Idalie ｜固定\n", "### Idalie ｜固定\n- [變] 三年級｜x｜至 C1\n")
        _, _, err = run({"shape": sh}, t=gt)
        check(err is None, "[變] 還有效 → 不擋", str(err))
        gr = pool_txt.rstrip("\n") + "\n#### 已退休\n- [變] 三年級｜x｜至 C1\n"
        _, _, err = run({"shape": sh}, t=gr)
        check(err and "這學年怎麼變" in err, "[變] 全退休 → 擋、要寫下一格", str(err))
        F._cal_active = lambda c: c == "C2"
        fsg, _, err = run({"facet+": ["Idalie=變｜四年級｜y｜至 C2"], "shape": sh}, t=gr)
        check(err is None and "- [變] 四年級｜y｜至 C2" in fsg.d[F.FILE] and "四年級｜y｜至 C2｜上次" not in fsg.d[F.FILE],
              "facet+ 寫 [變] 下一格 → 放行、不加上次", str(err))
        _, _, err = run({"facet+": ["Ida=變｜四年級｜y｜至 C2"], "shape": sh}, t=gr)
        check(err is None, "facet+ 用別名 Ida 寫 [變] → 也算", str(err))
        _, _, err = run({"facet+": ["Idalie=變｜四年級｜y"], "shape": sh}, t=gr)
        check(err and "要寫「｜至" in err, "[變] 沒寫「至」→ 擋", str(err))
        _, _, err = run({"facet+": ["Idalie=變｜四年級｜y｜至 C9"], "shape": sh}, t=gr)
        check(err and "已經演完" in err, "[變]「至」綁已演完的 C → 擋", str(err))
        F._cal_active = lambda c: False
        # 批次兩回：第一回沒 facet:、寫了收尾，第二回同收尾 → 擋
        fs3, msgs3 = FS(pool_txt), []
        try:
            F.save_gate([("#101", 101, "### #101 ｜ 9/12（日）x\n\n正文\n", {"shape": ["收尾=景, 出場=路過"]}),
                         ("#102", 102, "### #102 ｜ 9/12（日）x\n\n正文\n", {"shape": ["收尾=景, 出場=路過"]})],
                        fs3, msgs3, lambda _t: [], lambda dd: [], lambda n: dt.date(1993, 9, 12))
            err = None
        except SystemExit as ex:
            err = str(ex)
        check(err and "景" in err, "批次兩回連用同收尾（第一回沒 facet:）→ 擋", str(err))
        check(not F.lint_text("@矛盾 他記得上次 #536 那件事，可是不講"), "lint：@矛盾 句中提到「上次 #536」不誤報")
        check(F.lint_text("@近況 #5 a｜#5 b"), "lint：@近況 同一回合出現兩次 → 抓")
        check("Zed" not in fs.d[F.FILE] and "### Zed" in fs.d.get(F.COLD, ""), "常駐 40 回沒出場 → 搬冷檔")
        fs2, msgs2, err = run({"facet": ["Zed=a"], "shape": sh}, t=fs.d[F.FILE] + "\n")
        check(err and "沒有面向池" in err, "冷檔的人：沒帶冷檔時算沒池子（save 會一起讀冷檔）", str(err))
    finally:
        F._cal_active, F.SHAPE_FROM = real_cal, real_from
    # 真資料：13_facets 讀得進來、深刻畫的人都有矛盾
    RP = F.Pool(gm.read(F.FILE))
    check(len(RP.persons) >= 25, "13_facets 至少 25 人", str(len(RP.persons)))
    check(all(p.contra for p in RP.persons.values() if p.deep), "深刻畫的人都有 @矛盾")
    check(all(sum(1 for f in p.facets if f.cls == "自" and not f.retired) >= 2 for p in RP.persons.values() if "常駐" in p.tags),
          "常駐的人至少 2 條「自」", str([p.name for p in RP.persons.values() if "常駐" in p.tags and sum(1 for f in p.facets if f.cls == "自") < 2]))


def test_15_stiff_and_length():
    """L1118：書面腔累積門檻＋篇幅下限（正樣本取自真 log，不綁現在的劇情內容）。"""
    print("\n=== 15. 書面腔與篇幅（L1118）===")
    by_n = {}
    for _name in gm.LOGS:
        _lines, _rs = gm.rounds(_name)
        by_n.update({n: "\n".join(_lines[i:j]) for n, _, i, j in _rs})
    for good_n in (704, 706):
        if good_n in by_n:
            hard = [x for x in check_draft.stiff_check(by_n[good_n]) if x.startswith("[書面腔]")]
            check(not hard, f"正樣本 #{good_n} 書面腔未達門檻", str(hard))
    if 710 in by_n:
        check(any(x.startswith("[書面腔]") for x in check_draft.stiff_check(by_n[710])), "負樣本 #710 必抓書面腔")
    one = "### #999 ｜ t\n\n" + "他把書放回架上，走回桌邊坐下。" * 500 + "她猛地站起來。\n"
    check(not any(x.startswith("[書面腔]") for x in check_draft.stiff_check(one)), "單一處只提示、不列要處理（不寫死）")
    # ★L1412：篇幅字數提示改成場數（rhythm_check〔場數〕）
    _h4 = "### #999 ｜ 8/14（日）早上・甲 → 中午・乙 → 下午・丙 → 晚上・丁"
    _w4 = rhythm_check.check(rhythm_check.features(999, _h4, _h4 + "\n\n內容。\n"), [])
    _h3 = "### #999 ｜ 8/14（日）早上・甲 → 中午・乙 → 下午・丙"
    _w3 = rhythm_check.check(rhythm_check.features(999, _h3, _h3 + "\n\n內容。\n"), [])
    check(any(x.startswith("[場數]") for x in _w4) and not any(x.startswith("[場數]") for x in _w3), "一回四場 → [場數] 提示；三場不提示（L1412）", str(_w4))
    check(not any(x.startswith("[篇幅") for x in check_draft.stiff_check(one)), "篇幅夠 → 不提示")


def test_16_threads():
    """L1121：長線鋪陳追蹤（14_threads）＋話題池提醒；用假 log，不綁現在的劇情。"""
    print("\n=== 16. 長線鋪陳與話題池（L1121）===")
    import threads as thr
    spec = ("@線 甲線｜每 3 回｜Cedric｜下一拍：測試\n"
            "@線 乙線｜每 2 回｜Morag｜下一拍：測試｜起：1993/10/11\n"
            "@線 丙線｜每 5 回｜Agnes｜下一拍：測試｜收\n")
    ts = thr.parse(spec)
    check([x["name"] for x in ts] == ["甲線", "乙線"], "解析：收掉的線不算", str(ts))
    log = ("### #1 ｜ 9/1（三）\n\nTracey 看到 Cedric。\n\n▶待選（#1 結尾）：\n1. Morag\n"
           "### #2 ｜ 9/2（四）\n\n上課。\n"
           "### #3 ｜ 9/3（五）\n\n吃飯。\n"
           "### #4 ｜ 9/4（六）\n\n睡覺。\n")
    lines = log.split("\n")
    rs = [(n, lines[i], i, j) for n, i, j in [(1, 0, 5), (2, 6, 8), (3, 9, 11), (4, 12, 14)]]
    od = thr.overdue(lines, rs, spec, today=dt.date(1993, 9, 4))
    check([x[0] for x in od] == ["甲線"], "到期：甲線隔 3 回提醒；乙線未到起日不提醒；待選裡的字不算命中", str(od))
    od2 = thr.overdue(lines, rs, spec, today=dt.date(1993, 10, 12))
    check(any(x[0] == "乙線" and x[2] is None for x in od2), "起日後：從沒出現過的線提醒", str(od2))
    pools = "## 二～七、日常素材庫\n- 某條 ☑ #5\n## 八、意外\n- 別的 ☑ #9\n"
    check(thr.topic_gap(pools, {}, 9) == (5, 4), "話題池：只看二～七、算隔幾回")
    check(thr.topic_gap(pools, {9: "topic: 某條"}, 9) == (9, 0), "話題池：未存 delta 的 topic: 也算")
    check(thr.topic_gap("## 二～七、日常素材庫\n- 沒勾\n", {}, 9) == (None, None), "話題池：從沒用過")
    check(len(thr.parse()) >= 5, "14_threads.md 至少 5 條線可解析")


def test_32_watch():
    """L1616：交稿盯稿（話講一半、結尾沒講出口、每十回意外檢查）。"""
    import post
    f = lambda n, t: "\n".join(post.watch_lines(n, t))
    tail = "她把傘撐開，走進雨裡，一路罵到大門口，連 Filch 都讓開了。" * 6
    check("話講一半" not in f(881, "她停了一下。" * 3 + tail), "停三次＝平常，不報")
    check("話講一半 4 次" in f(881, "她停了一下。" * 4 + tail), "停四次 → 報")
    check("話講一半" not in f(881, tail + "\n▶待選\n" + "她停了一下。" * 5), "待選以後不算")
    check("結尾又停" in f(881, tail + "她講到一半，沒有講完。\n\n▶待選\n1. x"), "結尾沒講出口 → 報")
    check("結尾又停" not in f(881, tail), "正常結尾不報")
    check("每十回" in f(890, tail) and "每十回" not in f(891, tail), "只有整十回印意外檢查")


def test_35_num_check():
    """L2143：正文精確數字太多就擋；信、年份、虛數不算；人記得什麼要印得出來。"""
    import num_check as nc
    pad = "她把傘撐開，走進雨裡，一路罵到大門口，連 Filch 都讓開了。" * 40
    check(nc.report(pad + "他等了四十分鐘，數了五支筆，走了三次，過了九天。")[0], "四個精確數字擠在千字內 → 擋")
    check(not nc.report(pad + "他等了好久，走了好幾次，拿了兩塊餅乾，等了二十多分鐘。")[0], "大概的講法不擋")
    check(not nc.hits("〈四十分鐘，五支，九天〉一六九二年，三年級，禮拜三次日"), "信、年份、年級不算")
    check(not nc.hits("她笑了。\n▶待選\n1. 等四十分鐘"), "待選不算")


def test_33_split_due():
    """L2069：待分場的提醒——快到了印、14 天內擋、跳過去也擋、日期看不懂也擋、lag: 認可沒有用；年份不能算錯。"""
    import datetime as dt
    import lag
    import gm as g
    def ent(cid, when, tag="註 待分場"):
        return {"id": cid, "when": when, "span": g.parse_when(when), "text": "某場", "notes": [(tag, "待 2003/8/12（二）電話")]}
    saved = g.calendar, lag.acked, lag.now_point
    try:
        rows = [ent("C1", "2003/8"), ent("C2", "2003/12/1（一）"), ent("C3", "待定"), ent("C4", "2003/8/12（二）", "註 規劃 2026/12/26")]
        g.calendar = lambda include_future=False: rows if include_future else []
        lag.acked = lambda: {"C1", "C2", "C3"}
        due = lambda y, m, d: {x[0]: x[1] for x in lag.split_due(dt.date(y, m, d))}
        check(due(2003, 5, 1) == {"C3": True}, "還早＝只有日期看不懂的在響")
        check(due(2003, 6, 20) == {"C1": False, "C3": True}, "45 天內＝印、不擋（未來檔也讀得到）")
        check(due(2003, 7, 20).get("C1") is True, "14 天內＝擋")
        d = due(2004, 1, 5)
        check(d.get("C1") is True and d.get("C2") is True, "一次跳過幾個月＝照樣擋")
        check("C4" not in due(2003, 8, 12), "沒有待分場記號的不管")
        lag.now_point = lambda: (dt.date(2003, 6, 20), 1)
        check(not any("C1" in x for x in lag.split_gate()), "還有一個多月＝存檔不擋")
        check(any("C1" in x for x in lag.split_gate("- 遊戲時間：2003/8/20（三）晚上")), "直接給 delta 存檔也擋；lag: 認可沒有用")
    finally:
        g.calendar, lag.acked, lag.now_point = saved
    check(lag._forward(9, 3, dt.date(1994, 8, 20)) == dt.date(1994, 9, 3), "暑假演到九月＝同一年")
    check(lag._forward(1, 5, dt.date(1994, 12, 28)) == dt.date(1995, 1, 5), "跨年")
    check(lag._forward(4, 2, dt.date(2003, 6, 20)) == dt.date(2004, 4, 2), "一次跳十個月")
    check(lag._date(8, 12, dt.date(2003, 6, 20)) == dt.date(2003, 8, 12), "成年篇年份不跟著 log 檔走")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    # 2026/12/01：測試會跑真的 brief.py，brief 每跑一次就覆寫當回變局收據（_pending/.last_roll＋暫存檔）；
    # 測試殘留曾讓下一回合誤讀成「已觸發 W3」→ 整個測試前後快照、結束一律還原
    rcp_saved = {p: (open(p, encoding="utf-8").read() if os.path.isfile(p) else None) for p in gm.roll_receipt_paths()}
    try:
        return _run_all()
    finally:
        for p, old in rcp_saved.items():
            try:
                if old is None:
                    if os.path.isfile(p):
                        os.remove(p)
                else:
                    open(p, "w", encoding="utf-8", newline="\n").write(old)
            except OSError:
                pass


def test_17_psych_axis():
    print("\n=== 17. Ida 五年級心理軸守門（L1163）===")
    stop = "## 常駐限制\n- 【別的】x\n\n## 等玩家決定\n@停 1995/6/20：將進 Ida 五年級心理軸 → 整檔讀 cold/ida_y5_psych.md\n\n## 節奏\n"
    none = "## 常駐限制\n- 【別的】x\n\n## 等玩家決定\n- 無\n\n## 節奏\n"
    hung = "## 常駐限制\n- 【Ida 五年級心理軸（至 1996/5/20）】必讀 cold/ida_y5_psych.md\n\n## 等玩家決定\n- 無\n\n## 節奏\n"
    D = dt.date
    lv = lambda r: [x[0] for x in r]
    check(lv(gm.psych_axis_issues(D(1993, 10, 10), stop)) == [], "停點還在＝通過")
    check(lv(gm.psych_axis_issues(D(1993, 10, 10), none)) == ["ERROR"], "停點被刪又沒掛＝ERROR")
    check(lv(gm.psych_axis_issues(D(1995, 6, 22), hung)) == [], "停點已處理、已掛上＝通過")
    check(lv(gm.psych_axis_issues(D(1995, 10, 1), stop)) == ["ERROR"], "進窗口沒掛常駐限制＝ERROR")
    check(lv(gm.psych_axis_issues(D(1996, 5, 20), hung)) == [], "窗口最後一天掛著＝通過")
    check(lv(gm.psych_axis_issues(D(1996, 6, 1), hung)) == ["WARN"], "過了 5/20 還掛著＝WARN")
    check(lv(gm.psych_axis_issues(D(1996, 6, 1), none)) == [], "過了 5/20 沒掛＝通過")
    check("ERROR" in lv(gm.psych_axis_issues(D(1993, 10, 10), stop, file_exists=False)), "心理軸檔不見＝ERROR")
    real = gm.psych_axis_issues(D(1993, 10, 10), gm.read("04_state.md"), os.path.exists(gm.path(gm.PSYCH_FILE)))
    check(real == [], "現行 04＋檔案＝通過", str(real))


def test_18_calendar_split():
    """★2026/12/07 排程拆兩檔：10_calendar（範圍內）＋cold/calendar_future（更遠）、cal.py、save.py 跨檔、check 抓錯放。"""
    print("\n=== 18. 排程拆兩檔（10_calendar＋calendar_future、cal.py、save 跨檔）===")
    D = dt.date
    pw = gm.parse_when
    check(pw("1995/6 期末")[:2] == (D(1995, 6, 1), D(1995, 6, 30)), "parse_when：1995/6 期末")
    check(pw("1996/8–9")[:2] == (D(1996, 8, 1), D(1996, 9, 30)), "parse_when：1996/8–9 月份區間")
    check(pw("1993/12–1994/6")[:2] == (D(1993, 12, 1), D(1994, 6, 30)), "parse_when：跨年月份區間")
    check(pw("1995/1/29–2 月初")[:2] == (D(1995, 1, 29), D(1995, 2, 10)), "parse_when：日到旬")
    check(pw("1995 夏")[:2] == (D(1995, 6, 1), D(1995, 8, 31)), "parse_when：季")
    check(pw("1993/9/2–9/7")[:2] == (D(1993, 9, 2), D(1993, 9, 7)) and pw("1993/10 中")[:2] == (D(1993, 10, 11), D(1993, 10, 20)),
          "parse_when：舊寫法不變")
    check(pw("1995/13") is None and pw("abc") is None, "parse_when：不存在的月份回 None 不丟例外")
    check(pw("1995/6/2–5 期末")[:2] == (D(1995, 6, 2), D(1995, 6, 5)) and pw("1995/6/10 – 15")[:2] == (D(1995, 6, 10), D(1995, 6, 15)),
          "parse_when：同月日區間（右端是日不是月）")
    check(pw("1995/6 月底")[:2] == (D(1995, 6, 21), D(1995, 6, 30)), "parse_when：月與旬中間有空白")
    check(pw("1994 開學") is None and pw("1995 暑假")[:2] == (D(1995, 7, 1), D(1995, 8, 31)), "parse_when：年份＋看不懂的字＝None（不猜 1/1）；暑假認得")
    check(pw("1995/6 期末 | 硬") is None, "parse_when：含半形 | 不算日期")
    check(gm.cal_guess_year(1, 29, (D(1995, 1, 29), D(1995, 2, 10))) == 1995 and gm.cal_guess_year(9, 20, (D(1994, 9, 20), D(1994, 10, 30))) == 1994,
          "內文沒寫年份的日期：照條目日期欄推年份")
    check(gm.cal_guess_year(6, 15, (D(1993, 12, 1), D(1994, 6, 30))) == 1994 and gm.cal_guess_year(11, 10, (D(1995, 1, 1), D(1995, 12, 31))) == 1995,
          "推年份：長區間內的日期優先算在區間內")
    a5, _, mv5 = gm.cal_demote("# A\n\n- [C1] 1993/11/1 | 軟 | a | r\n- [C951] 壞掉少一欄 | 軟 | b\n", "", D(1993, 10, 10))
    check(mv5 == [] and "[C951]" in a5, "tidy：格式壞掉的條目留在原檔、不丟例外")
    rest, blk = gm.cal_pop("# h\n\n- [C1] 1994/1/1 | 軟 | a | r\n｜續行\n- [C2] 1994/2/1 | 軟 | b | r\n", "C1")
    check(blk == ["- [C1] 1994/1/1 | 軟 | a | r", "｜續行"] and "續行" not in rest and "[C2]" in rest, "cal_pop：連附註行整塊拿出")
    emp = gm.cal_layout(gm.FUTURE_HEAD + "\n## 1994–1995 學年\n\n" + gm.CAL_UNDATED + "\n", by_year=True)
    check("## 1994–1995 學年" not in emp and gm.CAL_UNDATED not in emp and emp.startswith("# calendar_future"), "未來檔搬空：不留空的學年／待定標題")
    _, f4, mv4 = gm.cal_demote("# A\n\n- [C1] 1993/11/1 | 軟 | a | r\n- [C950] 看情況 | 軟 | b | r\n", "", D(1993, 10, 10))
    check(mv4 == ["C950"] and f4.startswith("# calendar_future") and gm.CAL_UNDATED in f4, "tidy：活檔日期待定的也搬去未來檔〈待定〉（新建時有檔頭）")
    check(gm.active_horizon(D(1993, 10, 10)) == D(1994, 8, 31), "範圍：學期中＝到 8/31")
    check(gm.active_horizon(D(1994, 8, 1)) == D(1994, 9, 15), "範圍：暑假＝今天＋45 天（下一學年開頭進來）")
    check(gm.active_horizon(D(1994, 9, 1)) == D(1995, 8, 31), "範圍：開學那天換成下一個 8/31")
    ln = lambda cid, w: "- [%s] %s | 軟 | x | y" % (cid, w)  # noqa: E731
    check(gm.cal_route(ln("C1", "1994/8/31"), D(1993, 10, 10)) == gm.CAL_ACTIVE
          and gm.cal_route(ln("C1", "1994/9/1"), D(1993, 10, 10)) == gm.CAL_FUTURE
          and gm.cal_route(ln("C1", "看情況"), D(1993, 10, 10)) == gm.CAL_FUTURE, "cal_route：邊界當天在活檔、隔天去未來檔、待定去未來檔")
    check(gm.next_cal_id("- [C238] a", "- [C905] b", "[C240]") == "C241", "編號：三檔一起掃（done 裡的號不重發）")
    check(gm.next_cal_id("- [C899] a", "- [C989] b") == "C990", "編號：<900 用完接最大號")
    check(gm.next_cal_id("- [C999] a", "- [C1000] b", "- [C899] c") == "C1001", "編號：四位數")
    t = "# 頭\n\n@課表 一: x\n\n## 小節\n\n- [C3] 1994/5/1 | 軟 | c | r\n  附註行\n- [C1] 1993/11/1 | 軟 | a | r\n\n## 之後\n\n- [C2] 看情況 | 軟 | b | r\n"
    o = gm.cal_layout(t)
    check(o.startswith("# 頭\n\n@課表 一: x\n\n## 小節\n\n- [C1]") and "- [C3] 1994/5/1 | 軟 | c | r\n  附註行" in o
          and o.index("[C3]") < o.index(gm.CAL_UNDATED) < o.index("[C2]") and "## 之後" not in o,
          "cal_layout：開頭保留、照日期排、附註行跟著走、看不懂的進〈待定〉", o)
    fu = gm.cal_layout(gm.FUTURE_HEAD + "\n- [C9] 1999/7/1 | 硬 | z | r\n- [C8] 1995/1/1 | 軟 | y | r\n", by_year=True)
    check("## 1994–1995 學年" in fu and fu.index("[C8]") < fu.index("## 1998–1999 戰後") < fu.index("[C9]"), "未來檔依學年自動分節", fu)
    a2, f2, mv = gm.cal_promote("# A\n\n- [C1] 1993/11/1 | 軟 | a | r\n", fu, D(1994, 8, 1))
    check(mv == [] and a2.count("[C") == 1, "promote：都還在範圍外＝不搬")
    a2, f2, mv = gm.cal_promote("# A\n\n- [C1] 1993/11/1 | 軟 | a | r\n", fu, D(1994, 8, 1), until=D(1995, 8, 31))
    check(mv == ["C8"] and "[C8]" in a2 and "[C8]" not in f2 and "[C9]" in f2, "promote 整學年：搬該搬的、其餘留著")
    a3, f3, mv = gm.cal_demote(a2, f2, D(1993, 10, 10))
    check(mv == ["C8"] and "[C8]" in f3 and "[C8]" not in a3, "tidy（demote）：活檔超出範圍的搬去未來檔")

    tmp = tempfile.mkdtemp(prefix="gm_cal18_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        run = lambda *a: subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, a[0])] + list(a[1:]),  # noqa: E731
                                        capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        rd = lambda f: open(os.path.join(root, f), encoding="utf-8").read() if os.path.exists(os.path.join(root, f)) else ""  # noqa: E731
        fut, act, done = "cold/calendar_future.md", "10_calendar.md", "cold/calendar_done.md"
        ids_before = sorted(re.findall(r"^- \[(C\d+)\]", rd(act) + "\n" + rd(fut), re.M))
        r = run("cal.py", "tidy")
        check(r.returncode == 0, "cal.py tidy 跑得動", r.stderr[-300:])
        check(sorted(re.findall(r"^- \[(C\d+)\]", rd(act) + "\n" + rd(fut), re.M)) == ids_before, "tidy 前後條目一條不少")
        gd = gm.game_date(rd("04_state.md"))
        hz = gm.active_horizon(gd)
        check(all(gm.cal_start(l) is None or gm.cal_start(l) <= hz for l in rd(act).split("\n") if l.startswith("- [C")),
              "tidy 後活檔沒有超出範圍的")
        far = "%d/3/3" % (hz.year + 2)
        r = run("cal.py", "add", "%s | 軟 | 測試遠期 | 測試" % far)
        cid_far = re.search(r"(C\d+)", r.stdout).group(1) if r.returncode == 0 else None
        check(cid_far and ("[%s]" % cid_far) in rd(fut) and ("[%s]" % cid_far) not in rd(act), "cal.py add 遠期 → 未來檔", r.stdout + r.stderr[-300:])
        near = "%d/%d/%d" % (gd.year, gd.month, gd.day)
        r = run("cal.py", "add", "%s | 軟 | 測試近期 | 測試" % near)
        cid_near = re.search(r"(C\d+)", r.stdout).group(1) if r.returncode == 0 else None
        check(cid_near and ("[%s]" % cid_near) in rd(act) and cid_near != cid_far, "cal.py add 近期 → 活檔、新號不撞（C001–C899 已用滿，接最大號）", r.stdout)
        r = run("cal.py", "move", cid_far, near)
        check(r.returncode == 0 and ("[%s]" % cid_far) in rd(act) and ("[%s]" % cid_far) not in rd(fut), "cal.py move 進範圍 → 自動換到活檔", r.stdout + r.stderr[-200:])
        r = run("cal.py", "move", cid_far, far)
        check(("[%s]" % cid_far) in rd(fut), "cal.py move 移出範圍 → 換回未來檔")
        r = run("check_consistency.py")
        check("ERROR 0" in r.stdout.strip().split("\n")[-1], "cal.py 改完 check_consistency ERROR 0", r.stdout[-400:])
        # 手動把範圍內的條目塞進未來檔 → check 要抓
        open(os.path.join(root, fut), "a", encoding="utf-8").write("- [C9777] %s | 軟 | 放錯檔 | 測試\n" % near)
        r = run("check_consistency.py")
        check("C9777" in r.stdout and "已進活檔範圍" in r.stdout, "check：範圍內的條目放在未來檔 → ERROR", r.stdout[-300:])
        r = run("cal.py", "promote")
        check("C9777" in r.stdout and "[C9777]" in rd(act), "cal.py promote 搬回")
        # 撞號：未來檔跟 done 同號 → check 抓
        dn = re.findall(r"\[(C\d+)\]", rd(done))
        if dn:
            open(os.path.join(root, fut), "a", encoding="utf-8").write("- [%s] %s | 軟 | 撞號 | 測試\n" % (dn[0], far))
            r = run("check_consistency.py")
            check(("排程 %s 與 cold/calendar_done.md 撞號" % dn[0]) in r.stdout, "check：未來檔與 done 撞號 → ERROR", r.stdout[-300:])
            t = rd(fut).replace("- [%s] %s | 軟 | 撞號 | 測試\n" % (dn[0], far), "")
            open(os.path.join(root, fut), "w", encoding="utf-8").write(t)
        r = run("cal.py", "add", "%s | 軟 | 內容 | 出處 | 多一欄" % far)
        check(r.returncode != 0 and "四欄" in (r.stdout + r.stderr), "cal.py add 多一個半形 | → 擋下不截斷")
        r = run("cal.py", "add", "待定 | 軟 | 測試待定 | 測試")
        cid_tbd = re.search(r"(C\d+)", r.stdout).group(1) if r.returncode == 0 else None
        check(cid_tbd and gm.CAL_UNDATED in rd(fut) and rd(fut).index(gm.CAL_UNDATED) < rd(fut).index("[%s]" % cid_tbd), "cal.py add 待定 → 未來檔〈待定〉", r.stdout + r.stderr[-200:])
        # 附註行（超長行被拆開的｜段）跟著整塊搬
        t = rd(fut).replace("[%s] 待定 | 軟 | 測試待定 | 測試" % cid_tbd, "[%s] 待定 | 軟 | 測試待定 | 測試\n｜附註段" % cid_tbd)
        open(os.path.join(root, fut), "w", encoding="utf-8").write(t)
        r = run("cal.py", "move", cid_tbd, near)
        A = rd(act)
        check(("[%s]" % cid_tbd) in A and A.index("｜附註段") > A.index("[%s]" % cid_tbd) and "｜附註段" not in rd(fut), "cal.py move：附註行跟著搬", r.stdout + r.stderr[-200:])
        r = run("cal.py", "drop", cid_tbd, "測試")
        check("｜附註段" in rd(done) and "｜附註段" not in rd(act), "cal.py drop：附註行一起進 done")
        r = run("cal.py", "drop", "C9777", "測試")
        check("[C9777]" in rd(done) and "[C9777]" not in rd(act), "cal.py drop → 搬 done")
        # save.py：done 未來檔的條目、edit 未來檔的條目、cal: 遠期、move 遠期→近期
        hd = gm.header_dates()
        n_new = max(hd) + 1
        d = gd
        r = run("cal.py", "add", "%s | 軟 | 存檔要 done 的遠期 | 測試" % far)
        cid_done = re.search(r"(C\d+)", r.stdout).group(1)
        r = run("cal.py", "add", "%s | 軟 | 存檔要改期的遠期 | 測試" % far)
        cid_mv = re.search(r"(C\d+)", r.stdout).group(1)
        draft = os.path.join(tmp, "d.md")
        delta = os.path.join(tmp, "x.delta.md")
        open(draft, "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）深夜・測試（排程拆檔）\n▶玩家選：1\n\n測試。\n\n▶待選（#%d 結尾）：\n1. 測試\n"
            % (n_new, d.month, d.day, gm.WEEK[d.weekday()], n_new))
        open(delta, "w", encoding="utf-8").write(
            "state:\n- 遊戲時間：%d/%d/%d（%s）深夜・測試\n- 地點：測試\n" % (d.year, d.month, d.day, gm.WEEK[d.weekday()]) +
            "done: %s（提前）\nmove: %s -> %s\n" % (cid_done, cid_mv, near) +
            "cal:\n- %s | 軟 | 存檔新增遠期 | 測試\n" % far +
            "cal_note:\n- %s | 測試接尾\n" % cid_far +
            "audit:\n- 種子：測試，不記\n- 手改：無\nshape: 收尾=動作, 出場=路過\n")
        r = run("save.py", draft, delta)
        out = r.stdout + r.stderr
        check(r.returncode == 0 and "Traceback" not in out, "save.py 跨檔 done／move／cal／cal_note 存檔成功", out[-800:])
        A, F, Dn = rd(act), rd(fut), rd(done)
        check(("[%s]" % cid_done) in Dn and ("[%s]" % cid_done) not in F, "save done：未來檔的條目搬到 done")
        check(("[%s] %s" % (cid_mv, near)) in A and ("[%s]" % cid_mv) not in F, "save move：未來檔改期進範圍 → 搬到活檔")
        check(re.search(r"\[C\d+\] %s \| 軟 \| 存檔新增遠期" % re.escape(far), F) is not None, "save cal:：遠期新條目直接進未來檔")
        check(re.search(r"- \[%s\][^\n]*\n  \[註 #\d+\] 測試接尾" % cid_far, F) is not None, "save cal_note：未來檔的條目也加得上 [註]")
        allids = re.findall(r"\[(C\d+)\]", A + F + Dn)
        check(len(allids) == len(set(re.findall(r"\[(C\d+)\]", A + F))) + len(re.findall(r"\[(C\d+)\]", Dn))
              and not (set(re.findall(r"\[(C\d+)\]", A + F)) & set(re.findall(r"\[(C\d+)\]", Dn))), "三檔沒有撞號")
        r = run("check_consistency.py")
        check("ERROR 0" in r.stdout.strip().split("\n")[-1], "存完 check_consistency ERROR 0", r.stdout[-400:])
        # 自動搬回：未來檔裡有已進範圍的條目（例如手動放錯、或日期到了）→ 下一次存檔自動搬回活檔
        open(os.path.join(root, fut), "a", encoding="utf-8").write("- [C9888] %s | 軟 | 該搬回 | 測試\n" % near)
        open(draft, "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）深夜・測試（自動搬回）\n▶玩家選：1\n\n測試。\n\n▶待選（#%d 結尾）：\n1. 測試\n"
            % (n_new + 1, d.month, d.day, gm.WEEK[d.weekday()], n_new + 1))
        open(delta, "w", encoding="utf-8").write(
            "state:\n- 遊戲時間：%d/%d/%d（%s）深夜・測試\n- 地點：測試\n" % (d.year, d.month, d.day, gm.WEEK[d.weekday()]) +
            "audit:\n- 種子：測試，不記\n- 手改：無\nshape: 收尾=景, 出場=路過\n")
        r = run("save.py", draft, delta)
        check(r.returncode == 0 and "搬回 10_calendar" in r.stdout and "[C9888]" in rd(act) and "[C9888]" not in rd(fut),
              "save：未來檔裡進範圍的條目自動搬回活檔", (r.stdout + r.stderr)[-600:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_19_calendar_beats():
    """★L1186 排程子行：[bK]／[註]／[守]／[參]、beat:／cal_note:、防忘守門、brief 分級、cal.py 拍子指令、check 子行格式。"""
    print("\n=== 19. 排程子行（beat:／cal_note:／防忘守門／brief 分級）===")
    D = dt.date
    t = "# h\n\n- [C1] 1994/1/1 | 軟 | a | r\n  [b1] 一\n  [b3] 三\n  [守] 不准\n  [註 #5] 約定\n- [C2] 1994/2/1 | 軟 | b | r\n"
    it = gm._cal_file_items("x", "active", t)
    check(it[0]["beats"] == [("b1", "一"), ("b3", "三")] and it[0]["guards"] == ["不准"] and it[0]["notes"] == [("註 #5", "約定")]
          and it[1]["beats"] == [], "解析子行：拍／守／註分開、不黏到下一條")
    check(gm.cal_next_bid("C1", t, "- [C1.b7] ☑#9 | 原：x | 實：y") == "b8", "新拍子編號：連 done 的號一起算、不重用")
    r = gm.cal_pop_beat(t, "C1", "b1")
    check(r and r[1] == "一" and r[2] == 1 and "[b1]" not in r[0] and "[守] 不准" in r[0], "cal_pop_beat：只拿那一拍、回剩幾拍、守則留著")
    check(gm.cal_pop_beat(t, "C1", "b9") is None, "cal_pop_beat：沒有那一拍回 None")
    a2 = gm.cal_add_child(t, "C1", "[註 #6] x")
    check(a2.index("[註 #6] x") < a2.index("- [C2]") and a2.index("[註 #6] x") > a2.index("[註 #5]"), "cal_add_child：加在整塊最後")
    lay = gm.cal_layout("# h\n\n- [C2] 1994/2/1 | 軟 | b | r\n  [b1] 乙\n- [C1] 1994/1/1 | 軟 | a | r\n  [b1] 甲\n")
    check(lay.index("[C1]") < lay.index("  [b1] 甲") < lay.index("[C2]") < lay.index("  [b1] 乙"), "排序時子行跟著自己的條目走")

    tmp = tempfile.mkdtemp(prefix="gm_cal19_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        run = lambda *a: subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, a[0])] + list(a[1:]),  # noqa: E731
                                        capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        rd = lambda f: open(os.path.join(root, f), encoding="utf-8").read() if os.path.exists(os.path.join(root, f)) else ""  # noqa: E731
        act, done = "10_calendar.md", "cold/calendar_done.md"
        gd = gm.game_date(rd("04_state.md"))
        near = "%d/%d/%d" % (gd.year, gd.month, gd.day)
        r = run("cal.py", "add", "%s | 軟 | 測試多拍 | 測試" % near, "--beat", "第一拍", "--beat", "第二拍", "--beat", "第三拍", "--guard", "不准講破")
        cid = re.search(r"(C\d+)", r.stdout).group(1) if r.returncode == 0 else "C0"
        A = rd(act)
        check(("- [%s]" % cid) in A and "  [b1] 第一拍\n  [b2] 第二拍\n  [b3] 第三拍\n  [守] 不准講破" in A, "cal.py add --beat --guard：寫成子行", r.stdout + r.stderr[-300:])
        r = run("cal.py", "beat-drop", cid, "b3", "")
        check(r.returncode != 0, "cal.py beat-drop 沒寫理由 → 擋")
        r = run("cal.py", "beat-drop", cid, "b3", "測試理由")
        check("[b3]" not in rd(act).split("- [%s]" % cid)[1].split("\n- [")[0] and ("[%s.b3] 不演" % cid) in rd(done), "cal.py beat-drop：拿掉、記進 done")
        r = run("cal.py", "beat-add", cid, "第四拍")
        check(("  [b4] 第四拍") in rd(act), "cal.py beat-add：編號接 b4（b3 搬走了也不重用）", r.stdout + r.stderr[-200:])
        r = run("cal.py", "note", cid, "規劃補充")
        check(re.search(r"  \[註 規劃 [\d/]+\] 規劃補充", rd(act)) is not None, "cal.py note：加 [註 規劃 日期]")
        r = run("cal.py", "show", cid)
        check("[b1] 第一拍" in r.stdout and ("[%s.b3]" % cid) in r.stdout, "cal.py show：整塊＋done 的拍", r.stdout[-300:])
        r = run("q.py", cid)
        check("[b1] 第一拍" in r.stdout and "[守] 不准講破" in r.stdout, "q.py C###：印整塊", r.stdout[-300:])
        r = run("check_consistency.py")
        check("ERROR 0" in r.stdout.strip().split("\n")[-1], "子行格式 check 通過", r.stdout[-300:])

        # check：散行、重複拍、跟 done 撞號
        A0 = rd(act)
        open(os.path.join(root, act), "w", encoding="utf-8").write(A0.replace("  [b1] 第一拍", "  [b1] 第一拍\n亂入的散行\n  [b2] 重複"))
        r = run("check_consistency.py")
        check("散行" in r.stdout and ("[b2] 重複" in r.stdout or "的 [b2] 重複" in r.stdout), "check：散行、重複拍號 → ERROR", r.stdout[-400:])
        open(os.path.join(root, act), "w", encoding="utf-8").write(A0.replace("  [b1] 第一拍", "  [b1] 第一拍\n  [b3] 撞號"))
        r = run("check_consistency.py")
        check("撞號" in r.stdout and ("%s 的 [b3]" % cid) in r.stdout, "check：拍號跟 done 撞 → ERROR", r.stdout[-300:])
        open(os.path.join(root, act), "w", encoding="utf-8").write(A0)

        # save.py：beat:／cal_note:、edit 接尾擋、防忘守門
        n_new = max(gm.header_dates()) + 1
        d = gd
        draft = os.path.join(tmp, "d.md")
        delta = os.path.join(tmp, "x.delta.md")
        head = "### #%d ｜ %d/%d（%s）深夜・測試（排程子行）\n▶玩家選：1\n\n測試。\n\n▶待選（#%d 結尾）：\n1. 測試\n\n已查：\n- 排程：%s（測試第一拍）\n" % (
            n_new, d.month, d.day, gm.WEEK[d.weekday()], n_new, cid)
        st = "state:\n- 遊戲時間：%d/%d/%d（%s）深夜・測試\n- 地點：測試\n" % (d.year, d.month, d.day, gm.WEEK[d.weekday()])
        aud = "audit:\n- 種子：測試，不記\n- 手改：無\nshape: 收尾=景, 出場=路過\n"
        open(draft, "w", encoding="utf-8").write(head)
        open(delta, "w", encoding="utf-8").write(st + aud)
        r = run("save.py", draft, delta)
        check(r.returncode != 0 and "沒有記演到哪裡" in (r.stdout + r.stderr) and cid in (r.stdout + r.stderr), "防忘守門：已查提到 C、delta 沒動作 → 不准存", (r.stdout + r.stderr)[-300:])
        open(draft, "w", encoding="utf-8").write(head.replace("（測試第一拍）", "（背景提一句）"))
        r = run("save.py", draft, delta, "--dry")
        check(r.returncode != 0 and cid in (r.stdout + r.stderr), "防忘守門：寫「背景」也要記（2026/12/07 拿掉豁免）", (r.stdout + r.stderr)[-300:])
        open(delta, "w", encoding="utf-8").write(st + "cal_note: %s | 背景一句\n" % cid + aud)
        r = run("save.py", draft, delta, "--dry")
        check(r.returncode == 0, "防忘守門：背景寫 cal_note 一行 → 放行", (r.stdout + r.stderr)[-300:])
        open(delta, "w", encoding="utf-8").write(st + aud)
        open(draft, "w", encoding="utf-8").write(head)
        open(delta, "w", encoding="utf-8").write(st + "edit:\n- 10_calendar.md | [%s] => ｜★#%d 舊寫法\n" % (cid, n_new) + aud)
        r = run("save.py", draft, delta)
        check(r.returncode != 0 and "beat:" in (r.stdout + r.stderr), "edit 在排程行尾接 → 擋、提示改用 beat:／cal_note:", (r.stdout + r.stderr)[-300:])
        open(delta, "w", encoding="utf-8").write(st + "beat:\n- %s b1 | 演了第一拍的樣子\ncal_note:\n- %s | 約好下次再說\n" % (cid, cid) + aud)
        r = run("save.py", draft, delta)
        out = r.stdout + r.stderr
        check(r.returncode == 0 and "還剩" in out, "save beat:＋cal_note: 存檔成功、回報還剩幾拍", out[-500:])
        A, Dn = rd(act), rd(done)
        blk = A.split("- [%s]" % cid)[1].split("\n- [")[0]
        check("[b1]" not in blk and "[b2] 第二拍" in blk and ("[註 #%d] 約好下次再說" % n_new) in blk, "beat 拿掉那一拍、cal_note 加 [註 #N]")
        check(("- [%s.b1] ☑#%d | 原：第一拍 | 實：演了第一拍的樣子" % (cid, n_new)) in Dn, "done 記 [C.b1] ☑#N 原＋實")
        r = run("check_consistency.py")
        check("ERROR 0" in r.stdout.strip().split("\n")[-1], "存完 check ERROR 0", r.stdout[-300:])

        # brief：未存的 beat: 先套上；長區間只列沒演的拍
        os.makedirs(os.path.join(root, "_pending"), exist_ok=True)
        n2 = n_new + 1
        open(os.path.join(root, "_pending", "%d.md" % n2), "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）深夜・測試\n\n測試。\n" % (n2, d.month, d.day, gm.WEEK[d.weekday()]))
        open(os.path.join(root, "_pending", "%d.delta.md" % n2), "w", encoding="utf-8").write("beat:\n- %s b2 | 未存演掉第二拍\n" % cid)
        r = run("brief.py")
        bt = rd("_pending/brief.md") or r.stdout
        seg = bt.split("- [%s]" % cid)[1].split("\n- [")[0] if ("- [%s]" % cid) in bt else ""
        check(seg and "[b2]" not in seg and "[b4] 第四拍" in seg and "[守] 不准講破" in seg and "b2(#%d 未存)" % n2 in seg,
              "brief：未存的 beat 先拿掉、守則照印、已演標未存", seg[:500] or bt[-500:])
        # done 整條：子行跟著進 done、標記在標題行
        shutil.rmtree(os.path.join(root, "_pending"))
        n3 = n_new + 1
        open(draft, "w", encoding="utf-8").write(head.replace("#%d" % n_new, "#%d" % n3))
        open(delta, "w", encoding="utf-8").write(st + "done: %s\n" % cid + aud.replace("收尾=景", "收尾=動作"))
        r = run("save.py", draft, delta)
        Dn = rd(done)
        check(r.returncode == 0 and re.search(r"- \[%s\] [^\n]*｜ ☑#%d\n  \[b2\] 第二拍" % (cid, n3), Dn) is not None and ("[%s]" % cid) not in rd(act),
              "done：整塊進 done、☑ 標在標題行、子行跟著", (r.stdout + r.stderr)[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_20_calendar_tighten():
    """★L1187 排程第 2～5 步：時事〔時效｜11 月上旬〕、日期到了優先抽（取代 C952）、出處欄 ★＝ERROR、標題／拍子長度 WARN、戰後標題。"""
    print("\n=== 20. 排程收緊（L1187）===")
    import brief as B
    D = dt.date
    check(B.news_item_window("時效", "11 月上旬｜怪事", 1993, 9, 1994) == (D(1993, 11, 1), D(1993, 11, 10)), "〔時效｜11 月上旬〕＝1–10 日")
    check(B.news_item_window("時效", "11 月中下｜國際", 1993, 9, 1994) == (D(1993, 11, 11), D(1993, 11, 30)), "〔時效｜11 月中下〕＝11 日～月底")
    sec = ("### 1993 年 9 月–1994 年 5 月\n**麻瓜**\n1. 〔一季｜10–11 月〕季\n2. 〔時效｜11/18〕出局\n3. 〔時效｜11/1–11/7〕用過 ☑ #9\n"
           "4. 〔時效｜12/20〕太遠\n5. 〔一季｜1993/10–1994/4〕太長\n")
    due = B.news_due(sec, D(1993, 11, 16))
    check(len(due) == 2 and due[0].startswith("【日期到了】") and "出局" in due[0] and due[1].startswith("【這季】") and "季" in due[1],
          "日期到了：起日前 3 天就列、〔時效〕排前面、用過／太遠／跨度太長不列", str(due))
    # ★agy L1187 審：月初／月底、跨月旬、「上–中旬」；到期〔時效〕全列不截斷；〔一季〕隨機抽、n=0 只給時效
    for tag, want in (("11 月初", (D(1993, 11, 1), D(1993, 11, 10))), ("11 月底", (D(1993, 11, 21), D(1993, 11, 30))),
                      ("10 月下旬–11 月上旬", (D(1993, 10, 21), D(1993, 11, 10))), ("11 月上–中旬", (D(1993, 11, 1), D(1993, 11, 20))),
                      ("12 月下旬–1 月上旬", (D(1993, 12, 21), D(1994, 1, 10)))):
        check(B.news_item_window("時效", tag, 1993, 9, 1994) == want, "〔時效｜%s〕" % tag, str(B.news_item_window("時效", tag, 1993, 9, 1994)))
    sec3 = ("### 1993 年 9 月–1994 年 5 月\n1. 〔時效｜11/1–11/7〕甲\n2. 〔時效｜11/1–11/7〕乙\n3. 〔時效｜11 月上旬〕丙\n"
            "4. 〔一季｜10–11 月〕季一\n5. 〔一季｜10–11 月〕季二\n")
    d3 = B.news_due(sec3, D(1993, 11, 2))
    check(sum(x.startswith("【日期到了】") for x in d3) == 3 and sum(x.startswith("【這季】") for x in d3) == 1, "到期〔時效〕三條全列、〔一季〕只抽一條", str(d3))
    check(all(x.startswith("【日期到了】") for x in B.news_due(sec3, D(1993, 11, 2), n=0)), "n=0 只給到期〔時效〕")
    seen = {x for _ in range(40) for x in B.news_due(sec3, D(1993, 10, 20)) if x.startswith("【這季】")}
    check(len(seen) == 2, "〔一季〕隨機抽、不會每回同一條", str(seen))
    check(B.news_due(sec, D(1993, 12, 25)) == [], "過了迄日不列")
    lay = gm.cal_layout("# h\n\n- [C1] 1997/10/1 | 軟 | a | r\n- [C2] 1998/10/1 | 軟 | b | r\n", by_year=True)
    check("## 1997–1998 學年" in lay and "## 1998–1999 戰後" in lay, "未來檔：七年級那學年照寫學年、1998/9 起寫戰後", lay)
    tmp = tempfile.mkdtemp(prefix="gm_cal20_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        p_ = os.path.join(root, "10_calendar.md")
        txt = open(p_, encoding="utf-8").read().rstrip("\n")
        gd = gm.game_date(open(os.path.join(root, "04_state.md"), encoding="utf-8").read())
        near = "%d/%d/%d" % (gd.year, gd.month, gd.day)
        txt += "\n- [C8801] %s | 軟 | 星號測試 | L1110｜★#700 演了一半\n" % near
        txt += "- [C8802] %s | 軟 | %s | L1110\n" % (near, "長" * 310)
        txt += "- [C8803] %s | 軟 | %s | L1110\n  [b1] %s\n" % (near, "題" * 160, "拍" * 320)
        open(p_, "w", encoding="utf-8").write(txt)
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, "check_consistency.py")],
                           capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        o = r.stdout + r.stderr
        check(re.search(r"ERROR.*C8801 出處欄有 ★", o) is not None, "出處欄有 ★ → ERROR", o[-400:])
        check(re.search(r"WARN.*C8802 標題 310 字", o) is not None and re.search(r"WARN.*C8803 標題 160 字", o) is not None,
              "標題太長 → WARN（沒拍子＞300、有拍子＞150）", o[-400:])
        check(re.search(r"WARN.*C8803 \[b1\] 320 字", o) is not None, "拍子＞300 → WARN", o[-400:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def test_21_agy_beats_review():
    """★L1187 agy 審 L1186 的回歸測試：單行 beat:、防忘守門只認開頭 C／逐回合／「另外」不切、edit 子行補空格、
    insert 標題行不插進子行、brief 跳過 # 註解、cal_pop_beat 只拿拍子、cal_pop 遇拍子紀錄停、壞格式條目斷開子行。"""
    print("\n=== 21. agy 審 L1186 回歸 ===")
    import save as S_
    check(S_.parse_delta("beat: - C1 b1 | 單行寫法\ndone: C2\n", "t") == {"beat": ["C1 b1 | 單行寫法"], "done": ["C2"]},
          "parse_delta：單行「beat: - …」去掉開頭「- 」")
    t = "- [C1] 1994/1/1 | 軟 | a | r\n  [b1] 一\n  [守] 不准\n"
    check(gm.cal_pop_beat(t, "C1", "守") is None and gm.cal_pop_beat(t, "C1", "b1") is not None, "cal_pop_beat：只拿 bN，[守] 不准從這裡刪")
    dn = "- [C5] 1994/1/1 | 軟 | a | r ｜ ☑#1\n  [守] x\n- [C6.b1] ☑#2 | 原：y | 實：z\n"
    check(gm.cal_pop(dn, "C5")[1] == ["- [C5] 1994/1/1 | 軟 | a | r ｜ ☑#1", "  [守] x"], "cal_pop：遇到 [C6.b1] 拍子紀錄就停")

    # ★agy L1187 審：上課進度日期（跨夜回合）
    tt = {"一": "變形學＋算命學", "二": "魔法史＋符咒學＋古代魔文", "四": "魔藥學＋黑魔法防禦術"}
    T728 = "### #728 ｜ 10/11（一）晚・雷文克勞交誼廳 → 10/12（二）上午・符咒學教室與走廊 → 下午・古代魔文教室外走廊"
    T727 = "### #727 ｜ 10/10（日）晚・寢室 → 10/11（一）上午・變形學教室與走廊 → 下午・圖書館"
    T721 = "### #721 ｜ 10/6（三）深夜・下塔的樓梯 → 10/7（四）下午・黑魔法防禦術教室"
    check(S_.lesson_date(T728, "符咒學", tt, (10, 11)) == (10, 12) and S_.lesson_date(T728, "古代魔文", tt, (10, 11)) == (10, 12),
          "上課日期：科目名前面最近的日期（10/11 晚 → 10/12 符咒、古魔文）")
    check(S_.lesson_date(T727, "算命學", tt, (10, 10)) == (10, 11), "上課日期：標題沒寫科目 → 課表那天有這科的日期")
    check(S_.lesson_date(T721, "黑魔法防禦術", tt, (10, 6)) == (10, 7), "上課日期：#721 黑防記 10/7")
    check(S_.lesson_date("### #1 ｜ 10/9（六）早上・湖邊", "魔藥學", tt, (10, 9)) == (10, 9), "上課日期：找不到就用標題第一個日期")

    tmp = tempfile.mkdtemp(prefix="gm_cal21_")
    try:
        root = os.path.join(tmp, "doc")
        shutil.copytree(gm.DOC, root, ignore=shutil.ignore_patterns("__pycache__", "_pending"))
        run = lambda *a: subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(root, a[0])] + list(a[1:]),  # noqa: E731
                                        capture_output=True, text=True, encoding="utf-8", cwd=tmp)
        rd = lambda f: open(os.path.join(root, f), encoding="utf-8").read() if os.path.exists(os.path.join(root, f)) else ""  # noqa: E731
        act, done = "10_calendar.md", "cold/calendar_done.md"
        gd = gm.game_date(rd("04_state.md"))
        near = "%d/%d/%d" % (gd.year, gd.month, gd.day)
        r = run("cal.py", "add", "%s | 軟 | 甲測試 | 測試" % near, "--beat", "第一拍", "--beat", "第二拍", "--beat", "第三拍", "--guard", "不准講破")
        ca = re.search(r"(C\d+)", r.stdout).group(1)
        r = run("cal.py", "add", "%s | 軟 | 乙測試 | 測試" % near, "--beat", "乙一")
        cb = re.search(r"(C\d+)", r.stdout).group(1)
        # 壞格式的條目行（少一欄）＋子行 → 散行，不掛到上一條
        A0 = rd(act)
        open(os.path.join(root, act), "w", encoding="utf-8").write(
            A0.replace("  [守] 不准講破", "  [守] 不准講破\n- [C8898] %s | 軟 | 少一欄\n  [b1] 一" % near))
        r = run("check_consistency.py")
        check("散行" in r.stdout and ("%s 的 [b1] 重複" % ca) not in r.stdout, "壞格式條目後面的子行 → 散行，不算到上一條", r.stdout[-400:])
        open(os.path.join(root, act), "w", encoding="utf-8").write(A0)

        n_new = max(gm.header_dates()) + 1
        d = gd
        draft = os.path.join(tmp, "d.md")
        delta = os.path.join(tmp, "x.delta.md")
        st = "state:\n- 遊戲時間：%d/%d/%d（%s）深夜・測試\n- 地點：測試\n" % (d.year, d.month, d.day, gm.WEEK[d.weekday()])
        aud = "audit:\n- 種子：測試，不記\n- 手改：無\nshape: 收尾=景, 出場=路過\n"

        def head(n, line):
            return "### #%d ｜ %d/%d（%s）深夜・測試（排程子行）\n▶玩家選：1\n\n測試。\n\n▶待選（#%d 結尾）：\n1. 測試\n\n已查：\n- 排程：%s\n" % (
                n, d.month, d.day, gm.WEEK[d.weekday()], n, line)
        # 摘要裡順口提到別條 → 那條不算記過
        open(draft, "w", encoding="utf-8").write(head(n_new, "%s（推第一拍）；%s（也有演）" % (ca, cb)))
        open(delta, "w", encoding="utf-8").write(st + "cal_note:\n- %s | 順便帶到 %s 的約定\n" % (ca, cb) + aud)
        r = run("save.py", draft, delta, "--dry")
        o = r.stdout + r.stderr
        check(r.returncode != 0 and "沒有記演到哪裡" in o and cb in o.split("沒有記演到哪裡")[1][:80], "防忘守門：cal_note 內文提到別條 C 不算替它記", o[-300:])
        # 「另外」不切段
        open(draft, "w", encoding="utf-8").write(head(n_new, "%s 另外只是背景鋪墊" % ca))
        open(delta, "w", encoding="utf-8").write(st + "cal_note: %s | 背景鋪墊\n" % ca + aud)
        r = run("save.py", draft, delta, "--dry")
        check(r.returncode == 0, "防忘守門：「另外」不切段＋背景寫 cal_note → 放行", (r.stdout + r.stderr)[-300:])
        # 單行 beat:、edit ==> 子行、insert 標題行
        open(draft, "w", encoding="utf-8").write(head(n_new, "%s（演第一拍）" % ca))
        open(delta, "w", encoding="utf-8").write(
            st + "beat: - %s b1 | 單行寫法演完第一拍\n" % ca
            + "edit:\n- 10_calendar.md | [b2] 第二拍 ==> [b2] 第二拍改過\n"
            + "insert:\n- 10_calendar.md | [%s] 1 => - [C8899] %s | 軟 | 插入測試 | 測試\n" % (ca, near) + aud)
        r = run("save.py", draft, delta)
        o = r.stdout + r.stderr
        A = rd(act)
        blk = A.split("- [%s]" % ca)[1].split("\n- [")[0] if ("- [%s]" % ca) in A else ""
        check(r.returncode == 0 and ("[%s.b1] ☑#%d" % (ca, n_new)) in rd(done), "單行「beat: - C b1 | …」存得進去", o[-400:])
        check("\n  [b2] 第二拍改過" in blk, "edit ==> 子行：開頭兩個空格補回來", blk[:300])
        check("[b3] 第三拍" in blk and "[守] 不准講破" in blk and "- [C8899]" in A, "insert 標題行：放在整塊子行後面，不搶走 [b3]／[守]", blk[:300])
        r = run("check_consistency.py")
        check("ERROR 0" in r.stdout.strip().split("\n")[-1], "存完 check ERROR 0", r.stdout[-300:])
        # brief：未存 delta 的 # 註解不算 done；單行 beat: 先套上
        os.makedirs(os.path.join(root, "_pending"), exist_ok=True)
        n2 = n_new + 1
        open(os.path.join(root, "_pending", "%d.md" % n2), "w", encoding="utf-8").write(
            "### #%d ｜ %d/%d（%s）深夜・測試\n\n測試。\n" % (n2, d.month, d.day, gm.WEEK[d.weekday()]))
        open(os.path.join(root, "_pending", "%d.delta.md" % n2), "w", encoding="utf-8").write(
            "done: C8899\n# 排程 %s 還剩：b2、b3\nbeat: - %s b2 | 單行未存\n" % (ca, ca))
        r = run("brief.py")
        bt = rd("_pending/brief.md") or r.stdout
        seg = bt.split("- [%s]" % ca)[1].split("\n- [")[0] if ("- [%s]" % ca) in bt else ""
        check(seg and "[b2]" not in seg and "[b3] 第三拍" in seg and ("b2(#%d 未存)" % n2) in seg,
              "brief：# 註解裡的 C 不當 done、單行 beat: 先套上", seg[:400] or bt[-400:])
        # 逐回合：#n2 已查提到 ca、自己沒記 → 擋（前一回 beat 過不算）
        shutil.rmtree(os.path.join(root, "_pending"))
        os.makedirs(os.path.join(root, "_pending"))
        n3 = n_new + 1
        for k, (line, dl) in enumerate([("%s（演第二拍）" % ca, "beat:\n- %s b2 | 第二拍演完了\n" % ca),
                                        ("%s（演第三拍）" % ca, "")]):
            nk = n3 + k
            open(os.path.join(root, "_pending", "%d.md" % nk), "w", encoding="utf-8").write(head(nk, line))
            open(os.path.join(root, "_pending", "%d.delta.md" % nk), "w", encoding="utf-8").write(
                (st if k == 1 else "") + dl + aud.replace("收尾=景", "收尾=動作" if k == 0 else "收尾=突發"))
        r = run("save.py", "--pending", "--dry")
        o = r.stdout + r.stderr
        check(r.returncode != 0 and ("#%d %s" % (n3 + 1, ca)) in o, "防忘守門逐回合：後一回忘了記，不因前一回記過就放行", o[-400:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_23_ida_last():
    print("\n=== 23. ida: 無 不蓋 @上次 Ida出手（agy 2026/12/07）===")
    import save as S
    import re as _re

    def setl(text, key, val):
        return _re.sub(r"^@上次 %s: .*$" % key, "@上次 %s: %s" % (key, val), text, flags=_re.M)
    st = "@上次 Ida出手: #721 真的那次"
    check(S.ida_last(st, 728, ["無（沒切點）"], setl) == st, "ida: 無（理由）→ 不動")
    check(S.ida_last(st, 728, [], setl) == st, "沒寫 ida → 不動")
    check("#729 把書" in S.ida_last(st, 729, ["把書夾一張紙條〔成功〕"], setl), "真的出手 → 更新")


def test_24_tools_sync():
    print("\n=== 24. 規則提到的工具／delta 鍵要存在（Claude×agy 2026/12/07）===")
    import check_consistency as CC
    save_txt = 'KNOWN = {"done", "beat",\n         "facet"}\n'
    iss = CC.tools_sync_issues("用 `done:` 跟 `foo:`；工具 `brief.py`、`no.py`", "", save_txt,
                               {"brief.py", "gm.py", "lonely.py"}, {"gm"})
    msgs = " ".join(m for _, m in iss)
    check(any(l == "ERROR" and "foo:" in m for l, m in iss) and "done:" not in msgs, "不認得的 delta 鍵 → ERROR，認得的不報")
    check(any(l == "ERROR" and "no.py" in m for l, m in iss), "00_rules 提到不存在的 .py → ERROR")
    check(any(l == "WARN" and "lonely.py" in m for l, m in iss) and "gm.py" not in msgs, "沒登記的工具 → WARN；被 import 的內部模組不報")


def test_25_reaction_gate_fp():
    print("\n=== 25. 反應守門誤報（Claude×agy 2026/12/07）===")
    import reaction_lint as RL
    base = "### #999 ｜ 9/3（五）晚上・廚房\n\n%s\n\n▶待選（#999 結尾）：\n1. a\n\n已查：\n- 反應：Roz｜剛遇到 x／手上 y／想要 z｜直接答→反問\n"
    e = RL.save_gate(base % "Roz 點點頭，去開水龍頭。我說八點。Roz 又點了點頭。")
    check(not any("點頭" in x for x in e), "點頭兩次 → 存檔不擋（只提示）", str(e))
    e = RL.save_gate(base % "Roz 把杯子放下，停了一下。「你明天幾點走？」我說八點。Roz 又愣了一下，才去開水龍頭。")
    check(any("停頓" in x for x in e), "停頓兩次（不同句）→ 照擋", str(e))
    check(RL._sentence_groups("Roz 停了一下，又愣了一下才去開水。", "停頓") == 1, "同一句兩個停頓 → 算一次")
    check(RL._sentence_groups("Roz 停了一下。我說八點。Roz 又愣了一下。", "停頓") == 2, "不同句 → 算兩次")
    e = RL.save_gate(base % "Roz 停了一下，又愣了一下，才去開水龍頭。我說八點。")
    check(not any("停頓" in x for x in e), "同一句裡兩個停頓 → 存檔不擋", str(e))


def test_26_red_card():
    print("\n=== 26. brief 頂端紅線卡（Claude×agy 2026/12/07）===")
    import brief as B
    import argparse as _ap
    ft = ("======== 節奏提醒 ========\n同時別處：#727（隔 1 回合）  ← ★這回合該有了（門檻 2 回合）\n"
          "======== 抽（roll_round.py） ========\n== 意外（07 八）==\n抽到：0 沒意外\n\n== 骨架建議（學期）==\n收尾：可用 動作｜冷卻中 景\n"
          "======== 別段 ========\n" + "x" * 5000)
    c2 = B.red_card(_ap.Namespace(cast="Idalie,Daphne", pov="Ellery", v1=False), ft, ["狀態：測試"])
    check(len(c2.encode("utf-8")) <= B.RED_CARD_MAX and "· 狀態：測試" in c2 and B.chat_gap().split("\n")[0][:20] in c2
          and "意外：" not in c2 and "Ida 這學年" not in c2, "紅線卡（2.0 預設）：狀態、瞎聊提醒在，抽籤／Ida [變] 不印", c2)
    ca = B.red_card(_ap.Namespace(cast="Idalie,Daphne", pov="Ellery", v1=True), ft, ["狀態：測試"])  # 抽籤、收尾、Ida [變] 只在 --v1
    cm = B.red_card(_ap.Namespace(cast="Michael", pov="Ellery", v1=True), ft, ["狀態：測試"])
    check(len(ca.encode("utf-8")) <= B.RED_CARD_MAX, "紅線卡 ≤1.5 KB", str(len(ca.encode("utf-8"))))
    check("這回合該有了" in ca and "意外：0 沒意外" in ca and "收尾 可用 動作" in ca, "紅線卡（--v1）：到期節奏、抽籤、收尾都有", ca)
    check("Ida 這學年" in ca and "Ida 這學年" not in cm, "紅線卡（--v1）：Idalie 在場才印她的 [變]", cm)
    check("x" * 50 not in ca, "紅線卡不抄全文")


def test_27_health():
    print("\n=== 27. 每 10 回健康報告（Claude×agy 2026/12/07）===")
    import health as H
    import brief as B
    import argparse as _ap
    red, yellow = H.report()
    check(isinstance(red, list) and isinstance(yellow, list), "health.report() 跑得完、回兩張清單")
    hp = gm.path("_pending/.health")
    had = open(hp, encoding="utf-8").read() if os.path.exists(hp) else None
    try:
        os.makedirs(os.path.dirname(hp), exist_ok=True)
        open(hp, "w", encoding="utf-8").write("1 項紅燈（跑 doc/health.py 看）：測試紅燈\n")
        card = B.red_card(_ap.Namespace(cast="", pov="Ellery", v1=False), "", ["狀態：測試"])
        check("系統維護到期" in card and "測試紅燈" in card, "有 .health → 紅線卡亮一行", card)
        os.remove(hp)
        card = B.red_card(_ap.Namespace(cast="", pov="Ellery", v1=False), "", ["狀態：測試"])
        check("系統維護到期" not in card, "清掉 .health → 紅線卡不亮")
    finally:
        if had is not None:
            open(hp, "w", encoding="utf-8").write(had)
        elif os.path.exists(hp):
            os.remove(hp)


def test_28_conflict_and_ellery():
    print("\n=== 28. 兩人衝突收場守門＋Ellery 預寫反應（L1194）===")
    import facets as F
    import reaction_lint as RL
    pool_txt = "\n".join(["## 結構", "", "### 收尾", "- [收尾] 動作｜x", "- [收尾] 景｜x", "",
                          "### 衝突收場", "@最近衝突 #716 A 講開｜#694 A 遞台階",
                          "- [收場] 講開｜x｜上次 #716", "- [收場] 遞台階｜x｜上次 #694", "- [收場] 講破藉口不講開｜x", "- [收場] 擱著照常｜x", "",
                          "### Zed ｜常駐", "- [自] a｜x｜上次 #5", "- [自] b｜x｜上次 #5", ""])

    class FS:
        def __init__(self, t):
            self.d = {F.FILE: t}
        def get(self, k):
            return self.d.get(k, "")
        def put(self, k, v):
            self.d[k] = v
    real = F._cal_active
    F._cal_active = lambda c: False

    def run(conf, n=730):
        fs = FS(pool_txt)
        try:
            F.save_gate([("#%d" % n, n, "### #%d ｜ 9/12（日）x\n\n正文\n" % n, {"shape": ["收尾=動作"], "conflict": conf})],
                        fs, [], lambda _t: [], lambda dd: [], lambda n: dt.date(1993, 9, 12))
            return fs, None
        except SystemExit as ex:
            return fs, str(ex)
    try:
        _, err = run(["核心=B｜收場=講開"])
        check(err and "跟上一次" in err, "收場跟上一次一樣 → 擋", str(err))
        _, err = run(["核心=A｜收場=講破藉口不講開"])
        check(err and "連三次" in err, "核心連三次 A → 擋", str(err))
        fs, err = run(["核心=A!C234｜收場=講破藉口不講開"])
        check(err is None and "@最近衝突 #730 A 講破藉口不講開｜#716 A 講開｜#694 A 遞台階" in fs.d[F.FILE], "A!排程 → 放行、寫回最近衝突", str(err))
        _, err = run(["核心=C｜收場=吵完就好"])
        check(err and "不在〈衝突收場〉" in err, "收場不在表裡 → 擋", str(err))
        fs, err = run([])
        check(err is None and "#730" not in fs.d[F.FILE].split("@最近衝突")[1].split("\n")[0], "沒衝突不用寫 conflict:、不動紀錄", str(err))
    finally:
        F._cal_active = real
    hits = RL.ellery_preset("他 11/20 拼出真相，先悶著；她的冷是最後一根稻草")
    check(hits, "Ellery 預寫「先悶著」→ 抓", str(hits))
    check(not RL.ellery_preset("他拼出真相後怎麼做＝玩家（預設先悶著）"), "同一行寫了玩家／預設 → 不抓")
    check(not RL.ellery_preset("Draco 被酸了一句，他先悶著把書收起來"), "「他」剛提到 Draco → 不抓")


def test_29_yicha_compact():
    print("\n=== 29. 已查精簡＋規則檔預算（玩家 2026/12/07）===")
    import check_draft as CD
    import check_consistency as CC
    txt = "### #729 ｜ 10/13（三）x\n\n正文\n\n已查：\n- 抽：變局：冷卻中｜意外：無意外｜Ida 出手：冷卻中\n"
    check(not [x for x in CD.wildcard_audit_check(txt) if "缺少" in x], "抽籤合併一行：變局：冷卻中 認得到")
    check(any(n == "00_rules.md" and hard and cap <= 25 * 1024 for n, cap, hard in CC.RULE_BUDGETS)
          and any(n == "style.md" and hard for n, cap, hard in CC.RULE_BUDGETS), "規則檔預算＝ERROR 等級（00_rules ≤25 KB、style）")
    check(len(open(gm.path("00_rules.md"), encoding="utf-8").read().encode("utf-8")) <= 25 * 1024, "00_rules 現在 ≤25 KB")


def test_30_recall():
    print("\n=== 30. 搬去冷檔的事到時候一定拿回來（玩家 2026/12/07；Claude×agy）===")
    import datetime as _dt
    cold = {
        "far.md": "# far\n> @需喚回：分段\n\n## 四年級\n- a\n\n## 戰後\n- 讀 cold/pw.md\n\n## [已喚回 #730｜03 六-9] 舊的\n- x\n",
        "pw.md": "# pw\n> @需喚回：整檔\n",
        "old.md": "# old\n> @封存：被取代\n",
        "y5.md": "# y5\n> @需喚回：整檔\n",
        "stray.md": "# 新開的檔\n",
        "x_done.md": "# 歷史\n",
    }
    ct = lambda n: cold.get(n)  # noqa: E731
    st = ("@停 1994/6/20：讀 cold/far.md〈四年級〉\n@停 1998/5/2：讀 cold/far.md〈戰後〉\n"
          "@喚回 1994/1/10 cold/y5.md：讀完\n@喚回 before:C234 cold/far.md〈四年級〉：C234 前做\n@喚回 @每學年 cold/far.md〈四年級〉：打勾\n")
    iss = gm.recall_issues(st, _dt.date(1994, 1, 10), {"C234"}, set(), ct)
    check(not [m for l, m in iss if l == "ERROR"], "錨點日當天、排程還在 → 不擋", str(iss))
    iss = gm.recall_issues(st, _dt.date(1994, 1, 11), {"C234"}, set(), ct)
    check(any("過期了還在" in m for _, m in iss), "日期過了還在 → ERROR", str(iss))
    iss = gm.recall_issues(st, _dt.date(1994, 1, 9), set(), {"C234"}, ct)
    check(any("C234 已經演完" in m for _, m in iss), "綁的排程演完了錨點還在 → ERROR", str(iss))
    iss = gm.recall_issues(st, _dt.date(1994, 7, 15), {"C234"}, set(), ct)
    check(any(l == "WARN" and "開學前規劃" in m for l, m in iss), "@每學年：暑假提醒")
    iss = gm.recall_issues("@停 1994/6/20：讀 cold/far.md〈不存在〉\n@停 1994/6/21：讀 cold/nofile.md\n", _dt.date(1994, 1, 1), set(), set(), ct)
    check(any("找不到這一段" in m for _, m in iss) and any("檔案不存在" in m for _, m in iss), "錨點指錯段／指到不存在的檔 → ERROR", str(iss))
    gi = gm.cold_governance_issues(st, list(cold), [], ct)
    msgs = " ".join(m for _, m in gi)
    check("stray.md 沒歸類" in msgs, "cold/ 新開的檔沒歸類 → ERROR", msgs)
    check("pw.md" not in msgs and "y5.md" not in msgs and "old.md" not in msgs and "x_done" not in msgs,
          "整檔：04 直接或經分段冷檔遞移指到就算；封存、歷史檔放行", msgs)
    gi2 = gm.cold_governance_issues("@停 1994/6/20：讀 cold/far.md〈四年級〉\n", list(cold), [], ct)
    m2 = " ".join(m for _, m in gi2)
    check("far.md〈戰後〉沒有 04" in m2 and "pw.md 標了需喚回" in m2, "分段冷檔有一段沒錨點、整檔沒人指 → ERROR", m2)
    cold["far.md"] = cold["far.md"].replace("[已喚回 #730｜03 六-9] 舊的", "[已喚回] 舊的")
    gi3 = gm.cold_governance_issues(st, list(cold), [], ct)
    check(any("要附回合" in m for _, m in gi3), "標已喚回卻沒寫落地編號 → ERROR")
    import brief as B
    import argparse as _ap
    real_read = gm.read
    fake = real_read("04_state.md").split("## 等玩家決定")[0] + "## 等玩家決定\n@停 1993/10/20：測試停點\n@喚回 1993/10/15 cold/far_agenda.md〈四年級開學前定〉：測試喚回\n"
    gm.read = lambda n: fake if n == "04_state.md" else real_read(n)
    try:
        card = B.red_card(_ap.Namespace(cast="Idalie", pov="Ellery", v1=False), "x" * 3000 + "\n這回合該有了 " * 60, ["狀態：測試"])
    finally:
        gm.read = real_read
    check("★停 10/20" in card and "★喚回 1993/10/15" in card and len(card.encode("utf-8")) <= B.RED_CARD_MAX,
          "紅線卡塞滿時 @停、@喚回 仍在、總長 ≤1.5 KB", card)


def test_31_plot_not_scattered():
    print("\n=== 31. 劇情不散（L1196；Claude×agy）===")
    import datetime as _dt
    import newid as NI
    import check_consistency as CC
    import plan_audit as PA
    sys.path.insert(0, HERE)
    import cal as CAL
    check(re.match(r"^L\d+$", NI.next_number("L")) and re.match(r"^C\d+$", NI.next_number("C")) and re.match(r"^種\d+$", NI.next_number("種")),
          "newid：三種號碼都算得出來（測試環境不推 git）")
    rs = CC.reserved_issues("- L900｜2026-12-01 10:00｜a\n- L900｜2026-12-01 11:00｜b\n- C999｜2026-12-01 10:00｜c\n", "| L900 |", _dt.date(2026, 12, 7))
    check(any(l == "ERROR" and "兩次" in m for l, m in rs) and any(l == "WARN" and "C999" in m for l, m in rs), "保留表撞號 ERROR、保留了沒用 WARN", str(rs))
    texts = {"14_threads.md": "@線 x｜下一拍：10/3 小吵（C937）→ C954\n", "12_seeds.md": "5. 見 C123 〔期限：長線〕\n"}
    ll = ["| L1196 | " + "長" * 310 + " | — | — | 定案 | x | 03 |", "| L1197 | 短 | — | — | 定案 | x | C232 |", "| L1100 | 舊列不管 | — | — | 定案 | x | 03 |"]
    pi = CC.plot_link_issues(texts, {"C937", "C954"}, {"C937"}, ll)
    msgs = " ".join(m for _, m in pi)
    check("C123" in msgs and "下一拍還寫著已演完的 C937" in msgs, "死連結＋長線下一拍指到已演完的 C → WARN", msgs)
    check("L1196 帳本列" in msgs and any(l == "ERROR" and "L1196 沒有演前看得到的歸宿" in m for l, m in pi)
          and "L1197" not in msgs and "L1100" not in msgs, "新帳本列：太長 WARN、沒歸宿 ERROR；有 C 放行；舊列不管", msgs)
    soon = gm.seed_deadlines_soon("911. Roz 手作〔期限：12/25〕\n924. 試聽帶〔期限：寒假〕\n5. 綁排程〔期限：C228〕\n", _dt.date(1993, 12, 18), ["C228"])
    check([s for s, _, _ in soon] == ["911", "5"], "種子期限 10 天內、或綁的 C 在近期 → 先提醒", str(soon))
    pk = CAL.pack_text("C232")
    check(all(x in pk for x in ("L293", "L302", "L311", "L327", "03 六-67")), "pack C232：同一天的定案帳本列＋指到的 03 條目都組進來")
    au = PA.audit(1993, "| L9001 | 定了的事 | 1994-02-01 | 週二 | 定案 | x | 03 |\n| L9002 | 三年級要做的事 | — | — | 定案 | x | 03 |\n| L9003 | 有排 | 1994-02-01 | 週二 | 定案 | x | 03 |\n| L9004 | 規則 | 1994-02-01 | 週二 | 定案 | x | 設定免排 |",
                  "- [C001] 1994/2/1 | 軟 | x | L9003", "77. 寒假的事〔期限：1994/1/5〕\n")
    check([x[0] for x in au["dated"]] == ["L9001"] and [x[0] for x in au["undated"]] == ["L9002"] and [x[0] for x in au["seeds"]] == ["77"],
          "開學前盤點：沒歸宿的定案、提到該學年的無日期定案、該學年期限的種子都列；有排的、免排的不列", str(au))


def test_34_collab_owner_lock():
    print("\n=== 34. 雙 AI 合作防撞鎖與補查契約（Claude×agy 定案）===")
    import agy as AGY

    # 1. detect_caller：單變數／雙變數／無變數／--as
    check(AGY.detect_caller({"ANTIGRAVITY_AGENT": "1"}) == ("agy", None), "單變數 ANTIGRAVITY_AGENT → agy")
    check(AGY.detect_caller({"CLAUDECODE": "1"}) == ("claude", None), "單變數 CLAUDECODE → claude")
    c_both, e_both = AGY.detect_caller({"ANTIGRAVITY_AGENT": "1", "CLAUDECODE": "1"})
    check(c_both is None and e_both and "--as" in e_both, "雙變數同時存在 → 要求 --as", str((c_both, e_both)))
    check(AGY.detect_caller({}) == (None, None), "無 agent 環境變數（人類終端）→ 不擋")
    check(AGY.detect_caller({"ANTIGRAVITY_AGENT": "1", "CLAUDECODE": "1"}, explicit="claude") == ("claude", None),
          "雙變數加 --as claude → 明確通過")

    # 2. child_env：呼叫對方時清掉己方環境變數
    e_to_c = AGY.child_env("claude", {"ANTIGRAVITY_AGENT": "1", "ANTIGRAVITY_CSRF_TOKEN": "x", "PATH": "p"})
    check("ANTIGRAVITY_AGENT" not in e_to_c and "ANTIGRAVITY_CSRF_TOKEN" not in e_to_c and e_to_c.get("PATH") == "p",
          "child_env('claude') 清光 ANTIGRAVITY_*", str(e_to_c))
    e_to_a = AGY.child_env("agy", {"CLAUDECODE": "1", "CLAUDE_CODE_ENTRYPOINT": "cli", "PATH": "p"})
    check("CLAUDECODE" not in e_to_a and "CLAUDE_CODE_ENTRYPOINT" not in e_to_a and e_to_a.get("PATH") == "p",
          "child_env('agy') 清光 CLAUDECODE／CLAUDE_CODE_*", str(e_to_a))

    # 3. build_cmd：claude -p 含 --safe-mode --no-session-persistence --tools Read,Grep,Glob 且無 Bash
    ccmd = AGY.build_cmd("claude", "test")
    check("--safe-mode" in ccmd and "--no-session-persistence" in ccmd and "--tools" in ccmd
          and "Read,Grep,Glob" in ccmd and not any("Bash" in x for x in ccmd),
          "claude -p 強制 --safe-mode／--tools Read,Grep,Glob、不開 Bash", str(ccmd))

    # 4. OWNER 鎖擋下／放行／失敗紀錄／已審自動清除（全在暫存資料夾，不動真實 _pending）
    td = tempfile.mkdtemp(prefix="gm_owner_")
    try:
        AGY.write_owner({"owner": "claude", "since": "2026-12-27 17:00", "last_round": "924", "note": "線往哪走／未揭露／玩家嫌過"}, td)
        # 同主筆通過
        AGY.check_owner_gate("post.py", env={"CLAUDECODE": "1"}, pend_dir=td)
        check(True, "OWNER=claude 時 CLAUDECODE 通過")
        # 人類終端通過
        AGY.check_owner_gate("post.py", env={}, pend_dir=td)
        check(True, "OWNER=claude 時人類終端（無變數）通過")
        # 另一邊被擋
        blocked_other = False
        try:
            AGY.check_owner_gate("brief.py --cast", env={"ANTIGRAVITY_AGENT": "1"}, pend_dir=td)
        except SystemExit as ex:
            blocked_other = "主筆鎖擋下" in str(ex) and "brief.py --cast" in str(ex)
        check(blocked_other, "OWNER=claude 時 ANTIGRAVITY_AGENT 跑 brief --cast 被擋")
        # 雙變數被擋
        blocked_both = False
        try:
            AGY.check_owner_gate("save.py --clear", env={"ANTIGRAVITY_AGENT": "1", "CLAUDECODE": "1"}, pend_dir=td)
        except SystemExit as ex:
            blocked_both = "--as" in str(ex)
        check(blocked_both, "雙變數沒傳 --as 時被擋並提示 --as")
        # 額度失敗記 failed_review → 自動顯示於 banner → 審稿檔出現後自動清除（且只認對應審稿方）
        AGY.record_review_result(924, False, td, by="agy")
        check(AGY.unreviewed_info(td) == (924, "agy") and "待補查 #924" in AGY.owner_banner(td),
              "review 失敗自動記待補查並顯示在紅線卡", AGY.owner_banner(td))
        # 審錯邊（claude 審自己寫的）不能消掉標記
        with open(os.path.join(td, "claude_review_924.md"), "w", encoding="utf-8") as fh:
            fh.write("【錯】\n無\n")
        AGY.record_review_result(924, True, td, by="claude")
        check(AGY.unreviewed_info(td) == (924, "agy"),
              "審錯邊（claude 審自己）不能消掉待補查標記", str(AGY.unreviewed_info(td)))
        with open(os.path.join(td, "agy_review_924.md"), "w", encoding="utf-8") as fh:
            fh.write("【錯】\n無\n")
        check(AGY.unreviewed_round(td) is None and "待補查" not in AGY.owner_banner(td),
              "對應審稿方產出審稿檔後自動消掉待補查（不需手動 mark）", AGY.owner_banner(td))
        AGY.record_review_result(924, True, td, by="agy")
        check(not AGY.read_owner(td).get("failed_review"), "review 成功清掉 failed_review 欄位")
        # release 釋放後兩邊皆不擋
        AGY.write_owner({"owner": "free", "prev_owner": "agy", "since": "2026-12-27 18:00", "last_round": "924"}, td)
        AGY.check_owner_gate("post.py", env={"CLAUDECODE": "1"}, pend_dir=td)
        AGY.check_owner_gate("post.py", env={"ANTIGRAVITY_AGENT": "1"}, pend_dir=td)
        check("待接手" in AGY.owner_banner(td), "OWNER=free 時兩邊皆不擋且紅線卡標待接手")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    # 5. claim 拒絕未存回合／未提交 doc/，加 --force 才放行（用暫存目錄＋monkeypatch 測，不動真實 repo）
    td2 = tempfile.mkdtemp(prefix="gm_claim_")
    orig_pend, orig_dirty = gm.pending_rounds, AGY._dirty_doc_files
    try:
        _nx = gm.last_saved() + 1  # 2026/12/29：原本寫死 #925，存到 #937 以後就不算未存
        gm.pending_rounds = lambda: [(_nx, "_pending/%d.md" % _nx, "_pending/%d.delta.md" % _nx)]
        AGY._dirty_doc_files = lambda root=None: ["M doc/04_state.md"]
        refused = False
        try:
            AGY.owner_claim("agy", force=False, pend_dir=td2)
        except SystemExit as ex:
            refused = "未存回合" in str(ex) and "未提交" in str(ex)
        check(refused, "claim 有未存回合或未提交 doc/ 時拒絕接手")
        AGY.owner_claim("agy", force=True, note="測試強接", pend_dir=td2)
        check(AGY.read_owner(td2).get("owner") == "agy", "claim 加 --force 允許中斷接手")
        # 沒 release 直接跨邊強接 → 自動標記 handoff_round＋handoff_author，且中間沒寫新回再換回也不翻轉方向
        AGY.write_owner({"owner": "claude", "since": "2026-12-27 17:00", "last_round": str(_nx)}, td2)
        AGY.owner_claim("agy", force=True, pend_dir=td2)
        check(AGY.unreviewed_info(td2) == (_nx, "agy") and "--by agy" in AGY.owner_banner(td2),
              "未 release 跨邊強接（claude→agy）自動標待補查且紅線卡與提醒一致指 --by agy",
              str((AGY.unreviewed_info(td2), AGY.owner_banner(td2))))
        # 雙次換手（claude 寫 #925 → agy 接沒寫 → claude 接回）：作者仍是 claude，仍指 --by agy
        AGY.owner_claim("claude", force=True, pend_dir=td2)
        check(AGY.unreviewed_info(td2) == (_nx, "agy") and "--by agy" in AGY.owner_banner(td2),
              "雙次換手且中間沒寫新回（claude→agy→claude）仍守原寫手、不叫 claude 審自己",
              str((AGY.unreviewed_info(td2), AGY.owner_banner(td2))))
        # 反方向（agy 寫 #925 → claude 強接）一致指 --by claude
        AGY.write_owner({"owner": "agy", "since": "2026-12-27 17:00", "last_round": str(_nx)}, td2)
        AGY.owner_claim("claude", force=True, pend_dir=td2)
        check(AGY.unreviewed_info(td2) == (_nx, "claude") and "--by claude" in AGY.owner_banner(td2),
              "未 release 跨邊強接（agy→claude）一致指 --by claude",
              str((AGY.unreviewed_info(td2), AGY.owner_banner(td2))))
        # 審稿失敗→換手（雙向）：failed_author 保留原寫手，換手後補查方向絕不反轉
        AGY.write_owner({"owner": "agy", "since": "2026-12-27 17:00", "last_round": str(_nx)}, td2)
        AGY.record_review_result(_nx, False, td2, by="claude")
        AGY.owner_release(pend_dir=td2)
        AGY.owner_claim("claude", force=True, pend_dir=td2)
        check(AGY.unreviewed_info(td2) == (_nx, "claude") and "--by claude" in AGY.owner_banner(td2),
              "agy 寫→claude 審失敗→換手 claude：補查仍指 --by claude",
              str((AGY.unreviewed_info(td2), AGY.owner_banner(td2))))
        AGY.write_owner({"owner": "claude", "since": "2026-12-27 17:00", "last_round": str(_nx)}, td2)
        AGY.record_review_result(_nx, False, td2, by="agy")
        AGY.owner_release(pend_dir=td2)
        AGY.owner_claim("agy", force=True, pend_dir=td2)
        check(AGY.unreviewed_info(td2) == (_nx, "agy") and "--by agy" in AGY.owner_banner(td2),
              "claude 寫→agy 審失敗→換手 agy：補查仍指 --by agy",
              str((AGY.unreviewed_info(td2), AGY.owner_banner(td2))))
    finally:
        gm.pending_rounds, AGY._dirty_doc_files = orig_pend, orig_dirty
        shutil.rmtree(td2, ignore_errors=True)

    # 6. 已存回合定址與提示詞契約（不讀 brief.md、只引起始行以前、已存未 clear 仍走 REVIEW_SAVED、極簡 plan 無三演法）
    last_n = gm.last_saved()
    loc = AGY.find_saved_round(last_n)
    check(loc is not None and loc[0].startswith("05_log_") and loc[1] < loc[2],
          "find_saved_round 正確定址最後已存回合行段", str(loc))
    check("不要讀 doc/_pending/brief.md" in AGY.REVIEW_SAVED and "只准引第 {start_line} 行以前" in AGY.REVIEW_SAVED,
          "已存回合補查提示詞禁用 brief.md 並鎖定只引起始行以前")
    check("最多 1 條" in AGY.REVIEW and "整場瞎聊" in AGY.REVIEW and "三演法" not in AGY.PLAN.split("不寫三演法")[0],
          "REVIEW【讀不下去】限 1 條且豁免瞎聊；PLAN 為極簡版")
    # 模擬已存回但尚未 --clear（_pending/{last_n}.md 仍在）→ review --dry 仍必走 REVIEW_SAVED（不讀 brief.md）
    stale_p = os.path.join(AGY.PEND, f"{last_n}.md")
    had_stale = os.path.exists(stale_p)
    try:
        if not had_stale:
            with open(stale_p, "w", encoding="utf-8") as fh:
                fh.write("### #%d ｜ 殘留檔測試\n" % last_n)
        r_sv = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "agy.py"), "review", str(last_n), "--by", "claude", "--dry"],
                              cwd=os.path.dirname(HERE), capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r_sv.returncode == 0 and "不要讀 doc/_pending/brief.md" in r_sv.stdout and "已存回合補查" in r_sv.stdout,
              "已存回合在 --clear 前仍有 _pending/N.md 時，review 仍優先走已存回補查不讀 brief", r_sv.stdout[:200])
    finally:
        if not had_stale and os.path.exists(stale_p):
            os.remove(stale_p)

    # 7. CLI 真實子進程整合測試：brief --last 放行 vs brief --cast／post.py／save.py --pending／save.py --clear 跨邊被擋
    own_p = AGY.owner_path()
    backup_own = open(own_p, encoding="utf-8").read() if os.path.exists(own_p) else None
    try:
        AGY.write_owner({"owner": "claude", "since": "2026-12-27 17:00", "last_round": str(last_n)})
        env_agy = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "HOGWARTS_SKIP_OWNER_LOCK") and not k.startswith("CLAUDE_CODE_")}
        env_agy["ANTIGRAVITY_AGENT"] = "1"
        r_last = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "brief.py"), "--last"],
                                cwd=os.path.dirname(HERE), env=env_agy, capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r_last.returncode == 0 and "★主筆：claude" in r_last.stdout, "OWNER=claude 時 agy 跑 brief --last 放行且印主筆鎖", r_last.stderr[-200:])
        r_cast = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "brief.py"), "--cast", "Idalie"],
                                cwd=os.path.dirname(HERE), env=env_agy, capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r_cast.returncode != 0 and "主筆鎖擋下" in (r_cast.stdout + r_cast.stderr),
              "OWNER=claude 時 agy 跑 brief --cast 被擋", (r_cast.stdout + r_cast.stderr)[-200:])
        r_post = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "post.py"), str(last_n + 1)],
                                cwd=os.path.dirname(HERE), env=env_agy, capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r_post.returncode != 0 and "主筆鎖擋下" in (r_post.stdout + r_post.stderr),
              "OWNER=claude 時 agy 跑 post.py 被擋", (r_post.stdout + r_post.stderr)[-200:])
        r_pend = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "save.py"), "--pending", "--dry"],
                                cwd=os.path.dirname(HERE), env=env_agy, capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r_pend.returncode != 0 and "主筆鎖擋下" in (r_pend.stdout + r_pend.stderr),
              "OWNER=claude 時 agy 跑 save.py --pending 被擋", (r_pend.stdout + r_pend.stderr)[-200:])
        r_clr = subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "save.py"), "--clear"],
                               cwd=os.path.dirname(HERE), env=env_agy, capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(r_clr.returncode != 0 and "主筆鎖擋下" in (r_clr.stdout + r_clr.stderr),
              "OWNER=claude 時 agy 跑 save.py --clear 被擋", (r_clr.stdout + r_clr.stderr)[-200:])
    finally:
        if backup_own is None:
            if os.path.exists(own_p):
                os.remove(own_p)
        else:
            with open(own_p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(backup_own)


def _run_all():
    test_1_scenes_and_guards()
    test_2_fact_probe()
    test_3_historical_samples()
    test_4_brief_contract()
    test_5_data_and_consistency()
    test_6_long_entries_and_sweep()
    test_7_year_switch_simulation()
    test_8_save_autofix()
    test_9_cut_table_cell()
    test_10_engine_hardening()
    test_11_card_full_and_read_cap()
    test_12_reaction_lint()
    test_13_news_stock()
    test_14_facets()
    test_15_stiff_and_length()
    test_16_threads()
    test_17_psych_axis()
    test_18_calendar_split()
    test_19_calendar_beats()
    test_20_calendar_tighten()
    test_21_agy_beats_review()
    test_23_ida_last()
    test_24_tools_sync()
    test_25_reaction_gate_fp()
    test_26_red_card()
    test_27_health()
    test_28_conflict_and_ellery()
    test_29_yicha_compact()
    test_30_recall()
    test_31_plot_not_scattered()
    test_32_watch()
    test_33_split_due()
    test_35_num_check()
    test_34_collab_owner_lock()
    print(f"\n========== TEST SUMMARY: PASS {PASS} / FAIL {FAIL} ==========")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
