"""把單獨產的一格換進角度表。用法：python angles_fix.py 角度表 單格圖 輸出 [格子]
格子：左下（預設，側臉）／右上（3/4）／左上（正臉）／右下（背面）"""
import sys, cv2, numpy as np
rd = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)  # Windows 中文路徑要繞 imread/imwrite
s = rd(sys.argv[1]); p = rd(sys.argv[2])
cell = sys.argv[4] if len(sys.argv) > 4 else "左下"
H, W = s.shape[:2]; h, w = H // 2, W // 2
ys = (0, h) if cell[1] == "上" else (h, H)
xs = (0, w) if cell[0] == "左" else (w, W)
s[ys[0]:ys[1], xs[0]:xs[1]] = cv2.resize(p, (xs[1] - xs[0], ys[1] - ys[0]), interpolation=cv2.INTER_AREA)
cv2.imencode(".jpg", s, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(sys.argv[3])
