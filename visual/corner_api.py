"""她左眼（影像右）眼尾灰影：用 API 修（玩家 2026/12/01；本機提亮的 eye_corner.py 失敗不用）。
流程：每張臉（|yaw|>45 跳過）照母圖比例裁出左眼周圍（以眼寬 w 為單位：中心＝眼中心＋(0.366w, 0.199w)，邊長 3.51w）→ 放大到 1024 送 gen.py
→ 縮回、相位對齊 → patch_paste 只貼眼尾那一塊回原圖（色調對齊、羽化）。原地覆蓋。
用法：PY visual/corner_api.py [--prompt prompts/xxx.txt] [--ref2 參考圖] 圖…   （每張臉花 1 次額度）"""
import sys, subprocess, os, warnings
warnings.filterwarnings("ignore")
import cv2, numpy as np
from pathlib import Path
from face_morph import rd, wr
from patch_paste import paste, faces

ROOT = Path(__file__).resolve().parent
PY = sys.executable
args = sys.argv[1:]
prompt = "prompts/fix_leftcorner_shadow_one.txt"
extra = []
if "--ref2" in args:                       # 第二張參考圖（例如修好的母圖眼周，當膚色參考）
    i = args.index("--ref2"); extra = [args[i + 1]]; del args[i:i + 2]
if "--prompt" in args:
    i = args.index("--prompt"); prompt = args[i + 1]; del args[i:i + 2]

for f in args:
    im = rd(f); H, W = im.shape[:2]; done = 0
    for k, q in enumerate(sorted(faces(im), key=lambda r: r.bbox[0])):
        if abs(q.pose[1]) > 45: continue
        L = q.landmark_2d_106.astype(np.float64)
        E = L[87:97]; w = E[:, 0].max() - E[:, 0].min(); c = E.mean(0)
        s = int(round(3.51 * w)); cx, cy = c[0] + 0.366 * w, c[1] + 0.199 * w
        x0, y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
        x0 = max(0, min(W - s, x0)); y0 = max(0, min(H - s, y0))
        crop = im[y0:y0 + s, x0:x0 + s]
        tmp = ROOT / "ida" / "_crop_tmp.png"
        cv2.imencode(".png", cv2.resize(crop, (1024, 1024), interpolation=cv2.INTER_LANCZOS4))[1].tofile(str(tmp))
        out_name = f"_fixc_{Path(f).stem}_{k}.jpg"
        r = subprocess.run([PY, "-X", "utf8", str(ROOT / "gen.py"), prompt, out_name, "--ref", str(tmp), *extra, "--model", "gemini-3-pro-image"],
                           capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        tmp.unlink(missing_ok=True)
        got = ROOT / "ida" / out_name
        if not got.exists():
            print(f, "臉", k, "API 失敗：", (r.stdout + r.stderr)[-300:]); continue
        fc = cv2.resize(rd(got), (s, s), interpolation=cv2.INTER_AREA)
        g = lambda x: cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32)
        (dx, dy), _ = cv2.phaseCorrelate(g(crop), g(fc))
        fc = cv2.warpAffine(fc, np.float32([[1, 0, -dx], [0, 1, -dy]]), (s, s), borderMode=cv2.BORDER_REPLICATE)
        full = im.copy(); full[y0:y0 + s, x0:x0 + s] = fc
        res, info = paste(im, full)
        # paste 會貼所有臉；只留這張臉的那塊：用 full 只改了 crop 範圍，其他臉的 al≈原圖
        im = res; done += 1
        print(f, "臉", k, f"位移 {dx:.2f},{dy:.2f}", info, "｜", [l for l in r.stdout.splitlines() if "次｜" in l][-1:])
    if done: wr(f, im)
    print(f, f"修了 {done} 張臉")
