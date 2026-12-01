"""修過很多次的圖細節會被磨掉（每次放大送 API、縮小貼回）→ 分頻合併：明暗（低頻）取修好的圖、細節（高頻：睫毛、毛孔、摺痕線）取原圖。
灰影是大範圍明暗，所以拿掉的效果留著，清晰度回到原圖。只在兩張有差的地方合併。
用法：PY visual/detail_restore.py 原圖 修好的圖 輸出 [sigma=2.5]"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from face_morph import rd, wr


def restore(orig, fixed, sigma=2.5):
    o = orig.astype(np.float32); f = fixed.astype(np.float32)
    out = cv2.GaussianBlur(f, (0, 0), sigma) + (o - cv2.GaussianBlur(o, (0, 0), sigma))
    diff = cv2.GaussianBlur(np.abs(f - o).max(2), (0, 0), 4)
    m = np.clip(diff / 3.0, 0, 1)[..., None]                      # 沒改過的地方原樣
    return np.clip(o * (1 - m) + out * m, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    s = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
    wr(sys.argv[3], restore(rd(sys.argv[1]), rd(sys.argv[2]), s)); print("合併 →", sys.argv[3])
