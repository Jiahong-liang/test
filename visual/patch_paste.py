"""從 API 修過的同一張圖，只取一小塊貼回原圖（本機）。用途：API 修局部時會順手改整張（膚色、紅暈），只要修的那塊。
用法：PY visual/patch_paste.py 原圖 API修過的圖 輸出 [區域=leftcorner]
  under＝兩隻眼下方（臥蠶＋陰影線，玩家 2026/12/02「有幾張臥蠶有點重」）；她左眼（影像右）：big（預設）＝整個上眼皮＋眼尾到髮際（眼球保留原圖）；small＝只有眼尾外側（母圖修三次時用的，太小，上眼皮中間的灰貼不進來）
對齊：106 點相似變換（一張圖多張臉時每張臉分別貼，|yaw|>45 跳過）；色調：貼的範圍外圍一圈的平均色對齊原圖；邊緣羽化。"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from face_morph import rd, wr


def faces(im):
    from insightface.app import FaceAnalysis
    global _app
    try: _app
    except NameError:
        _app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'], allowed_modules=['detection', 'landmark_2d_106', 'landmark_3d_68'])
        _app.prepare(ctx_id=-1, det_size=(640, 640))
    return _app.get(im)


def region(L, H, W, mode="big"):
    """small＝只有眼尾外側；big＝整個上眼皮（內眼角到眉下）＋眼尾外側到髮際，眼球本身（眼裂）保留原圖。"""
    E = L[87:97]; w = E[:, 0].max() - E[:, 0].min(); oc = E[E[:, 0].argmax()]
    m = np.zeros((H, W), np.float32)
    if mode == "under":                                               # 兩隻眼下方（臥蠶＋下面的陰影線），眼睛本身與下睫毛用原圖
        eye = np.zeros((H, W), np.uint8)
        for g in (L[33:43], L[87:97]):
            ww = g[:, 0].max() - g[:, 0].min(); c = g.mean(0); lo = g[:, 1].max()
            cv2.ellipse(m, (int(c[0]), int(lo + 0.16 * ww)), (int(0.62 * ww), int(0.24 * ww)), 0, 0, 360, 1.0, -1)
            cv2.fillPoly(eye, [cv2.convexHull(np.int32(g))], 1)
        eye = cv2.dilate(eye, np.ones((max(3, int(0.08 * w)),) * 2, np.uint8))
        m *= 1 - cv2.GaussianBlur(eye.astype(np.float32), (0, 0), 1.5)
        return m, w
    if mode == "small":
        c = oc + np.array([0.18 * w, -0.25 * w])
        cv2.ellipse(m, (int(c[0]), int(c[1])), (int(0.65 * w), int(0.62 * w)), 0, 0, 360, 1.0, -1)
        return m, w
    c = E.mean(0) + np.array([0.22 * w, -0.22 * w])
    cv2.ellipse(m, (int(c[0]), int(c[1])), (int(1.0 * w), int(0.72 * w)), 0, 0, 360, 1.0, -1)
    eye = np.zeros((H, W), np.uint8); cv2.fillPoly(eye, [cv2.convexHull(np.int32(E))], 1)
    eye = cv2.erode(eye, np.ones((3, 3), np.uint8))                  # 眼裂往內縮一點：睫毛根部用修過的
    m *= 1 - cv2.GaussianBlur(eye.astype(np.float32), (0, 0), 1.5)
    return m, w


def paste(base, fixed, mode="big", k=1.0):
    H, W = base.shape[:2]
    if fixed.shape[:2] != (H, W): fixed = cv2.resize(fixed, (W, H), interpolation=cv2.INTER_CUBIC)
    fb, ff = faces(base), faces(fixed)
    out = base.astype(np.float32); info = []
    for q in fb:
        if abs(q.pose[1]) > 45: continue
        Lb = q.landmark_2d_106.astype(np.float64)
        qf = min(ff, key=lambda r: np.linalg.norm(r.landmark_2d_106.mean(0) - Lb.mean(0)))
        Lf = qf.landmark_2d_106.astype(np.float64)
        st = list(range(33, 52)) + list(range(87, 106)) + [72, 73, 74, 86]
        T, _ = cv2.estimateAffinePartial2D(Lf[st].astype(np.float32), Lb[st].astype(np.float32))
        al = cv2.warpAffine(fixed, T, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        La = Lf @ T[:, :2].T + T[:, 2]
        err = np.abs(La[87:97] - Lb[87:97]).max()
        m, w = region(Lb, H, W, mode)
        ring = (cv2.dilate(m, np.ones((int(w * 0.25), int(w * 0.25)), np.uint8)) > 0) & (m == 0)
        gray = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY)
        ring &= gray > 110                                                   # 只拿皮膚對色（不拿頭髮）
        if ring.sum() > 50: al += base[ring].mean(0) - al[ring].mean(0)
        m = cv2.GaussianBlur(m, (0, 0), max(3, w * 0.09))[..., None] * k
        out = out * (1 - m) + al * m
        info.append(f"眼點誤差 {err:.1f}px")
    return np.clip(out, 0, 255).astype(np.uint8), info


if __name__ == "__main__":
    res, info = paste(rd(sys.argv[1]), rd(sys.argv[2]))
    wr(sys.argv[3], res); print(sys.argv[3], "｜".join(info) or "沒有可貼的臉")
