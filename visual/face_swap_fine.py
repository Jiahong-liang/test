# 精修換臉（12/05 長髮街拍）：python -X utf8 face_swap_fine.py 原圖 換臉圖 輸出；在 visual/ 下跑。膚色對齊原圖、原圖髮絲（暗＋black-hat 細線）蓋回、眉毛用原圖；之後再跑 iris_recolor。來源臉只用 A1 沒表情最準
import sys, numpy as np, cv2
sys.path.insert(0,".")
from PIL import Image
from face_morph import landmarks
rd=lambda p: cv2.cvtColor(np.asarray(Image.open(p).convert("RGB")),cv2.COLOR_RGB2BGR)
o=rd(sys.argv[1]); s=rd(sys.argv[2])
L=landmarks(o); ec=[L[33:43].mean(0),L[87:97].mean(0)]; ed=np.linalg.norm(ec[1]-ec[0])
lo=cv2.cvtColor(o,cv2.COLOR_BGR2LAB).astype(np.float32); ls=cv2.cvtColor(s,cv2.COLOR_BGR2LAB).astype(np.float32)
# 換臉影響範圍
chg=(np.abs(s.astype(np.float32)-o.astype(np.float32)).max(2)>6).astype(np.uint8)
chg=cv2.morphologyEx(chg,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
reg=cv2.GaussianBlur(cv2.dilate(chg,np.ones((9,9),np.uint8)).astype(np.float32),(0,0),ed*0.05)
# ①膚色對齊原圖（只看皮膚：亮度夠、不是頭髮）
sk=(chg>0)&(lo[...,0]>110)&(ls[...,0]>110)
for c in range(3):
    ms,ss=ls[...,c][sk].mean(),ls[...,c][sk].std(); mo,so=lo[...,c][sk].mean(),lo[...,c][sk].std()
    k=(so/ss) if c==0 else 1.0
    ls[...,c]=ls[...,c]*(1-reg)+((ls[...,c]-ms)*k+mo)*reg
# ②髮絲：原圖裡的頭髮（很暗）＋細的暗線（black-hat）一律用原圖
Lo=lo[...,0]
kk=int(ed*0.12)|1
bh=cv2.morphologyEx(Lo,cv2.MORPH_BLACKHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(kk,kk)))
hair=((Lo<60)|(bh>22)).astype(np.float32)
# 眼睛、嘴巴內部的暗線不算髮絲
prot=np.zeros(o.shape[:2],np.uint8)
for idx in (range(33,43),range(87,97),range(52,72)):
    cv2.fillConvexPoly(prot,cv2.convexHull(L[list(idx)].astype(np.int32)),1)
prot=cv2.dilate(prot,np.ones((int(ed*0.12)|1,)*2,np.uint8))
hair*=(1-prot)
# ③眉毛用原圖（平直黑眉），羽化
bm=np.zeros(o.shape[:2],np.uint8)
for idx in (range(43,52),range(97,106)):
    cv2.fillConvexPoly(bm,cv2.convexHull(L[list(idx)].astype(np.int32)),1)
bm=cv2.dilate(bm,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(ed*0.2)|1,)*2)).astype(np.float32)
m=np.maximum(cv2.GaussianBlur(hair,(3,3),0),cv2.GaussianBlur(bm,(0,0),ed*0.04))[...,None]
out=cv2.cvtColor(ls.clip(0,255).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)
out=(out*(1-m)+o.astype(np.float32)*m).clip(0,255).astype(np.uint8)
cv2.imencode(".png",out)[1].tofile(sys.argv[3]); print("ok")
