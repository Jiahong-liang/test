"""她左眼（影像右）眼皮與眼尾偏灰（玩家 2026/12/01「還是有陰影」）：API 看得到兩隻眼才修得對 → 每張臉裁出整張臉送 API
（prompts/fix_lefteye_match.txt：左眼皮修到跟右眼皮一樣亮），縮回後用 patch_paste 的 big 範圍貼回（眼球保留原圖），
貼的強度 k 自動找：讓兩邊上眼皮亮度差最接近 0（正臉；3/4 臉固定 0.7）；修完還暗 >5 就再送一次，最多 3 次。原地覆蓋。
用法：PY visual/lid_fix.py 圖…"""
import sys, os, subprocess, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from pathlib import Path
from face_morph import rd, wr
from patch_paste import paste, faces

ROOT = Path(__file__).resolve().parent
PROMPT = "prompts/fix_lefteye_match.txt"


def lid_diff(im, near):
    """左眼皮 − 右眼皮（LAB 亮度，上眼皮中央一小圈的平均）；near＝要量的那張臉的中心。"""
    q = min(faces(im), key=lambda r: np.linalg.norm(r.landmark_2d_106.mean(0) - near))
    L = q.landmark_2d_106.astype(np.float64)
    Lc = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32), (0, 0), 3)
    v = []
    for g in (L[33:43], L[87:97]):
        w = g[:, 0].max() - g[:, 0].min(); c = g.mean(0) + np.array([0, -0.33 * w])
        mk = np.zeros(Lc.shape, np.uint8); cv2.circle(mk, (int(c[0]), int(c[1])), max(2, int(0.1 * w)), 1, -1)
        v.append(Lc[mk > 0].mean())
    return v[1] - v[0], abs(q.pose[1])


def api_once(im, box, tag):
    x0, y0, s = box
    crop = im[y0:y0 + s, x0:x0 + s]
    tmp = ROOT / "ida" / "_lid_tmp.png"
    cv2.imencode(".png", cv2.resize(crop, (1024, 1024), interpolation=cv2.INTER_LANCZOS4))[1].tofile(str(tmp))
    out = f"_lidfix_{tag}.jpg"
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "gen.py"), PROMPT, out, "--ref", str(tmp), "--model", "gemini-3-pro-image"],
                       capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    tmp.unlink(missing_ok=True)
    got = ROOT / "ida" / out
    if not got.exists():
        print("  API 失敗：", (r.stdout + r.stderr)[-200:]); return None
    fc = cv2.resize(rd(got), (s, s), interpolation=cv2.INTER_AREA)
    full = im.copy(); full[y0:y0 + s, x0:x0 + s] = fc
    return full


for f in sys.argv[1:]:
    im = rd(f); H, W = im.shape[:2]; orig = im
    for k_, q in enumerate(sorted(faces(im), key=lambda r: r.bbox[0])):
        if abs(q.pose[1]) > 45: continue
        near = q.landmark_2d_106.mean(0)
        b = q.bbox; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        s = int(min(1.5 * max(b[2] - b[0], b[3] - b[1]), H, W))
        x0 = int(max(0, min(W - s, cx - s / 2))); y0 = int(max(0, min(H - s, cy - s / 2)))
        d0, yaw = lid_diff(im, near); log = [f"修前 {d0:+.0f}"]
        for it in range(3):
            if d0 > -5: break
            full = api_once(im, (x0, y0, s), f"{Path(f).stem}_{k_}_{it}")
            if full is None: break
            if yaw > 20:
                best = (0.7, *paste(im, full, k=0.7))
            else:
                best = None
                for kk in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
                    r, info = paste(im, full, k=kk); d, _ = lid_diff(r, near)
                    if best is None or abs(d) < abs(best[3]): best = (kk, r, info, d)
                    if d > 2: break
            kk, r, info = best[0], best[1], best[2]
            im = r; d0, _ = lid_diff(im, near); log.append(f"第{it + 1}次 k={kk} → {d0:+.0f}")
        print(f, "臉", k_, f"yaw {yaw:.0f}", "｜".join(log))
    if im is not orig: wr(f, im)                     # 沒修到就不重存（避免多壓一次 JPEG）
