"""Ida 同一人檢測：ArcFace 相似度＋臉部比例（insightface buffalo_l，106 點定位）。

用法：
  visual/.venv/bin/python visual/face_check.py 母圖.png 其他圖1.png 其他圖2.png ...
  圖裡有多張臉（轉身表／表情表）會由左到右每張臉各算一次。

輸出：每張臉 vs 母圖的 cosine 相似度、比例差異（%）、眼尾角度，超出門檻標 ⚠。
門檻 THRESH 先用預設值，拿到轉身表／表情表後校準。側臉比例量不準，只看相似度＋人工。
"""
import sys
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import cv2

THRESH = {"sim": 0.60, "sim_side": 0.50, "ratio_pct": 8.0}  # 2026/12/01 用玩家三張同一人校準：正臉約 0.95、側臉約 0.7


def load(path):
    img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)  # Windows 的 cv2.imread 讀不了中文路徑
    if img is None:
        sys.exit(f"讀不到圖：{path}")
    return img


def eye_corners(lm, center, radius):
    pts = lm[np.linalg.norm(lm - center, axis=1) < radius]
    if len(pts) < 4:
        return None
    return pts[pts[:, 0].argmin()], pts[pts[:, 0].argmax()]


def measures(f):
    kps = f.kps  # 左眼、右眼、鼻尖、左嘴角、右嘴角（影像座標的左右）
    lm = f.landmark_2d_106
    x1, y1, x2, y2 = f.bbox
    face_w, face_h = x2 - x1, y2 - y1
    eye_d = np.linalg.norm(kps[1] - kps[0])
    mouth_w = np.linalg.norm(kps[4] - kps[3])
    eye_mid = (kps[0] + kps[1]) / 2
    mouth_mid = (kps[3] + kps[4]) / 2
    m = {
        "眼距/臉寬": eye_d / face_w,
        "嘴寬/眼距": mouth_w / eye_d,
        "鼻到嘴/眼到嘴": np.linalg.norm(mouth_mid - kps[2]) / np.linalg.norm(mouth_mid - eye_mid),
        "臉長/臉寬": face_h / face_w,
    }
    # 眼寬與眼尾角度（從 106 點取每隻眼睛附近的點，最左最右＝眼角）
    r = eye_d * 0.35
    L = eye_corners(lm, kps[0], r)
    R = eye_corners(lm, kps[1], r)
    if L and R:
        eye_w = (np.linalg.norm(L[1] - L[0]) + np.linalg.norm(R[1] - R[0])) / 2
        m["內眼角距/眼寬"] = np.linalg.norm(R[0] - L[1]) / eye_w
        # 影像左側那隻眼：外眼角＝最左點；右側那隻：外眼角＝最右點；正＝外眼角比內眼角高（上揚）
        tilt_l = np.degrees(np.arctan2(L[1][1] - L[0][1], L[1][0] - L[0][0]))
        tilt_r = np.degrees(np.arctan2(R[0][1] - R[1][1], R[1][0] - R[0][0]))
        m["眼尾角度°"] = (tilt_l + tilt_r) / 2
    # 頭部轉角（yaw）：鼻尖偏離兩眼中線的程度，太側就不比比例
    m["_yaw"] = (kps[2][0] - eye_mid[0]) / eye_d
    return {k: float(v) for k, v in m.items()}


def main(paths):
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"],
                       allowed_modules=["detection", "recognition", "landmark_2d_106"])
    app.prepare(ctx_id=-1, det_size=(640, 640))

    ref_faces = app.get(load(paths[0]))
    if len(ref_faces) != 1:
        sys.exit(f"母圖要剛好一張臉，偵測到 {len(ref_faces)} 張")
    ref = ref_faces[0]
    ref_m = measures(ref)
    print(f"母圖 {paths[0]}\n   " + "｜".join(f"{k}={v:.3f}" for k, v in ref_m.items() if not k.startswith("_")))

    for path in paths[1:]:
        img_ = load(path)
        H_, W_ = img_.shape[:2]
        faces = sorted(app.get(img_), key=lambda f: ((f.bbox[1] + f.bbox[3]) / 2 > H_ / 2, f.bbox[0]))
        if not faces:
            print(f"\n{path}：偵測不到臉（側面／背面常見 → 人工看）")
            continue
        for i, f in enumerate(faces, 1):
            sim = float(np.dot(ref.normed_embedding, f.normed_embedding))
            m = measures(f)
            flags = ["相似度低"] if sim < (THRESH["sim_side"] if abs(m["_yaw"]) > 0.25 else THRESH["sim"]) else []
            cx, cy = (f.bbox[0] + f.bbox[2]) / 2, (f.bbox[1] + f.bbox[3]) / 2
            pos = ("上" if cy < H_ / 2 else "下") + ("左" if cx < W_ / 2 else "右")
            out = [f"\n{path} 臉{i}（{pos}）：相似度 {sim:.3f}（yaw {m['_yaw']:+.2f}）"]
            if abs(m["_yaw"]) > 0.25:
                out.append("   角度太側，比例不比（只看相似度＋人工）")
            else:
                parts = []
                for k, v in m.items():
                    if k.startswith("_") or k not in ref_m:
                        continue
                    if k == "眼尾角度°":
                        parts.append(f"{k} {v:+.1f}（母圖 {ref_m[k]:+.1f}）")
                    else:
                        pct = (v - ref_m[k]) / ref_m[k] * 100
                        parts.append(f"{k} {pct:+.1f}%")
                        if abs(pct) > THRESH["ratio_pct"]:
                            flags.append(f"{k}偏")
                out.append("   " + "｜".join(parts))
            out.append("   " + ("⚠ " + "、".join(flags) if flags else "✓ 通過"))
            print("\n".join(out))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
