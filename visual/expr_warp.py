"""在母圖上做極小的表情液化（不花額度、臉百分之百是母圖）。目前用在社交微笑：把兩邊嘴角往上、微往外推。
用法：PY visual/expr_warp.py 輸入 輸出 [上推像素=6] [外推像素=1.5] [半徑=14]
嘴角位置用 insightface 五點的嘴角（kps[3]、kps[4]）。"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from insightface.app import FaceAnalysis

src, dst = sys.argv[1], sys.argv[2]
up = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
out_ = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5
sig = float(sys.argv[5]) if len(sys.argv) > 5 else 14.0

im = cv2.imdecode(np.fromfile(src, np.uint8), cv2.IMREAD_COLOR)
app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection"])
app.prepare(ctx_id=-1, det_size=(640, 640))
k = app.get(im)[0].kps
H, W = im.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
mx, my = xx.copy(), yy.copy()
for (cx, cy), sgn in ((k[3], -1), (k[4], 1)):  # 影像左邊的嘴角往左推、右邊往右推
    g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sig ** 2))
    my += up * g          # 反向取樣：從下面取 → 內容往上
    mx -= sgn * out_ * g  # 從內側取 → 內容往外
res = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
ext = ".png" if dst.lower().endswith(".png") else ".jpg"  # 2026-12-03：.png 檔名寫真 PNG（以前一律 JPEG，整張多壓一次）
cv2.imencode(ext, res, [cv2.IMWRITE_JPEG_QUALITY, 95] if ext == ".jpg" else [])[1].tofile(dst)
print(f"嘴角 {k[3].round()} {k[4].round()}｜上推 {up}px 外推 {out_}px 半徑 {sig}px → {dst}")
