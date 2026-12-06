"""Recover the supplied teahouse screenshot's ordinary camera by sampling real right-drag angles."""
import argparse,json,shutil,sys,time
from pathlib import Path
import cv2,numpy as np
from inspect_reported import ROOT,CASES,SEEDS,RightDragLive,sha

def score(ref,img):
    sift=cv2.SIFT_create(nfeatures=2500)
    def features(i,reference):
        h,w=i.shape[:2];m=np.zeros((h,w),np.uint8)
        m[int(h*.17):int(h*.80),int(w*.17):int(w*.89)]=255
        return sift.detectAndCompute(i,m)
    if not isinstance(ref,tuple):ref=features(ref,True)
    k,d=ref;kd,dd=features(img,False)
    good=[m for (m,n) in cv2.BFMatcher().knnMatch(d,dd,k=2) if m.distance<.72*n.distance]
    if len(good)<5:return ref,dict(inliers=0,matches=len(good))
    a=np.float32([k[m.queryIdx].pt for m in good]);b=np.float32([kd[m.trainIdx].pt for m in good])
    affine,mask=cv2.estimateAffinePartial2D(a,b,ransacReprojThreshold=4.5,maxIters=4000)
    if affine is None:return ref,dict(inliers=0,matches=len(good))
    return ref,dict(inliers=int(mask.sum()),matches=len(good),affine=affine.round(5).tolist())

def search(player,session,out,source,fine=False):
    out.mkdir(parents=True,exist_ok=True)
    seed=SEEDS/CASES["returnTea"][0];g=RightDragLive(player,session,seed=seed,trace=True)
    ref=cv2.imread(str(source),cv2.IMREAD_GRAYSCALE)
    scores=[];best=-1
    try:
        g.enter("returnTea");g.tap(0x24,"Home")
        for zoom in ([1] if fine else range(2)):
            if zoom:g.zoom(120)
            for ix,pitch in enumerate(([-3,1,5,8] if fine else [-8,2,12])):
                angles=[-54,-58,-61,-64,-67] if fine else [-36,-48,-60,-72]
                for yaw in (angles[::-1] if ix%2 else angles):
                    g.turn(yaw,1.25);g.tilt(pitch,1.1);time.sleep(.34)
                    candidate=g.capture(session/f"camera-{zoom}-{yaw}-{pitch}.png")
                    ref,v=score(ref,cv2.imread(str(candidate),cv2.IMREAD_GRAYSCALE));v.update(dict(zoom=zoom,view=g.view(),photo=candidate.name));scores.append(v)
                    if v["inliers"]>best:
                        best=v["inliers"];shutil.copyfile(candidate,out/"reference-view.png")
                        (out/"matched-camera.json").write_text(json.dumps(v,indent=2),encoding="utf8")
                        print(v["inliers"],v["view"]["yaw"],v["view"]["pitch"],zoom,flush=True)
                    (out/"angle-search.json").write_text(json.dumps(scores,indent=2),encoding="utf8")
    finally:g.close()
    shutil.copyfile(session/"pid.json",out/"launch.json")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("player","session","out","ref"):p.add_argument(k,type=Path)
    p.add_argument("--fine",action="store_true");a=p.parse_args();search(a.player.resolve(),a.session.resolve(),a.out.resolve(),a.ref.resolve(),a.fine)
