"""把一張圖的嘴（含嘴角旁的笑肌陰影）貼到另一張同一人的臉上（本機、不花額度）。
用途：API 產的笑嘴很自然但會把臉撐圓、眼神也跑掉 → 只取嘴，臉型與眼睛留原圖。
用法：PY visual/mouth_swap.py 底圖 嘴的來源 輸出 [範圍=1.0]
對齊：嘴的來源用雙眼＋鼻（106 點）相似變換對到底圖；貼的範圍＝嘴角外擴、上到鼻下、下到下唇下方的橢圓，邊緣羽化；色調對齊底圖。"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from face_morph import rd, wr, landmarks

base, src = rd(sys.argv[1]), rd(sys.argv[2])
k = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
Lb, Ls = landmarks(base), landmarks(src)
st = [38, 88, 72, 73, 74, 80, 86]
T, _ = cv2.estimateAffinePartial2D(Ls[st].astype(np.float32), Lb[st].astype(np.float32))
H, W = base.shape[:2]
al = cv2.warpAffine(src, T, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
La = Ls @ T[:, :2].T + T[:, 2]
mouth = np.vstack([La[52:72], Lb[52:72]])
cx, cy = mouth.mean(0)
w = (mouth[:, 0].max() - mouth[:, 0].min()) / 2 * 1.45 * k
top = Lb[80][1] + (cy - Lb[80][1]) * 0.25                     # 鼻下一點
bot = mouth[:, 1].max() + (mouth[:, 1].max() - cy) * 0.9
cy2, h = (top + bot) / 2, (bot - top) / 2
m = np.zeros((H, W), np.float32)
cv2.ellipse(m, (int(cx), int(cy2)), (int(w), int(h)), 0, 0, 360, 1.0, -1)
m = cv2.GaussianBlur(m, (0, 0), max(4, w / 6))[..., None]
# 色調：嘴的來源在貼的範圍內，亮度與顏色均值對齊底圖
ring = m[..., 0] > 0.05
al = al.astype(np.float32); al += base[ring].mean(0) - al[ring].mean(0)
out = np.clip(base * (1 - m) + al * m, 0, 255).astype(np.uint8)
wr(sys.argv[3], out)
print("貼嘴 →", sys.argv[3])
