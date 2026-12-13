# AGENTS.md ｜ 霍格華茲文字模擬器專案入口

本專案為霍格華茲互動敘事／GM 引擎（`Ellery Marlowe × Idalie de Valombre` 時間線），所有正式規則與資料皆在 `doc/`，**本檔僅作跨 Agent 自動啟動指標，不抄寫規則內容（單一來源見 `doc/00_rules.md` 與 `doc/style.md`）**。

## 極簡開局口令（重開／新對話自動觸發）
只要玩家在新對話說「**繼續之前進度**」（或「繼續進度」「繼續之前遊戲進度」「從上次繼續」「開局」），**直接自動執行完整重開與 2.0 跑戲流程**，不需玩家逐條提醒：
1. **整檔閱讀** `doc/00_rules.md` 與 `doc/style.md`（合計 ~11 KB，不能跳讀）。
2. 執行以下兩支腳本確認最新進度與檔案健康（若 `python`／`python3` 為 pyenv shim 失效，直接改用系統已安裝的 Python 執行檔）：
   - `python3 -X utf8 -I doc/brief.py --last`（輸出最新進度、排程、無劇透近期看點與最後回合全文；有 `doc/_pending/` 未存回合時以其為準）
   - `python3 -X utf8 -I doc/check_consistency.py`（須為 `ERROR 0`）
3. 確認無誤後，若玩家未指定選項，簡短回報目前進度並原樣列出最後一回合待選（與近期看點）；動筆前跑 `brief.py --cast 核心 [--side 路過] [--pov Idalie]`（預設 2.0 精簡模式直接印終端），草稿直接寫成 `doc/_pending/N.md`＋極簡 `N.delta.md`，跑 `post.py N` 過四條硬紅線守門與試存；對話只貼路徑＋待選＋【近期看點（無劇透）】，其餘遵守 `doc/00_rules.md`〈四〉（累積 ≥4 回合未存時先存檔再寫新回）。
