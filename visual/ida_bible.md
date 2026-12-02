# Ida 視覺聖經（產圖用）

依據：`02_registry.md`〈外型〉〈外型細節〉（L517、L589、L606、L848、★L1074、★L1079、★L1087）。改設定時兩邊一起改。
母圖（2026-12-02 換 v8b）：`ida/master.png`＝OpenArt（Nano Banana Pro）用 `prompts/master_v8_refs.txt`（參考圖依序 05_french_bun_lower_front、88c926b6、7986a04b 街拍，原檔在 Downloads/pic）產的四張裡的第 2 張——玩家要「混血感稍微強一點」時改選它：眉骨較高、眼窩較深、眉毛壓低，眼型仍是細長薄內雙。顴骨下有陰影（玩家 12/02 看過，維持原樣不補光；鼻子、人中也試修過，玩家選維持原版）。本機只清掉模型畫的 6 顆痣、照規格補太陽穴＋鼻樑兩顆。原圖留 `ida/_raw/master_v8b_openart2.png`；之前選過的第 1 張留 `ida/_raw/master_v8_openart1.png`。舊母圖（master.jpg）與它衍生的表情表、髮型表、角度表、轉身表全部作廢（玩家 12/02 已刪，git 歷史可取回）；之後一律從新母圖重產。
★玩家 12/02 想要的方向：高級感＋厭世感；街拍 `7986a04b` 的味道（3/4 回頭、斜眼、碎髮、有血色的皮膚、陰天自然光）是目標氣質，正面棚拍只當身分基準。人中照母圖原樣、不改短（玩家 12/02 看過嘴上移 6／9／12px 三版：「都很怪，原本的反而是最正常的」；母圖鼻底到嘴縫：嘴縫到下巴＝0.583，衍生圖跟這個比，不跟 1:2 比）。
規則：身分區塊＋氣場區塊**一字不改**原樣貼；只換造型／鏡頭區塊；prompt 不寫真人名字；每次都拿**母圖**當參考圖（不從衍生圖再衍生）。
額度：agy 產圖額度低——一次一張、每張最多重試 1–2 次，失敗先改文字（見 `ida_log.md`）。
眼尾陰影（玩家 2026/12/01 指認 B 區：她左眼〔影像右〕眼尾到頭髮之間那條灰帶＋上眼皮的灰）：做法＝`corner_api.py --prompt prompts/fix_leftcorner_shadow_pass2.txt`（裁眼放大送 API、`patch_paste` big 範圍貼回，眼球留原圖），**連修到跟母圖修三次一樣乾淨**（表情大約 3–5 次），最後 `detail_restore.py 原圖 修好的圖 輸出` 把睫毛、毛孔、摺痕的清晰度從原圖補回來（多次放大縮小會把眼周磨糊，表情 #7 只剩兩成）；**半閉眼或往旁邊看的照片加 `--keep-eye`**（API 會把眼睛畫成睜開、黑眼珠往中間跑，#7 變鬥雞眼），修完一定要並排看兩隻眼的眼神；API 修到不再變、眼尾還比母圖灰時加 `--boost=1.5`（只放大亮度，#3 用過）。目標＝母圖眼尾亮度（跟臉頰比：眼皮中 -22、外眼角上 -53、眼尾外 -70）。**不要用**：`eye_corner.py`（本機拉亮度→發白亮斑、摺痕變白線）、寫「上到眉、摺痕上方」的加強版 prompt（會重畫更高的雙眼皮和更粗的睫毛）、`lid_fix.py`（整張臉送 API，只量眼皮中央，眼尾不夠乾淨）。
臥蠶太重（玩家 2026/12/02 指 #5）：`PY visual/undereye_flat.py 圖 [--k=0.85]`（本機收掉眼下鼓起與弧形陰影的起伏，平均亮度不變）；API 不太動下眼皮，不用。笑或使壞的表情下眼皮被推上來最容易重。嘴角笑紋太深：`undereye_flat.py --mouth 圖 [--k=0.9]`（只提亮暗線）。**法令紋＋嘴角外側陰影**：`fold_fill.py 圖 輸出 多邊形JSON`（範圍內整個用外圍皮膚補平、細膚質加回；範圍＝玩家圈的、照片座標）——「收幾成」的做法紋路永遠留著，玩家說「完全不行」；#5 用 fold_fill，相似度沒掉。修這類先放大＋畫座標＋畫明暗圖看清楚在哪，再動手，不要一直調強度。
檢測：`visual/.venv/bin/python visual/face_check.py 母圖 新圖…`（ArcFace 相似度＋比例）→ 驗收清單 → 玩家看。
痣（★L1087）：**prompt 一律寫不要痣**（模型畫的痣太大太深，還會在臉頰亂長），產完再本機加：`PY visual/mole_batch.py 輸出資料夾 圖…`（正臉／3/4 自動；側臉 |yaw|>0.6 跳過、手動用 `mole.py` 的 `draw`）。規格＝右太陽穴靠髮際線（母圖 master.png 座標 310,327）＋右側鼻樑下眼瞼高度（433,472），都很小很淡（T2：rx 1.8 ry 2.5 alpha 0.6；N1：rx 1.8 ry 1.8 alpha 0.6，乘臉的縮放）；被頭髮蓋住、或那一側轉到背面就不畫。左耳後只在綁頭髮、看得到耳後時手動加。母圖本身已經有痣，用母圖當參考圖產的新圖要先清掉模型照抄或多長的痣再加。

## 身分區塊（age 20, 1999）
young Eurasian woman, half Japanese and half French-English, whose face leans Japanese like her mother but is noticeably mixed on a closer look; very fair, thin porcelain skin with faint blue veins at temples; eyes a blend of grey, blue and black: dark grey irises with a cool blue-grey sheen visible in daylight and a near-black outer limbal ring, reading almost black indoors; eye sockets and brow bone slightly deeper and more sculpted than typical East Asian; long eye shape with flat, level outer corners (not upturned), slightly wide-set; very thin inner-fold double eyelids; a hint of lower scleral show when looking straight ahead; straight black natural brows, medium thickness; high, narrow, straight nose bridge starting high between the brows, small non-upturned tip (a strikingly high European bridge in profile); small mouth, thinner upper lip with defined bow, full soft lower lip, pale pink; short philtrum; small narrow oval face between fashion-editorial and beauty-campaign: defined cheekbones and jawline, cheeks slightly lean below the cheekbones but not hollow; heavy jet-black hair to mid-back, mostly straight with a slight natural wave at the ends and face-framing strands; long neck, narrow flat shoulders, long fingers; no moles on her face; height 171 cm.

## 氣場區塊
strikingly beautiful in a quiet, cool way — the kind of face strangers turn back to look at on the street; effortless, understated elegance, no glamour styling needed; languid, heavy-lidded eyes with a faint world-weary, bored-with-everything detachment (not sad, not tired, not empty) that turn clear, intense and magnetic when meeting the camera; composed, unreadable expression; an air of distance that makes her more captivating.

## 負面清單
upturned cat eyes, upturned nose, heavy makeup, thick brows, very deep-set eyes, fully Western features, brown eyes, blonde or brown hair, tan skin, hollow gaunt cheeks, runway-thin face, beauty-filter face, doll face, toothy smile, cartoon or illustration style.

## 年齡變體（只換這段）
- 20（1999，預設）：上面原文。
- 17（七年級）：slightly softer cheeks, bone structure becoming defined, languid gaze just starting.
- 13–14（三年級）：youthful softness in cheeks, clean jawline, clear steady gaze (no languid look), no makeup.

## 造型區塊（擇一）
- 法式低盤髮：low loose French chignon, a few wavy strands falling free, plain black hair clip tucked in the bun.
- 放下：hair down, combed smooth, a plain black hair clip on the left side.
- 盛裝：hair fully swept up in an elegant high updo.
- 騎馬：tight low bun.
- 色盤：black, white, ivory, charcoal, navy, with dark brown / deep bronze accents；1998–99 一身黑。
- 真笑（只在指定時加）：a small, relaxed smile that lives in the mouth and a softening of the eyes; cheeks stay relaxed and smooth (do not bunch or bulge), lower eyelids stay where they are; lips parted showing only the lower edges of the upper front teeth, chin dipped.（全文見 `prompts/expr_04_truesmile_v6.txt`）

## 鏡頭區塊（擇一）
- 棚拍：photorealistic editorial beauty photograph, plain mid-grey seamless backdrop, large soft key light, 85mm lens, natural skin texture, minimal makeup.
- 日常：photorealistic candid photo, natural light, subtle film grain, late-1990s Paris / London.

## 玩家審美備註（2026/12/01）
- **高冷≠不高興**：閉著、平淡、微抿的嘴＝她的高冷感，要保留；不要為了「親切」把嘴角往上修。
- 眼神＝慵懶（眼皮重、看人慢、不在乎）＋仍有眼神光與一點虹膜上緣＝小松菜奈式；太睜開＝失去慵懶，太垂＝變睏。
- 混血＝甲為主（正臉偏東方、長平薄內雙的眼型），v5 那種圓眼明顯雙眼皮＝太西方。
- **表情的做法（玩家 2026/12/01 第四次「超不自然」後定）**：
  - **一律拿母圖當唯一參考、讓 API 一次畫完整張臉**；本機只做痣，必要時眼周輕度 `face_morph.smooth_skin`（k≤0.6、只在眼周）。**不再拼部位**（貼嘴、貼眼周、變形五官、從衍生圖再衍生）——拼出來的臉頰不會跟著笑，像貼上去的。
  - **允許一點頭部與眼神的動作**（下巴微收、頭微歪、眼睛往旁邊看）；全部正面直視＝證件照換表情，不自然。構圖、光、衣服不變。
  - ~~笑的時候臉頰會變圓鼓~~（12/01 寫的，12/02 玩家改：笑肌太明顯顯老）→ 臉頰照參考圖放鬆，不鼓也不凹；prompt 寫 smooth, plump skin of a twenty-year-old、NO crow's feet、no lines or hollows under the eyes；不要寫任何 creases。
  - **她的笑一律小**；判斷先看自然，笑的相似度底線 0.70（不用變形去追分數）。笑越用力模型越會畫紋路與笑肌（法令紋、眼尾、眼下、太陽穴、臉側陰影）。**prompt 不寫推蘋果肌、推下眼皮**（12/02 玩家「笑肌太明顯、笑太認真」）：笑只在嘴與眼神，臉頰照參考圖放鬆平滑，光照參考圖一樣柔、低反差（`expr_04_truesmile_v6`、`expr_10_politepanic_v4`、`expr_11_holdlaugh_v8`）。產完一律跑 `expr_soften.py 圖 輸出 0.15`：母圖變形對齊成「她不笑時的明暗」，整張臉只收掉比母圖多出來的起伏、細紋剪到母圖毛孔程度（不是圈一塊補一塊——`fold_fill` 在笑臉上會變色塊，被打回）；**手在臉前要 `--keep` 圈起來**（不圈手會變半透明）；會剪淡痣，所以先修再跑 `mole_batch`。臥蠶再跑 `undereye_flat.py --k=0.85`。順序：眼尾 corner_api → detail_restore → expr_soften → undereye_flat → mole_batch。
  - **擋笑＝忍笑**：不該笑的場合忍不住，嘴抿著、一隻手的手背指節輕擋嘴、頭低一點往旁邊看，笑只在眼睛和臉頰（`prompts/expr_11_holdlaugh_v8.txt`：笑只在眼睛與抿著的嘴、臉頰不推、光照參考圖——v6 笑得開會畫紋路，v7 仍推蘋果肌）。不是大笑——大笑的幅度會帶出整臉紋路。
- **慌但有禮貌**（registry 弱項②：越慌儀態越完美）＝**用力的完美禮貌笑**：慵懶眼皮收起、眼睛正常張開清醒穩定（**不瞪大**）、閉嘴微笑左右對稱、嘴唇有點緊、笑不到眼睛、頭很正、脖子有點繃（`prompts/expr_10_politepanic_v4.txt`：只有嘴角動、臉頰不推）。跟社交微笑（#3，眼睛照舊慵懶、隨口的笑）差在一個隨便、一個用力。

## 同一人門檻（ArcFace vs 母圖；玩家 2026/12/01 定）
| 用途 | 正臉 | 3/4 | 側臉 | 笑 |
|---|---|---|---|---|
| 參考圖（同場棚拍） | 0.9 | 0.75 | 0.55 | 0.75 |
| 髮型表 | 盤髮 0.9／瀏海或短髮 0.80（只修頭髮的測試圖都只有 0.833） | — | — | — |
| 正式棚拍（換造型換光） | 0.8 | 0.7 | 0.5 | 0.7 |
| 日常／情境 | 0.75 | 0.65 | 0.5 | 0.65 |
每格另用眼睛把關，分數過但不像也重來；每張最多重試 3 次，不過就停下來討論。表情表其他表情 0.85；表情表的笑（3／4／10／11）0.70（玩家 2026/12/01）。

## 驗收清單
眼距稍寬｜眼尾平收不上揚｜極輕下三白｜鼻樑高窄直、鼻尖不翹｜嘴小、下唇豐｜膚極白｜髮黑重、髮尾微捲｜痣（只有本機加的：右太陽穴、右側鼻樑兩顆很小很淡＋左耳後，看得到時；沒有別的痣）｜不露齒（除非指定真笑）｜她左眼眼尾外側沒有灰褐陰影｜笑的時候眼下平滑、沒有淚溝陰影與魚尾紋｜氣場：清冷、眼神有吸引力
