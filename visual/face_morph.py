"""控制點變形（thin-plate spline，本機、不花額度）：只動指定的臉部點，其他點與畫面邊緣固定。
用 insightface 106 點：52／61＝嘴角（影像左／右），0–32＝臉的輪廓，33–51、87–105＝眉眼，72–86＝鼻，52–71＝嘴。
當模組用：
  from face_morph import landmarks, warp
  L = landmarks(im)                       # (106,2)
  out = warp(im, src_pts, dst_pts)        # 讓 src_pts 那些點移到 dst_pts
命令列：
  PY face_morph.py smile 輸入 輸出 [上提=7] [外拉=4]        閉嘴微笑：只拉嘴角，嘴唇中間不動
  PY face_morph.py slim  輸入 輸出 [強度=0.6]               下半臉輪廓往母圖拉（笑把臉撐寬時用）"""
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
    L = landmarks(im); M = landmarks(rd(ROOT / "ida" / "master.jpg"))
    stable = [38, 88, 72, 73, 74, 86]                    # 雙眼、鼻樑
    T, _ = cv2.estimateAffinePartial2D(M[stable].astype(np.float32), L[stable].astype(np.float32))
    Mt = M @ T[:, :2].T + T[:, 2]
    jaw = [i for i in range(0, 33) if L[i][1] > L[86][1] - 10]   # 鼻尖以下的輪廓
    fixed = ANCHOR + list(range(52, 72)) + [i for i in range(0, 33) if i not in jaw]
    src = [L[i] for i in jaw] + [L[i] for i in fixed]
    # 只收寬度，不動高度（張嘴下巴本來就會低）
    dst = [L[i] + np.array([(Mt[i][0] - L[i][0]) * k, 0]) for i in jaw] + [L[i] for i in fixed]
    return warp(im, np.array(src), np.array(dst))


def tame(im, nose_k=0.7, mouth_w=1.15):
    """笑的時候模型把鼻翼、嘴撐太寬：鼻翼往母圖拉 nose_k 倍；嘴寬收到母圖的 mouth_w 倍（嘴角跟著帶上下唇）。"""
    L = landmarks(im); M = landmarks(rd(ROOT / "ida" / "master.jpg"))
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
    res = smile(im, *extra) if mode == "smile" else slim(im, *extra)
    wr(b, res)
    print(mode, "→", b)
