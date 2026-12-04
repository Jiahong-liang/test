# Ida 視覺聖經（產圖用）

依據：`02_registry.md`〈外型〉〈外型細節〉（L517、L589、L606、L848、★L1074、★L1079、★L1087）。改設定時兩邊一起改。
母圖（2026-12-02 換 v8b）：`ida/master.png`＝OpenArt（Nano Banana Pro）用 `prompts/master_v8_refs.txt`（參考圖依序 05_french_bun_lower_front、88c926b6、7986a04b 街拍，原檔在 Downloads/pic）產的四張裡的第 2 張——玩家要「混血感稍微強一點」時改選它：眉骨較高、眼窩較深、眉毛壓低，眼型仍是細長薄內雙。顴骨下有陰影（玩家 12/02 看過，維持原樣不補光；鼻子、人中也試修過，玩家選維持原版）。本機只清掉模型畫的 6 顆痣、照規格補太陽穴＋鼻樑兩顆。原圖留 `ida/_raw/master_v8b_openart2.png`；之前選過的第 1 張留 `ida/_raw/master_v8_openart1.png`。舊母圖（master.jpg）與它衍生的表情表、髮型表、角度表、轉身表全部作廢（玩家 12/02 已刪，git 歷史可取回）；之後一律從新母圖重產。
★12/03 定案：v8b 下半臉窄、顴骨下有陰影＝爸爸那邊的骨架＋高級感的來源，**不修**（本機加寬、edit、從頭重產都試過，見 ida_log 12/03）。正面棚拍＋長髮直垂是最不討好的組合，看起來會長；3/4、瀏海、自然光下沒問題。街拍正式檔：`ida/v10_街拍_長髮.png`、`v10_街拍_A1_1.png`、`v10_街拍_A1_2.png`、`v10_街拍_D1.png`（prompt：`prompts/v10_街拍_*.txt`）。**代表氣質圖＝`ida/v10_街拍_A1_1.png`**。★12/03 v10 全部正式檔（街拍 4 張＋表情 3 張）已本機調色（`tone_adjust.py flush,porcelain:0.5`：凍紅淡化＋膚色往瓷白半強度，讓外景更像 20 歲、更貼棚拍；柔光 soft 會抹平骨架，不用）；原圖留 `ida/_raw/v10_tone/*_原圖.png`。**之後新產的外景／表情一律最後跑同一組調色**，整組膚色才一致。**痣 12/03 已處理**：A1_1、A1_2、07_1、07_2 清掉模型照抄的粉紅鼻樑點、照規格畫鼻樑痣；D1 清下巴多出來的一顆；太陽穴七張都不畫（被瀏海蓋住，或換算位置落在頭髮／背景上——長髮、07_1 自動判斷曾誤畫，放大才發現）；長髮、D1、08 鼻樑在背光側不畫。**mole_batch 的自動判斷在外景不可靠**（逆光髮絲會被當成皮膚、粉紅色的模型痣抓不到），一律放大看每一顆。表情正式檔（1999 巴黎外景、A1 鮑伯）：`ida/v10_表情_05_小真笑.png`（12/03 救回，不收紋）、`v10_表情_07_使壞_2.png`（眼珠改色＋`expr_soften` 收法令紋；07_1 撤下）、`v10_表情_08_嘴硬.png`（眼珠改色＋腮紅淡化＋清紅點）。05 小真笑 12/03 跟棚拍 A1 比後撤下（臉頰推最多、跟 07_1 同底圖幾乎重複），待重產（底圖改 A1_2、笑再小）；01 放空、02 專注、04 慌但有禮未過。**D1 髮型一律加身分鎖句**（She IS the woman in image 1… do not replace her with a more Western-looking model；`prompts/v10_街拍_D1b.txt`）——12/02 角度表、12/03 街拍都出過換臉。
★玩家 12/02 想要的方向：高級感＋厭世感；街拍 `7986a04b` 的味道（3/4 回頭、斜眼、碎髮、有血色的皮膚、陰天自然光）是目標氣質，正面棚拍只當身分基準。人中照母圖原樣、不改短（玩家 12/02 看過嘴上移 6／9／12px 三版：「都很怪，原本的反而是最正常的」；母圖鼻底到嘴縫：嘴縫到下巴＝0.583，衍生圖跟這個比，不跟 1:2 比）。
★12/05 v12 外拍正式檔放 `ida/v12/外拍/`（清單與做法見 `ida/外拍清單.md`〈正式檔〉）：`長髮_巴黎石板街.png`（玩家指定原圖、本機換臉精修＋tone_adjust；12/05 換成 v2：來源 A1 正面＋3/4朝左，正面、側面都像）。
規則：身分區塊＋氣場區塊**一字不改**原樣貼；只換造型／鏡頭區塊；prompt 不寫真人名字；每次都拿**母圖**當參考圖（不從衍生圖再衍生）。
額度：agy 產圖額度低——一次一張、每張最多重試 1–2 次，失敗先改文字（見 `ida_log.md`）。
眼尾陰影（玩家 2026/12/01 指認 B 區：她左眼〔影像右〕眼尾到頭髮之間那條灰帶＋上眼皮的灰）：做法＝`corner_api.py --prompt prompts/fix_leftcorner_shadow_pass2.txt`（裁眼放大送 API、`patch_paste` big 範圍貼回，眼球留原圖），**連修到跟母圖修三次一樣乾淨**（表情大約 3–5 次），最後 `detail_restore.py 原圖 修好的圖 輸出` 把睫毛、毛孔、摺痕的清晰度從原圖補回來（多次放大縮小會把眼周磨糊，表情 #7 只剩兩成）；**半閉眼或往旁邊看的照片加 `--keep-eye`**（API 會把眼睛畫成睜開、黑眼珠往中間跑，#7 變鬥雞眼），修完一定要並排看兩隻眼的眼神；API 修到不再變、眼尾還比母圖灰時加 `--boost=1.5`（只放大亮度，#3 用過）。目標＝母圖眼尾亮度（跟臉頰比：眼皮中 -22、外眼角上 -53、眼尾外 -70）。**不要用**：`eye_corner.py`（本機拉亮度→發白亮斑、摺痕變白線）、寫「上到眉、摺痕上方」的加強版 prompt（會重畫更高的雙眼皮和更粗的睫毛）、`lid_fix.py`（整張臉送 API，只量眼皮中央，眼尾不夠乾淨）。
臥蠶太重（玩家 2026/12/02 指 #5）：`PY visual/undereye_flat.py 圖 [--k=0.85]`（本機收掉眼下鼓起與弧形陰影的起伏，平均亮度不變）；API 不太動下眼皮，不用。笑或使壞的表情下眼皮被推上來最容易重。嘴角笑紋太深：`undereye_flat.py --mouth 圖 [--k=0.9]`（只提亮暗線）。**法令紋＋嘴角外側陰影**：`fold_fill.py 圖 輸出 多邊形JSON`（範圍內整個用外圍皮膚補平、細膚質加回；範圍＝玩家圈的、照片座標）——「收幾成」的做法紋路永遠留著，玩家說「完全不行」；#5 用 fold_fill，相似度沒掉。修這類先放大＋畫座標＋畫明暗圖看清楚在哪，再動手，不要一直調強度。
檢測：`visual/.venv/bin/python visual/face_check.py 母圖 新圖…`（Windows：`visual/.venv/Scripts/python.exe -X utf8`；v12 驗收數字用 `visual/new_check.py --base ida/master_v12.png [--ref 參考圖] 新圖…`）（ArcFace 相似度＋比例）→ 驗收清單 → 玩家看。
痣（★L1087）：**prompt 一律寫不要痣**（模型畫的痣太大太深，還會在臉頰亂長），產完再本機加：`PY visual/mole_batch.py 輸出資料夾 圖…`（正臉／3/4 自動；側臉 |yaw|>0.6 跳過、手動用 `mole.py` 的 `draw`）。規格＝右太陽穴靠髮際線（母圖 master.png 座標 310,327）＋右側鼻樑下眼瞼高度（433,472），都很小很淡（T2：rx 1.8 ry 2.5 alpha 0.6；N1：rx 1.8 ry 1.8 alpha 0.6，乘臉的縮放）；被頭髮蓋住、或那一側轉到背面就不畫。左耳後只在綁頭髮、看得到耳後時手動加。母圖本身已經有痣，用母圖當參考圖產的新圖要先清掉模型照抄或多長的痣再加。

## ★★★ v12 定案（2026/12/03 晚；優先於下面「新版重產計畫」）
- **母圖＝`ida/master_v12.png`**（舊母圖 `_old_v10/master.png` 輕度年輕化，`prompts/v12/中和_乙_輕年輕化.txt`；OpenArt id `8nenYstkzTJEZFwydp1T`）。vs 舊母圖 0.96、vs v11 0.74。玩家：「原本的就很好了」——**不做本機去累／提亮／收下顎**（`ida/_raw/v12/` 試過都不採用）。
- **作廢**：下面計畫裡的基準「中」、`master_v11`、v11 驗收表（v11 系列全在 `ida/_raw/_v11作廢/`）。產圖項目照 `ida/產圖清單.md`。
- **氣質（玩家 12/03 晚定）**：平常＝高冷＋高級感＋有特色就好；甜只在笑的時候出現（小真笑）。不為了「冷六甜四」改臉或改沒表情的樣子；嘴角微勾維持現在的寫法（偏「想到什麼但不說」）。
- **瀏海寫法（12/03 晚，B2 起用）**：A1 寫「wispy see-through bangs of separated strands」被畫成一縷縷垂到眼睛、像濕髮、扣高級感。改寫：「soft, light, airy see-through bangs that rest on her brows, fine and feathery, never covering her eyes; clean and well-kept, not stringy, wet-looking or clumped into strands」；Avoid 加「stringy or wet-looking bangs, bangs over the eyes」。
- **方向**：保留辨識度（窄臉、顴骨下淡陰影、慵懶厚眼皮、低平眉、高直鼻樑、灰藍眼）＝別往平均臉推；年輕感交給髮型（瀏海）和正面平光，不改骨架。乾淨正面棚拍做 AI edit 幾乎不動骨架＝別花點數走那條。
- **prompt**：身分區塊＋氣場區塊原樣貼（第 43、46 行），加鼻子句「a straight, slender nose with a high bridge and good length; a small, softly rounded tip that points straight forward — neither turned up nor hanging down. Never hooked, humped, drooping or upturned.」；角度表成對角度用「同一排互相對看」。
- **v12 驗收標準**（取代下面的表）：

| 項目 | 過關 | 不過 |
|---|---|---|
| 同一人 vs master_v12 | **單張**：正面 ≥0.80（盤髮 ≥0.85；**從已定稿沒表情 edit 換髮型的**：vs master ≥0.80 且 vs 來源圖 ≥0.90——上限就是來源圖的分數，12/03 C4 玩家定）、抬頭單張 ≥0.55。**角度表（每格只有 1024 px，分數本來就低；換人時是 0.29–0.33）**：正面 ≥0.75、3/4 ≥0.60、回頭 ≥0.60、低頭 ≥0.65、**抬頭 ≥0.55**、側臉 ≥0.45（12/03 B2 校正，玩家定；抬頭 12/03 C4 改：頭真的抬起來臉會被壓扁，平視的假抬頭反而 0.82，0.65 會獎勵沒抬頭）＋放大看眼鼻下巴 | 重產 |
| 辨識度沒被磨掉（棚拍） | 頰凹 master ×0.80–1.20（**雙向**：太平＝變平均臉、太深＝變老）；臉寬 ±5% | 重產 |
| 眼神 | 眼開 −10%～+8%；慵懶不累（低頭、笑不量眼開：低頭 −58% 是往下看、笑是下眼皮推上）。眼開會被瀏海／眉毛影響（12/03 補瀏海實測：眼睛像素沒動，眼開差 5%），只當參考 | 重產 |
| 眼珠 | 虹膜 b ≤ +3 | `iris_recolor.py` |
| 年齡估計 | 沒表情 ≤ master +3。**年齡會被瀏海影響**（12/03 同一張只換瀏海就 +2.0），笑只跟**瀏海一樣的同髮型沒表情**比 | 放大找原因 |
| 笑（★12/03 B2 校正，玩家定；取代 A1 v11 的嘴寬門檻） | **數字只擋災難**：微勾 vs master ≥0.65、年齡 vs 同髮型沒表情 ≤ +3；小真笑 vs master ≥0.60、年齡 ≤ +4；都不露牙。**嘴寬只記錄不當門檻**（模型改笑一定拉寬 +18–28%；量測誤差約 ±3%：A1 定稿重量 微勾 +14.7%、小真笑 +24.9%）。**主要靠看**：①臉頰沒被推圓推鼓 ②嘴角／鼻翼旁沒深摺 ③眼睛沒瞇成一條線 ④（小真笑）眼睛有笑意，不是只有嘴在笑；最後玩家看是不是她、像不像 20 歲。笑臉不量頰凹 | 重產／問玩家 |
| 髮型一致（★12/03 新增） | 同一款的每張、每格：瀏海有無、長度、分線跟同髮型沒表情一致（數字過了也要看：B2 乙 v1、小真笑 v2 都是數字過、瀏海不見） | 重產 |
| 角度對（★12/03 新增） | 逐格看：抬頭看得到下巴底、低頭眼往下、3/4 約 30–45°、側臉全側、上排互相對看（工具不量上下角度，只能看；B2 乙 v2 抬頭格平視是玩家抓到的） | 重產該格（可單張產再貼回） |
| 本機修圖接縫（★12/03 新增） | 貼圖／合成／液化處放大看：接縫、模糊帶、重影、雙眉；結果寫進 log、交玩家判斷 | 改遮罩重做 |
| 鼻子 | 3/4、側臉放大看：直、不勾、不翹、不短 | 重產 |

看：灰藍眼、高直鼻樑、眉骨、細長厚眼皮都在；原尺寸自然；髮型對、空氣瀏海不變厚；痣照規格（模型畫的清掉）；角度格左右不重複、同一人；**定稿一律存 PNG**（mole_batch、expr_warp 12/03 已改成寫真 PNG）。同一張重產最多 2 次，再不過停下來討論。

## ★★新版 Ida（年輕版）重產計畫（2026/12/03 玩家定；以下優先於本檔其他舊規則）
**基準＝`ida/_raw/alt/r5/變年輕_edit_中.png`（「中」）**：對照組 alt_0 用 `prompts/alt/r5/edit_變年輕_中.txt` 改出來——頰凹淡、下顎柔、眉稍高、眼稍睜開；灰藍眼、鼻樑、眉骨、細長內雙都保留。玩家 12/03：原本 Ida 不夠大眾的原因＝「太成熟＋臉太長太窄」；實測臉其實不長（眼到下巴、臉寬跟一般臉差 <5%），顯長顯老主要是**顴骨下陰影（2.3 倍）＋眼皮厚眼睛細＋眉低平＋中分長髮**。**舊規則作廢**：第 5 行「頰凹＝高級感、不修」、第 96 行「棚拍 A1＝窄臉顴骨下微凹」都改以「中」為準（頰飽滿、下顎柔）。另一版新臉（純文字、Seedream、融合）都試過不合格，見 ida_log 12/03。
- **第 0 步 新母圖**：甲＝舊母圖套「中」的修圖（`prompts/alt/r5/master_甲_edit.txt`）；乙＝「中」當參考產正面棚拍（`master_乙_from中.txt`）；兩張跟「中」並排挑一張 → 再補一張新 A1 正面（取代 `v9_05_A1` 當外景／表情身分參考）。
- **★新母圖定案（12/03）＝`ida/master_v11.png`**（①乙修正：「中」→正面棚拍、正面平光、瓷白、A1 鮑伯＋空氣瀏海；`prompts/alt/r5/master_1_乙修正.txt`；OpenArt 原圖 id `GejqVBgfafjtbGpAi2sg`，本機只清了頰上 5 顆模型小點，右鼻樑那顆剛好在痣規格位置、保留）。vs 中 0.77；放進同一個巴黎鏡頭 vs 中 0.78（`ida/_raw/new/master_1_巴黎驗證.png`）。眼開度 0.340＝跟「中」一樣。舊母圖 `master.png` 新版全部過關前先留著。之後參考圖一律放 master_v11（OpenArt 用原圖 id）。
- **慵懶（玩家 12/03「可以再慵懶一點」）**：不改母圖眼睛，改在每張 prompt 的氣場加「a slightly languid gaze — upper lids resting softly on the top edge of the irises, unhurried and calm, never tired or sleepy」；驗收眼開度上限收緊為 **母圖 +8%**（太睜大、洋娃娃就打回），下限維持 −10%。
- **資料夾（12/03 整理）**：`ida/` 上層只放現行版——`master_v11.png`＋`v11/<髮型>/`（定稿，乾淨檔名）；舊母圖、v9、v10 全搬 `ida/_old_v10/`（本檔與 log 舊路徑 `ida/master.png`、`ida/v9_*`、`ida/v10_*` 一律改看 `_old_v10/`）；試產、失敗、中間檔留 `ida/_raw/`（log 路徑照舊有效）。
- **鼻子（玩家 12/03「鼻子都太勾了」）**：勾感出在 3/4（鼻樑近鼻頭微凸＋鼻頭垂過鼻翼），正面看不出。改母圖鼻子效果很小（`ida/_raw/new/master_鼻子_輕／中.png` 不採用），**每張 prompt 加鼻子規格句**就有效（`鼻驗_甲_v11.png`）：「a straight, slender nose with a high bridge and a small, softly rounded tip turned very slightly up — the line of the bridge runs straight from between the brows to the tip with no bump, and the tip does not hang below the nostrils. Never hooked, humped or drooping.」Avoid 加 hooked/aquiline nose, bump on the bridge, drooping nose tip。**鼻子驗收看 3/4**。
- **方向詞不可靠**：「nose points toward the left/right side」同一句兩次朝相反方向＝角度表成對角度改寫「同一排兩張臉互相對看（face each other across the centre gutter）」，不靠 left/right。
- **髮型 12 款**（全部空氣瀏海，E3 除外）：A1 法式鮑伯、B2 長髮、C4 低髻、D1 慵懶中低盤髮（加身分鎖句；12/03 由低改中低：髻在後腦中段、約耳朵高度，不掛到後頸，跟 C4 分開）、D2 鯊魚夾、D5 鬆散中高丸子（12/03 由高改中高：頭頂偏後、頭頂與耳朵之間，不頂在正上方）、E1 半紮公主頭、E2 鎖骨長髮、E3 長髮波浪側分（**無瀏海**）、E4 齊耳短髮、E5 法式扭轉髻、E6 半紮丸子。
- **每款產**：髮型表＝正面棚拍單張 ×3 表情（沒表情 → 嘴角微勾、小真笑用 edit 從沒表情改，先場景後表情）；角度表＝**3×3 一張 4K**、只做沒表情：正面／左 3/4／右 3/4／左側／右側／背面／回頭／低頭／抬頭。
- **參考圖**：舊 6 款＝新母圖（臉）＋舊 v9 同款髮型（只看頭髮）；新 6 款＝新母圖＋文字描述髮型。
- **順序**：新母圖 → **A1 試產**（單張、角度表、兩種笑；用結果校正門檻）→ 其餘 11 款每批 3–4 款，每批驗收完再送下一批。
- **點數**：約 2,500（母圖 80＋髮型表 36×40＋角度表 12×80），含重產估 3,200。
- **舊圖**：新版過關後，舊母圖、v9、v10 全部搬 `ida/_old_v10/`。

### 新版驗收標準（三層：工具量 → 我放大＋原尺寸看 → 玩家拍板；每一張都要看過）
| 項目 | 量法 | 過關 | 不過 |
|---|---|---|---|
| 同一人 | ArcFace vs 新母圖 | 正面單張 瀏海／短髮 ≥0.80、盤髮 ≥0.85；笑 ≥0.70；角度表 正面／3/4 格 ≥0.70、側臉格 ≥0.50 | 重產 |
| 像「中」 | ArcFace vs 中 | ≥0.60（中是 3/4 外景） | 放大看＋問玩家 |
| 臉頰沒凹回去（**只用在棚拍**） | 顴骨下 vs 顴骨高處亮度差 | ≤ 新母圖 ×1.15 | 重產 |
| 臉型（**只用在棚拍**） | 臉寬 ÷ 兩眼距離 | 新母圖 ±5% | 重產 |
| 眼神不累／不變圓 | 眼高 ÷ 眼寬 | 不低於新母圖 −10%（−5～−10% 放大看）；不高於 **+8%**（12/03 改，原 +15%） | 重產 |
| 眼珠 | 虹膜 LAB b | ≤ +3 | 本機 `iris_recolor.py` |
| 沒變老 | genderage 年齡估計（相對值） | ≤ 新母圖 +3 | 放大找原因：紋路本機收、骨感重產 |
看：混血三要素（灰藍眼、鼻樑、眉骨）都在；原尺寸自然；笑不能有法令紋魚尾紋、嘴不變寬；髮型符合、空氣瀏海不變厚齊瀏海；鼻樑痣只在右邊（模型多畫的清掉再照規格補）；角度表 9 格同一人、左右不畫反、背面／回頭格髮型一致、沒有多出來的耳朵手頭髮。玩家必打回 4 條：不像「中」、混血感不見、臉頰凹回去、眼神又厭世又累。
不過關：本機能修（眼珠、痣、膚色、輕微紋路）就修；要重產的同一張最多 2 次，2 次不過停下來討論。**門檻是 12/03 依當天實測估的，只有相似度用真人照校準過**；頰凹／眼開度／臉寬／年齡沒用真人量過，A1 試產後校正，玩家日後提供真人一組照片時再改成真人範圍。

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

## ★下次產表情的順序（2026/12/03 玩家定，同日改版加「眼神」；下次從這裡繼續，做完一格改狀態）
按依賴與風險排：前一張是後一張的底圖，前一張不過就不往下花點數。OpenArt 並行上限 4。

| 批 | 表情 | 底圖 | 寫法 | 風險 | 狀態 |
|---|---|---|---|---|---|
| 0（本機） | 現有正式檔眼神提亮 | A1_1、D1、08 | 眼珠加一點自然反光、虹膜外圈微提亮，不動眼皮（`eye_bright.py`，`_raw/v10_eye/`） | 低 | ✗ 12/03 試過效果很小：眼睛暗是**眼皮蓋住上 1/3 虹膜＋光從上方來**，不是亮度問題；正式檔不換。要亮只能靠第 1 批抬眼、第 4 批窗光 |
| 1 | **① 嘴角微勾、不露齒** | 街拍 A1_2 | 快要笑了：嘴角微上、臉頰不動，像想到有趣的事但不說（自然度參考 `ida/_raw/ref/04b_放鬆微笑_參考.png`：笑得自然，但眼型變圓、不能收） | 低 | 待產 |
| 1 | **01 放空** | 街拍 A1_1 | 只改眼神：視線失焦、看向遠處，臉不動 | 低 | 待產 |
| 1 | **02 專注** | 街拍 A1_2 | 只改眼神：平視盯著旁邊某樣東西，**眼珠要露出來**（舊版往下看無法驗收） | 低 | 待產 |
| 1 | **★抬眼看你** | 街拍 A1_1 | 從慵懶突然抬眼對上你（＝氣場句「languid… turn clear, intense and magnetic when meeting the camera」）。參考圖**加棚拍 A1 正面**（證明這張臉睜眼成立）；眼皮只抬到露出完整眼珠，眼型維持細長、不變圓不瞪大 | **中**（抬眼皮＝眼型最容易跑掉的地方） | 待產 |
| 2 | **② 笑在眼睛（smize）** | ① | 嘴照 ①，只改眼睛：下眼皮微提、眼神變軟 | 低～中 | 等 ① |
| 2 | **③ 低頭／轉開笑** | ① | 被逗到時不看鏡頭，往下或往旁邊，頭髮擋一點；眼神變軟、嘴閉或微開 | 中 | 等 ① |
| 2 | **04 慌但有禮** | ① | 閉嘴、左右對稱、嘴唇有點緊、笑不到眼睛；慵懶眼皮收起、眼睛清醒但**不瞪大**（舊 04b 眼睛變圓不過） | 中 | 等 ① |
| 3 | **⑤ 真的大笑（反差）** | ③ | 露齒、瞇眼、孩子氣；用遮擋（手背擋嘴、頭髮蓋半邊、轉側臉）＋抓拍感（一點動態模糊、焦點略偏）。劇情裡留給很重要的一刻 | 高，預估 3–5 次 | 等 ③ |
| 4（再說） | 窗邊正面光新場景 | 重產場景 | 唯一能讓灰藍眼珠真正透出來的光；要產新底圖＝換人風險回來，玩家決定做不做 | 中～高 | 未定 |
| — | ④ 不對稱的笑 | — | 一邊嘴角上揚、帶點壞 | — | ✓ `v10_表情_07_使壞_2`（07_1 12/03 撤下：做出來的笑、不自然） |
| — | 05 小真笑 | — | 回頭對熟人真心笑（偏暖，是她很少給的那一面，不是平常的樣子） | — | ✓ `v10_表情_05_小真笑`（＝05b 救回：改色＋**半收紋 k=0.4**＋調色＋痣。12/03 年齡估計：不收 29／k0.6 26.7／k0.4 25（＝跟底圖 A1_1 同）／k0.15 24 但像修過；整張看四版分不出差別，差在臉部特寫。其他強度留 `_raw/v10_05/`） |
| — | 08 嘴硬 | — | — | — | ✓ `v10_表情_08_嘴硬` |

- **眼神原則**：她平常眼皮重、室內眼珠近黑＝設定；**眼神清亮是特別時刻**（對上你視線那一刻），不是每張都要亮。
- **換光不能用 edit 做**（edit 只改表情；換光＝整張重畫）；眉骨深＋陰天頂光＝眼睛在陰影裡是物理，不是錯。
- **停損**：① 試兩次都不過就停下來討論，不往下花點數（②③04 都靠它）。
- **點數**：第 1 批 160（4 張）＋重試，全部約 400–640 點；送之前報點數、等玩家同意。
- **共同做法**：先場景後表情（edit 只改表情，一次只改一點）；參考圖＝底圖＋棚拍 A1（`v9_05_A1`）＋母圖；prompt 加鎖眼珠色、眼型、嘴寬、臉頰（參考 `prompts/v10_expr/07b_使壞_edit.txt`）。產完照〈驗收清單〉嚴格驗 → `iris_recolor.py`（眼珠偏暖時）→ 笑的才跑 `expr_soften.py`（側臉、冷臉不要跑，08 試過會抹平）→ `tone_adjust.py 圖 輸出 flush,porcelain:0.5` → 痣（逐顆放大看）。
- ⑤ 眼睛瞇到看不到時改驗鼻樑、眉、下顎、髮際線，門檻用笑的 0.70。

## 同一人門檻（ArcFace vs 母圖；玩家 2026/12/01 定）
| 用途 | 正臉 | 3/4 | 側臉 | 笑 |
|---|---|---|---|---|
| 參考圖（同場棚拍） | 0.9 | 0.75 | 0.55 | 0.75 |
| 髮型表 | 盤髮 0.9／瀏海或短髮 0.80（只修頭髮的測試圖都只有 0.833） | — | — | — |
| 正式棚拍（換造型換光） | 0.8 | 0.7 | 0.5 | 0.7 |
| 日常／情境 | 0.75 | 0.65 | 0.5 | 0.65 |
每格另用眼睛把關，分數過但不像也重來；每張最多重試 3 次，不過就停下來討論。表情表其他表情 0.85；表情表的笑（3／4／10／11）0.70（玩家 2026/12/01）。

## 驗收清單
★**嚴格同一人驗收（2026/12/03 定）**：ArcFace 分數過、全身看起來像都**不算過**——12/03 表情 07、08 分數 0.63／0.64、全圖像她，放大後眼珠是榛色、07 眼睛變圓臉變肉。每張新圖一律：
1. **放大並排**：眉眼、鼻、嘴三條裁切＋大頭並排，跟母圖、同髮型棚拍（A1＝`v9_05_A1`、`v9_13_角度A1` 的 3/4 與側面格）、同角度街拍比。街拍本身 vs 棚拍約 0.64–0.71，改表情再掉超過 0.1 就要特別看。
2. **眼珠色實測**：眼睛範圍內中間亮度那段的 LAB b 值，母圖／A1_1 為 −1～−2（冷）；**> +3 就是偏棕／榛／綠＝不過**（可本機改色救）。
3. **眼型**：長、平、眼皮重、薄內雙；變圓、睜大、雙眼皮變明顯＝不過（本機救不了）。
4. **下半臉**：臉頰、下巴不能變肉變短（不笑時）。★（12/03 修正）**笑的正常變形不算不像**：臉頰被推起、嘴變寬、淺淺的笑紋是真人笑都會有的，身分看骨架、鼻、眉、眼型與眼珠色；收紋（`expr_soften.py`）只在紋路明顯到顯老時用，會掉分、會像修過（05b 0.535→0.453）。
6. ★（12/03 加）**正常大小也要看一次自然度**：放大驗身分，原尺寸驗自然。12/03 放大驗把 05b 錯刷掉、留下較做作的 07_1，玩家用手機看才抓到。嘴寬只在不笑時比；笑的表情嘴自然會寬 10–20%（12/03 量：05b +19%、07b +13～16%），不當不過，但要看唇形（上唇薄、下唇豐）。
5. 眼睛看不到（往下看、閉眼）＝**無法確認，不收**。
7. ★（12/04 加）**瀏海**：側分斜瀏海左右不對稱，角度表左右格本來就不同——驗「分線那邊固定、不左右對調」。法式瀏海＝額頭段落在眉上、眉毛看得到、兩側留長弧度（12/04 v3 定義；v2 蓋眉成片＝做錯成 Birkin），門檻照一般 vs 母圖 ≥0.80；瀏海不准蓋眼睛。右太陽穴痣被八字／斜瀏海蓋住就不畫（照痣規格）。
- **本機可救**：眼珠色 `PY visual/iris_recolor.py 圖 輸出 [b=125.5] [環亮度=1.12]`（不花點，12/03 05b／07b／08 用過）、腮紅成塊（往臉中位色拉）。**救不了**：眼型、臉寬——不要用變形硬修（12/03「越弄越怪」）。
- ★**外景、街拍、表情一律加棚拍 A1 當身分參考（2026/12/03 定）**：只放母圖時，外景會越產越軟（臉頰變肉、下顎變圓、膚色偏暖；12/03 07 系列 vs 棚A1 只剩 0.60）。參考圖固定放 `ida/v9_05_A1.png`（OpenArt 上傳 id `fRfuYDB3iyTmXvitRVSb`）＋母圖，prompt 寫明「棚拍那張是她的骨架：窄臉、顴骨下微凹、下顎線清楚、瓷白膚色；外景光線可以不同，骨架不能變」。**非 A1 髮型時**（D1、長髮）同樣放，但要寫「棚拍那張只看臉、不照它的頭髮」，不然模型會把頭髮改成鮑伯。光線、天冷泛紅、笑推臉頰造成的差異是合理的；**下顎骨形與眼珠色不能因為外景而變**。
- **笑／放鬆的表情一律「先場景後表情」**：底圖＝已過關的街拍＋母圖當身分參考，edit 只改表情，prompt 加鎖眼珠色、眼型、嘴寬、臉頰（`prompts/v10_expr/07b_使壞_edit.txt`）。直接從母圖產笑臉會換人（12/03 04、05 相似度 0.11）。冷臉、使壞直接產身分還在，但眼珠一樣會飄，照上面驗。

眼距稍寬｜眼尾平收不上揚｜極輕下三白｜鼻樑高窄直、鼻尖不翹｜嘴小、下唇豐｜膚極白｜髮黑重、髮尾微捲｜痣（只有本機加的：右太陽穴、右側鼻樑兩顆很小很淡＋左耳後，看得到時；沒有別的痣）｜不露齒（除非指定真笑）｜她左眼眼尾外側沒有灰褐陰影｜笑的時候眼下平滑、沒有淚溝陰影與魚尾紋｜氣場：清冷、眼神有吸引力
