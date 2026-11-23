# AGENTS.md ｜ 霍格華茲文字模擬器專案入口

本專案為霍格華茲互動敘事／GM 引擎（`Ellery Marlowe × Idalie de Valombre` 時間線），所有正式規則與資料皆在 `doc/`，**本檔僅作跨 Agent 自動啟動指標，不抄寫規則內容（單一來源見 `doc/00_rules.md` 與 `doc/style.md`）**。

## 新對話／重開／壓縮後必做（照 `doc/00_rules.md`〈重開程序〉）
1. **整檔閱讀** `doc/00_rules.md` 與 `doc/style.md`（不能跳讀、不能只看摘要）。
2. 執行以下兩支腳本確認最新進度與檔案健康（若 `python` 為 pyenv shim 找不到版本，改用環境中已安裝的 Python 3.12+ 執行）：
   - `python -X utf8 -I doc/brief.py --last`（自動依 `04_state.md` 的 `@模式` 輸出現在、階段外顯、在途信、排程、滿月與最後回合全文；有 `doc/_pending/` 未存回合時以其為準）
   - `python -X utf8 -I doc/check_consistency.py`（須為 `ERROR 0`）
3. 每回合跑戲、查證、草稿檢查與存檔，一律遵守 `doc/00_rules.md`〈每回合〉與〈存檔〉流程（寫 Idalie 側簡報加 `--pov Idalie`；寄收信用 delta 的 `mail+:`／`mail-:`；討論定案當場落檔並 commit／push）。
