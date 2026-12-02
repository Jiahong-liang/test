"""精準去小點（2026-12-02 v9_05 用）：在 (x,y) 半徑 R 內找比周圍暗的連通塊 → 小遮罩 inpaint → 補回單色顆粒。
比 mole.remove 乾淨（不留淡色補丁）；R 要小到不碰頭髮。用法：from dotfix import fix; im,info=fix(im,x,y,R=6)"""
import cv2,numpy as np
def fix(im,x,y,R=8,thr=0.5,seed=0):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
    d=cv2.GaussianBlur(g,(0,0),5)-g
    w=np.zeros_like(d); w[y-R:y+R+1,x-R:x+R+1]=d[y-R:y+R+1,x-R:x+R+1]
    m=(w>max(w.max()*thr,4)).astype(np.uint8)
    n,lab,st,cen=cv2.connectedComponentsWithStats(m)
    yy,xx=np.unravel_index(w.argmax(),w.shape)
    m=(lab==lab[yy,xx]).astype(np.uint8)
    m=cv2.dilate(m,np.ones((5,5),np.uint8))
    out=cv2.inpaint(im,m*255,4,cv2.INPAINT_TELEA).astype(np.float32)
    hp=im.astype(np.float32)-cv2.GaussianBlur(im.astype(np.float32),(0,0),2)
    ring=cv2.dilate(m,np.ones((15,15),np.uint8))-m
    sd=hp[ring>0].std(0)
    rng=np.random.default_rng(seed)
    noise=cv2.GaussianBlur(rng.normal(0,1,im.shape[:2]).astype(np.float32),(0,0),0.7)
    noise=(noise/noise.std())[...,None]*sd.mean()*0.8
    mm=cv2.GaussianBlur(m.astype(np.float32),(0,0),1)[...,None]
    out=out+noise*(m[...,None]>0)
    res=im*(1-mm)+out*mm
    return np.clip(res,0,255).astype(np.uint8),(int(xx),int(yy),int(m.sum()))
