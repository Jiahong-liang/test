"""新版 Ida 驗收量測（bible〈新版驗收標準〉）：每張量 相似度（vs 基準圖們）、頰凹、臉寬、眼開度、虹膜 b、年齡估計、轉頭角度。
用法：visual/.venv/bin/python visual/new_check.py --base 新母圖.png [--ref 中.png ...] 圖1 圖2 ...
頰凹＝近光那側臉頰：顴骨高處亮度 − 鼻尖下方亮度（越大越凹）；臉寬＝輪廓寬 ÷ 兩眼距離；眼開＝眼高 ÷ 眼寬。
只有 base 有門檻比較；ref 只列相似度。"""
import sys, warnings; warnings.filterwarnings('ignore')
import cv2, numpy as np
from face_morph import rd, landmarks
from insightface.app import FaceAnalysis
_app = None
def app():
    global _app
    if _app is None:
        _app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider']); _app.prepare(ctx_id=-1, det_size=(640, 640))
    return _app
big = lambda g: max(g, key=lambda f: (f.bbox[2] - f.bbox[0]))

def measure(p):
    im = rd(p); f = big(app().get(im)); L = landmarks(im)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); H, W = im.shape[:2]
    el, er = L[33:43].mean(0), L[87:97].mean(0); iod = np.linalg.norm(er - el); ey = (el[1] + er[1]) / 2
    x0 = L[0:33, 0].min(); fw = np.ptp(L[0:33, 0]); r = max(2, iod * 0.07); Lc = lab[..., 0]
    pt = lambda x, y: Lc[int(y - r):int(y + r), int(x - r):int(x + r)].mean()
    side = []
    for cx in (x0 + fw * 0.25, x0 + fw * 0.75):
        side.append(pt(cx, ey + iod * 0.4) - pt(cx, L[86, 1] + iod * 0.3))
    bs = []
    for idx in (range(33, 43), range(87, 97)):
        hull = np.zeros((H, W), np.uint8); cv2.fillPoly(hull, [cv2.convexHull(L[list(idx)].astype(np.int32))], 1)
        Lv = Lc[hull > 0]; b = lab[..., 2][hull > 0]; m = (Lv > np.percentile(Lv, 20)) & (Lv < np.percentile(Lv, 60)); bs.append(b[m].mean() - 128)
    eh = np.mean([np.ptp(L[33:43, 1]), np.ptp(L[87:97, 1])]); ew = np.mean([np.ptp(L[33:43, 0]), np.ptp(L[87:97, 0])])
    ages = [big(g).age for s in (1.0, 0.5, 0.35) if (g := app().get(cv2.resize(im, None, fx=s, fy=s)))]
    return dict(emb=f.normed_embedding, cheek=min(side), width=fw / iod, eye=eh / ew, iris=max(bs), age=float(np.mean(ages)), yaw=float(f.pose[1]))

if __name__ == '__main__':
    a = sys.argv[1:]; base = None; refs = []; imgs = []
    i = 0
    while i < len(a):
        if a[i] == '--base': base = a[i + 1]; i += 2
        elif a[i] == '--ref': refs.append(a[i + 1]); i += 2
        else: imgs.append(a[i]); i += 1
    B = measure(base) if base else None; R = {r: measure(r)['emb'] for r in refs}
    if B: print(f"基準 {base.split('/')[-1]}：頰凹 {B['cheek']:.1f}  臉寬 {B['width']:.2f}  眼開 {B['eye']:.3f}  虹膜b {B['iris']:+.1f}  年齡 {B['age']:.1f}")
    for p in imgs:
        M = measure(p); out = [f"{p.split('/')[-1]}  轉頭 {M['yaw']:+.0f}°"]
        if B:
            out.append(f"vs基準 {float(M['emb'] @ B['emb']):.2f}")
            out.append(f"頰凹 {M['cheek']:.1f}（×{M['cheek'] / max(B['cheek'], 1e-3):.2f}）")
            out.append(f"臉寬 {M['width']:.2f}（{(M['width'] / B['width'] - 1) * 100:+.0f}%）")
            out.append(f"眼開 {M['eye']:.3f}（{(M['eye'] / B['eye'] - 1) * 100:+.0f}%）")
            out.append(f"年齡 {M['age']:.1f}（{M['age'] - B['age']:+.1f}）")
        else:
            out.append(f"頰凹 {M['cheek']:.1f}  臉寬 {M['width']:.2f}  眼開 {M['eye']:.3f}  年齡 {M['age']:.1f}")
        out.append(f"虹膜b {M['iris']:+.1f}")
        for r, e in R.items(): out.append(f"vs{r.split('/')[-1][:10]} {float(M['emb'] @ e):.2f}")
        print('  '.join(out))
