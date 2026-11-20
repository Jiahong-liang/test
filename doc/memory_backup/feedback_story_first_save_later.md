---
name: feedback_story_first_save_later
description: 霍格華茲跑團存檔時機——劇情先行；交稿同時寫 doc/_pending；未存≥2回合＋玩家說「繼續」/選選項就自動存檔（細則以 00_rules〈每回合〉5-1、6、〈存檔〉為準）
metadata:
  node_type: memory
  type: feedback
  originSessionId: 51d0fef4-f9f7-4144-8bad-02327220d958
  modified: 2026-11-20T04:22:13.075Z
---

★規則本體在 `doc/00_rules.md`〈每回合〉5-1、6、7 與〈存檔〉、`09_ledger` L532；這裡只是指標，衝突以 00_rules 為準。

- 每回合劇情先行：先寫完劇情＋選項，不在劇情前落檔。
- 回合之間不改遊戲檔（log、04 等）；但**交稿同時**寫 `doc/_pending/N.md`（全文）＋`N.delta.md`（趁剛寫完記種子、知情、audit）。`_pending` 被 .gitignore 擋掉、重開機還在。
- 自動存檔（2026/11/20 玩家定，觸發選 A）：`_pending` 已有 2 回合以上，玩家說「繼續」或選選項 → 先 `save.py --pending`、git push、`save.py --clear`，再寫下一回合；最新一回合不存，留給「重來」。玩家說「存檔」也照同一套。
- 存檔報告要分四項：一致性、完整性、正確性、種子，最後附 commit hash。

**Why:** 玩家怕沒存檔時種子接不到之後的劇情、playlog 存不完整（2026/11/20）；更早（2026/7、11/3）玩家要劇情先行、回合間不落檔，曾因每回合 append log 被糾正。

**How to apply:** 交稿時必寫 `_pending`；壓縮後以 `_pending` 全文與 delta 為準，不以前情摘要為準。相關：[[project_hogwarts_gm_engine]]
