"""臥蠶太重（玩家 2026/12/02 指 #5 使壞）：只在兩隻眼下方，把臥蠶鼓起的亮和下面那條弧形陰影收掉一部分（本機、不花額度）。
平均亮度不變（不會變成發白亮斑）、毛孔與下睫毛留著、兩眼一起收。API 試過兩次都不太動下眼皮，不用 API。
用法：PY visual/undereye_flat.py 圖… [--k=0.85]（原地覆蓋）"""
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


if __name__ == "__main__":
    k = [float(a.split("=")[1]) for a in sys.argv if a.startswith("--k=")]
    for f in [a for a in sys.argv[1:] if not a.startswith("--")]:
        wr(f, flatten(rd(f), k[0] if k else 0.85)); print("臥蠶收", k[0] if k else 0.85, "→", f)
