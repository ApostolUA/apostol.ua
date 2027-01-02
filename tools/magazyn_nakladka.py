# Накладає справжню пласку обкладинку на лицьову сторону книжки, намальованої ChatGPT: об'єм і світло лишаються його, малюнок і літери справжні.
# Запуск: python3 tools/magazyn_nakladka.py <пласка обкладинка> <картинка ChatGPT> <куди зберегти png>
import cv2, numpy as np, sys
def overlay(flat_p, gpt_p, out_p):
    flat=cv2.imread(flat_p)
    a=flat.min(2); ys=np.where((a<245).mean(1)>0.03)[0]; xs=np.where((a<245).mean(0)>0.03)[0]   # білі поля картинки не є обкладинкою
    flat=flat[ys[0]:ys[-1]+1, xs[0]:xs[-1]+1]
    g=cv2.imread(gpt_p, cv2.IMREAD_UNCHANGED)
    if g.shape[2]==3: g=np.dstack([g,np.full(g.shape[:2],255,np.uint8)])
    gb=g[:,:,:3]; al=g[:,:,3]
    s=cv2.SIFT_create(6000)
    k1,d1=s.detectAndCompute(cv2.cvtColor(flat,cv2.COLOR_BGR2GRAY),None)
    k2,d2=s.detectAndCompute(cv2.cvtColor(gb,cv2.COLOR_BGR2GRAY),al)
    m=cv2.BFMatcher().knnMatch(d1,d2,k=2)
    good=[a for a,b in m if a.distance<0.75*b.distance]
    src=np.float32([k1[a.queryIdx].pt for a in good]); dst=np.float32([k2[a.trainIdx].pt for a in good])
    H,inl=cv2.findHomography(src,dst,cv2.RANSAC,4.0)
    n=int(inl.sum()); h,w=flat.shape[:2]
    quad=cv2.perspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]).reshape(-1,1,2),H).reshape(-1,2)
    size=(gb.shape[1],gb.shape[0])
    # upscale flat first for sharper warp
    warp=cv2.warpPerspective(flat,H,size,flags=cv2.INTER_LANCZOS4)
    mask=cv2.warpPerspective(np.full((h,w),255,np.uint8),H,size)
    # освітлення GPT: низькі частоти відношення яскравості
    k=int(max(size)*0.06)|1
    lg=cv2.GaussianBlur(cv2.cvtColor(gb,cv2.COLOR_BGR2GRAY).astype(np.float32),(k,k),0)+1
    lw=cv2.GaussianBlur(cv2.cvtColor(warp,cv2.COLOR_BGR2GRAY).astype(np.float32),(k,k),0)+1
    ratio=np.clip(lg/lw,0.75,1.25)[:,:,None]
    lit=np.clip(warp.astype(np.float32)*ratio,0,255)
    # накладаємо лише всередині лицьової сторони, з відступом від краю, щоб лишилися його краї й корінець
    e=max(3,int(max(size)*0.004)); m2=cv2.erode(mask,np.ones((e,e),np.uint8)); m2=cv2.bitwise_and(m2,al)
    m2=cv2.GaussianBlur(m2,(0,0),1.2).astype(np.float32)[:,:,None]/255
    out=gb.astype(np.float32)*(1-m2)+lit*m2
    cv2.imwrite(out_p,np.dstack([out.astype(np.uint8),al]))
    return n,len(good),quad.round().tolist()
if __name__=='__main__': print(overlay(*sys.argv[1:4]))
