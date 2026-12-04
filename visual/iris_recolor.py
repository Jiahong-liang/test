import cv2,numpy as np,sys
from face_morph import rd, landmarks
def recolor(src,dst,tb=125.5,lg=1.12):
    I=rd(src); L=landmarks(I)
    lab=cv2.cvtColor(I,cv2.COLOR_BGR2LAB).astype(np.float32); H,W=I.shape[:2]; yy,xx=np.mgrid[:H,:W]
    M=np.zeros((H,W),np.float32); PUP=np.zeros((H,W),np.float32)
    chroma=np.hypot(lab[...,1]-128,lab[...,2]-128)
    for idx in (range(33,43),range(87,97)):
        pts=L[list(idx)]
        hull=np.zeros((H,W),np.uint8); cv2.fillPoly(hull,[cv2.convexHull(pts.astype(np.int32))],1)
        Lv=lab[...,0]; Lc=Lv[hull>0]
        dark=(hull>0)&(Lv<np.percentile(Lc,25)); cy,cx=yy[dark].mean(),xx[dark].mean()
        r=np.ptp(pts[:,1])*0.80
        circ=((yy-cy)**2+(xx-cx)**2)<r*r
        sclera=(Lv>np.percentile(Lc,80)*0.92)&(chroma<7)
        m=(hull>0)&circ&~sclera&~(lab[...,1]-128>9)
        M=np.maximum(M,m.astype(np.float32))
        PUP=np.maximum(PUP,(((yy-cy)**2+(xx-cx)**2)<(r*0.25)**2).astype(np.float32))
    M=cv2.GaussianBlur(M,(0,0),1.2); ring=M*(1-cv2.GaussianBlur(PUP,(0,0),1.5))
    out=lab.copy()
    out[...,1]=lab[...,1]*(1-M)+128.5*M; out[...,2]=lab[...,2]*(1-M)+tb*M
    out[...,0]=lab[...,0]*(1-ring)+lab[...,0]*lg*ring
    cv2.imencode(".png",cv2.cvtColor(np.clip(out,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR))[1].tofile(dst)  # 中文路徑也能寫

if __name__ == "__main__":
    # 用法：.venv/bin/python iris_recolor.py 原圖 輸出 [b目標=125.5] [虹膜環亮度倍率=1.12]
    # 眼珠改回冷灰帶藍（LAB a≈+0.5、b 目標 128 以下＝偏冷）；瞳孔不提亮。偏太藍就把 b 調高、偏太亮就把倍率調低。
    a = sys.argv[1:]
    recolor(a[0], a[1], *(float(x) for x in a[2:4]))
