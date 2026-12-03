"""外景臉部調色（本機、不花點數；2026/12/03 玩家要外景「更美、更像 20 歲」）。三項可分開疊：
  flush     凍紅淡化：臉內 a 值高出整張臉中位數的區塊往中位數拉（嘴唇、眼睛排除）
  porcelain 膚色往瓷白：臉＋耳朵的皮膚，暖紅色偏往中性收、稍微提亮（臉和脖子一起，不會斷層）
  soft      光變柔：只提亮臉上比周圍暗的大塊陰影（眉骨下、顴骨下、臉側），毛孔細節不動
用法：PY visual/tone_adjust.py 原圖 輸出 flush,porcelain:0.5[,soft:0.3] [總強度=1.0]（冒號後＝單項強度）
12/03 定案組合：flush,porcelain:0.5（soft 會把骨架抹平，不用）"""
import sys, warnings; warnings.filterwarnings('ignore')
import cv2, numpy as np
from face_morph import rd, wr, landmarks


def masks(im, L):
    H, W = im.shape[:2]
    face = np.zeros((H, W), np.uint8); cv2.fillPoly(face, [cv2.convexHull(np.int32(L[:33]))], 1)
    fh = np.ptp(L[:33, 1]); fw = np.ptp(L[:33, 0])
    # 範圍＝臉的輪廓往外擴一點（含耳朵）；不往下延伸（外景脖子被領子擋住，往下只會吃到背景）
    region = cv2.dilate(face, np.ones((int(fw * 0.18) | 1,) * 2, np.uint8))
    top = int(L[:33, 1].min() - fh * 0.9); region[:max(top, 0)] = 0
    region[int(L[:33, 1].max() + fh * 0.04):] = 0
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    # 皮膚＝跟臉中央膚色接近的（a、b 距離），只留跟臉連在一起或耳朵那塊
    core = cv2.erode(face, np.ones((int(fw * 0.15) | 1,) * 2, np.uint8)) > 0
    ma, mb = np.median(lab[..., 1][core]), np.median(lab[..., 2][core])
    dist = np.hypot(lab[..., 1] - ma, lab[..., 2] - mb)
    skin = region & (lab[..., 0] > 70).astype(np.uint8) & (dist < 9).astype(np.uint8)
    n, lb, stt, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
    keep = np.zeros_like(skin)
    for i in range(1, n):
        comp = lb == i
        if (comp & core).any() or stt[i, 4] > (fw * 0.12) ** 2: keep[comp] = 1   # 跟臉連著，或夠大（耳朵）
    skin = keep
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ex = np.zeros((H, W), np.uint8)
    for g in (L[33:43], L[87:97], L[43:52], L[97:106], L[52:72]): cv2.fillPoly(ex, [cv2.convexHull(np.int32(g))], 1)
    ex = cv2.dilate(ex, np.ones((int(fw * 0.05) | 1,) * 2, np.uint8))
    nos = np.zeros((H, W), np.uint8); cv2.fillPoly(nos, [cv2.convexHull(np.int32(L[[76, 77, 78, 79, 80, 85, 84, 83, 82]]))], 1)
    ex |= cv2.dilate(nos, np.ones((7, 7), np.uint8))
    return lab, face, skin, ex, fw


def adjust(im, ops, s=1.0):
    st = {o.split(':')[0]: (float(o.split(':')[1]) if ':' in o else 1.0) * s for o in ops}; ops = st
    L = landmarks(im); lab, face, skin, ex, fw = masks(im, L)
    feather = lambda m, sg: cv2.GaussianBlur(m.astype(np.float32), (0, 0), sg)
    lips = np.zeros(face.shape, np.uint8); cv2.fillPoly(lips, [cv2.convexHull(np.int32(L[52:72]))], 1)
    lips = cv2.dilate(lips, np.ones((int(fw * 0.08) | 1,) * 2, np.uint8))
    if 'flush' in ops:
        a = lab[..., 1]; med = np.median(a[(face > 0) & (lips == 0) & (ex == 0)])
        B = np.clip((a - med - 1) / 5, 0, 1) * (face > 0) * (lips == 0)
        B = cv2.GaussianBlur(B.astype(np.float32), (0, 0), fw * 0.03)
        lab[..., 1] -= (lab[..., 1] - med) * B * 0.7 * st['flush']
    if 'porcelain' in ops:
        w = feather(skin & (1 - lips), fw * 0.02) * st['porcelain']
        lab[..., 1] -= (lab[..., 1] - 128) * 0.25 * w
        lab[..., 2] -= (lab[..., 2] - 128) * 0.30 * w
        lab[..., 0] += 5 * w
    if 'soft' in ops:
        w = feather(cv2.erode(face, np.ones((9, 9), np.uint8)) & (1 - ex), fw * 0.03) * st['soft']
        Lc = lab[..., 0]
        big = cv2.GaussianBlur(Lc, (0, 0), fw * 0.08)       # 臉上整體亮度
        mid = cv2.GaussianBlur(Lc, (0, 0), fw * 0.012)      # 陰影形狀（不含毛孔）
        lift = np.clip(big - mid, 0, None)                  # 只提亮比周圍暗的
        lab[..., 0] += lift * 0.4 * w
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


if __name__ == '__main__':
    a = sys.argv[1:]
    out = adjust(rd(a[0]), a[2].split(','), float(a[3]) if len(a) > 3 else 1.0)
    wr(a[1], out); print('→', a[1])
