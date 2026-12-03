"""批次改痣（2026-12-01 玩家定 T2＋(a)＋N1）：右太陽穴那顆照原位置改小改淡，右側鼻樑加一顆小淡痣。
位置以母圖為準（master 座標），用每張臉的雙眼＋鼻尖換算；側臉（|yaw|>0.6）跳過，另外手動。
用法：PY visual/mole_batch.py 輸出資料夾 圖1 圖2 ...   → 寫出改好的圖＋_review.jpg（每張臉改前／改後放大對照）
母圖 master.png 本身已經改過就不要再跑（會再找一次痣）。"""
import sys, json, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from pathlib import Path
from insightface.app import FaceAnalysis
from mole import remove, draw

D = Path(__file__).resolve().parent / "ida"
rd = lambda p: cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
wr = lambda p, im: (cv2.imencode(".png", im)[1] if str(p).lower().endswith(".png") else cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])[1]).tofile(str(p))  # 12/03：.png 寫真 PNG

# 母圖座標（master.png，2026-12-02 換母圖 v8b＝OpenArt 第 2 張）：五點、太陽穴痣、鼻樑痣；尺寸以母圖為 1
M_KPS = np.array([[364.2, 438.6], [543.9, 437.2], [453.7, 559.9]], np.float32)
TEMPLE, NOSE = (310.0, 327.0), (433.0, 472.0)
T_SPEC = dict(rx=1.8, ry=2.5, alpha=0.6, angle=-15)   # T2
N_SPEC = dict(rx=1.8, ry=1.8, alpha=0.6, angle=0)     # N1


def find_mole(im, x, y, s):
    """在 (x,y) 附近找一顆深色小點；回傳 (x,y,半徑) 或 None。"""
    R = int(28 * s)
    H, W = im.shape[:2]
    x0, y0, x1, y1 = max(int(x) - R, 0), max(int(y) - R, 0), min(int(x) + R, W), min(int(y) + R, H)
    g = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
    bg = cv2.medianBlur(g.astype(np.uint8), max(3, int(15 * s) | 1)).astype(np.float32)
    d = bg - g
    d[bg < 140] = 0                      # 背景太暗＝頭髮，不算
    if d.max() < 22:
        return None
    yy, xx = np.unravel_index(d.argmax(), d.shape)
    m = (d > d.max() * 0.45).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    w, h, area = st[lab[yy, xx]][2:5]
    if area > (9 * s) ** 2 or max(w, h) > 14 * s:   # 太大＝不是痣（髮絲、陰影）
        return None
    return x0 + xx, y0 + yy, max(w, h) * 0.75 + 5 * s


def skin_ok(im, x, y, s):
    """(x,y) 周圍是皮膚（不是頭髮或手）才畫。"""
    r = int(max(4, 6 * s))
    p = im[max(int(y) - r, 0):int(y) + r, max(int(x) - r, 0):int(x) + r]
    return p.size and cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).min() > 120


def main():
    out = Path(sys.argv[1]); out.mkdir(exist_ok=True)
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection"])
    app.prepare(ctx_id=-1, det_size=(640, 640))
    tiles, report = [], {}
    for f in sys.argv[2:]:
        p = Path(f) if Path(f).exists() else D / f
        im = rd(p); new = im.copy(); notes = []
        for face in sorted(app.get(im), key=lambda q: (q.bbox[1] > im.shape[0] / 2, q.bbox[0])):
            k = face.kps
            eye_mid = (k[0] + k[1]) / 2
            yaw = (k[2][0] - eye_mid[0]) / np.linalg.norm(k[1] - k[0])
            if abs(yaw) > 0.6:
                notes.append(f"側臉 yaw {yaw:+.2f}：跳過（手動）"); continue
            A, _ = cv2.estimateAffinePartial2D(M_KPS, k[:3].astype(np.float32))
            s = float(np.sqrt(abs(np.linalg.det(A[:, :2]))))
            mp = lambda pt: A @ np.array([pt[0], pt[1], 1.0])
            tx, ty = mp(TEMPLE); nx, ny = mp(NOSE)
            before = im.copy()
            # 太陽穴：找到舊痣就補掉，在舊痣位置畫淡的；找不到但是皮膚就畫在換算位置
            hit = find_mole(new, tx, ty, s)
            if hit and not skin_ok(new, hit[0], hit[1], s):   # 12/03：亮髮絲被當痣、補出一塊模糊斑
                hit = None
            if hit:
                new = remove(new, hit[0], hit[1], hit[2]); tx, ty = hit[0], hit[1]
            if hit or skin_ok(new, tx, ty, s):
                new = draw(new, tx, ty, T_SPEC["rx"] * s, T_SPEC["ry"] * s, T_SPEC["alpha"], T_SPEC["angle"])
                notes.append(f"太陽穴（{'找到舊痣' if hit else '沒找到舊痣'}）({tx:.0f},{ty:.0f})")
            else:
                notes.append(f"太陽穴被遮住：不畫{'（但補掉舊痣）' if hit else ''}")
            # 鼻樑：臉朝左（她右側鼻樑轉到後面）就不畫
            if yaw < -0.15:
                notes.append("鼻樑在背光側：不畫")
            elif skin_ok(new, nx, ny, s):
                # 12/03：模型照抄的鼻樑點跟換算位置差一點，會變成兩顆——先補掉舊點、畫在舊點位置
                nhit = find_mole(new, nx, ny, s * 0.6)
                if nhit and skin_ok(new, nhit[0], nhit[1], s):
                    new = remove(new, nhit[0], nhit[1], nhit[2]); nx, ny = nhit[0], nhit[1]
                new = draw(new, nx, ny, N_SPEC["rx"] * s, N_SPEC["ry"] * s, N_SPEC["alpha"])
                notes.append(f"鼻樑{'（補掉舊點）' if nhit else ''} ({nx:.0f},{ny:.0f})")
            def z(img, x, y):
                r = int(30 * s); H_, W_ = img.shape[:2]
                c = img[max(int(y) - r, 0):min(int(y) + r, H_), max(int(x) - r, 0):min(int(x) + r, W_)]
                return cv2.resize(c, (200, 200), interpolation=cv2.INTER_CUBIC)
            row = np.hstack([z(before, tx, ty), z(new, tx, ty), np.full((200, 8, 3), 255, np.uint8), z(before, nx, ny), z(new, nx, ny)])
            tiles.append((p.name, row))
        wr(out / p.name, new)
        report[p.name] = notes
    # 對照總表：每列一張臉（太陽穴 前｜後 ┃ 鼻樑 前｜後），10 張臉一頁
    for i in range(0, len(tiles), 10):
        wr(out / f"_review_{i // 10 + 1}.jpg", np.vstack([np.vstack([t[1], np.full((6, t[1].shape[1], 3), 255, np.uint8)]) for t in tiles[i:i + 10]]))
    (out / "_report.json").write_text(json.dumps({"tiles": [t[0] for t in tiles], "notes": report}, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in report.items():
        print(k, "｜", "；".join(v))


if __name__ == "__main__":
    main()
