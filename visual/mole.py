"""Ida 的痣（本機修，不花額度）：拿掉舊痣、畫新痣。
當模組用：from mole import remove, draw
  remove(im, x, y, r)                      # 用周圍皮膚補掉 (x,y) 半徑 r 的痣
  draw(im, x, y, rx, ry, alpha, angle=0)   # 在 (x,y) 畫一顆柔邊的淡褐色痣，alpha＝深淺（0–1）
顏色取自母圖原本那顆痣（淡褐）。"""
import cv2, numpy as np

MOLE_BGR = np.array([95, 108, 140], np.float32)  # 母圖太陽穴痣中心的顏色附近（淡褐）


def remove(im, x, y, r):
    """在附近找一塊乾淨皮膚（沒有頭髮、沒有痣、亮度接近）整塊複製過來，羽化貼上。
    找不到才退回 inpaint（inpaint 靠近髮際線會把黑髮抹進皮膚）。"""
    x, y, r = int(round(x)), int(round(y)), max(2, int(round(r)))
    H, W = im.shape[:2]
    R = r + max(3, r // 2)                         # 貼上範圍（含羽化邊）
    if not (R <= x < W - R and R <= y < H - R):
        return _inpaint(im, x, y, r)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    ring = g[y - R:y + R + 1, x - R:x + R + 1]
    target = np.median(ring[ring > 120]) if (ring > 120).any() else 200
    best = None
    for dist in (2.5, 3.5, 4.5, 6):
        for ang in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            cx, cy = int(x + dist * R * np.cos(ang)), int(y + dist * R * np.sin(ang))
            if not (R <= cx < W - R and R <= cy < H - R):
                continue
            p = g[cy - R:cy + R + 1, cx - R:cx + R + 1]
            if p.min() < 125:                       # 有頭髮或深色東西
                continue
            local = p - cv2.GaussianBlur(p, (0, 0), 3)
            if local.min() < -12:                   # 有小深點（別的痣）
                continue
            score = abs(p.mean() - target) + p.std()
            if best is None or score < best[0]:
                best = (score, cx, cy)
        if best:
            break
    if best is None:
        return _inpaint(im, x, y, r)
    _, cx, cy = best
    src = im[cy - R:cy + R + 1, cx - R:cx + R + 1].astype(np.float32)
    dst = im[y - R:y + R + 1, x - R:x + R + 1].astype(np.float32)
    gd = g[y - R:y + R + 1, x - R:x + R + 1]
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    d = np.sqrt(xx ** 2 + yy ** 2)
    skin = (gd > 120) & (d > r)                                                 # 原處的皮膚（不含痣本身、不含頭髮）
    if skin.sum() > 8:
        src += dst[skin].mean(0) - src[d > r].mean(0)                          # 顏色對齊原處皮膚
    a = np.clip((R - d) / max(1, R - r), 0, 1)                                  # 中心全換、邊緣羽化
    keep = cv2.GaussianBlur((gd > 105).astype(np.float32), (0, 0), 0.8)
    keep[d <= r * 0.45] = 1                                                     # 痣本身（中心）一律換掉
    a = (a * keep)[..., None]                                                   # 頭髮不蓋
    out = im.copy()
    out[y - R:y + R + 1, x - R:x + R + 1] = np.clip(dst * (1 - a) + src * a, 0, 255).astype(np.uint8)
    return out


def _inpaint(im, x, y, r):
    m = np.zeros(im.shape[:2], np.uint8)
    cv2.circle(m, (int(round(x)), int(round(y))), int(round(r)), 255, -1)
    return cv2.inpaint(im, m, 5, cv2.INPAINT_TELEA)


def draw(im, x, y, rx, ry, alpha, angle=0.0):
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.deg2rad(angle)
    dx, dy = xx - x, yy - y
    u = (dx * np.cos(a) + dy * np.sin(a)) / rx
    v = (-dx * np.sin(a) + dy * np.cos(a)) / ry
    g = np.exp(-(u ** 2 + v ** 2) * 1.6)[..., None] * alpha  # 柔邊，中心最深
    out = im.astype(np.float32)
    out = out * (1 - g) + np.minimum(out, MOLE_BGR) * g  # 只往深褐色壓，不會比原本皮膚亮
    return np.clip(out, 0, 255).astype(np.uint8)
