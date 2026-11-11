---
name: hogwarts-gm-notes-file
description: 霍格華茲遊戲的寫作回饋從 2026/11/10 起只記在 doc/gm_notes.md（已 push），不再寫進 memory
metadata:
  node_type: memory
  type: project
  originSessionId: 0b190e67-c2b6-43f2-b451-7bcc4f9f12ff
  modified: 2026-11-10T07:14:03.978Z
---

2026/11/10 玩家要求：遊戲相關的寫作回饋全部搬到 `doc/gm_notes.md`（跟遊戲檔一起 push 到 GitHub），以後**不靠 memory**，改依賴那個檔讀取與更新。

**Why:** memory 不在 repo 裡，換電腦或被清掉就沒了；而 memory 裡混有公司資料，不能整包推。

**How to apply:** 重開時照 `doc/00_rules`〈重開程序〉第 2 步讀 `gm_notes.md`；每回合讀〈一、最優先〉；玩家給新的寫作回饋時，存檔時寫進 `gm_notes`〈八、新回饋〉（`00_rules`〈存檔清單〉第 5 步），**不要再新增 feedback_* 的 memory 檔**。舊的遊戲 feedback memory 內容已整理進 gm_notes，有衝突時以 gm_notes 為準。相關 [[project_hogwarts_gm_engine]]。
