"""控制點變形（thin-plate spline，本機、不花額度）：只動指定的臉部點，其他點與畫面邊緣固定。
用 insightface 106 點：52／61＝嘴角（影像左／右），0–32＝臉的輪廓，33–51、87–105＝眉眼，72–86＝鼻，52–71＝嘴。
當模組用：
  from face_morph import landmarks, warp
  L = landmarks(im)                       # (106,2)
  out = warp(im, src_pts, dst_pts)        # 讓 src_pts 那些點移到 dst_pts
命令列：
  PY face_morph.py smile 輸入 輸出 [上提=7] [外拉=4]        閉嘴微笑：只拉嘴角，嘴唇中間不動
  PY face_morph.py slim  輸入 輸出 [強度=0.6]               下半臉輪廓往母圖拉（笑把臉撐寬時用）
  PY face_morph.py widen 輸入 輸出 [比例=0.03] [下巴底=1] [下巴放寬=0]   下半臉直接加寬（改母圖本身用）；下巴底<1＝鵝蛋不方"""
import sys, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent
rd = lambda p: cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
wr = lambda p, im: cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(str(p))
_app = None


def landmarks(im):
    global _app
    if _app is None:
        from insightface.app import FaceAnalysis
        _app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "landmark_2d_106"])
        _app.prepare(ctx_id=-1, det_size=(640, 640))
    f = max(_app.get(im), key=lambda q: q.det_score)
    return f.landmark_2d_106.astype(np.float64)


def _U(r2):
    with np.errstate(divide="ignore", invalid="ignore"):
        u = r2 * np.log(r2)
    u[r2 == 0] = 0
    return u


def warp(im, src, dst, step=4):
    """反向取樣：對輸出每個點，找原圖哪裡來。TPS 從 dst 擬合到 src。"""
    H, W = im.shape[:2]
    border = [(x, y) for x in np.linspace(0, W - 1, 6) for y in (0, H - 1)] + [(x, y) for y in np.linspace(0, H - 1, 6)[1:-1] for x in (0, W - 1)]
    src = np.vstack([src, border]); dst = np.vstack([dst, border])
    n = len(dst)
    K = _U(((dst[:, None] - dst[None]) ** 2).sum(-1))
    P = np.hstack([np.ones((n, 1)), dst])
    A = np.zeros((n + 3, n + 3)); A[:n, :n] = K + np.eye(n) * 1e-6; A[:n, n:] = P; A[n:, :n] = P.T
    b = np.zeros((n + 3, 2)); b[:n] = src
    coef = np.linalg.solve(A, b)
    gy, gx = np.mgrid[0:H:step, 0:W:step].astype(np.float64)
    g = np.stack([gx.ravel(), gy.ravel()], 1)
    m = _U(((g[:, None] - dst[None]) ** 2).sum(-1)) @ coef[:n] + np.hstack([np.ones((len(g), 1)), g]) @ coef[n:]
    mx = cv2.resize(m[:, 0].reshape(gx.shape).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    my = cv2.resize(m[:, 1].reshape(gx.shape).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


ANCHOR = list(range(33, 52)) + list(range(72, 106))  # 眉眼鼻固定


def smile(im, up=7.0, out=4.0):
    L = landmarks(im)
    s = np.linalg.norm(L[61] - L[52]) / 120.0          # 以母圖嘴寬 ~120px 為 1
    up, out = up * s, out * s
    move = {52: (-out, -up), 61: (out, -up),             # 嘴角：往上、往外
            65: (-out * .5, -up * .55), 69: (out * .5, -up * .55),   # 上唇靠嘴角
            55: (-out * .4, -up * .45), 58: (out * .4, -up * .45),   # 下唇靠嘴角（跟著拉平）
            64: (0, -up * .12), 68: (0, -up * .12)}
    fixed = ANCHOR + [53, 56, 59, 60, 62, 63, 67, 71, 54, 57, 66, 70] + list(range(0, 33))
    src = [L[i] for i in move] + [L[i] for i in fixed]
    dst = [L[i] + move[i] for i in move] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


def slim(im, k=0.6):
    """把下半臉輪廓（顴骨以下）往母圖輪廓拉 k 倍；眉眼鼻嘴不動。"""
    L = landmarks(im); M = landmarks(rd(ROOT / "ida" / "_old_v10" / "master.png"))
    stable = [38, 88, 72, 73, 74, 86]                    # 雙眼、鼻樑
    T, _ = cv2.estimateAffinePartial2D(M[stable].astype(np.float32), L[stable].astype(np.float32))
    Mt = M @ T[:, :2].T + T[:, 2]
    jaw = [i for i in range(0, 33) if L[i][1] > L[86][1] - 10]   # 鼻尖以下的輪廓
    fixed = ANCHOR + list(range(52, 72)) + [i for i in range(0, 33) if i not in jaw]
    src = [L[i] for i in jaw] + [L[i] for i in fixed]
    # 只收寬度，不動高度（張嘴下巴本來就會低）
    dst = [L[i] + np.array([(Mt[i][0] - L[i][0]) * k, 0]) for i in jaw] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


def widen(im, p=0.03, end=1.0, chin=0.0, peak="mouth"):
    """下半臉輪廓（鼻尖以下）直接往外推：離臉中線的距離 ×(1+p×w)。
    w：鼻尖 0 → 嘴中 1 → 下巴底 end（end=1 一路推到底＝下顎角最外推、容易方；end<1＝鵝蛋，下顎角少推）。
    chin：下巴兩側（下 1/4）額外放寬比例，V 變 U。
    不參考母圖（拿來改母圖本身）；眉眼鼻嘴、上半臉輪廓固定，只動寬度不動高度。"""
    L = landmarks(im)
    cx = L[86][0]                                        # 鼻尖 x 當臉中線
    y0, y1 = L[86][1], L[52:72][:, 1].mean()             # 鼻尖 → 嘴中
    y2 = L[0:33][:, 1].max()                             # 下巴底
    if peak == "nose":                                   # 峰值提到鼻尖：從眼下開始推，下顎角（嘴高）已在收→不出直角
        y0, y1 = L[87:97][:, 1].max() + 0.3 * (L[86][1] - L[87:97][:, 1].max()), L[86][1]
    jaw = [i for i in range(0, 33) if L[i][1] > y0 - 10]
    fixed = ANCHOR + list(range(52, 72)) + [i for i in range(0, 33) if i not in jaw]

    def w(y):
        if y <= y1:
            return float(np.clip((y - y0) / (y1 - y0), 0, 1))
        return 1 + (end - 1) * (y - y1) / (y2 - y1)

    def c(y):
        return chin * float(np.clip((y - (y2 - (y2 - y1) * 0.35)) / ((y2 - y1) * 0.35), 0, 1))

    dst = [L[i] + np.array([(L[i][0] - cx) * (p * w(L[i][1]) + c(L[i][1])), 0]) for i in jaw] + [L[i] for i in fixed]
    src = [L[i] for i in jaw] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


def tame(im, nose_k=0.7, mouth_w=1.15):
    """笑的時候模型把鼻翼、嘴撐太寬：鼻翼往母圖拉 nose_k 倍；嘴寬收到母圖的 mouth_w 倍（嘴角跟著帶上下唇）。"""
    L = landmarks(im); M = landmarks(rd(ROOT / "ida" / "_old_v10" / "master.png"))
    stable = [38, 88, 72, 73, 74]
    T, _ = cv2.estimateAffinePartial2D(M[stable].astype(np.float32), L[stable].astype(np.float32))
    Mt = M @ T[:, :2].T + T[:, 2]
    move = {}
    for i in (76, 77, 78, 79, 82, 83, 84, 85):                       # 鼻翼兩側
        move[i] = np.array([(Mt[i][0] - L[i][0]) * nose_k, 0])
    cx = (L[52][0] + L[61][0]) / 2
    cur = L[61][0] - L[52][0]; want = np.linalg.norm(Mt[61] - Mt[52]) * mouth_w
    f = want / cur if want < cur else 1.0
    for i in range(52, 72):                                           # 嘴：以中線水平收
        move[i] = np.array([(L[i][0] - cx) * (f - 1), 0])
    fixed = [i for i in ANCHOR if i not in move] + list(range(0, 33))
    src = [L[i] for i in move] + [L[i] for i in fixed]
    dst = [L[i] + move[i] for i in move] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


EYE_PTS = [i for i in list(range(33, 43)) + list(range(87, 97)) if i not in (38, 88)]   # 眼眶（不含瞳孔中心）
MOUTH_PTS = list(range(52, 72))


def tone(im, neutral, k=0.3, eyes=True, mouth=True):
    """表情幅度往回收：把眼眶／嘴的點往「不笑的臉」（同一人，neutral）拉 k 倍。輪廓、鼻子、瞳孔中心、眉毛固定。"""
    L = landmarks(im); N = landmarks(neutral)
    st = [38, 88, 72, 73, 74, 86]
    T, _ = cv2.estimateAffinePartial2D(N[st].astype(np.float32), L[st].astype(np.float32))
    Nt = N @ T[:, :2].T + T[:, 2]
    move = (EYE_PTS if eyes else []) + (MOUTH_PTS if mouth else [])
    fixed = list(range(0, 33)) + list(range(72, 87)) + [38, 88] + list(range(43, 52)) + list(range(97, 106)) \
        + ([] if eyes else EYE_PTS) + ([] if mouth else MOUTH_PTS)
    src = [L[i] for i in move] + [L[i] for i in fixed]
    dst = [L[i] + (Nt[i] - L[i]) * k for i in move] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


def sym_mouth(im, k=1.0):
    """嘴角左右對稱：以雙眼連線為水平、兩眼中點為中線，兩邊嘴角的高度與離中線距離拉到平均（k＝拉幾成），旁邊的唇點跟一半。"""
    L = landmarks(im)
    e = L[88] - L[38]; ang = np.arctan2(e[1], e[0])
    R = np.array([[np.cos(-ang), -np.sin(-ang)], [np.sin(-ang), np.cos(-ang)]]); Ri = R.T
    o = (L[38] + L[88]) / 2
    P = (L - o) @ R.T
    move = {}
    for a, b, w in ((52, 61, 1.0), (65, 69, 0.5), (55, 58, 0.5)):
        dx = (abs(P[a][0]) + abs(P[b][0])) / 2; hy = (P[a][1] + P[b][1]) / 2
        ta = np.array([-dx, hy]); tb = np.array([dx, hy])
        move[a] = ((ta - P[a]) * k * w) @ Ri.T; move[b] = ((tb - P[b]) * k * w) @ Ri.T
    fixed = list(range(0, 33)) + list(range(33, 52)) + list(range(72, 106)) + [53, 56, 59, 60, 62, 63, 67, 71, 54, 57, 66, 70, 64, 68]
    src = [L[i] for i in move] + [L[i] for i in fixed]
    dst = [L[i] + move[i] for i in move] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


def young_eyes(im, k=0.8):
    """20 歲的笑：眼尾魚尾紋、眼下紋路淡掉 k（只留皮膚紋理）。位置由 106 點算。"""
    L = landmarks(im)
    for grp, sgn in ((list(range(33, 43)), -1), (list(range(87, 97)), 1)):
        P = L[grp]; w = P[:, 0].max() - P[:, 0].min()
        outer = P[P[:, 0].argmin()] if sgn < 0 else P[P[:, 0].argmax()]
        low_y = P[:, 1].max()
        for ang in (-35, -10, 15, 40):                                   # 眼尾往外放射的幾條
            a = np.deg2rad(ang); d = np.array([sgn * np.cos(a), np.sin(a)])
            im = soften(im, [outer + d * w * 0.08, outer + d * w * 0.45], max(6, w * 0.09), k)
        xs = np.linspace(P[:, 0].min() + w * 0.1, P[:, 0].max() - w * 0.05, 5)
        for off in (0.12, 0.25):                                           # 下眼皮下方兩道
            im = soften(im, [(x, low_y + w * off) for x in xs], max(8, w * 0.12), k)
    return im


def smooth_skin(im, k=0.8, L=None, lift=0.4):
    """分頻去紋（只在眼周）：每隻眼睛外圍一圈（眼下、眼尾，眼睛本身／眉毛／頭髮除外）把皺紋尺度（約 1–4px）的起伏壓掉 k，毛孔與五官明暗保留；
    比周圍暗的中尺度陰影（眼下紋的陰影、淚溝）提亮 lift。"""
    if L is None: L = landmarks(im)
    H, W = im.shape[:2]
    m = np.zeros((H, W), np.float32); cut = np.zeros((H, W), np.uint8)
    for g, sgn in ((L[33:43], -1), (L[87:97], 1)):
        w = g[:, 0].max() - g[:, 0].min(); c = g.mean(0)
        cv2.ellipse(m, (int(c[0] + sgn * 0.25 * w), int(c[1] + 0.15 * w)), (int(0.95 * w), int(0.55 * w)), 0, 0, 360, 1.0, -1)
        cv2.fillPoly(cut, [cv2.convexHull(np.int32(g))], 1)
    cut = cv2.dilate(cut, np.ones((5, 5), np.uint8))
    for g in (L[43:52], L[97:106], L[72:87]):
        cv2.fillPoly(cut, [cv2.convexHull(np.int32(g))], 1)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    dark = (cv2.GaussianBlur(gray, (0, 0), 2) < 80).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(dark)
    cut |= np.isin(lbl, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 900]).astype(np.uint8)
    m = cv2.GaussianBlur(m * (1 - cv2.dilate(cut, np.ones((3, 3), np.uint8))), (0, 0), 4)[..., None]
    f = im.astype(np.float32)
    g1, g2, g3 = (cv2.GaussianBlur(f, (0, 0), s) for s in (1.0, 3.5, 9))
    mid = g1 - g2                       # 紋路本身
    low = g2 - g3                       # 紋路旁的陰影
    out = f - mid * m * k - np.minimum(low, 0) * m * lift
    return np.clip(out, 0, 255).astype(np.uint8)


def soften(im, pts, r, k=0.5):
    """法令紋、眼下紋：把 pts 連成的線附近 r 像素內的大尺度明暗起伏壓掉 k（皮膚細紋理保留）。"""
    m = np.zeros(im.shape[:2], np.float32)
    cv2.polylines(m, [np.int32(pts)], False, 1.0, int(r))
    m = cv2.GaussianBlur(m, (0, 0), r / 2)[..., None] * k
    f = im.astype(np.float32)
    low = cv2.GaussianBlur(f, (0, 0), r / 3); base = cv2.GaussianBlur(f, (0, 0), r * 1.5)
    return np.clip(f - (low - base) * m * (low < base), 0, 255).astype(np.uint8)   # 只把比周圍暗的（紋路陰影）提亮


if __name__ == "__main__":
    mode, a, b = sys.argv[1:4]
    extra = [float(x) for x in sys.argv[4:]]
    im = rd(a)
    res = {"smile": smile, "slim": slim, "widen": widen}[mode](im, *extra)
    wr(b, res)
    print(mode, "→", b)
