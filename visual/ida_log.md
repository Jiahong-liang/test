# Ida 產圖記帳

| # | 日期 | 用途 | prompt 版本 | 參考圖 | 結果檔 | face_check | 判定與原因 |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-01 | 母圖 | prompts/master_v1.md | 無 | ida/ida_master_v1a.jpg | （基準） | 待玩家判定：五官大致對；鏡像錯（髮夾、痣在她右側／左側顛倒）；氣場偏證件照、不夠「回頭率」；眉偏重 |
| 2 | 2026-12-01 | 母圖（同 prompt，被拒那次其實有跑） | prompts/master_v1.md | 無 | ida/ida_master_v1b.jpg | vs v1a 相似度 0.687、內眼角距 +10% | 待玩家判定：臉更長更削（偏伸展台）、頰上多一顆痣、鏡像錯同上 |
| 3 | 2026-12-01 | 母圖 v2 | prompts/master_v2.md | 無 | — | — | 未產出：agy 生圖配額用盡（429 RESOURCE_EXHAUSTED，約 66 小時後重置＝約 12/4 上午）；同一份 prompt 重置後再跑 |
| api1 | 2026-12-01 | master_v2 | master_v2_api.txt | 無 | ida/master_v2.jpg | — | 待判定（gemini-3-pro-image） |
| api2 | 2026-12-01 | grid_mix_v1 | grid_mix_v1.txt | 無 | ida/grid_mix_v1.jpg | — | 待判定（gemini-3-pro-image） |
| api3 | 2026-12-01 | editorial_v1 | editorial_v1.txt | 無 | ida/editorial_v1.jpg | — | 待判定（gemini-3-pro-image） |
| api4 | 2026-12-01 | diptych_v1 | diptych_v1.txt | 01_center_part_front.jpg 03_french_updo_front.jpg | ida/diptych_v1.jpg | — | 待判定（gemini-3-pro-image） |
| api5 | 2026-12-01 | master_v3 | master_v3.txt | 01_center_part_front.jpg 03_french_updo_front.jpg 7986a04b-23e7-4c0c-931a-fd93347c1707.jpg | ida/master_v3.jpg | — | 待判定（gemini-3-pro-image） |
| api6 | 2026-12-01 | master_v4 | master_v4_edit.txt | master_v3.jpg 01_center_part_front.jpg | ida/master_v4.jpg | — | 待判定（gemini-3-pro-image） |
| (本機) | 2026-12-01 | master_v4 左右翻轉 | — | — | ida/master_v4_flip.jpg | — | 不花額度：把痣換到她的右太陽穴 |
| api7 | 2026-12-01 | turnaround_v1 | turnaround_v1.txt | master.jpg | ida/turnaround_v1.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/turnaround_v1.jpg 臉1：相似度 0.924（yaw +0.03） ✓ 通過 /Users/hugolian | 待判定（gemini-3-pro-image） |
| api8 | 2026-12-01 | expressions_v1 | expressions_v1.txt | master.jpg turnaround_v1.jpg | ida/expressions_v1.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/expressions_v1.jpg 臉1：相似度 0.687（yaw -0.01） ⚠ 嘴寬/眼距偏、鼻到嘴/眼到嘴偏 / | 待判定（gemini-3-pro-image） |
| api9 | 2026-12-01 | master_v5 | master_v5_edit.txt | master.jpg 01_center_part_front.jpg 03_french_updo_front.jpg 7986a04b-23e7-4c0c-931a-fd93347c1707.jpg | ida/master_v5.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/master_v5.jpg 臉1：相似度 0.828（yaw +0.03） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api10 | 2026-12-01 | master_v6 | master_v6_edit.txt | master_v5.jpg master.jpg 01_center_part_front.jpg 03_french_updo_front.jpg | ida/master_v6.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/master_v6.jpg 臉1：相似度 0.943（yaw +0.04） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api11 | 2026-12-01 | master_v7 | master_v7_edit.txt | master_v6.jpg master.jpg 01_center_part_front.jpg | ida/master_v7.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/master_v7.jpg 臉1：相似度 0.932（yaw +0.04） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api12 | 2026-12-01 | master_v8 | master_v8_edit.txt | master_v7.jpg master_v6.jpg | ida/master_v8.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/master_v8.jpg 臉1：相似度 0.923（yaw +0.03） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api13 | 2026-12-01 | master_v9 | master_v9_edit.txt | master.jpg master_v8.jpg | ida/master_v9.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/master_v9.jpg 臉1：相似度 0.895（yaw +0.03） ✓ 通過 | 待判定（gemini-3-pro-image） |
| (本機) | 2026-12-01 | 舊母圖＋v8 眉毛（本機合成） | — | master.jpg, master_v8.jpg | ida/master_v10_composite.jpg | — | 不花額度：v9 API 修圖把眼睛也換掉，改本機貼眉毛 |
| (本機) | 2026-12-01 | ★定母圖＝master_v10_composite | — | — | ida/master.jpg | — | 玩家：「這張最好」；舊母圖、舊轉身表、舊表情表移到 ida/old/ |
| api14 | 2026-12-01 | turnaround_v2 | turnaround_v2.txt | master.jpg 7986a04b-23e7-4c0c-931a-fd93347c1707.jpg 01_center_part_front.jpg | ida/turnaround_v2.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/turnaround_v2.jpg 臉1：相似度 0.922（yaw +0.03） ⚠ 鼻到嘴/眼到嘴偏 /Users/hu | 待判定（gemini-3-pro-image） |
| api15 | 2026-12-01 | expressions_v2 | expressions_v2.txt | master.jpg turnaround_v2.jpg | ida/expressions_v2.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/expressions_v2.jpg 臉1：相似度 0.743（yaw +0.02） ⚠ 嘴寬/眼距偏、鼻到嘴/眼到嘴偏 / | 待判定（gemini-3-pro-image） |
| api16 | 2026-12-01 | smile_v1 | smile_v1.txt | master.jpg expressions_v2.jpg | ida/smile_v1.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/smile_v1.jpg 臉1：相似度 0.780（yaw +0.01） ⚠ 嘴寬/眼距偏、鼻到嘴/眼到嘴偏、內眼角距/眼寬 | 待判定（gemini-3-pro-image） |
| (本機) | 2026-12-01 | 表情表定稿＝expressions_v2 左下換 smile_v1 | — | — | ida/expressions_v2_final.jpg | 0.923/0.868/0.852/0.780 | 全格過門檻（正 0.9、表情 0.85、真笑 0.75） |
| api17 | 2026-12-01 | hair_short_v1 | hair_short_v1.txt | master.jpg turnaround_v2.jpg 01_center_part_front.jpg | ida/hair_short_v1.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_short_v1.jpg 臉1（上左）：相似度 0.811（yaw -0.01） ⚠ 內眼角距/眼寬偏 /User | 待判定（gemini-3-pro-image） |
| api18 | 2026-12-01 | hair_short_v2 | hair_short_v2.txt | master.jpg expressions_v2_final.jpg | ida/hair_short_v2.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_short_v2.jpg 臉1（上左）：相似度 0.806（yaw -0.01） ✓ 通過 /Users/hugo | 待判定（gemini-3-pro-image） |
| api19 | 2026-12-01 | hair_test_bob | hair_test_bob_edit.txt | master.jpg | ida/hair_test_bob.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_test_bob.jpg 臉1（上右）：相似度 0.833（yaw +0.04） ⚠ 內眼角距/眼寬偏 | 待判定（gemini-3-pro-image） |
| api20 | 2026-12-01 | hair_sleekbob | hair_sleekbob_edit.txt | master.jpg | ida/hair_sleekbob.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_sleekbob.jpg 臉1（上右）：相似度 0.926（yaw +0.03） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api21 | 2026-12-01 | hair_pixie | hair_pixie_edit.txt | master.jpg | ida/hair_pixie.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_pixie.jpg 臉1（上右）：相似度 0.812（yaw +0.03） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api22 | 2026-12-01 | hair_lob | hair_lob_edit.txt | master.jpg | ida/hair_lob.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_lob.jpg 臉1（上右）：相似度 0.865（yaw +0.01） ⚠ 內眼角距/眼寬偏 | 待判定（gemini-3-pro-image） |
| api23 | 2026-12-01 | hair_longcurtain | hair_longcurtain_edit.txt | master.jpg | ida/hair_longcurtain.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_longcurtain.jpg 臉1（上右）：相似度 0.883（yaw +0.02） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api24 | 2026-12-01 | hair_longwispy | hair_longwispy_edit.txt | master.jpg | ida/hair_longwispy.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_longwispy.jpg 臉1（上右）：相似度 0.817（yaw +0.04） ⚠ 內眼角距/眼寬偏 | 待判定（gemini-3-pro-image） |
| api25 | 2026-12-01 | hair_sleekbun | hair_sleekbun_edit.txt | master.jpg | ida/hair_sleekbun.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_sleekbun.jpg 臉1（上右）：相似度 0.943（yaw +0.03） ✓ 通過 | 待判定（gemini-3-pro-image） |
| api26 | 2026-12-01 | hair_frenchbun | hair_frenchbun_edit.txt | master.jpg | ida/hair_frenchbun.jpg | /Users/hugoliang/python-workspace/data-analyze/visual/ida/hair_frenchbun.jpg 臉1（上右）：相似度 0.925（yaw +0.02） ✓ 通過 | 待判定（gemini-3-pro-image） |
