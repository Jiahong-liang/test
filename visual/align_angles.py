"""v12 定稿各髮型：同角度把臉的大小、位置對齊（本機，不花額度），每個角度一個資料夾。
用法：.venv/Scripts/python.exe visual/align_angles.py
輸出：ida/_raw/v12/_compare_對齊/<角度>/<髮型>.jpg ＋ 00_對照.jpg
臉的角度：insightface 偵測框高度＝大小，兩眼中點＝位置；以該角度各款的中位數為準。
背面：沒有臉，對齊頭頂與頭頂中點；頭頂到肩線短於中位數 10% 以上才當成鏡頭偏遠放大，肩線偏低（脖子變長）不縮。
另印每張 vs master_v12 的 ArcFace 相似度，給看臉有沒有飄。
"""
import sys
import warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
V = ROOT / "ida" / "v12"
OUT = ROOT / "ida" / "_raw" / "v12" / "_compare_對齊"
FONT = ImageFont.truetype("C:/Windows/Fonts/msjhbd.ttc", 30)

SETS = [("A1", "法式鮑伯"), ("B2", "長髮"), ("C4", "低髻"), ("D1", "慵懶中低盤髮"),
        ("D1_法式", "D1＋法式瀏海"), ("D2", "鯊魚夾"), ("D5", "木馬捲"), ("E1", "半紮公主頭"),
        ("E2", "鎖骨長髮"), ("E3", "長髮波浪側分"), ("E4", "圓弧短鮑伯")]
VIEWS = [("01_沒表情", "沒表情.png", None), ("02_嘴角微勾", "嘴角微勾.png", None),
         ("03_小真笑", "小真笑.png", None),
         ("04_34朝右", "角度表_甲_34正回頭.png", (0, 0)), ("05_34朝左", "角度表_甲_34正回頭.png", (0, 1)),
         ("06_正面_甲表", "角度表_甲_34正回頭.png", (1, 0)), ("07_回頭", "角度表_甲_34正回頭.png", (1, 1)),
         ("08_側臉朝右", "角度表_乙_側低抬.png", (0, 0)), ("09_側臉朝左", "角度表_乙_側低抬.png", (0, 1)),
         ("10_低頭", "角度表_乙_側低抬.png", (1, 0)), ("11_抬頭", "角度表_乙_側低抬.png", (1, 1)),
         ("12_背面", "背面.png", None)]


def white_runs(m, lo, hi):
    idx = [i for i in range(lo, hi) if m[i] > 240]
    return (min(idx), max(idx)) if idx else (None, None)


def trim(a):
    g = a.mean(2)
    rows, cols = g.mean(1), g.mean(0)
    t, b, l, r = 0, len(rows), 0, len(cols)
    while t < len(rows) // 4 and rows[t] > 240: t += 1
    while b > len(rows) * 3 // 4 and rows[b - 1] > 240: b -= 1
    while l < len(cols) // 4 and cols[l] > 240: l += 1
    while r > len(cols) * 3 // 4 and cols[r - 1] > 240: r -= 1
    return a[t:b, l:r]


def quadrant(a, rc):
    g = a.mean(2)
    H, W = g.shape
    c0, c1 = white_runs(g.mean(0), int(W * .44), int(W * .56))
    r0, r1 = white_runs(g.mean(1), int(H * .44), int(H * .56))
    c0, c1 = (c0, c1) if c0 is not None else (W // 2, W // 2)
    r0, r1 = (r0, r1) if r0 is not None else (H // 2, H // 2)
    r, c = rc
    q = trim(a[0 if r == 0 else r1 + 1:r0 if r == 0 else H, 0 if c == 0 else c1 + 1:c0 if c == 0 else W])
    return q[6:-6, 6:-6]                                   # 切格白邊的殘線


def load(p, rc):
    a = np.asarray(Image.open(p).convert("RGB"))
    return quadrant(a, rc) if rc else trim(a)


def bg_color(a):
    edge = np.concatenate([a[:8].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
    return tuple(int(v) for v in np.median(edge, 0))


def fill_warp(a, M, OW, OH, fade=48):
    """縮放平移；原圖外的區域從邊緣像素漸層到背景色（不鏡射、不留框）。"""
    rep = cv2.warpAffine(a, M, (OW, OH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    valid = cv2.warpAffine(np.full(a.shape[:2], 255, np.uint8), M, (OW, OH), flags=cv2.INTER_NEAREST,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    dist = cv2.distanceTransform((valid == 0).astype(np.uint8), cv2.DIST_L2, 5)
    alpha = np.clip(dist / fade, 0, 1)[..., None]
    bg = np.array(bg_color(a), np.float32)
    return (rep * (1 - alpha) + bg * alpha).clip(0, 255).astype(np.uint8)


def back_measure(a):
    """背面：頭頂列、肩線列、頭頂中點 x。肩線＝黑色寬度到達最底下衣服寬度 78% 的那一列。"""
    dark = a.mean(2) < 70
    H, W = dark.shape
    frac = dark.sum(1) / W
    top = int(np.argmax(frac > 0.12))                      # 頭髮夠寬才算頭頂（排除鯊魚夾、碎髮）
    xs = [np.flatnonzero(dark[r]) for r in range(top, top + 20)]
    cx = float(np.mean([(x[0] + x[-1]) / 2 for x in xs if len(x)]))
    body = float(np.median(frac[int(H * .92):]))          # 最底下衣服的寬度
    r = int(np.argmax(frac[top + 40:] > 0.78 * body)) + top + 40
    return top, r, cx


def main():
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"],
                       allowed_modules=["detection", "recognition", "landmark_2d_106"])
    app.prepare(ctx_id=-1, det_size=(640, 640))
    ref = app.get(cv2.cvtColor(np.asarray(Image.open(ROOT / "ida" / "master_v12.png").convert("RGB")), cv2.COLOR_RGB2BGR))[0]
    ref_e = ref.normed_embedding

    for name, fn, rc in VIEWS:
        items = []
        for code, label in SETS:
            p = V / code / fn
            if not p.exists():
                continue
            a = load(p, rc)
            H, W = a.shape[:2]
            if name == "12_背面":
                top, sh, cx = back_measure(a)
                items.append(dict(code=code, label=label, a=a, size=(sh - top) / W, ax=cx / W, ay=top / W, sim=None))
                continue
            faces = app.get(cv2.cvtColor(a, cv2.COLOR_RGB2BGR))
            if not faces:
                print(f"  {name} {code}：偵測不到臉，略過")
                continue
            f = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
            eye = (f.kps[0] + f.kps[1]) / 2
            items.append(dict(code=code, label=label, a=a, size=(f.bbox[3] - f.bbox[1]) / W,
                              ax=eye[0] / W, ay=eye[1] / W, sim=float(np.dot(ref_e, f.normed_embedding))))
        if not items:
            continue
        # 尺寸都以「圖寬＝1」計，輸出寬 1024
        OW = 1024
        aspect = items[0]["a"].shape[0] / items[0]["a"].shape[1]
        OH = round(OW * aspect)
        size_t = float(np.median([i["size"] for i in items]))
        ax_t = float(np.median([i["ax"] for i in items]))
        ay_t = float(np.median([i["ay"] for i in items]))
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        tiles = []
        print(f"\n{name}（大小以中位數為 1.00）")
        for it in items:
            a = it["a"]
            W = a.shape[1]
            ratio = size_t / it["size"]
            note = ""
            if name == "12_背面":
                # 背面頭頂、頭寬各款本來一致；肩線偏低＝脖子變長（比例飄），不縮。
                # 只有肩線高出中位數 10% 以上（頭也跟著變小）才當成鏡頭拉遠來放大。
                if ratio < 1.10:
                    note = f"｜肩線低 {1 / ratio - 1:.0%}，脖子偏長，不縮" if ratio < 0.95 else ""
                    ratio = 1.0
                else:
                    note = "｜鏡頭偏遠，放大到肩線對齊"
            k = ratio * OW / W          # 原圖像素 → 輸出像素
            tx = ax_t * OW - it["ax"] * W * k
            ty = ay_t * OW - it["ay"] * W * k
            M = np.float32([[k, 0, tx], [0, k, ty]])
            out = fill_warp(a, M, OW, OH)
            Image.fromarray(out).save(d / f"{it['code']}.jpg", quality=92)
            tiles.append((f"{it['code']}  {it['label']}", Image.fromarray(out)))
            sim = f"｜vs 母圖 {it['sim']:.3f}" if it["sim"] is not None else ""
            print(f"  {it['code']:<7} 原本大小 {it['size'] / size_t:.2f}（縮放 ×{ratio:.2f}）{sim}{note}")
        # 對照總表
        CW, LH, GAP, PER = 560, 48, 8, 6
        ch = round(CW * aspect)
        nrow = -(-len(tiles) // PER)
        sheet = Image.new("RGB", (PER * CW + (PER - 1) * GAP, nrow * (ch + LH) + (nrow - 1) * GAP), "white")
        dr = ImageDraw.Draw(sheet)
        for i, (lab, t) in enumerate(tiles):
            x, y = (i % PER) * (CW + GAP), (i // PER) * (ch + LH + GAP)
            dr.rectangle((x, y, x + CW, y + LH), fill=(245, 245, 245))
            dr.text((x + 14, y + 7), lab, fill=(20, 20, 20), font=FONT)
            sheet.paste(t.resize((CW, ch), Image.LANCZOS), (x, y + LH))
            # 對齊參考線：眼睛高度
        ey = round(ay_t * CW + LH)
        for r in range(nrow):
            yy = r * (ch + LH + GAP) + ey
            dr.line((0, yy, sheet.width, yy), fill=(255, 80, 80), width=1)
        sheet.save(d / "00_對照.jpg", quality=90)


if __name__ == "__main__":
    main()
