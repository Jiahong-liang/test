"""2026/12/02 新母圖 master_v2：有角度表的 7 款髮型（A1 B1 B2 C4 D1 D2 D5）重產。
每款：髮型單張（相似度 <0.80 重試，最多 3 次取最好）→ 角度表（3/4 <0.75 重試 1 次）→ 側臉另產 1 次 → 合成：左上換髮型單張、左下換側臉。
輸出 ida/v3_*；最後另跑 mole_batch。"""
import re, subprocess, sys, json
from pathlib import Path
import cv2, numpy as np
R = Path(__file__).resolve().parent; PY = sys.executable
rd = lambda p: cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
wr = lambda p, im: cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(str(p))
HAIR = {"A1": "hair_test_bob", "B1": "hair_longcurtain", "B2": "hair_longwispy", "C4": "hair_bunwispy",
        "D1": "hair_frenchbunwispy", "D2": "hair_claw", "D5": "hair_highbunwispy"}
M = "ida/master_v2.jpg"
def gen(prompt, out, refs):
    r = subprocess.run([PY, "gen.py", prompt, out, "--ref", *refs, "--model", "gemini-3-pro-image"],
                       cwd=R, capture_output=True, text=True)
    o = r.stdout + r.stderr; print(o.strip()[-600:], flush=True)
    if "存到" not in o: raise SystemExit(f"產圖失敗：{out}")
    path = re.search(r"存到 (\S+)", o).group(1)
    sims = [float(x) for x in re.findall(r"相似度 ([0-9.]+)", o)]
    return path, sims
def square(im):
    h, w = im.shape[:2]; s = min(h, w); y = (h - s) // 2; x = (w - s) // 2
    return im[y:y + s, x:x + s]
res = {}
for k in ([a for a in sys.argv[1:] if not a.startswith("--")] or HAIR):
    print(f"===== {k} =====", flush=True)
    if "--have-hair" in sys.argv:  # 髮型單張已選好，直接用 ida/v3_髮型_{k}.jpg
        hair, hs = f"ida/v3_髮型_{k}.jpg", []
    else:
        best = None
        for t in range(1, 4):
            p, s = gen(f"prompts/v2/{HAIR[k]}_edit.txt", f"v3_髮型_{k}" + ("" if t == 1 else f"_t{t}"), [M])
            if best is None or (s and s[0] > best[1][0]): best = (p, s)
            if s and s[0] >= 0.80: break
        hair, hs = best
    for t in range(1, 3):
        sheet, ss = gen(f"prompts/v2/angles_{k}.txt", f"v3_angles_{k}" + ("" if t == 1 else f"_t{t}"), [M, hair, "ida/turnaround_v3.jpg"])
        if len(ss) >= 2 and ss[1] >= 0.75: break
    prof, ps = gen(f"prompts/v2/profile_{k}.txt", f"v3_profile_{k}", ["ida/profile_ref_v3.jpg", M, hair])
    S = rd(R / sheet); H, W = S.shape[:2]; h, w = H // 2, W // 2
    S[:h, :w] = cv2.resize(square(rd(R / hair) if not Path(hair).is_absolute() else rd(hair)), (w, h), interpolation=cv2.INTER_AREA)
    S[h:, :w] = cv2.resize(square(rd(prof)), (w, H - h), interpolation=cv2.INTER_AREA)
    out = R / f"ida/v3_角度_{k}.jpg"; wr(out, S)
    res[k] = dict(hair=str(hair), hair_sim=hs, sheet=sheet, sheet_sims=ss, profile=prof, profile_sim=ps, final=str(out))
    (R / "ida/_v3_angles_report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print("ALL DONE", flush=True)
