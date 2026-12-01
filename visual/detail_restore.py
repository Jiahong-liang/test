"""修過很多次的圖細節會被磨掉（每次放大送 API、縮小貼回）→ 分頻合併：明暗（低頻）取修好的圖、細節（高頻：睫毛、毛孔、摺痕線）取原圖。
灰影是大範圍明暗，所以拿掉的效果留著，清晰度回到原圖。只在兩張有差的地方合併。
用法：PY visual/detail_restore.py 原圖 修好的圖 輸出 [sigma=2.5] [--keep-eye] [--boost=1.5]
--boost：API 修到不會再變（再送也一樣灰）時，把它「變亮」的修正只在亮度上放大幾倍（顏色不動；連顏色一起放大會出現橘粉色亮斑，#6 試過）；1.5 以內、修完量眼尾跟母圖比。
--keep-eye：她左眼（影像右）整隻眼含眼皮邊緣一律用原圖——半閉眼、往旁邊看的表情，API 會把眼睛重畫成睜開、黑眼珠往中間跑（#7 變鬥雞眼，玩家 2026/12/01）。"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from face_morph import rd, wr, landmarks


def restore(orig, fixed, sigma=2.5):
    o = orig.astype(np.float32); f = fixed.astype(np.float32)
    out = cv2.GaussianBlur(f, (0, 0), sigma) + (o - cv2.GaussianBlur(o, (0, 0), sigma))
    diff = cv2.GaussianBlur(np.abs(f - o).max(2), (0, 0), 4)
    m = np.clip(diff / 3.0, 0, 1)[..., None]                      # 沒改過的地方原樣
    return np.clip(o * (1 - m) + out * m, 0, 255).astype(np.uint8)


def boost(orig, fixed, a, s=2.5):
    lo = cv2.cvtColor(orig, cv2.COLOR_BGR2LAB).astype(np.float32); lf = cv2.cvtColor(fixed, cv2.COLOR_BGR2LAB).astype(np.float32)
    d = cv2.GaussianBlur(cv2.GaussianBlur(lf[..., 0], (0, 0), s) - cv2.GaussianBlur(lo[..., 0], (0, 0), s), (0, 0), 3)
    lf[..., 0] += np.where(d > 0, d * (a - 1), 0)
    return cv2.cvtColor(np.clip(lf, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def keep_eye(orig, fixed, k=0.06):
    E = landmarks(orig)[87:97]; w = E[:, 0].max() - E[:, 0].min()
    m = np.zeros(orig.shape[:2], np.uint8); cv2.fillPoly(m, [cv2.convexHull(np.int32(E))], 1)
    r = int(k * w); m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), w * 0.05)[..., None]
    return np.clip(fixed * (1 - m) + orig * m, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    ke = "--keep-eye" in sys.argv
    bo = [float(a.split("=")[1]) for a in sys.argv if a.startswith("--boost")]
    sys.argv = [a for a in sys.argv if not a.startswith("--")]
    s = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
    o, f = rd(sys.argv[1]), rd(sys.argv[2])
    r = restore(o, keep_eye(o, f) if ke else f, s)
    wr(sys.argv[3], boost(o, r, bo[0]) if bo else r); print("合併 →", sys.argv[3])
