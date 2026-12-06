"""Find a reachable shoulder view of the supplied screenshot using the Windows camera controls."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path
import cv2
import numpy as np
from ordinary import RightDragLive, SEEDS, sha


def features(img):
    mask=np.zeros(img.shape,np.uint8)
    # Speech, chapter and options are screen-space UI and do not establish a 3D camera match.
    mask[66:401,35:850]=255
    return cv2.SIFT_create(nfeatures=2200).detectAndCompute(img,mask)


def compare(reference,image):
    target,desc=reference
    k,d=features(image)
    pairs=[m for m,n in cv2.BFMatcher().knnMatch(desc,d,k=2) if m.distance<.74*n.distance]
    if len(pairs)<8: return dict(score=0,features=0)
    a=np.float32([target[m.queryIdx].pt for m in pairs])
    b=np.float32([k[m.trainIdx].pt for m in pairs])
    h,m=cv2.findHomography(a,b,cv2.RANSAC,2.4)
    if h is None: return dict(score=0,features=0)
    accepted=m.ravel().astype(bool)
    err=np.linalg.norm(a[accepted]-b[accepted],axis=1)
    close=int((err<8).sum())
    return dict(features=int(accepted.sum()),within8pixels=close,median=float(np.median(err)),
                score=round(float(np.sum(1/(1+(err/12)**2))),3))


def run(player,source,root):
    root.mkdir(exist_ok=True,parents=True)
    dims=(900,506)
    def sample(path):
        return cv2.resize(cv2.imread(str(path),cv2.IMREAD_GRAYSCALE),dims,interpolation=cv2.INTER_AREA)
    ref=features(sample(source))
    game=RightDragLive(player,root/"Session",seed=SEEDS/"029-afterSip.json",trace=True)
    best=None;records=[]
    def observe(yaw,pitch,zoom):
        nonlocal best
        game.turn(yaw,1.5);game.tilt(pitch,1.25)
        time.sleep(.34)
        before=set(game.proof.glob("*.png"))
        path=game.capture(root/"trial.png");stats=compare(ref,sample(path));view=game.view()
        stats.update(yaw=float(view["yaw"]),pitch=float(view["pitch"]),wheel=zoom)
        records.append(stats)
        if best is None or stats["score"]>best["score"]:
            best=stats
            shutil.copyfile(path,root/"best.png")
            print(best,flush=True)
        # The calibration working PNG is reused. Preserve the strongest full image and every score.
        for new in set(game.proof.glob("*.png"))-before:
            if sha(new)==sha(path):new.unlink()
        return stats
    try:
        game.enter("afterSip");game.tap(0x24,"Home initial calibration");time.sleep(.65)
        for zoom in (0,1):
            if zoom:game.zoom(120)
            for idx,pitch in enumerate((0,8,16)):
                for yaw in ([-32,-48,-64] if idx%2==0 else [-64,-48,-32]):
                    observe(yaw,pitch,zoom)
        y,p,z=best["yaw"],best["pitch"],best["wheel"]
        if not z:game.zoom(-120)
        for dy,dp in ((-5,0),(5,0),(0,-4),(0,4),(-4,-3),(4,3)):
            observe(y+dy,p+dp,z)
        (root/"match.json").write_text(json.dumps(dict(sourceSHA256=sha(source),referenceSize=dims,
            foregroundPID=game.pid,player=str(player),best=best,samples=records),indent=2),encoding="utf8")
    finally:game.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("player","screenshot","out"):parser.add_argument(key,type=Path)
    args=parser.parse_args();run(args.player.resolve(),args.screenshot.resolve(),args.out.resolve())

