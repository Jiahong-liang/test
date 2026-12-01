"""表情表：每張照片用雙眼＋鼻尖對齊到母圖（大小、位置一致），拼成格子並標名字與相似度（本機，不花額度）。
用法：PY visual/expr_sheet.py 輸出 每列格數 圖1=標籤 圖2=標籤 ...（圖用 visual/ida/ 底下的檔名）"""
import os, sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from insightface.app import FaceAnalysis

D = Path(__file__).resolve().parent / "ida"
FONT = next(f for f in ("/System/Library/Fonts/PingFang.ttc", "C:/Windows/Fonts/msjh.ttc") if os.path.exists(f))
rd = lambda p: cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)

out, cols, items = sys.argv[1], int(sys.argv[2]), [a.split("=", 1) for a in sys.argv[3:]]
app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))
master = rd(D / "master.jpg"); H, W = master.shape[:2]
mf = app.get(master)[0]; ref = mf.kps[:3]
CW, CH, CAP = 450, 600, 70
f1 = ImageFont.truetype(FONT, 30); f2 = ImageFont.truetype(FONT, 22)
rows = (len(items) + cols - 1) // cols
sheet = Image.new("RGB", (cols * CW, rows * (CH + CAP)), "white"); d = ImageDraw.Draw(sheet)
for i, (fn, label) in enumerate(items):
    im = rd(D / fn); f = max(app.get(im), key=lambda x: x.det_score)
    M, _ = cv2.estimateAffinePartial2D(f.kps[:3], ref)  # 雙眼＋鼻尖 → 母圖位置（只縮放旋轉平移）
    al = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    sim = float(np.dot(f.normed_embedding, mf.normed_embedding))
    x, y = (i % cols) * CW, (i // cols) * (CH + CAP)
    sheet.paste(Image.fromarray(cv2.cvtColor(al, cv2.COLOR_BGR2RGB)).resize((CW, CH)), (x, y))
    d.text((x + 12, y + CH + 6), label, font=f1, fill="black")
    d.text((x + CW - 12, y + CH + 42), "母圖" if fn == "master.jpg" else f"相似度 {sim:.3f}", font=f2, fill="#666", anchor="ra")
sheet.save(D / out, quality=92)
print(out, len(items), "格")
