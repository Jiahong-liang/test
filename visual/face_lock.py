"""換髮後鎖臉：把新髮型角度表每格對位到 A1，再把 A1 的臉貼回去（本機，不花額度）。
只換頭髮：臉的皮膚與五官取 A1；任一張是頭髮（黑）的地方保留新圖。
新髮型露出、A1 被頭髮遮住的皮膚（例如額頭、眉毛）只能用新圖，無法跟 A1 一樣。

用法：.venv/Scripts/python.exe -X utf8 visual/face_lock.py A1角度表.png 新角度表.png 輸出資料夾 [格名 格名 格名 格名]
輸出：每格 <格名>.png（對位＋貼臉後）、<格名>_切換.gif（A1 ↔ 新，模擬按下一張）、00_四格.png
"""
import sys
import warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import numpy as np
import cv2
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from align_angles import quadrant  # noqa: E402


def lum(a):
    return a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def pt(v):
    return (int(v[0]), int(v[1]))


def face_hull(lm, shape):
    """106 點外框＋額頭（眼睛以上的點往上推）。"""
    eye_y = lm[:, 1].min() + (lm[:, 1].max() - lm[:, 1].min()) * 0.35
    top = lm[lm[:, 1] < eye_y].copy()
    h = lm[:, 1].max() - lm[:, 1].min()
    top[:, 1] -= 0.28 * h
    pts = np.vstack([lm, top]).astype(np.int32)
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillConvexPoly(m, cv2.convexHull(pts), 255)
    return m


def lock(a, n, app):
    fa, fn = app.get(cv2.cvtColor(a, cv2.COLOR_RGB2BGR)), app.get(cv2.cvtColor(n, cv2.COLOR_RGB2BGR))
    if not fa or not fn:
        return None, None, None
    fa = max(fa, key=lambda f: f.bbox[3] - f.bbox[1])
    fn = max(fn, key=lambda f: f.bbox[3] - f.bbox[1])
    la, ln = fa.landmark_2d_106.astype(np.float32), fn.landmark_2d_106.astype(np.float32)
    M, _ = cv2.estimateAffinePartial2D(ln, la, method=cv2.LMEDS)
    H, W = a.shape[:2]
    nw = cv2.warpAffine(n, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    before = float(np.linalg.norm(cv2.transform(ln[None], M)[0] - la, axis=1).mean())

    hull = face_hull(la, a.shape).astype(np.float32) / 255
    k = max(3, int((la[:, 1].max() - la[:, 1].min()) * 0.06) | 1)
    hull = cv2.GaussianBlur(cv2.erode(hull, np.ones((k, k), np.uint8)), (k * 2 + 1, k * 2 + 1), 0)
    La, Ln = lum(a), lum(nw)
    med = float(np.median(La[hull > 0.9]))
    # ①五官（眼、鼻、嘴）固定取 A1：用 5 點關鍵點畫橢圓
    kp = fa.kps.astype(np.float32)
    ed = float(np.linalg.norm(kp[1] - kp[0]))
    feat = np.zeros(a.shape[:2], np.uint8)
    # 眼睛：A1 與對位後新圖的眼眶點（106 點裡離眼睛中心 0.3 眼距內的）取聯集外框，
    #   兩張開眼程度不同時（A1 垂眼、新圖睜眼）新圖眼眶也蓋掉，不會露出雙層眼線
    kn = cv2.transform(fn.kps.astype(np.float32)[None], M)[0]
    ln_w = cv2.transform(ln[None], M)[0]
    # 106 點裡的眼睛輪廓（33–42 左眼、87–96 右眼）；以前用「離眼睛 0.3 眼距內」會把眉毛點（43–51、97–105）也算進來，
    #   眼睛區一路延伸到眉毛 → A1 的瀏海細絲、半截眉毛被強制貼上
    EYE = [np.arange(33, 43), np.arange(87, 97)]
    eye_of = lambda lm, c: lm[np.r_[EYE[0], EYE[1]]][np.linalg.norm(lm[np.r_[EYE[0], EYE[1]]] - c, axis=1) < ed * 0.3]
    for i in range(2):
        pts = [p for lm, c in ((la, kp[i]), (ln_w, kn[i])) for p in eye_of(lm, c)]
        pts += [kp[i], kn[i]]
        hullp = cv2.convexHull(np.array(pts, np.float32).astype(np.int32))
        cv2.fillConvexPoly(feat, hullp, 255)
    feat = cv2.dilate(feat, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(ed * 0.12) | 1,) * 2))
    mc, mw = (kp[3] + kp[4]) / 2, float(np.linalg.norm(kp[4] - kp[3]))
    # 嘴巴：同眼睛，A1 與對位後新圖的嘴唇點取聯集外框，一律取 A1。
    #   新圖笑法不同時（嘴縫較低、嘴角較寬），新圖的深色嘴縫會落在 A1 嘴巴外，
    #   以前被當成「新圖較暗＝髮絲」保留下來 → 出現雙層嘴縫。頭髮不會蓋到嘴，所以整塊取 A1。
    mcn = (kn[3] + kn[4]) / 2
    pts = [p for lm, c in ((la, mc), (ln_w, mcn)) for p in lm[np.linalg.norm(lm - c, axis=1) < mw * 0.75]]
    pts += [kp[3], kp[4], kn[3], kn[4]]
    mouth = np.zeros(a.shape[:2], np.uint8)
    cv2.fillConvexPoly(mouth, cv2.convexHull(np.array(pts, np.float32).astype(np.int32)), 255)
    mouth = cv2.dilate(mouth, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(mw * 0.18) | 1,) * 2))
    feat = np.maximum(feat, mouth)
    eyes = feat.copy()   # 眼睛、嘴巴一律取 A1（瀏海規定不蓋眼；新圖睜眼的深色瞳孔、新圖嘴縫不能被當成髮絲）
    cv2.ellipse(feat, pt(mc), (int(mw * 0.7), int(mw * 0.4)), 0, 0, 360, 255, -1)
    cv2.line(feat, pt((kp[0] + kp[1]) / 2 + (kp[2] - (kp[0] + kp[1]) / 2) * 0.3), pt(kp[2]), 255, int(ed * 0.3))
    cv2.circle(feat, pt(kp[2]), int(ed * 0.28), 255, -1)
    kf = max(3, (k // 2) | 1)
    feat = cv2.GaussianBlur(feat.astype(np.float32) / 255, (kf * 2 + 1, kf * 2 + 1), 0)
    eyes = cv2.GaussianBlur(eyes.astype(np.float32) / 255, (kf * 2 + 1, kf * 2 + 1), 0)
    # ②其他地方：A1 跟新圖看起來一樣（兩邊都是皮膚，亮度差 < 12）才取 A1；
    #   任一邊有髮絲（A1 的空氣瀏海細毛、新髮型的瀏海）亮度差就大 → 保留新圖，不會貼出鬼影
    diff = np.abs(La - Ln)
    same = np.clip((24 - diff) / 12, 0, 1)
    # A1 的細髮絲：比周圍皮膚暗一截的細線 → 不取 A1
    wisp_a = np.clip((cv2.GaussianBlur(La, (0, 0), 6) - La - 5) / 8, 0, 1)
    wisp_a = cv2.dilate(wisp_a, np.ones((3, 3), np.uint8))
    same = same * (1 - wisp_a)
    clean_a = np.clip((La - (med - 45)) / 25, 0, 1)
    # ③新圖在這裡有髮絲蓋住（比 A1 暗很多）→ 連五官也保留新圖
    strand_n = np.clip((La - Ln - 40) / 40, 0, 1)
    take = np.maximum.reduce([eyes, feat * (1 - strand_n), same * clean_a])
    # ④眉毛以上（眉、額頭）一律用新圖：A1 這裡被空氣瀏海蓋住，取 A1 會把瀏海細絲當鬼影貼上、
    #   眉毛變成 A1 半截＋新圖半截。以兩眼連線為基準，上眼皮再往上一點開始漸變成新圖。
    u = kp[1] - kp[0]; u = u / np.linalg.norm(u)
    nrm = np.array([u[1], -u[0]], np.float32)            # 往頭頂的方向（影像 y 向下）
    if nrm[1] > 0:
        nrm = -nrm
    eye_pts = np.vstack([eye_of(lm, kp[i]) for lm in (la, ln_w) for i in range(2)])
    up = (eye_pts - kp[0]) @ nrm
    top = float(up.max()) + ed * 0.04
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    dist = (xx - kp[0][0]) * nrm[0] + (yy - kp[0][1]) * nrm[1]
    above = np.clip((dist - top) / (ed * 0.06), 0, 1)
    # 上眼皮（A1 眼睛輪廓以外、兩眼連線以上）：A1 有瀏海細絲（比新圖暗很多）的地方用新圖
    eyeA = np.zeros(a.shape[:2], np.uint8)
    for i in range(2):
        cv2.fillConvexPoly(eyeA, cv2.convexHull(eye_of(la, kp[i]).astype(np.int32)), 255)
    eyeA = cv2.dilate(eyeA, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(ed * 0.05) | 1,) * 2))
    zone = (dist > 0) & (eyeA == 0)
    lid = zone.astype(np.float32) * np.clip((Ln - La - 25) / 25, 0, 1)
    lid = cv2.dilate(lid, np.ones((3, 3), np.uint8))
    take = take * (1 - np.maximum(above, lid))
    take = cv2.GaussianBlur(take, (5, 5), 0)
    m = (hull * take)[..., None]
    skin = same * clean_a

    # 膚色微調：貼進去的 A1 跟周圍新圖的色差，在臉框邊緣帶上補平
    ring = ((hull > 0.05) & (hull < 0.6) & (skin > 0.9))
    if ring.sum() > 200:
        shift = nw[ring].astype(np.float32).mean(0) - a[ring].astype(np.float32).mean(0)
    else:
        shift = np.zeros(3, np.float32)
    a_adj = np.clip(a.astype(np.float32) + shift * (1 - hull[..., None]), 0, 255)
    out = (nw.astype(np.float32) * (1 - m) + a_adj * m).clip(0, 255).astype(np.uint8)
    return out, before, shift


def main():
    a_path, n_path, out_dir = sys.argv[1:4]
    names = sys.argv[4:8] if len(sys.argv) >= 8 else ["左上", "右上", "左下", "右下"]
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"],
                       allowed_modules=["detection", "landmark_2d_106"])
    app.prepare(ctx_id=-1, det_size=(640, 640))
    A = np.asarray(Image.open(a_path).convert("RGB"))
    N = np.asarray(Image.open(n_path).convert("RGB"))
    tiles = []
    for name, rc in zip(names, [(0, 0), (0, 1), (1, 0), (1, 1)]):
        a, n = quadrant(A, rc), quadrant(N, rc)
        res, err, shift = lock(a, n, app)
        if res is None:
            print(f"{name}：偵測不到臉，跳過")
            continue
        if err > 8:   # 新圖這格姿勢跟 A1 差太多（例如回頭變後腦勺），硬貼會破圖
            print(f"{name}：對位殘差 {err:.1f}px 太大，姿勢跟 A1 不同，跳過（要重產這格）")
            continue
        Image.fromarray(res).save(out / f"{name}.png")
        fr = [Image.fromarray(a), Image.fromarray(res)]
        fr = [f.resize((768, round(768 * f.height / f.width)), Image.LANCZOS) for f in fr]
        fr[0].save(out / f"{name}_切換.gif", save_all=True, append_images=fr[1:], duration=900, loop=0)
        tiles.append(Image.fromarray(res))
        print(f"{name}：對位後五官點殘差 {err:.1f}px（格寬 {a.shape[1]}）｜膚色補正 {np.round(shift, 1)}")
    w = min(t.width for t in tiles); h = min(t.height for t in tiles)
    sheet = Image.new("RGB", (w * 2 + 10, h * 2 + 10), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t.crop((0, 0, w, h)), ((i % 2) * (w + 10), (i // 2) * (h + 10)))
    sheet.save(out / "00_四格.png")


if __name__ == "__main__":
    main()
