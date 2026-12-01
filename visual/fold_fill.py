"""法令紋＋嘴角外側陰影補平（玩家 2026/12/02 #5 使壞「看起來很老」，本機、不用 API）。
範圍內的明暗與顏色整個拿掉，用外圍正常皮膚平滑擴散補進來（嘴唇、鼻翼、頭髮不當參考），最細膚質從原圖加回、
紋路細線的亮暗壓到毛孔程度（clip）。範圍限制在臉輪廓內、離臉邊 7px（不然會把頭髮補成皮膚）。
「收幾成」的做法（undereye_flat 那種）紋路永遠留兩到五成，玩家說「完全不行」。
用法：PY visual/fold_fill.py 圖 輸出 '[[[x,y],...],[[x,y],...]]'（照片座標的多邊形＝玩家圈的範圍） [a=1.0] [clip=2.5]"""
import sys, json, warnings
warnings.filterwarnings('ignore')
import cv2, numpy as np
from face_morph import rd, wr, landmarks


def fill(im, polys, a=1.0, tex_s=1.6, clip=2.5):
    H, W = im.shape[:2]; L = landmarks(im)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    low = cv2.GaussianBlur(lab, (0, 0), tex_s); tex = lab - low                  # 最細膚質留著
    R = np.zeros((H, W), np.uint8)
    for P in polys: cv2.fillPoly(R, [np.int32(P)], 1)
    face = np.zeros((H, W), np.uint8); cv2.fillPoly(face, [cv2.convexHull(np.int32(L[0:33]))], 1)
    face &= (cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 3) > 95).astype(np.uint8)   # 臉輪廓內、而且是皮膚（陰影那側的皮膚也要算）
    R &= cv2.erode(face, np.ones((15, 15), np.uint8))                            # 離臉邊留一點距離
    lip = np.zeros((H, W), np.uint8); cv2.fillPoly(lip, [cv2.convexHull(np.int32(L[52:72]))], 1)
    nose = np.zeros((H, W), np.uint8); cv2.fillPoly(nose, [cv2.convexHull(np.int32(L[[76, 77, 78, 79, 80, 85, 84, 83, 82]]))], 1)
    ex = cv2.dilate(lip, np.ones((3, 3), np.uint8)) | cv2.dilate(nose, np.ones((7, 7), np.uint8))   # 嘴唇只留一點點：嘴角旁的紋路也要補到
    eye = np.zeros((H, W), np.uint8)
    for g in (L[33:43], L[87:97]): cv2.fillPoly(eye, [cv2.convexHull(np.int32(g))], 1)
    ex = ex | cv2.dilate(eye, np.ones((9, 9), np.uint8))                          # 眼睛（睫毛、眼皮邊）不補也不當參考
    ex = ex | ((lab[..., 0] < 95) & (R == 0)).astype(np.uint8)                  # 範圍外的頭髮、太暗的不當參考
    ys, xs = np.where(R > 0)
    y0, y1 = max(0, ys.min() - 30), min(H, ys.max() + 30); x0, x1 = max(0, xs.min() - 30), min(W, xs.max() + 30)
    sub = low[y0:y1, x0:x1].copy(); r = R[y0:y1, x0:x1] > 0; v = ex[y0:y1, x0:x1] == 0
    unk = r & v; known = v & ~r
    sub[unk] = sub[known].mean(0)
    vf = v.astype(np.float32)[..., None]
    for _ in range(4000):                                                        # 外圍皮膚往內平滑擴散（嘴唇鼻子不算）
        s = sub * vf
        num = np.zeros_like(sub); cnt = np.zeros(sub.shape[:2] + (1,), np.float32)
        num[1:] += s[:-1]; cnt[1:] += vf[:-1]
        num[:-1] += s[1:]; cnt[:-1] += vf[1:]
        num[:, 1:] += s[:, :-1]; cnt[:, 1:] += vf[:, :-1]
        num[:, :-1] += s[:, 1:]; cnt[:, :-1] += vf[:, 1:]
        sub[unk] = (num / np.maximum(cnt, 1))[unk]
    F = low.copy(); F[y0:y1, x0:x1] = sub
    m = cv2.GaussianBlur((R & (ex == 0)).astype(np.float32), (0, 0), 4)[..., None] * a
    tl = tex[..., 0]; tex[..., 0] = tl * (1 - m[..., 0]) + np.clip(tl, -clip, clip) * m[..., 0]   # 範圍內：紋路的暗線和亮邊壓到毛孔程度
    out = low * (1 - m) + F * m + tex
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR), R


if __name__ == "__main__":
    im = rd(sys.argv[1]); polys = json.loads(sys.argv[3])
    a = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    c = float(sys.argv[5]) if len(sys.argv) > 5 else 2.5
    out, _ = fill(im, polys, a, clip=c)
    wr(sys.argv[2], out); print("補平 →", sys.argv[2])
