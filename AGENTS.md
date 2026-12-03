# AGENTS.md ｜ 霍格華茲文字模擬器專案入口

本專案為霍格華茲互動敘事／GM 引擎（`Ellery Marlowe × Idalie de Valombre` 時間線），所有正式規則與資料皆在 `doc/`，**本檔僅作跨 Agent 自動啟動指標，不抄寫規則內容（單一來源見 `doc/00_rules.md` 與 `doc/style.md`）**。

## 極簡開局口令（重開／新對話自動觸發）
只要玩家在新對話說「**繼續之前進度**」（或「繼續進度」「從上次繼續」「開局」），**直接自動執行完整重開與高品質跑戲流程**，不需玩家逐條提醒：
1. **整檔閱讀** `doc/00_rules.md` 與 `doc/style.md`（不能跳讀、不能只看摘要）。
2. 執行以下兩支腳本確認最新進度與檔案健康（若 `python` 為 pyenv shim 找不到版本，改用 `python3`）：
   - `python3 -X utf8 -I doc/brief.py --last`（輸出現在、階段外顯、在途信、排程、滿月與最後回合全文；有 `doc/_pending/` 未存回合時以其為準）
   - `python3 -X utf8 -I doc/check_consistency.py`（須為 `ERROR 0`）
3. 確認無誤後，若玩家只說「繼續之前進度」未指定選項，先簡短回報目前進度並原樣列出最後一回合待選（或依玩家已指定的選項直接跑戲）；動筆前必跑 `brief.py --cast ...`（超過 7.5 KB 會自動寫入 `doc/_pending/brief.md` 防截斷，務必用 Read 讀完（超過 45 KB 照終端印的分段 offset／limit 每段都讀）；Idalie 側加 `--pov Idalie`），草稿直接寫成 `doc/_pending/N.md`、對話只貼路徑＋待選＋已查（L1118）；定稿前必跑 `check_draft.py doc/_pending/N.md <check.out>` 看完終端全模組儀表板並逐條核對 `[事實斷言]`、`[世界觀]`、`[判斷型]` 與 `[歷史反查 fact_probe]`，其餘一律遵守 `doc/00_rules.md`〈每回合〉與〈存檔〉流程（寄收信用 `mail+:`／`mail-:`；討論定案當場落檔並 commit／push）。
