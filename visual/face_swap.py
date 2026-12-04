# 用法：python -X utf8 face_swap.py 來源臉1,來源臉2,... 目標圖 輸出 [目標圖 輸出 ...]（inswapper_128＋GFPGAN，模型在 ~/.insightface/models/swap/）
import warnings; warnings.filterwarnings("ignore")
import sys, numpy as np, cv2, onnxruntime as ort
from pathlib import Path
from PIL import Image
import insightface
from insightface.app import FaceAnalysis
M=Path.home()/".insightface/models/swap"
app=FaceAnalysis(name="buffalo_l",providers=["CPUExecutionProvider"],allowed_modules=["detection","recognition","landmark_2d_106"]); app.prepare(ctx_id=-1,det_size=(640,640))
sw=insightface.model_zoo.get_model(str(M/"inswapper_128.onnx"),providers=["CPUExecutionProvider"])
gf=ort.InferenceSession(str(M/"gfpgan_1.4.onnx"),providers=["CPUExecutionProvider"])
T=np.array([[0.37691676,0.46864664],[0.62285697,0.46912813],[0.50123859,0.61331904],[0.39308822,0.72541100],[0.61150205,0.72490465]],np.float32)*512
rd=lambda p: cv2.cvtColor(np.asarray(Image.open(p).convert("RGB")),cv2.COLOR_RGB2BGR)
big=lambda a: max(app.get(a),key=lambda f:(f.det_score>0.75, f.bbox[3]-f.bbox[1]))  # 先挑偵測清楚的臉（避開前景糊掉的路人），再挑大的
def restore(img, f, blend=0.8):
    Mx,_=cv2.estimateAffinePartial2D(f.kps.astype(np.float32),T,method=cv2.LMEDS)
    crop=cv2.warpAffine(img,Mx,(512,512),borderMode=cv2.BORDER_REPLICATE)
    x=crop[:,:,::-1].astype(np.float32)/255; x=(x-0.5)/0.5; x=x.transpose(2,0,1)[None]
    inp={gf.get_inputs()[0].name:x}
    if len(gf.get_inputs())>1: inp[gf.get_inputs()[1].name]=np.array([0.7],np.float64)
    y=gf.run(None,inp)[0][0].transpose(1,2,0); y=np.clip((y+1)/2,0,1)[:,:,::-1]*255
    mask=np.zeros((512,512),np.float32); cv2.ellipse(mask,(256,280),(170,215),0,0,360,1,-1)
    mask=cv2.GaussianBlur(mask,(0,0),25)*blend
    Mi=cv2.invertAffineTransform(Mx); H,W=img.shape[:2]
    yb=cv2.warpAffine(y.astype(np.float32),Mi,(W,H)); mb=cv2.warpAffine(mask,Mi,(W,H))[...,None]
    return (img*(1-mb)+yb*mb).clip(0,255).astype(np.uint8)
srcs=[rd(p) for p in sys.argv[1].split(",")]
sf=[big(a) for a in srcs]; src=sf[0]
e=np.mean([f.normed_embedding for f in sf],0); src.embedding=e/np.linalg.norm(e)*np.linalg.norm(sf[0].embedding)
for t,o in zip(sys.argv[2::2],sys.argv[3::2]):
    a=rd(t); f=big(a)
    out=sw.get(a,f,src,paste_back=True)
    out=restore(out,big(out))
    cv2.imencode(".png",out)[1].tofile(o); print("ok",o)
