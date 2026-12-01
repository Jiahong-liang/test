"""把單獨產的側臉換進角度表左下格。用法：python angles_fix.py 角度表 側臉圖 輸出"""
import sys, cv2
s = cv2.imread(sys.argv[1]); p = cv2.imread(sys.argv[2])
H, W = s.shape[:2]; h, w = H // 2, W // 2
s[h:H, 0:w] = cv2.resize(p, (w, H - h), interpolation=cv2.INTER_AREA)
cv2.imwrite(sys.argv[3], s, [cv2.IMWRITE_JPEG_QUALITY, 95])
