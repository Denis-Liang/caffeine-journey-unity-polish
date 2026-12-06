"""Publish the Kyoto skin measurements and a player-facing explanation from one signed build."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil

from summarize_skin import main as compare


ROOT=Path(__file__).resolve().parents[2]
TARGET=ROOT/'Evidence/Wrist38/Skin'
GROUPS=('Thumb','Index','Middle','Ring','Little','Hand')
NAMES={'addSenchaLeaf':'投叶','steepSencha':'注水','divideSencha':'分茶'}
SITES={'eaves':'檐下','road':'路边'}


def rows(path):
    with gzip.open(path,'rt',encoding='utf8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def main(staging,film):
    destination=TARGET/'After'
    for site in SITES:
        source=staging/site
        public=destination/site
        public.mkdir(parents=True,exist_ok=True)
        files=['summary.json','frames.tsv.gz','handle.json','handle.tsv.gz','sleeve.json']
        if site=='road':files+=['cuff.json','cuff.tsv.gz']
        for name in files:shutil.copyfile(source/name,public/name)
    compare(argparse.Namespace(before=TARGET/'Before',after=destination,old_film=ROOT/'Delivery/Wrist38Work/OldChinese/Side',
           new_film=film/'Side',out=TARGET))
    data=json.loads((TARGET/'comparison.json').read_bytes())
    # The controller records the two stalls in distinct processes. For each,
    # measure all recorded frames once, including the reach and the release.
    report=['# 京都投叶、注水与分茶的手腕','',
            '从两个原有存档进入京都，一次在檐下，一次在路边。表中列出卖茶人右手在整段动作中的最不利值。腕部中心截面数值为皮肤三角面与横切面的交面积，占绑定姿势的百分比；数值越低，表示手腕在该姿势下压得越扁。','',
            '| 场地与动作 | 新版实测帧 | 最大屈腕角 0.3.7 → 0.3.8 | 最大轴向转角 0.3.7 → 0.3.8 | 腕中心最小面积 0.3.7 → 0.3.8 |',
            '| --- | ---: | ---: | ---: | ---: |']
    for site in SITES:
        for action,title in NAMES.items():
            a,b=[data['runs'][version][site]['summary']['side'][action+'/R'] for version in ('0.3.7','0.3.8')]
            old,new=a['maxAbsSwingRollDeg'],b['maxAbsSwingRollDeg']
            report.append(f"| {SITES[site]} · {title} | {b['frames']} | {old[0]:.1f}° → {new[0]:.1f}° | {old[1]:.1f}° → {new[1]:.1f}° | {a['minimumWristSectionsPct'][1]:.2f}% → {b['minimumWristSectionsPct'][1]:.2f}% |")
    report.extend(['','分茶时手掌随横柄转动，最大全段轴向转角由约 16° 增至 26°。与此同时，两处摊位的最大屈腕角降低，活动中最扁的皮肤截面保留了约 95%。','',
                   '### 手与器物','',
                   '提叶、注水稳定段取点击后 1.30 至 2.50 秒，计算拇指末节与食指末两节的真实皮肤顶点到器物三角面的最近距离。下表取该区间内各自最大的间隙。','',
                   '| 地点 | 茶则拇指 / 食指 | 水注拇指 / 食指 |','| --- | ---: | ---: |'])
    for site in SITES:
        frames=rows(destination/site/'frames.tsv.gz')
        pad=[]
        for a in ('addSenchaLeaf','steepSencha'):
            work=[v for v in frames if v['hand']=='R' and v['action']==a and 1.30<=float(v['time'])<=2.50]
            pad.append(' / '.join(f"{max(float(z[k]) for z in work):.3f}" for k in ('thumbDistMm','indexDistMm'))+' mm')
        report.append(f'| {SITES[site]} | {pad[0]} | {pad[1]} |')
    report.extend(['','分茶时，右手以掌、环指和小指承担横柄，左手食指和中指扶住盖面。横柄由实际导出的九组 44 边陶面环重建。下表记录所有右掌和五指顶点到实际柄侧面的最大侵入量，单列合成封口面，避免把经过柄口的轮廓当作撞穿陶壁。','',
        '| 场地 | 分茶采样数 | 接柄 F20 | 第一碗 F49 | 第二碗 F87 | 开手 F132 | 整段最大侧面侵入 | 衣袖与壶腹 / 盖 / 嘴 / 柄的交切帧 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |'])
    for site in SITES:
        entry=data['runs']['0.3.8'][site];handle=entry['handle']
        phases=[max(handle['samples'][str(fr)][g+'SideMm'] for g in GROUPS) for fr in (20,49,87,132)]
        peaks=rows(destination/site/'handle.tsv.gz')
        depth,frame,part=max((float(row[group+'SideMm']),float(row['takeFrame']),group) for row in peaks for group in GROUPS)
        part={'Hand':'掌','Thumb':'拇指','Index':'食指','Middle':'中指','Ring':'环指','Little':'小指'}[part]
        sleeve=' / '.join(str(entry['sleeve']['components'][n]['intersecting']) for n in ('WheelThrownBody','VentedLid','CurvedHollowSpout','SideHandle'))
        fields=' | '.join(f'{v:.2f} mm' for v in phases)
        report.append(f"| {SITES[site]} | {handle['frames']} | {fields} | {part} {depth:.2f} mm，F{frame:.1f} | {sleeve} |")
    receipt=data['sideFilms'][1]
    report.extend(['','握力没有传感器读数。皮肤与壶柄的轻微重叠仍可在局部检测到。最近点可能来自指腹或指侧，完整记录保留了拇、食、中、环、小指和手掌各自的距离。托盘端送沿用原演出，两个版本的值均在逐帧表中。','',
       '[同一普通玩家机位的原像素对照](division-side.jpg) · [两版录像的散列、取帧与动作读数](comparison.json) · [制作源与 FBX 复开](../Source/README.md)','',
       '### 袖口与撤手','',
       '路边侧面约 58° 的普通镜头中，分茶点击后 5.30 至 5.56 秒，右手从横柄松开，腕与衣袖之间可以连续看到前臂。撤手收肘时，内肘褶之间仍短暂显出一小块肤色，约在 5.47 至 5.64 秒可见，5.67 秒已被衣褶遮回。两张图保留了原片像素和对应显示帧。','',
       '[开发中间包与交付包的撤手对照](forearm-release.jpg) · [交付包内肘逐相位](inner-elbow.jpg) · [两张图的裁区、原片散列与帧号](forearm-frames.json)','',
       '右前臂真实皮肤开边在距腕约 28 至 31 厘米处。路边 359 个几何采样中，两个抬壶时的采样（动作帧 42.3、42.7）各有三、四个开边顶点从侧面通过衣袖与同侧前臂遮挡测试；该检查不计其他衣片或屏幕像素覆盖。撤手 F132 的 138 个开边顶点全部被遮住。','',
       '原生回放中的准备、注水、分茶和端送四个动作分别测量。回放器在准备好分茶的节点会主动重载存档；跨该节点的自然衔接另取普通玩家无重载的连续录像。','',
       f"本次新版窗口、两组几何和录像对应 Windows ZIP SHA-256 `{receipt['zipSHA256']}`，程序集 `{receipt['assemblySHA256']}`。",'',
       '[檐下逐帧手腕和接触](After/eaves/frames.tsv.gz) · [路边逐帧手腕和接触](After/road/frames.tsv.gz) · [檐下逐帧横柄](After/eaves/handle.tsv.gz) · [路边逐帧横柄](After/road/handle.tsv.gz) · [侧视前臂开边检查](After/road/cuff.json)'])
    (TARGET/'README.md').write_text('\n'.join(report)+'\n',encoding='utf8')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('staging',type=Path)
    cli.add_argument('film',type=Path)
    supplied=cli.parse_args()
    main(supplied.staging.resolve(),supplied.film.resolve())
