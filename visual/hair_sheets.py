"""髮型改中文檔名＋重做標了名字的分類總表（本機，不花額度）。
用法：PY visual/hair_sheets.py [分類字母 ...]   # 例：D＝只重做總表_D；不給＝全部
"""
import os, sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent / "ida"
# (分類, 編號, 中文名, 舊英文檔名, 相似度)
H = [
 ("A 短髮到中長", "A1", "法式鮑伯＋空氣瀏海", "hair_test_bob", 0.833),
 ("A 短髮到中長", "A2", "俐落齊鮑伯＋八字瀏海", "hair_sleekbob", 0.926),
 ("A 短髮到中長", "A3", "精靈短髮＋長側瀏海", "hair_pixie", 0.812),
 ("A 短髮到中長", "A4", "鎖骨長度＋八字瀏海", "hair_lob", 0.865),
 ("B 長髮", "B1", "長髮＋八字瀏海", "hair_longcurtain", 0.883),
 ("B 長髮", "B2", "長髮＋空氣瀏海", "hair_longwispy", 0.817),
 ("B 長髮", "B3", "黑長直深側分", "hair_sidepart", 0.909),
 ("B 長髮", "B4", "黑長直＋齊瀏海", "hair_blunt", 0.800),
 ("B 長髮", "B5", "黑長直中分直順", "hair_sleekstraight", 0.903),
 ("B 長髮", "B6", "濕髮往後梳", "hair_wetback", 0.928),
 ("C 盤髮", "C1", "光滑低髻", "hair_sleekbun", 0.943),
 ("C 盤髮", "C2", "法式低盤髮", "hair_frenchbun", 0.925),
 ("C 盤髮", "C3", "低髻＋八字瀏海", "hair_buncurtain", 0.869),
 ("C 盤髮", "C4", "低髻＋空氣瀏海", "hair_bunwispy", 0.848),
 ("C 盤髮", "C5", "深側分低髻", "hair_sidebun", 0.898),
 ("C 盤髮", "C6", "法式扭轉髻", "hair_frenchtwist", 0.892),
 ("C 盤髮", "C7", "鬆散高盤髮", "hair_messyhigh", 0.904),
 ("D 冷中帶可愛", "D1", "慵懶低盤髮＋空氣瀏海", "hair_frenchbunwispy", 0.838),
 ("D 冷中帶可愛", "D2", "鯊魚夾＋空氣瀏海", "hair_claw", 0.813),
 ("D 冷中帶可愛", "D3", "半紮＋空氣瀏海", "hair_halfup", 0.862),
 ("D 冷中帶可愛", "D4", "低馬尾＋空氣瀏海", "hair_lowpony", 0.851),
 ("D 冷中帶可愛", "D5", "鬆散高丸子＋空氣瀏海", "hair_highbunwispy", 0.807),
]
FONT = next(f for f in ("/System/Library/Fonts/PingFang.ttc", "C:/Windows/Fonts/msjh.ttc") if os.path.exists(f))

def fname(code, name):
    return f"髮型_{code}_{name}.jpg"

# 1. 改檔名（已改過的跳過）
for cat, code, name, old, s in H:
    o, n = D / f"{old}.jpg", D / fname(code, name)
    if o.exists() and not n.exists():
        o.rename(n)

# 2. 分類總表：每格下面標「編號 名稱 相似度」
W, Hh, CAP, COLS = 448, 600, 64, 4
f1 = ImageFont.truetype(FONT, 30, index=0); f2 = ImageFont.truetype(FONT, 22, index=0)
for cat in dict.fromkeys(h[0] for h in H):
    if sys.argv[1:] and cat[0] not in sys.argv[1:]:
        continue
    items = [h for h in H if h[0] == cat]
    rows = (len(items) + COLS - 1) // COLS
    cols = min(COLS, len(items))
    sheet = Image.new("RGB", (cols * W, rows * (Hh + CAP)), "white")
    d = ImageDraw.Draw(sheet)
    for i, (_, code, name, _, s) in enumerate(items):
        x, y = (i % COLS) * W, (i // COLS) * (Hh + CAP)
        sheet.paste(Image.open(D / fname(code, name)).convert("RGB").resize((W, Hh)), (x, y))
        d.text((x + 14, y + Hh + 6), f"{code}  {name}", font=f1, fill="black")
        d.text((x + W - 14, y + Hh + 40), f"相似度 {s:.3f}", font=f2, fill="#666", anchor="ra")
    out = D / f"總表_{cat.replace(' ', '')}.jpg"
    sheet.save(out, quality=92)
    print(out.name, len(items), "款")
