# Ida 視覺聖經（產圖用）

依據：`02_registry.md`〈外型〉〈外型細節〉（L517、L589、L606、L848、★L1074、★L1079、★L1087）。改設定時兩邊一起改。
規則：身分區塊＋氣場區塊**一字不改**原樣貼；只換造型／鏡頭區塊；prompt 不寫真人名字；每次都拿**母圖**當參考圖（不從衍生圖再衍生）。
額度：agy 產圖額度低——一次一張、每張最多重試 1–2 次，失敗先改文字（見 `ida_log.md`）。
眼尾陰影（玩家 2026/12/01）：舊母圖她左眼（影像右）眼尾外側有一塊灰褐陰影，所有衍生圖都帶到；母圖與全部照片已用 `PY visual/eye_corner.py 圖…` 修掉。新產的圖驗收時看那一角，有就跑一次（只提亮、不會壓暗；同一張不要重複跑）。
檢測：`visual/.venv/bin/python visual/face_check.py 母圖 新圖…`（ArcFace 相似度＋比例）→ 驗收清單 → 玩家看。
痣（★L1087）：**prompt 一律寫不要痣**（模型畫的痣太大太深，還會在臉頰亂長），產完再本機加：`PY visual/mole_batch.py 輸出資料夾 圖…`（正臉／3/4 自動；側臉 |yaw|>0.6 跳過、手動用 `mole.py` 的 `draw`）。規格＝右太陽穴靠髮際線（母圖座標 309,294）＋右側鼻樑下眼瞼高度（455,478），都很小很淡（T2：rx 1.8 ry 2.5 alpha 0.6；N1：rx 1.8 ry 1.8 alpha 0.6，乘臉的縮放）；被頭髮蓋住、或那一側轉到背面就不畫。左耳後只在綁頭髮、看得到耳後時手動加。母圖本身已經有痣，用母圖當參考圖產的新圖要先清掉模型照抄或多長的痣再加。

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
- 真笑（只在指定時加）：genuine smile, eyes curving, a very fine gap between the front teeth.

## 鏡頭區塊（擇一）
- 棚拍：photorealistic editorial beauty photograph, plain mid-grey seamless backdrop, large soft key light, 85mm lens, natural skin texture, minimal makeup.
- 日常：photorealistic candid photo, natural light, subtle film grain, late-1990s Paris / London.

## 玩家審美備註（2026/12/01）
- **高冷≠不高興**：閉著、平淡、微抿的嘴＝她的高冷感，要保留；不要為了「親切」把嘴角往上修。
- 眼神＝慵懶（眼皮重、看人慢、不在乎）＋仍有眼神光與一點虹膜上緣＝小松菜奈式；太睜開＝失去慵懶，太垂＝變睏。
- 混血＝甲為主（正臉偏東方、長平薄內雙的眼型），v5 那種圓眼明顯雙眼皮＝太西方。
- **笑（玩家 2026/12/01：幅度太大、真笑連魚尾紋都有）**：她的笑一律**小**——真笑也只是眼睛微微變窄、仍張著，嘴微張只露上排門牙一條邊。皮膚是 20 歲：笑的當下眼尾頂多極淡細紋、下眼皮下方只有一點軟鼓、不寫線；**prompt 不寫任何 creases／crow's feet，反而要寫 NO crow's feet、no under-eye lines、no smile lines**（模型一笑就畫成 30 幾歲）。做法：①笑嘴用 API 產，再用 `mouth_swap.py` 只把嘴貼回原臉（臉型、眼神留原圖）②幅度大就用 `face_morph.tone` 往不笑的臉收 30–50%（只收嘴；收眼睛會變假笑）③眼周紋用 `face_morph.young_eyes` 淡掉 ④加手不要丟舊圖當手勢參考（模型會整張臉照抄），只用文字。
  - **年輕的笑眼**（玩家 2026/12/01「看起來很老」）：20 歲笑起來眼睛變窄靠的是**下睫毛正下方一條平滑飽滿的臥蠶（aegyo-sal）**，上面沒紋、下面沒凹陷陰影；老的笑眼＝臥蠶上有紋、下面有淚溝陰影、眼尾刻紋。prompt 寫 smooth, plump under-eye roll (aegyo-sal)…NO lines on it and NO shadow beneath it；但寫太重模型會把眼睛畫大畫圓（韓系）→ 寧可用 v3 寫法產、再 young_eyes。
  - **嘴歪**：笑嘴貼上後用 `face_morph.sym_mouth` 把兩邊嘴角拉對稱（母圖本身左右差 2px 屬正常）。
  - **顯老的真正來源**（玩家 2026/12/01 第三次「還是顯老」）：API 一畫笑就整張皮膚變老（眼下紋、淚溝陰影、鼻翼旁笑紋），局部淡紋救不回來。**真笑的做法＝皮膚用不笑的年輕臉**：以社交微笑（#3）為底，只把眼睛的點變形成笑的眼型（眼眶點往 API 笑臉拉 0.8，瞳孔中心、眉、鼻、輪廓固定）→ `mouth_swap.py` 貼笑嘴 → `sym_mouth` → `tone` 收 20%。**大笑／擋笑**（眼睛幾乎瞇起、整張換不了）＝留 API 圖，用 `face_morph.smooth_skin`（只在眼周、分頻壓 1–4px 紋路、毛孔保留）＋`soften` 鼻翼旁兩道；範圍開到全臉會變塑膠臉（0.505），不要。
- **慌但有禮貌**（registry 弱項②：越慌儀態越完美）＝外表**更得體**，不是嚇到：慵懶眼皮收起、眼睛正常張開清醒得體地看人（**不瞪大**）＋小而標準、左右對稱的禮貌笑；破綻只有一點點（笑不到眼睛、眼神太穩）。跟社交微笑的差別＝社交微笑眼睛照舊慵懶隨意。

## 同一人門檻（ArcFace vs 母圖；玩家 2026/12/01 定）
| 用途 | 正臉 | 3/4 | 側臉 | 笑 |
|---|---|---|---|---|
| 參考圖（同場棚拍） | 0.9 | 0.75 | 0.55 | 0.75 |
| 髮型表 | 盤髮 0.9／瀏海或短髮 0.80（只修頭髮的測試圖都只有 0.833） | — | — | — |
| 正式棚拍（換造型換光） | 0.8 | 0.7 | 0.5 | 0.7 |
| 日常／情境 | 0.75 | 0.65 | 0.5 | 0.65 |
每格另用眼睛把關，分數過但不像也重來；每張最多重試 3 次，不過就停下來討論。表情表其他表情 0.85。

## 驗收清單
眼距稍寬｜眼尾平收不上揚｜極輕下三白｜鼻樑高窄直、鼻尖不翹｜嘴小、下唇豐｜膚極白｜髮黑重、髮尾微捲｜痣（只有本機加的：右太陽穴、右側鼻樑兩顆很小很淡＋左耳後，看得到時；沒有別的痣）｜不露齒（除非指定真笑）｜她左眼眼尾外側沒有灰褐陰影｜笑的時候眼下平滑、沒有淚溝陰影與魚尾紋｜氣場：清冷、眼神有吸引力
