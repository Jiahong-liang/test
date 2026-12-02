"""v9 總表（本機，不花額度）：母圖＋髮型正面一張、角度表一張，格子下標名稱。
用法：.venv/Scripts/python -X utf8 v9_overview.py
輸出：ida/v9_總表_髮型.jpg、ida/v9_總表_角度.jpg
相似度數字抄自 ida_log.md（face_check vs master.png）；換圖時一起改。"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent / "ida"
FONT = next(f for f in ("C:/Windows/Fonts/msjh.ttc", "/System/Library/Fonts/PingFang.ttc") if os.path.exists(f))
f1 = ImageFont.truetype(FONT, 30, index=0)
f2 = ImageFont.truetype(FONT, 22, index=0)

# 髮型正面：(檔名, 標題, 相似度 or None)
FRONT = [
    ("master.png", "母圖", None),
    ("v9_05_A1.png", "A1  法式鮑伯＋空氣瀏海", 0.864),
    ("v9_03_B2.png", "B2  長髮＋空氣瀏海", 0.871),
    ("v9_06_C4.png", "C4  低髻＋空氣瀏海", 0.900),
    ("v9_07_D1.png", "D1  慵懶低盤髮＋空氣瀏海", 0.858),
    ("v9_04_D2.png", "D2  鯊魚夾＋空氣瀏海", 0.878),
    ("v9_08_D5.png", "D5  鬆散高丸子＋空氣瀏海", 0.848),
]
# 角度表（2x2：正面、3/4、側臉、背面）
ANGLE = [
    ("v9_01_轉身表.png", "轉身表（無瀏海）"),
    ("v9_13_角度A1.png", "A1  法式鮑伯＋空氣瀏海"),
    ("v9_09_角度B2.png", "B2  長髮＋空氣瀏海"),
    ("v9_10_角度C4.png", "C4  低髻＋空氣瀏海"),
    ("v9_14_角度D1.png", "D1  慵懶低盤髮＋空氣瀏海"),
    ("v9_11_角度D2.png", "D2  鯊魚夾＋空氣瀏海"),
    ("v9_12_角度D5.png", "D5  鬆散高丸子＋空氣瀏海"),
]


def front_sheet():
    W, H, CAP, COLS = 448, 600, 74, 4
    rows = (len(FRONT) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * W, rows * (H + CAP)), "white")
    d = ImageDraw.Draw(sheet)
    for i, (fn, title, s) in enumerate(FRONT):
        x, y = (i % COLS) * W, (i // COLS) * (H + CAP)
        sheet.paste(Image.open(D / fn).convert("RGB").resize((W, H), Image.LANCZOS), (x, y))
        d.text((x + 14, y + H + 6), title, font=f1, fill="black")
        if s is not None:
            d.text((x + W - 14, y + H + 44), f"相似度 {s:.3f}", font=f2, fill="#666", anchor="ra")
    sheet.save(D / "v9_總表_髮型.jpg", quality=92)


def angle_sheet():
    S, CAP, COLS, GAP = 600, 48, 4, 16
    rows = (len(ANGLE) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * S + (COLS - 1) * GAP, rows * (S + CAP) + (rows - 1) * GAP), "white")
    d = ImageDraw.Draw(sheet)
    for i, (fn, title) in enumerate(ANGLE):
        x, y = (i % COLS) * (S + GAP), (i // COLS) * (S + CAP + GAP)
        d.text((x + 4, y + 6), title, font=f1, fill="black")
        sheet.paste(Image.open(D / fn).convert("RGB").resize((S, S), Image.LANCZOS), (x, y + CAP))
    sheet.save(D / "v9_總表_角度.jpg", quality=92)


if __name__ == "__main__":
    front_sheet()
    angle_sheet()
    print("ida/v9_總表_髮型.jpg、ida/v9_總表_角度.jpg")
