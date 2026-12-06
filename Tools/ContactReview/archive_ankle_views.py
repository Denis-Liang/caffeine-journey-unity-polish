"""File the three ankle comparisons with exact frame/region provenance and native skin sections."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import cv2
from PIL import Image,ImageDraw

from appearance_page import write_page

ROOT=Path(__file__).resolve().parents[2]


def read(path):return json.loads(path.read_bytes())


def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def movie_frame(path,number):
    cap=cv2.VideoCapture(str(path));cap.set(cv2.CAP_PROP_POS_FRAMES,number)
    try:
        ok,image=cap.read()
        if not ok:raise ValueError((path,number))
        return Image.fromarray(image[:,:,::-1])
    finally:cap.release()


def panel(before,after,labels,path):
    w,h=before.size
    if after.size!=(w,h):raise ValueError('Use the same native magnification')
    board=Image.new('RGB',(2*w,h+27),'#20332a')
    draw=ImageDraw.Draw(board)
    for i,(img,label) in enumerate(zip((before,after),labels)):
        board.paste(img,(i*w,27));draw.text((i*w+5,7),label,fill='#fff4d8')
    board.save(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('package','cast','before_station','after_station','before_film','after_film','native','out'):p.add_argument(key,type=Path)
    p.add_argument('--before-frame',type=int,default=548);p.add_argument('--after-frame',type=int,required=True)
    p.add_argument('--after-label',default='0.3.5');p.add_argument('--after-rect',nargs=4,type=int,required=True)
    args=p.parse_args()
    dst=args.out/'Windows';detail=args.out/'Measurements';reference=args.out/'Reference'
    for folder in (dst,detail,reference):folder.mkdir(exist_ok=True,parents=True)
    receipt=read(args.package/'extracted.json');main=read(args.out/'windows-verification.json')
    if main['windowsZIP']!=receipt['sha256']:raise ValueError('Re-run the signed Windows wardrobe checks first')
    cases=[]
    for role,node,region,name in [('merchant','returnTea',(420,273,565,419),'Tea-merchant-ankle'),('painter','salonCompose',(373,421,527,575),'Huishan-ankle')]:
        sub=role+'-high-front';filename=node+'-middle.png';before=args.before_station/sub/'Images';after=args.after_station/sub/'Images'
        original=reference/(name+'-K.png');orig_info=reference/(name+'-K.json')
        if not original.exists():
            old=read(before/(node+'.json'))
            Image.open(before/filename).crop(region).save(original)
            orig_info.write_text(json.dumps(dict(archive=old['archiveSHA256'],sha256=sha(before/filename),node=node,crop=region),indent=2)+'\n','utf8')
        get=read(after/(node+'.json'));new=after/filename
        if get['archiveSHA256']!=receipt['sha256']:raise ValueError(new)
        panel(Image.open(original),Image.open(new).crop(region),['0.3.5 K',args.after_label],dst/(name+'.png'))
        cases.append(dict(role=role,ordinarySave=get['inputSaveSHA256'],before=read(orig_info),after=dict(archive=main['windowsZIP'],sha256=sha(new),node=node,crop=region,camera=[50,37,1.65])))
    r=(443,753,693,953);original=reference/'Poet-ankle-H.png';orig_info=reference/'Poet-ankle-H.json'
    if not original.exists():
        meta=read(args.before_film/'take.json');filename=args.before_film/'ordinary-1080p30.mp4'
        movie_frame(filename,args.before_frame).crop(r).save(original)
        orig_info.write_text(json.dumps(dict(movieSHA256=sha(filename),assembly=meta['assemblySHA256'],frame=args.before_frame,secondsAfterChoice=round(args.before_frame/30-meta['events']['passNext-input'],3),crop=r),indent=2)+'\n','utf8')
    newmovie=args.after_film/'ordinary-1080p30.mp4';rec=read(args.after_film/'take.json')
    if rec['assemblySHA256']!=main['assemblySHA256'] or sha(newmovie)!=rec['media']['sha256']:
        raise ValueError('Second-guest footage belongs to another Windows build')
    rect=tuple(args.after_rect);new=movie_frame(newmovie,args.after_frame)
    panel(Image.open(original),new.crop(rect),['0.3.5 H',args.after_label],dst/'Poet-ankle.png')
    cases.append(dict(role='poet',ordinarySave=rec['saveSHA256'],before=read(orig_info),after=dict(archive=main['windowsZIP'],movieSHA256=sha(newmovie),frame=args.after_frame,secondsAfterChoice=round(args.after_frame/30-rec['events']['passNext-input'],3),crop=rect)))
    for source in args.native.iterdir():
        if source.name.endswith(('.tsv.gz','.json')):shutil.copy2(source,detail/('ankle-'+source.name))
    shutil.copy2(args.cast,detail/'all-ankle-sources.json')
    counts={k:read(detail/('ankle-'+k+'.json')) for k in ('poet-eaves','poet-road','merchant','painter')}
    data=dict(windowsZIP=main['windowsZIP'],assemblySHA256=main['assemblySHA256'],cases=cases,nativeSections=counts)
    (dst/'ankles.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
    eaves,road=counts['poet-eaves'],counts['poet-road']
    painter,merchant=counts['painter'],counts['merchant']
    md=f"""# 三位演员的足踝

诗客走向矮凳时，大趾、小腿与活动的黑袴现在连成一体。之前能从脚踝的开口直接看到地面。恢复的是人物原本的皮肤、膝形和骨骼权重，黑袴后膝也按落座时的腿形重新放松。左脚皮肤网格连续至 {eaves['connectedFootSkin']['L']['highestConnectedSkinMm']:.1f} 毫米，右脚至 {eaves['connectedFootSkin']['R']['highestConnectedSkinMm']:.1f} 毫米。这两幅图取自普通 1080p 玩家侧面录像，展示两版各自接近凳子的时刻。[侧面原像素对照](Windows/Poet-ankle.png)

茶商倾盏、惠山画友伸笔时，从工作台前侧上方能看见脚踝。之前两位在约 15 厘米处被相同的皮肤蒙版截断。现有皮肤从鞋内连续到小腿约 38 厘米，衣料随本侧腿移动。正式玩家中回汤和作画各核 {merchant['sampledFrames']}、{painter['sampledFrames']} 个姿态，踝至袍内小腿与外裙出现互相跨过 0.3 毫米的三角面次数分别为 {merchant['framesWithCrossings']}、{painter['framesWithCrossings']}。[茶商](Windows/Tea-merchant-ankle.png) · [画友](Windows/Huishan-ankle.png)

完整换客动作另采檐下 {eaves['sampledFrames']} 帧和路旁 {road['sampledFrames']} 帧。抬脚和接近凳子时，从脚踝至袴口没有旧版的空气间隙。落座与叠膝时，腿与内侧衣褶仍有局部交切，两个存档各记录 {eaves['framesWithCrossings']}、{road['framesWithCrossings']} 帧，最大三角形跨面量分别为 {eaves['maxSupportingPlaneSpanMm']}、{road['maxSupportingPlaneSpanMm']} 毫米。椅沿、裤褶或另一只脚有时会遮挡脚尖。[檐下完整帧表](Measurements/ankle-poet-eaves.tsv.gz) · [路旁完整帧表](Measurements/ankle-poet-road.tsv.gz)

十四位演员的实际蒙皮和裤口、绑腿、长袍均已从制作源筛查。京都脚夫另有真实布绑腿从足底上约 94 毫米延伸到 315 毫米。江南采摘者与脚夫使用约 80 毫米起的裤口覆盖踝部。候选 H、K 的局部图用于复现修正前的缺口。右列照片全部来自本页签收版本。[全员源几何](Measurements/all-ankle-sources.json) · [取帧、存档和发行散列](Windows/ankles.json)
"""
    (args.out/'ankles.md').write_text(md,encoding='utf8')
    index=args.out/'README.md'
    current=index.read_text(encoding='utf8')
    if '(ankles.md)' not in current:
        with index.open('a',encoding='utf8') as stream:
            stream.write('\n诗客、茶商与惠山画友分别复核了原先露出的脚踝截面。全员腿脚检查与衣内仍然存在的接触另有原帧和明细。[足踝补充报告](ankles.md) · [离线照片册](index.html)\n')
    write_page(args.out,main)


if __name__=='__main__':main()
