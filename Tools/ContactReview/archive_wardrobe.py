"""File the wardrobe evidence from one verified Windows ZIP and its Unity mesh catalogue."""
import argparse
import re
import hashlib
import json
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path


ROOT=Path(__file__).resolve().parents[2]

from footbed_pair_plate import draw as sole_plate
from appearance_page import write_page



def read(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def archive(package,catalog,live,folds,counts,photos,output):
    proof=read(package/'extracted.json')
    if proof['identical_count']!=170:raise ValueError('The player has not been verified')
    output.mkdir(exist_ok=True,parents=True)
    sections=output/'Measurements';sections.mkdir(exist_ok=True)
    images=output/'Windows';images.mkdir(exist_ok=True)
    for picture in photos.iterdir():
        if picture.name in ('comparison.json','Tea-merchant-sleeve.json','Huishan-brush-sleeve.json') or picture.name in ('Travelling-sling.png','Kyoto-poet-shoulder.png','Seattle-rear-counter.png','Merchant-at-pour.png','Painter-brush-cuff.png','Tea-merchant-sleeve.jpg','Huishan-brush-sleeve.jpg'):
            shutil.copy2(picture,images/picture.name)
    frames=[]
    def validate(source,pose,camera):
        rec=read(source)
        if rec['archiveSHA256']!=proof['sha256'] or rec['assemblySHA256']!=proof['assembly']:raise ValueError(source)
        if rec['nativePosesSHA256']!=sha(pose):raise ValueError(pose)
        frames.append(dict(node=source.stem,camera=camera,inputSaveSHA256=rec['inputSaveSHA256'],actionFrames=rec['actualFrameCount'],reached=rec['reached'],posesSHA256=rec['nativePosesSHA256']))
    for src in sorted((live/'Images').glob('*/*.json')):
        validate(src,live/src.stem/'poses.bin.gz','low' if src.stem=='seattlePickup' else 'default')
    for src in sorted(folds.glob('*/Images/*.json')):
        raw=src.parents[1]
        validate(src,raw/'Raw/poses.bin.gz',raw.name.split('-')[-1])
    if len(frames)!=11:raise ValueError(('Expected seven route actions and four angle repeats',len(frames)))
    for item in counts.iterdir():
        if item.suffix in ('.json','.npz'):shutil.copy2(item,sections/item.name)
    sole_plate(ROOT/'Evidence/PlacementReview/Published/SandalSections',sections,images/'Footbeds.jpg')
    dcc=read(ROOT/'Verification/Art/Portable-Blender-source-audit.json')
    for row in dcc['sources']:
        if sha(ROOT/row['source'])!=row['sha256']:raise ValueError('Source changed: '+row['source'])
    fbx=read(output/'Imported-FBX-contracts.json')
    for row in fbx:
        if not all(row['checks'].values()) or sha(ROOT/row['fbx'])!=row['revisedSHA256']:raise ValueError(row['role'])
    soles=[r for f in sections.glob('*-soles.json') for r in read(f)]
    if len(soles)!=12 or any(r['outsidePoints'] or r['grid2mmUnsupportedCells'] or r['grid2mmThroughHole'] for r in soles):raise ValueError('Footbed clearance')
    shirts=[r for f in sections.glob('*-layers.json') for r in read(f)['rows']]
    counters=[r for f in sections.glob('*-counter.json') for r in read(f)['records']]
    if not shirts or not counters or any(r['pairs'] for r in shirts) or any(r['crossingTrianglePairs'] for r in counters):raise ValueError('Seattle clearances')
    sling=read(sections/'sling.json')['rows'][0]
    if sling['backFacingFirstSurfaces'] or sling['raysThroughRear'] or sling['visibleSurfaces'].get('stitched leather',0)<1000:raise ValueError('Rear panel')
    if not (output/'Footbeds-FBX.json').is_file():raise ValueError('Missing independent FBX readback')
    plant=read(output/'Footbeds-FBX.json')['rows']
    six=sorted({r['role'] for r in soles})
    fold_stats={}
    for node in ('returnTea','salonCompose'):
        per_view={}
        for a in ('default','side','low'):
            rs=read(sections/(node+'-'+a+'.json'))['rows']
            certain=[r for r in rs if r['qualifiedPairs']]
            peak=max(certain,key=lambda r:r['maximumSupportingPlaneSpanMm'])
            per_view[a]=dict(rows=len(rs),peakFrame=peak['frame'],peakPlaneSpanMm=peak['maximumSupportingPlaneSpanMm'],firstSurfaceAtPeak=peak['nearerSurfaces'][0])
        fold_stats[node]=per_view
    after=dict(windowsZIP=proof['sha256'],assemblySHA256=proof['assembly'],catalogSHA256=sha(catalog),zipMemberCount=proof['identical_count'],
               relocatedSources=dcc['blendFiles'],decodedPackedImages=dcc['decodedPackedImages'],independentlyReimportedActors=len(fbx),
               nativeFootRoles=six,nativeFeet=len(soles),plantarVertices=sum(r['eligibleRenderedPoints'] for r in soles),plantarGridCells=sum(r['grid2mmPlantarCells'] for r in soles),
               nativeUnsupportedPoints=0,nativeUnsupportedCells=0,FBXPoseFootPairs=len(plant),FBXPlantarSamples=sum(r['eligibleRenderedPoints'] for r in plant),
               FbxPlantarGridCells=sum(r['grid2mmPlantarCells'] for r in plant),seattleNativePoses=len(counters),seattleTrouserShirtChecks=len(shirts),seattlePenetratingPairs=0,
               travellerCloseup=sling,foldSamples=fold_stats,savedActions=frames)
    write(output/'windows-verification.json',after)

    text=f"""# 0.3.5 人物衣着与鞋底

六位穿草鞋的男演员按各自足底重新收边、绑绳，脚夫封罐时可从侧上方看到鞋底包住大趾。旅行者从石桌送罐抵达茶房，背带中段原有的浅色透缝和针状黑线已合拢。西雅图吧员身后的收纳格退回台面下，左臀处露出衬衫外的裤料也已收进衣内。[鞋底投影对照](Windows/Footbeds.jpg) · [旅行者肩带](Windows/Travelling-sling.png) · [西雅图柜台](Windows/Seattle-rear-counter.png)

| 位置 | 在交付的 Windows 玩家中怎么核对 |
| --- | --- |
| 草鞋 | 在江南封罐、茶房回汤、京都迎客与惠山作画四个自然存档中检查六人十二只脚。原鞋的大趾最多外伸 7.264 毫米。新版实际足底的 {after['plantarVertices']:,} 个皮肤样点、{after['plantarGridCells']:,} 个 2 毫米网格样格全部落在编织鞋底上。另从最终 FBX 独立重开检查 {len(plant)} 组左右脚与动作姿态。[Blender 回读](Footbeds-FBX.json) · [京都三位演员](Measurements/kyotoGuests-soles.json) |
| 旅行者 | 对照送罐后同一块背带。0.3.4 的 4,408 条屏幕射线中，有 113 条穿过后背。新版有 {sling['visibleSurfaces']['stitched leather']:,} 条先接触新缝的皮面，其余先接触衣身。穿透和反面朝向镜头的首个三角面均为 0。[同角实拍](Windows/Travelling-sling.png) · [逐区域测量](Measurements/sling.json) |
| 京都诗人 | 宽袍肩顶按三维肩形重新放顺。修改集中在袖山和肩的过渡，局部顶点最多移动 7.24 毫米。原先剪出小尖角的肩线现在连成缓坡，肩后仍有自然衣折。[同角原像素](Windows/Kyoto-poet-shoulder.png) |
| 西雅图 | 收纳格原先伸入吧员通道，裤片也从左臀露出一小块。做单与携杯出门共 {len(counters)} 个实际姿态中，衣身对柜体、裤料对外衣的交切检查都是 0。[低后角对照](Windows/Seattle-rear-counter.png) · [出杯时的柜体](Measurements/seattleReady-counter.json) · [携杯时的裤料](Measurements/seattlePickup-layers.json) |

**茶商与惠山画友的衣料接触仍然存在。** 茶商倾盏时左臂收向胸口，宽袖在内侧折回。抬到最大折叠位置，从推荐、侧面和低角度看，白釉碗或袖子的外表面先挡住该交点。惠山画友握笔前，拇指根和袖口的内沿会局部相接，实际能看到手从袖口探出，执笔与提腕时衣边连续。这两处保留原有动作。图中上排是普通 Windows 画面，下排为同一帧原像素裁切。[茶商三面实拍](Windows/Tea-merchant-sleeve.jpg) · [惠山三面实拍](Windows/Huishan-brush-sleeve.jpg)

实拍由签收的 Windows 游戏在独立桌面读取自然存档，执行游戏内的原生操作回放。侧面与低角复演只改用玩家可以到达的相机位置。网格跨面量描述两个三角形越过对方平面的范围，玩家可见程度还取决于衣服外层、手和器物在镜头前的位置。这里能核对的是实际记录的动作相位和机位。[茶商低角蒙皮与遮挡](Measurements/returnTea-low.json) · [画友侧面蒙皮与遮挡](Measurements/salonCompose-side.json) · [发行包、存档与汇总收据](windows-verification.json)
"""

    assert all((output/link).is_file() for link in re.findall(r'\]\(([^)]+)\)',text))
    (output/'README.md').write_text(text,encoding='utf8')
    write_page(output,after)
    print('ACTOR CONTACTS',after['windowsZIP'],len(frames),after['plantarVertices'],after['plantarGridCells'],len(shirts),len(counters))

def verify_then_publish(package,catalog,live,folds,counts,photos,output):
    output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix='verified-wardrobe-') as scratch:
        stage=Path(scratch)
        for name in ('Imported-FBX-contracts.json','Footbeds-FBX.json'):
            shutil.copy2(output/name,stage/name)
        archive(package,catalog,live,folds,counts,photos,stage)
        for path in sorted(stage.rglob('*')):
            if path.is_file():
                target=output/path.relative_to(stage)
                target.parent.mkdir(parents=True,exist_ok=True)
                path.replace(target)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('package','catalog','live','folds','measurements','photos','out'):p.add_argument(k,type=Path)
    q=p.parse_args();verify_then_publish(q.package,q.catalog,q.live,q.folds,q.measurements,q.photos,q.out)
