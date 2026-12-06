"""File the signed Kyoto pole replay and matching physical mouse-capture images."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


def assemble_photos(before,after,folder,sha):
    rows=[]
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
    sheet=Image.new('RGB',(1200,582),'#17251f')
    draw=ImageDraw.Draw(sheet)
    for line,(source,version) in enumerate(((before,'0.3.5'),(after,'0.3.6'))):
        evidence=read(source/'closeup.json')
        if evidence['assembly'].lower()!=sha[line]:raise ValueError('The ordinary stills are from a different player.')
        selected=[]
        for col,t in enumerate((1.35,1.60,1.73,1.88)):
            f=min(evidence['frames'],key=lambda frame:abs(frame['offset']-t))
            src=source/f['file']
            if abs(f['offset']-t)>.035:raise ValueError((t,f))
            x,y=col*300,line*291
            image=Image.open(src).convert('RGB')
            if image.size!=(1920,1080):raise ValueError(image.size)
            sheet.paste(image.crop((205,264,505,505)),(x,y+31))
            draw.text((x+5,y+5),f'{version}    +{f["offset"]:.2f} s    F{f["frame"]}',font=font,fill='#fff7e9')
            selected.append(dict(**f,sourceSHA256=digest(src),crop=[205,264,505,505]))
            if line==1 and col==2:shutil.copyfile(src,folder/'Windows-full.jpg')
        rows.append(dict(version=version,assembly=evidence['assembly'],pid=evidence['pid'],filmSHA256=evidence['sourceSHA256'],
            heading=evidence['heading'],seed=evidence['seed'],frames=selected))
    sheet.save(folder/'Windows-pole.jpg',quality=96,subsampling=0)
    write(folder/'camera.json',rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('package','catalog','before_photos','after_photos','destination'):ap.add_argument(key,type=Path)
    args=ap.parse_args()
    out=args.destination
    old=read(Path('Evidence/ContactReview/Kyoto/Published/windows-package.json'))
    package=read(args.package/'extracted.json')
    player=(args.package/'Windows/Caffeine Journey/Caffeine Journey.exe').resolve()
    projects={}
    allRows=[]
    for site in ('eaves','road'):
        pose=args.package/'Native'/site
        test=read(pose/'native-result.json')
        src=read(pose/'source.json')
        if test['status']!='pass' or test['completedSteps']!=2 or Path(src['command'][0]).resolve()!=player or src['gameplayDLL'].lower()!=package['assembly']:
            raise ValueError('Not the signed natural gameplay replay for '+site)
        directory=out/'0.3.6'/site
        hand=read(directory/'summary.json');shoulder=read(directory/'surroundings.json')
        if hand['poseSHA256']!=digest(pose/'poses.bin.gz') or min(hand['nativeFrames'],hand['closedFrames'],shoulder['inspectedFrames'])<=0:
            raise ValueError('Incomplete or mismatched skin measurements')
        if (hand['peakPenetrationMm']>0 or hand['closedBothPadsWithin4mm']!=hand['closedFrames']
                or shoulder['framesIntersectingSurroundings'] or shoulder['framesRodCrossesTorsoOrOtherActorSkin']
                or shoulder['pannierAgainstSlatsAtReleaseMm']=='' or shoulder['pannierAgainstSlatsAtReleaseMm']>1):
            raise ValueError('The measured pole or support contacts still require review at '+site)
        with gzip.open(directory/'pole.tsv.gz','rt') as f:rows=list(csv.DictReader(f,delimiter='\t'))
        held=[x for x in rows if float(x['weight'])>=.999]
        projects[site]=dict(seed=src['save'],seedSHA256=digest(Path(src['save'])),poseSHA256=hand['poseSHA256'],
          coverageSHA256=digest(pose/'coverage.tsv'),phaseFrames=hand['nativeFrames'],placementFrames=shoulder['inspectedFrames'],
          retainedFrames=hand['closedFrames'],upperPadGapMm=max(float(x['thumbMm']) for x in held),
          otherPadGapMm=max(float(x['opposingMm']) for x in held),minOpposition=hand['minimumClosedOppositionDeg'],
          wholeHandPenetrationMm=hand['peakPenetrationMm'],shoulder=shoulder,hand=hand)
        b=read(out/'0.3.5'/site/'summary.json')
        allRows.append((b,projects[site]))
    out.mkdir(parents=True,exist_ok=True)
    assemble_photos(args.before_photos,args.after_photos,out,[old['assembly'],package['assembly']])
    write(out/'verification.json',dict(zipSHA256=package['sha256'],assemblySHA256=package['assembly'],
        importedMeshSHA256=digest(args.catalog),beforeZIP=old['sha256'],sourceReference='Humanistic Studio 0bba0de',sites=projects))
    b0,s0=allRows[0];b1,s1=allRows[1]
    def row(name,a,b):
        return f'| {name} | {a} | {b} |'
    table='\n'.join([
        '| 实测项目 | 檐下茶摊 | 路边茶摊 |','| --- | ---: | ---: |',
        row('放担、坐下及接第一碗的原生渲染帧',s0['phaseFrames'],s1['phaseFrames']),
        row('从承重到收手的周边网格检查帧',s0['placementFrames'],s1['placementFrames']),
        row('合拢承重、两侧有托的连续帧',s0['retainedFrames'],s1['retainedFrames']),
        row('0.3.5 拇指入竹最深（毫米）',b0['thumbPeakMm'],b1['thumbPeakMm']),
        row('0.3.6 所有右掌与手指入竹最深（毫米）',s0['wholeHandPenetrationMm'],s1['wholeHandPenetrationMm']),
        row('承重时拇指到竹材的最大距离（毫米）',s0['upperPadGapMm'],s1['upperPadGapMm']),
        row('对向指垫到竹材的最大距离（毫米）',s0['otherPadGapMm'],s1['otherPadGapMm']),
        row('两处指垫绕杆轴所夹的最小角度',s0['minOpposition'],s1['minOpposition']),
        row('开始松指时，近侧担篮底相对凳面高度（毫米）',s0['shoulder']['pannierAgainstSlatsAtReleaseMm'],s1['shoulder']['pannierAgainstSlatsAtReleaseMm']),
        row('竹杆压入肩上衣料最深（毫米）',s0['shoulder']['peakShoulderClothInsideMm'],s1['shoulder']['peakShoulderClothInsideMm']),
        row('右手或前臂皮肤与身前衣物、他人、附近器物相交帧',s0['shoulder']['framesIntersectingSurroundings'],s1['shoulder']['framesIntersectingSurroundings']),
        row('承重至撤手的最大相邻帧腕角变化',s0['hand']['peakWristStepDeg'],s1['hand']['peakWristStepDeg'])])
    text=f"""# 京都脚夫扶竹担

从「有一位挑担的人」选垫低凳。脚夫引凳靠近时，拇指托在竹杆下方，中指在对侧挡住杆身。担篮随转身落到矮凳上，脚夫才放开拇指和其他手指，把手收回衣袴外侧。他放手的过程中，地点和选择的剧情沿用原版。[普通玩家反肩视角，逐帧原像素](Windows-pole.jpg) · [放担近完成时的整幅画面](Windows-full.jpg)

{table}

竹杆有十七个截面、六个侧面，半径约 22 毫米。距离来自导入网格中各指和掌部实际蒙皮顶点到竹材三角面的最近距离。指垫的位置沿竹杆纵轴投到横切面，用角度检验受力是否来自两侧。凳面高度来自篮底顶点与三块承重木板，负值表示低于木面。肩上软衣有轻微压入，普通机位有时会被衣袖、竹杆或帽檐挡住部分手指。[两份原档和发布散列](verification.json) · [实拍时点和原片指纹](camera.json)

| 逐帧数据 | 檐下茶摊 | 路边茶摊 |
| --- | --- | --- |
| 0.3.5 双侧扶持与腕角 | [檐下原表](0.3.5/eaves/pole.tsv.gz) | [路边原表](0.3.5/road/pole.tsv.gz) |
| 0.3.6 承重、放杆、收手与腕角 | [檐下原表](0.3.6/eaves/pole.tsv.gz) | [路边原表](0.3.6/road/pole.tsv.gz) |
| 0.3.6 竹杆、肩衣、腰部袴面、凳板与担篮 | [檐下原表](0.3.6/eaves/surroundings.tsv.gz) | [路边原表](0.3.6/road/surroundings.tsv.gz) |
"""
    (out/'README.md').write_text(text,encoding='utf8')


if __name__=='__main__':main()
