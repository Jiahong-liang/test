"""笑出來的明暗起伏與細紋往母圖收（本機，玩家 2026/12/02「笑肌太明顯、陰影皺紋太多」）。
母圖照表情的五官位置變形對齊（TPS，106 點）當作「她不笑時臉上該有的明暗」：
  形狀層（σ4–60：笑肌、法令凹影、眼下暗帶、臉側陰影）＝只把「比母圖多出來的起伏」收掉 (1-k)；
  細紋層（σ0.8–4）＝剪到母圖同位置毛孔的起伏程度（毛孔留著，紋路線剪掉）。
整張臉一起做、邊緣羽化，眼睛／眉毛／嘴唇／鼻孔不動——不是圈一塊補一塊（fold_fill 在笑臉上會變色塊，被打回）。
會把痣也剪淡：一律用加痣前的圖修，修完再跑 mole_batch。
用法：PY visual/expr_soften.py 表情圖 輸出 [k=0.15] [--keep='[[[x,y],...]]']   k＝笑造成的起伏留幾成；
     --keep＝不動的多邊形（照片座標）：**手在臉前面一定要圈**，不然手會被當成臉往母圖收、變半透明（#11 擋笑）"""
import sys, warnings; warnings.filterwarnings('ignore')
import cv2, numpy as np
from face_morph import rd, wr, landmarks, warp

from pathlib import Path
MASTER = str(Path(__file__).resolve().parent / 'ida' / '_old_v10' / 'master.png')


def skin_mask(im, L):
    H, W = im.shape[:2]
    Lc = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 0]
    sk = np.zeros((H, W), np.uint8); cv2.fillPoly(sk, [cv2.convexHull(np.int32(L[0:33]))], 1)
    # 額頭：往上延伸到眉上
    br = np.int32(np.vstack([L[43:52], L[97:106]])); top = br.copy(); top[:, 1] -= int(0.6 * np.ptp(L[33:43, 0]) + 0.6 * np.ptp(L[87:97, 0]))
    cv2.fillPoly(sk, [cv2.convexHull(np.vstack([br, top]))], 1)
    sk &= (cv2.GaussianBlur(Lc, (0, 0), 3) > 105).astype(np.uint8)   # 頭髮、手的陰影不算
    return sk


BIG = 60


def bands(Lc, sk):
    skf = sk.astype(np.float32)
    big = cv2.GaussianBlur(Lc * skf, (0, 0), BIG) / np.maximum(cv2.GaussianBlur(skf, (0, 0), BIG), 1e-3)
    s3 = cv2.GaussianBlur(Lc, (0, 0), 4)
    s1 = cv2.GaussianBlur(Lc, (0, 0), 0.8)
    return s3 - big, s1 - s3            # 形狀（笑肌、法令凹影、臉側陰影）、摺痕（細紋線）


def soften(im, k=0.15, kc=0.0, keep=()):
    H, W = im.shape[:2]
    M = rd(MASTER); Lx = landmarks(im); Lm = landmarks(M)
    if M.shape[:2] != (H, W):                                             # 母圖跟表情圖尺寸不同：母圖放進同尺寸畫布（左上對齊，點位不變）
        M = cv2.copyMakeBorder(M, 0, max(H - M.shape[0], 0), 0, max(W - M.shape[1], 0), cv2.BORDER_REPLICATE)[:H, :W]
    Mw = warp(M, Lm, Lx)                                                  # 母圖變形成這張的五官位置
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    labm = cv2.cvtColor(Mw, cv2.COLOR_BGR2LAB).astype(np.float32)
    sk = skin_mask(im, Lx) & skin_mask(Mw, Lx)
    # 不動：眼睛、眉毛、嘴唇、鼻孔
    ex = np.zeros((H, W), np.uint8)
    w = (np.ptp(Lx[33:43, 0]) + np.ptp(Lx[87:97, 0])) / 2
    for g in (Lx[33:43], Lx[87:97], Lx[43:52], Lx[97:106], Lx[52:72]): cv2.fillPoly(ex, [cv2.convexHull(np.int32(g))], 1)
    ex = cv2.dilate(ex, np.ones((int(0.12 * w),) * 2, np.uint8))
    nos = np.zeros((H, W), np.uint8); cv2.fillPoly(nos, [cv2.convexHull(np.int32(Lx[[76, 77, 78, 79, 80, 85, 84, 83, 82]]))], 1)
    ex |= cv2.dilate(nos, np.ones((5, 5), np.uint8))
    kp = np.zeros((H, W), np.uint8)
    for P in keep: cv2.fillPoly(kp, [np.int32(P)], 1)
    ex |= cv2.dilate(kp, np.ones((15, 15), np.uint8))
    wt = cv2.GaussianBlur((cv2.erode(sk, np.ones((9, 9), np.uint8)) & (1 - ex)).astype(np.float32), (0, 0), 6)
    out = lab.copy()
    for ch, kk in ((0, k), (1, 0.5 + 0.5 * k), (2, 0.5 + 0.5 * k)):
        bx, cx = bands(lab[..., ch], sk); bm, _ = bands(labm[..., ch], sk)
        D = bx - bm                                                       # 表情多出來的起伏
        out[..., ch] -= (1 - kk) * D * wt
        if ch == 0:                                                       # 細紋線：壓到母圖同位置毛孔的起伏程度（毛孔留著，線條剪掉）
            _, cm = bands(labm[..., 0], sk)
            t_ = 1.6 * np.sqrt(cv2.GaussianBlur(cm ** 2, (0, 0), 8)) + 0.5
            cl = np.clip(cx, -t_, t_)
            out[..., 0] += (cl - cx) * wt * (1 - kc)
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR), Mw


if __name__ == '__main__':
    import json
    kw = [a for a in sys.argv[1:] if a.startswith('--keep=')]; pos = [a for a in sys.argv[1:] if not a.startswith('--')]
    im = rd(pos[0]); k = float(pos[2]) if len(pos) > 2 else 0.15
    out, Mw = soften(im, k, keep=json.loads(kw[0][7:]) if kw else ())
    sys.argv[2] = pos[1]
    wr(sys.argv[2], out); print('→', sys.argv[2])
