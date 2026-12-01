"""她左眼（影像右側）眼尾的陰影（母圖帶出來、每張衍生圖都有）→ 把那一帶的低頻亮度與色偏拉回周圍皮膚（本機、不花額度）。
兩段：corner_fix＝眼尾外側那塊灰褐影；band_fix＝眼尾到頭髮之間那條灰帶（玩家指的 B 區：頭髮影子＋側光，提到同側眼下臉頰的亮度 k=0.7，不刷到跟右臉一樣白）。
用法：PY visual/eye_corner.py [--band-only] 圖…        # 原地覆蓋；一張圖多張臉（轉面圖）每張臉都修，|yaw|>45 的側臉跳過
睫毛、眼線、眉毛、頭髮不動；只提亮不壓暗。玩家 2026/12/01 指出。"""
import sys, warnings; warnings.filterwarnings("ignore")
import cv2, numpy as np
from face_morph import rd, wr, landmarks

def corner_fix(im, k=0.85, L=None, dbg=False):
    """她左眼（影像右）眼尾外側那塊灰褐陰影：把低頻亮度與色偏拉回周圍皮膚。"""
    if L is None: L = landmarks(im)
    E = L[87:97]; w = E[:, 0].max() - E[:, 0].min()
    oc = E[E[:, 0].argmax()]                      # 外眼角
    H, W = im.shape[:2]
    m = np.zeros((H, W), np.float32)
    c = oc + np.array([0.18 * w, -0.12 * w])
    cv2.ellipse(m, (int(c[0]), int(c[1])), (int(0.42 * w), int(0.34 * w)), -20, 0, 360, 1.0, -1)
    eye = np.zeros((H, W), np.uint8); cv2.fillPoly(eye, [cv2.convexHull(np.int32(E))], 1)
    eye = cv2.dilate(eye, np.ones((3, 3), np.uint8))
    brow = np.zeros((H, W), np.uint8); cv2.fillPoly(brow, [cv2.convexHull(np.int32(L[97:106]))], 1)
    brow = cv2.dilate(brow, np.ones((7, 7), np.uint8))
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    dark = (cv2.GaussianBlur(lab[..., 0], (0, 0), 2) < 95).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(dark)
    big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > (0.5 * w) ** 2]   # 頭髮＝大塊暗區；眼尾那塊褐影是小塊，不算
    hair = np.isin(lbl, big).astype(np.uint8)
    hair = cv2.dilate(hair, np.ones((9, 9), np.uint8))
    keep = (1 - eye) * (1 - brow) * (1 - hair)
    m = cv2.GaussianBlur(m, (0, 0), w * 0.08) * cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 3)
    # 參考：眼下臉頰（同一側、沒陰影）＋另一眼眼尾外側的皮膚
    ref = np.zeros((H, W), np.uint8)
    cv2.circle(ref, tuple(np.int32(oc + np.array([-0.15 * w, 0.55 * w]))), int(0.18 * w), 1, -1)
    E2 = L[33:43]; oc2 = E2[E2[:, 0].argmin()]
    cv2.circle(ref, tuple(np.int32(oc2 + np.array([-0.15 * w, -0.08 * w]))), int(0.14 * w), 1, -1)
    ref = ref.astype(bool) & (keep > 0)
    tgt = lab[ref].mean(0)
    sig = max(3, w * 0.06)
    low = cv2.GaussianBlur(lab, (0, 0), sig)
    d = np.zeros_like(lab)
    d[..., 0] = np.clip(tgt[0] - low[..., 0], 0, None) * 0.9      # 只提亮，不壓暗
    d[..., 1:] = (tgt[1:] - low[..., 1:]) * 0.8                    # 去褐色
    out = lab + d * (m * k)[..., None]
    res = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    if dbg: return res, m
    return res


HAIR_L = 45
def band_fix(im, k=0.7, L=None, dbg=False):
    """B 區：她左眼（影像右）眼尾到頭髮之間那條灰帶（頭髮影子＋側光）→ 低頻亮度往同側眼下臉頰拉 k；色偏一起拉；頭髮、眼睛、眉毛不動。"""
    if L is None: L = landmarks(im)
    E = L[87:97]; w = E[:, 0].max() - E[:, 0].min(); oc = E[E[:, 0].argmax()]
    H, W = im.shape[:2]
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    dark = (cv2.GaussianBlur(lab[..., 0], (0, 0), 2) < HAIR_L).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(dark)
    hair = np.isin(lbl, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > (0.5 * w) ** 2]).astype(np.uint8)
    # 離頭髮的距離：貼著頭髮那幾 px 不提（避免頭髮邊出現白邊）
    dist = cv2.distanceTransform((1 - hair).astype(np.uint8), cv2.DIST_L2, 5)
    near = np.clip((dist - 1) / 3, 0, 1)
    m = np.zeros((H, W), np.float32)
    c = oc + np.array([0.4 * w, -0.2 * w])
    cv2.ellipse(m, (int(c[0]), int(c[1])), (int(0.6 * w), int(0.7 * w)), 0, 0, 360, 1.0, -1)
    cut = np.zeros((H, W), np.uint8)
    cv2.fillPoly(cut, [cv2.convexHull(np.int32(E))], 1)
    cv2.fillPoly(cut, [cv2.convexHull(np.int32(L[97:106]))], 1)
    cut = cv2.dilate(cut, np.ones((5, 5), np.uint8))
    m = cv2.GaussianBlur(m * (1 - cut), (0, 0), w * 0.1)
    m = np.minimum(m * 1.6, 1) * near
    # 目標：同側眼下臉頰（外眼角下方）
    ref = np.zeros((H, W), np.uint8)
    cv2.circle(ref, tuple(np.int32(oc + np.array([-0.1 * w, 0.45 * w]))), int(0.15 * w), 1, -1)
    ref = ref.astype(bool) & (hair == 0)
    tgt = lab[ref].mean(0)
    low = cv2.GaussianBlur(lab, (0, 0), max(3, w * 0.08))
    d = np.zeros_like(lab)
    d[..., 0] = np.clip(tgt[0] - low[..., 0], 0, None)
    d[..., 1:] = (tgt[1:] - low[..., 1:]) * 0.7
    out = lab + d * (m * k)[..., None]
    res = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    return (res, m) if dbg else res


if __name__ == '__main__':
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'], allowed_modules=['detection', 'landmark_2d_106', 'landmark_3d_68'])
    app.prepare(ctx_id=-1, det_size=(640, 640))
    args = sys.argv[1:]; band_only = '--band-only' in args; args = [a for a in args if a != '--band-only']
    for f in args:
        im = rd(f); n = 0
        for q in app.get(im):
            if abs(q.pose[1]) > 45: continue
            L = q.landmark_2d_106.astype(np.float64)
            if not band_only: im = corner_fix(im, L=L)
            im = band_fix(im, L=L); n += 1
        wr(f, im); print(f, f'修 {n} 張臉')
