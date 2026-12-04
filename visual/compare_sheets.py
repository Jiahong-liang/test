"""v12 定稿各髮型：同一角度並排對照（本機拼圖，不花額度）。
用法：.venv/Scripts/python.exe visual/compare_sheets.py visual visual/ida/_raw/v12/_compare_全款
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V = Path(sys.argv[1]) / "ida" / "v12"
OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
FONT = ImageFont.truetype("C:/Windows/Fonts/msjhbd.ttc", 30)

SETS = [("A1", "法式鮑伯"), ("B2", "長髮"), ("C4", "低髻"), ("D1", "慵懶中低盤髮"),
        ("D1_法式", "D1＋法式瀏海"), ("D2", "鯊魚夾"), ("D5", "木馬捲"), ("E1", "半紮公主頭"),
        ("E2", "鎖骨長髮"), ("E3", "長髮波浪側分"), ("E4", "圓弧短鮑伯")]

# (輸出名, 來源檔, 象限 None=整張 / (列, 欄))
VIEWS = [("01_沒表情", "沒表情.png", None), ("02_嘴角微勾", "嘴角微勾.png", None),
         ("03_小真笑", "小真笑.png", None),
         ("04_34朝右", "角度表_甲_34正回頭.png", (0, 0)), ("05_34朝左", "角度表_甲_34正回頭.png", (0, 1)),
         ("06_正面_甲表", "角度表_甲_34正回頭.png", (1, 0)), ("07_回頭", "角度表_甲_34正回頭.png", (1, 1)),
         ("08_側臉朝右", "角度表_乙_側低抬.png", (0, 0)), ("09_側臉朝左", "角度表_乙_側低抬.png", (0, 1)),
         ("10_低頭", "角度表_乙_側低抬.png", (1, 0)), ("11_抬頭", "角度表_乙_側低抬.png", (1, 1)),
         ("12_背面", "背面.png", None)]


def white_runs(m, lo, hi):
    idx = [i for i in range(lo, hi) if m[i] > 240]
    return (min(idx), max(idx)) if idx else (None, None)


def trim(im):
    g = np.asarray(im.convert("L")).astype(float)
    rows, cols = g.mean(1), g.mean(0)
    t = 0
    while t < len(rows) // 4 and rows[t] > 240: t += 1
    b = len(rows)
    while b > len(rows) * 3 // 4 and rows[b - 1] > 240: b -= 1
    l = 0
    while l < len(cols) // 4 and cols[l] > 240: l += 1
    r = len(cols)
    while r > len(cols) * 3 // 4 and cols[r - 1] > 240: r -= 1
    return im.crop((l, t, r, b))


def quadrant(im, rc):
    g = np.asarray(im.convert("L")).astype(float)
    W, H = im.size
    c0, c1 = white_runs(g.mean(0), int(W * .44), int(W * .56))
    r0, r1 = white_runs(g.mean(1), int(H * .44), int(H * .56))
    c0, c1 = (c0, c1) if c0 is not None else (W // 2, W // 2)
    r0, r1 = (r0, r1) if r0 is not None else (H // 2, H // 2)
    r, c = rc
    box = (0 if c == 0 else c1 + 1, 0 if r == 0 else r1 + 1, c0 if c == 0 else W, r0 if r == 0 else H)
    return trim(im.crop(box))


def fit(im, w, h):
    im = im.convert("RGB")
    s = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), (235, 235, 235))
    canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


PER_ROW, CW, LH, GAP = 6, 560, 48, 8
for name, fn, rc in VIEWS:
    tiles = []
    for code, label in SETS:
        p = V / code / fn
        if p.exists():
            src = Image.open(p)
            img = quadrant(src, rc) if rc else trim(src)
            ch = CW if rc else round(CW * 2400 / 1792)
            tiles.append((f"{code}  {label}", fit(img, CW, ch)))
    ch = tiles[0][1].height
    nrow = -(-len(tiles) // PER_ROW)
    sheet = Image.new("RGB", (PER_ROW * CW + (PER_ROW - 1) * GAP, nrow * (ch + LH) + (nrow - 1) * GAP), "white")
    d = ImageDraw.Draw(sheet)
    for i, (lab, t) in enumerate(tiles):
        x, y = (i % PER_ROW) * (CW + GAP), (i // PER_ROW) * (ch + LH + GAP)
        d.rectangle((x, y, x + CW, y + LH), fill=(245, 245, 245))
        d.text((x + 14, y + 7), lab, fill=(20, 20, 20), font=FONT)
        sheet.paste(t, (x, y + LH))
    sheet.save(OUT / f"{name}.jpg", quality=90)
    print(name, len(tiles), sheet.size)
