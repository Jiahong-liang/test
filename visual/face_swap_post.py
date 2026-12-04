# 用法：python -X utf8 face_swap_post.py 原圖 換臉圖 輸出 [...]：在 visual/ 下執行
# ①原圖蓋在臉上的暗髮絲蓋回 ②眉毛一圈偏藍的亮邊（換臉＋GFPGAN 留下的）色度拉回膚色 ③虹膜改灰藍
import sys, os, numpy as np, cv2
sys.path.insert(0, ".")
from PIL import Image
from iris_recolor import recolor
from face_morph import landmarks
rd = lambda p: cv2.cvtColor(np.asarray(Image.open(p).convert("RGB")), cv2.COLOR_RGB2BGR)


def brow_fix(img):
    L = landmarks(img)
    ec = [L[33:43].mean(0), L[87:97].mean(0)]
    ed = np.linalg.norm(ec[1] - ec[0])
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    # 膚色參考：兩眼中間往下（鼻樑、臉頰上緣）
    cx, cy = (ec[0] + ec[1]) / 2
    y0, y1 = int(cy + ed * 0.25), int(cy + ed * 0.55)
    x0, x1 = int(cx - ed * 0.45), int(cx + ed * 0.45)
    ref = lab[y0:y1, x0:x1].reshape(-1, 3)
    sa, sb = np.median(ref[:, 1]), np.median(ref[:, 2])
    m = np.zeros(img.shape[:2], np.uint8)
    for idx in (range(43, 52), range(97, 106)):
        cv2.fillConvexPoly(m, cv2.convexHull(L[list(idx)].astype(np.int32)), 255)
    k = int(ed * 0.14) | 1
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    blue = np.clip((sb - lab[..., 2] - 2) / 6, 0, 1)  # 比膚色偏藍才拉
    w = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), ed * 0.02) * blue
    lab[..., 1] = lab[..., 1] * (1 - w) + sa * w
    lab[..., 2] = lab[..., 2] * (1 - w) + sb * w
    return cv2.cvtColor(lab.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


for orig, sw, out in zip(sys.argv[1::3], sys.argv[2::3], sys.argv[3::3]):
    o = rd(orig); s = rd(sw)
    if o.shape != s.shape: o = cv2.resize(o, (s.shape[1], s.shape[0]))
    go = cv2.cvtColor(o, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32); gs = cv2.cvtColor(s, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    changed = np.abs(s.astype(np.float32) - o.astype(np.float32)).max(2) > 6
    hair = changed & (go < 70) & (gs - go > 25)
    m = cv2.dilate(hair.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    m = cv2.GaussianBlur(m, (3, 3), 0)[..., None]
    r = (s * (1 - m) + o * m).astype(np.uint8)
    r = brow_fix(r)
    tmp = out + ".tmp.png"; cv2.imencode(".png", r)[1].tofile(tmp)
    recolor(tmp, out); os.remove(tmp); print("ok", out)
