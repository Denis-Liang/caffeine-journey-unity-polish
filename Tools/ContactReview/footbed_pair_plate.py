"""Lay out left plantar sections using the same millimetre scale on both releases."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROLES=[('TeaMakerRoastRig','江南脚夫 / 炒茶师','jarLeaves','jarLeaves'),
       ('TeaInnMerchantRig','茶房商人','returnTea','returnTea'),
       ('HuishanCompanionRig','惠山画友','salonCarryWalk','salonCompose'),
       ('HostRig','京都茶主','kyotoGuests','kyotoGuests'),
       ('PoetRig','京都诗人','kyotoGuests','kyotoGuests'),
       ('PorterRig','京都挑担者','kyotoGuests','kyotoGuests')]


def draw(previous,new,out):
    fontdir=Path('C:/Windows/Fonts')
    def font(h):return ImageFont.truetype(str(fontdir/'msyh.ttc'),h)
    canvas=Image.new('RGB',(1150,774),'#f7f5ec');pen=ImageDraw.Draw(canvas)
    pen.text((32,18),'草鞋对承重足底的覆盖',font=font(34),fill='#15362d')
    pen.text((35,72),'浅绿为实际足底投影，深线为编织鞋缘。橙点所在的皮肤超出鞋底。每格图取左脚，两版使用相同毫米比例。',font=font(17),fill='#3c524a')
    for ix,(role,title,before,after) in enumerate(ROLES):
        xx=32+(ix%3)*366;yy=118+(ix//3)*320
        pen.text((xx,yy),title,font=font(23),fill='#19372f')
        for col,path in enumerate([previous/(before+'.json'),new/(after+'-soles.json')]):
            rec=next(r for r in json.loads(path.read_bytes()) if r['role']==role and r['side']=='L')
            with np.load(path.with_suffix('.npz')) as a:
                grid=a[role+'Lcells'];hull=a[role+'Lhull']
            mid=(hull.max(0)+hull.min(0))/2
            cy=yy+157;cx=xx+81+col*171
            def xy(p):return (cx+.90*(p[0]-mid[0]),cy-.90*(p[1]-mid[1]))
            for x,y,k in grid:
                c='#a1b9a2' if k==1 else '#d95329' if k==0 else '#bbb49e'
                a,b=xy([x,y]);pen.rectangle((a-1,b-1,a+1,b+1),fill=c)
            outline=[xy(v) for v in hull];pen.line(outline+[outline[0]],fill='#244b3c',width=2)
            pen.text((cx-68,yy+283),('0.3.4' if col==0 else '0.3.5')+f"   {rec['gridEstimatedOutsideAreaPct']:.3f}%",font=font(16),fill='#324c41')
    pen.text((34,755),'百分比为承重投影超出鞋底的面积。逐只右脚数据与原始投影同表保存。',font=font(12),fill='#41544a')
    out.parent.mkdir(exist_ok=True,parents=True);canvas.save(out,quality=95)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('previous','new','out'):p.add_argument(n,type=Path)
    a=p.parse_args();draw(a.previous,a.new,a.out)
