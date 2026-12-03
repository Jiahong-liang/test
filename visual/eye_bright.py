"""眼神提亮（本機、不花點數；2026/12/03 第 0 批）：不動眼皮、不動眼型。
  1. 虹膜環微提亮（瞳孔與最外圈深色邊不動，保留「near-black limbal ring」）
  2. 反光點：眼珠裡原本有亮點就只加強一點；沒有才在虹膜上方偏光源那側點一個柔邊小反光（兩眼同方向）
用法：PY visual/eye_bright.py 原圖 輸出 [環亮度=1.12] [反光強度=0.55]"""
import sys, warnings; warnings.filterwarnings('ignore')
import cv2, numpy as np
from face_morph import rd, wr, landmarks


def brighten(im, lg=1.12, ca=0.55):
    L = landmarks(im); H, W = im.shape[:2]; yy, xx = np.mgrid[:H, :W]
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); Lv = lab[..., 0]
    out = lab.copy(); info = []
    for idx in (range(33, 43), range(87, 97)):
        pts = L[list(idx)]
        hull = np.zeros((H, W), np.uint8); cv2.fillPoly(hull, [cv2.convexHull(pts.astype(np.int32))], 1)
        hull = cv2.erode(hull, np.ones((3, 3), np.uint8))
        Lc = Lv[hull > 0]
        if Lc.size < 30: info.append('眼睛太小：跳過'); continue
        dark = (hull > 0) & (Lv < np.percentile(Lc, 25)); cy, cx = yy[dark].mean(), xx[dark].mean()
        r = np.ptp(pts[:, 1]) * 0.80
        d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
        chroma = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
        sclera = (Lv > np.percentile(Lc, 80) * 0.92) & (chroma < 7)
        iris = (hull > 0) & (d < r) & ~sclera
        # 1) 虹膜環：0.3r–0.8r 之間提亮，外圈與瞳孔不動
        ring = iris & (d > r * 0.30) & (d < r * 0.80)
        w = cv2.GaussianBlur(ring.astype(np.float32), (0, 0), max(1.0, r * 0.06))
        out[..., 0] = out[..., 0] * (1 - w) + out[..., 0] * lg * w
        # 2) 反光
        hi = iris & (Lv > np.percentile(Lv[iris], 97) + 15) if iris.any() else iris
        if hi.sum() >= 3:
            g = cv2.GaussianBlur(hi.astype(np.float32), (0, 0), max(1.0, r * 0.05))
            out[..., 0] += g / max(g.max(), 1e-3) * 18 * ca
            info.append('加強原有反光')
        else:
            px, py = cx - r * 0.28, cy - r * 0.30          # 上方偏左（兩眼同方向）
            if hull[int(py), int(px)] and not sclera[int(py), int(px)]:
                sg = max(0.8, r * 0.07)
                g = np.exp(-(((xx - px) ** 2 + (yy - py) ** 2) / (2 * sg * sg))).astype(np.float32) * (hull > 0)
                out[..., 0] = out[..., 0] * (1 - g * ca) + 235 * g * ca
                for ch in (1, 2): out[..., ch] = out[..., ch] * (1 - g * ca * 0.8) + 128 * g * ca * 0.8
                info.append('新點反光')
            else:
                info.append('反光位置被眼皮蓋住：不點')
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR), info


if __name__ == '__main__':
    a = sys.argv[1:]
    res, info = brighten(rd(a[0]), *(float(x) for x in a[2:4]))
    wr(a[1], res); print('→', a[1], info)
