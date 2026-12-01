"""臥蠶太重（玩家 2026/12/02 指 #5 使壞）：只在兩隻眼下方，把臥蠶鼓起的亮和下面那條弧形陰影收掉一部分（本機、不花額度）。
平均亮度不變（不會變成發白亮斑）、毛孔與下睫毛留著、兩眼一起收。API 試過兩次都不太動下眼皮，不用 API。
用法：PY visual/undereye_flat.py 圖… [--k=0.85]（原地覆蓋）
     PY visual/undereye_flat.py --mouth 圖… [--k=0.9]：兩邊嘴角的笑紋（玩家 2026/12/02 #5「嘴角有點多皺紋」），只把暗線提亮（亮暗一起收會在紋路旁多一條淺色邊），嘴唇不動。"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from face_morph import rd, wr, landmarks


def mask(L, H, W):
    m = np.zeros((H, W), np.float32); eye = np.zeros((H, W), np.uint8)
    for g in (L[33:43], L[87:97]):
        w = g[:, 0].max() - g[:, 0].min(); c = g.mean(0); lo = g[:, 1].max()
        cv2.ellipse(m, (int(c[0]), int(lo + 0.24 * w)), (int(0.68 * w), int(0.36 * w)), 0, 0, 360, 1.0, -1)
        cv2.fillPoly(eye, [cv2.convexHull(np.int32(g))], 1)
    eye = cv2.dilate(eye, np.ones((7, 7), np.uint8))                 # 眼睛本身與下睫毛不動
    m *= 1 - cv2.GaussianBlur(eye.astype(np.float32), (0, 0), 1.5)
    return cv2.GaussianBlur(m, (0, 0), w * 0.08), w


def flatten(im, k=0.85):
    L = landmarks(im); m, w = mask(L, *im.shape[:2])
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); l = lab[..., 0]
    a = cv2.GaussianBlur(l, (0, 0), w * 0.03); b = cv2.GaussianBlur(l, (0, 0), w * 0.25)
    lab[..., 0] = l - (a - b) * k * m                                # 臥蠶尺寸的明暗起伏收 k 成
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def mouth_corners(im, k=0.9):
    L = landmarks(im); H, W = im.shape[:2]; M = L[52:72]; w = M[:, 0].max() - M[:, 0].min()
    m = np.zeros((H, W), np.float32)
    for p, sg in ((M[M[:, 0].argmin()], -1), (M[M[:, 0].argmax()], 1)):
        cv2.ellipse(m, (int(p[0] + sg * 0.06 * w), int(p[1] - 0.08 * w)), (int(0.15 * w), int(0.26 * w)), 0, 0, 360, 1.0, -1)
    lip = np.zeros((H, W), np.uint8); cv2.fillPoly(lip, [cv2.convexHull(np.int32(M))], 1); lip = cv2.dilate(lip, np.ones((5, 5), np.uint8))
    m *= 1 - cv2.GaussianBlur(lip.astype(np.float32), (0, 0), 1.5); m = cv2.GaussianBlur(m, (0, 0), w * 0.04)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); l = lab[..., 0]
    d = np.minimum(cv2.GaussianBlur(l, (0, 0), w * 0.006) - cv2.GaussianBlur(l, (0, 0), w * 0.04), 0)
    lab[..., 0] = l - d * k * m
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


if __name__ == "__main__":
    mo = "--mouth" in sys.argv
    k = [float(a.split("=")[1]) for a in sys.argv if a.startswith("--k=")]
    for f in [a for a in sys.argv[1:] if not a.startswith("--")]:
        if mo: kk = k[0] if k else 0.9; wr(f, mouth_corners(rd(f), kk)); print("嘴角笑紋收", kk, "→", f)
        else: kk = k[0] if k else 0.85; wr(f, flatten(rd(f), kk)); print("臥蠶收", kk, "→", f)
