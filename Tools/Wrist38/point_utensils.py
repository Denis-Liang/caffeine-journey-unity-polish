"""Click three visible Kyoto utensils on the ordinary Windows player and retain the unmarked client frames."""
import argparse
import time
from pathlib import Path

from PIL import Image, ImageDraw
from record_wrist import RightDragLive, SEED, read, sha, write
from recover_view import click_game

STEPS=(("kyotoPrepare","addSenchaLeaf","kyotoSteep","bamboo scoop"),
       ("kyotoSteep","steepSencha","kyotoReady","white water pitcher"),
       ("kyotoReady","divideSencha","kyotoPoured","brown teapot"))


def verify(player,folder,receipt,points):
    package=read(receipt)
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=package["assembly"]:
        raise ValueError("Player assembly does not match receipt")
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/"Session/pid.json").exists():raise FileExistsError(folder)
    game=RightDragLive(player,folder/"Session",via="kyoto",seed=SEED,trace=True)
    rows=[]
    try:
        game.enter("kyotoPrepare")
        if not game.state().get("chinese"):
            game.tap("L","Display the Chinese scene dialogue")
            game.wait(lambda st:st.get("chinese"),5,"Chinese")
        game.tap(0x24,"Home recommended view")
        time.sleep(.7)
        for i,((node,choice,end,utensil),point) in enumerate(zip(STEPS,points)):
            before=game.state()
            if before.get("node")!=node or choice not in before["choices"]:raise ValueError(before)
            file=folder/(str(i+1)+"-"+node+".png")
            game.capture(file)
            with Image.open(file) as original:
                if original.size!=(1920,1080):raise ValueError(original.size)
                marked=original.copy();pen=ImageDraw.Draw(marked);x,y=point
                pen.ellipse((x-14,y-14,x+14,y+14),outline="#ffdf61",width=3)
                marked.save(file.with_name(file.stem+"-point.jpg"),quality=95)
            click_game(game,*point,"Left-click visible "+utensil)
            game.wait(lambda st:st.get("node")==end and not st.get("sequence"),15,"Physical click "+utensil)
            after=game.state();rows.append(dict(node=node,visible=utensil,expectedChoice=choice,clientXY=point,
                  arrived=after["node"],screenshot=file.name,screenshotSHA256=sha(file)))
            time.sleep(.6)
        photo=folder/"4-kyotoPoured.png";game.capture(photo)
    finally:
        game.close()
    write(folder/"result.json",dict(player=str(player),package=package["sha256"],assembly=package["assembly"],
          seedSHA256=sha(SEED),pid=game.pid,fromNode="kyotoPrepare",toNode="kyotoPoured",physicalLeftClicks=rows,
          afterPicture=photo.name,afterSHA256=sha(photo)))
    print("Three physical world clicks delivered to the ordinary player",game.pid)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("player","out","receipt"):p.add_argument(arg,type=lambda s:Path(s).resolve())
    for name in ("scoop","pitcher","pot"):p.add_argument("--"+name,type=int,nargs=2,required=True,metavar=("X","Y"))
    a=p.parse_args();verify(a.player,a.out,a.receipt,(a.scoop,a.pitcher,a.pot))
