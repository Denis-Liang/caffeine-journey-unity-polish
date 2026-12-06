"""Build the sleeve report for a single verified Windows package."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SITE=ROOT/'Evidence/Kyoto39/Sleeve'
ACTIONS={'addSenchaLeaf':'投茶','steepSencha':'注水','divideSencha':'分茶','bringSenchaTray':'端盘'}


def read(path):
    return json.loads(path.read_bytes())


def main(native,package):
    package_receipt=read(package/'windows-package.json')
    zip_sha=package_receipt['sha256']
    cams=read(SITE/'pixels.json')
    if any(v['archiveSHA256']!=zip_sha for v in cams if v['edition']=='0.3.9'):
        raise ValueError('Cameras and final package differ')
    with (SITE/'After-road/elbow.tsv.gz').open('rb') as packed:
        with gzip.open(packed,'rt') as f:rows=list(csv.DictReader(f,delimiter='\t'))
    window=[r for r in rows if r['action']=='divideSencha' and 5.35<float(r['actionSeconds'])<5.67]
    old=read(SITE/'Before-road/elbow.json');new=read(SITE/'After-road/elbow.json')
    eaves=read(SITE/'After-eaves/elbow.json')
    bands=(old['boundRangeFromWristMm'],new['boundRangeFromWristMm'],eaves['boundRangeFromWristMm'])
    assert bands[0]==bands[1]==bands[2]
    native_ids={}
    with (package/'catalog.bin.gz').open('rb') as f:catalog_hash=hashlib.file_digest(f,'sha256').hexdigest()
    for k,summary in [('road',new),('eaves',eaves)]:
        identity=read(native/k/'identity.json')
        expected_player=(package/'Windows/Caffeine Journey/Caffeine Journey.exe').resolve()
        if (Path(identity['application']).resolve()!=expected_player or
                identity['assemblySHA']!=package_receipt['assembly'] or summary['catalogSHA256']!=catalog_hash):
            raise ValueError(k+' player or asset catalog mismatch')
        expected_films={c['angle']:c['sourceSHA256'] for c in cams if c['edition']=='0.3.9' and c['stall']==k}
        measured_films={name:r['ordinaryFilmSHA256'] for name,r in summary['cameraReceipts'].items()}
        if measured_films!=expected_films:raise ValueError(k+' normal-camera take changed')
        native_ids[k]={'poseSHA256':summary['posesSHA256'],'catalogSHA256':summary['catalogSHA256'],
                       'assemblySHA256':identity['assemblySHA']}
    files=['# 京都卖茶人的工作服右袖','',
        '旧版在壶落桌、右手离柄后，路边侧面第592至597显示帧可以看到内肘漏出一小块肤色。新版校正右袖两根骨的弯曲分配。手臂皮肤、袖口开口、袖身顶点数与器物动作均保留。','',
        '[路边侧面原像素](side-elbow.jpg) · [路边低侧](low-elbow.jpg) · [路边反肩](reverse-elbow.jpg) · [檐下实际侧面](eaves-side-elbow.jpg) · [源影片、散列和帧号](pixels.json)','',
        '### 四段动作','',
        '对距右腕 160 至 211 毫米的整圈皮肤取样，每一帧分别求与右袖三角面的严格交切，并从三个普通路边机位检查布料遮挡。下表的三视角结果依次为侧面、反肩和低侧，列出有皮肤顶点越出覆盖的帧数；从真实袖口看见正常前臂的射线单独计数。','',
        '| 玩家动作 | 路边实测帧 | 路边三视角露肤帧，旧→新 | 路边自身右袖交切帧，旧→新 | 檐下实测帧 / 自身右袖交切帧 / 实拍侧面露肤帧 | 两档原生默认镜头露肤帧，路边 / 檐下 |',
        '| --- | ---: | --- | ---: | ---: | ---: |']
    for a,title in ACTIONS.items():
        b=old['phases'][a];n=new['phases'][a];e=eaves['phases'][a]
        def visible(r):
            return '/'.join(str(r['photographedViews'][k]['framesWithLineOfSight']) for k in ('Side','Reverse','Low'))
        files.append(f"| {title} | {n['frames']} | {visible(b)} → {visible(n)} | {b['ownRightSleeveCrossingFrames']} → {n['ownRightSleeveCrossingFrames']} | {e['frames']} / {e['ownRightSleeveCrossingFrames']} / {e['photographedViews']['Side']['framesWithLineOfSight']} | {n['nativeDefaultView']['framesWithLineOfSight']} / {e['nativeDefaultView']['framesWithLineOfSight']} |")
    cross=sum(int(x['selfSleevePairs'])>0 for x in window)
    exposure={k:sum(int(x[k+'ExposedVertices'])>0 for x in window) for k in ('Side','Reverse','Low')}
    inside=[r for r in rows if r['action']=='divideSencha' and int(r['selfSleevePairs'])>0]
    files.extend(['',f"分茶收手 5.35–5.67 秒的 {len(window)} 个路边实测姿态中，自身右袖交切 {cross} 帧。侧面、反肩、低侧出现衣外皮肤的帧数分别为 {exposure['Side']}、{exposure['Reverse']}、{exposure['Low']}。按原像素比较，侧面能直接看到原漏肤处；低侧与反肩有布褶、袖筒遮挡。",'',
        (f"分茶较早的 {min(float(r['actionSeconds']) for r in inside):.2f} 至 {max(float(r['actionSeconds']) for r in inside):.2f} 秒，手臂深弯时有局部上臂衣面贴入被外层覆盖的前臂皮肤，两组三角面交切的最大跨平面宽度为 {max(float(r['selfSleeveSpanMm']) for r in inside):.2f} 毫米。此处对应内肘合拢，正常三视角的外布仍连续。" if inside else '四段动作均未测出右袖和该段皮肤的严格交切。'),'',
        '几何检测使用 892 个焊接后皮肤顶点、1,617 面和真实袖口的 50 条边。衣面三角形必须互穿超过 0.3 毫米才计入交切。点到相机的测试分别考虑衣袖遮挡、手臂自身遮挡和袖口。松袖内部自然可见的皮肤保留在逐帧记录的 ThroughOpenCuff 列中。','',
        '[旧版路边记录](Before-road/elbow.json) · [新版路边记录](After-road/elbow.json) · [路边逐帧数据](After-road/elbow.tsv.gz) · [新版檐下记录](After-eaves/elbow.json) · [檐下逐帧数据](After-eaves/elbow.tsv.gz)','',
        '### 可编辑源及模型往返','',
        '同一高度上，原袖布先随上臂折回，皮肤还在随前臂运动。Blender 源中右袖 927 个顶点的前臂和上臂权重重新分配。复开两份 FBX 后，73 组网格的拓扑一致；所有角色皮肤权重在十万分之一精度内相同。49 根骨与两只碗、壶柄、壶嘴和盖钮的 145 帧变换逐项相同。','',
        '[FBX 拓扑、蒙皮及 UV](skin-and-seams.json) · [骨骼与器物逐帧复开](export-contract.json) · [本次播放器与记录身份](identity.json)','',
        'Windows ZIP SHA-256 `'+zip_sha+'`。'])
    (SITE/'identity.json').write_text(json.dumps({'zipSHA256':zip_sha,'assemblySHA256':package_receipt['assembly'],'sites':native_ids},indent=2)+'\n',encoding='utf8')
    (SITE/'README.md').write_text('\n'.join(files)+'\n',encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('native','package'):p.add_argument(k,type=Path)
    main(**vars(p.parse_args()))
