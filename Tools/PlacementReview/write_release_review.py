"""Write the Chinese placement report from the unpacked release's signed evidence."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def load(path):return json.loads(path.read_bytes())
def rows(path):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt',newline='',encoding='utf-8-sig') as source:return list(csv.DictReader(source,delimiter='\t'))


def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('evidence',type=Path);cli.add_argument('--label',required=True)
    args=cli.parse_args();d=args.evidence
    native=load(d/'native-cases.json');all_feet=load(d/'All-stations.json');london=load(d/'London-all-choices.json')
    assert native['windowsZIP']==london['zipSHA256']==all_feet['packageSHA256']
    assert native['gameplayDLL']==london['assemblySHA256']==all_feet['managedAssemblySHA256']
    assert native['meshCatalog']==london['meshCatalogSHA256']
    jars=load(d/'Porter-and-jar.json');wrist=[s['hollowShell']['wristWithin50mm.L'] for s in jars]
    def summ(metric):return sum(b[metric] for s in jars for k,b in s['hollowShell'].items() if '.' in k and not k.startswith('wrist'))
    def range_text(values):
        low,high=min(values),max(values)
        return f'{low:g}' if low==high else f'{low:g} 至 {high:g}'
    overlaps=sum(v['bodyJarTrianglePairs'] for v in jars)
    rack=sum(sum(s['rackIntersections'].values()) for s in jars);shed=sum(sum(v['pairs'] for v in s['dryingHouseIntersections'].values()) for s in jars)
    milan=[r for r in rows(d/'Milan-filter.tsv') if abs(float(r['verticalSeatGapMm']))<1 and float(r['rimRadialAxisMm'])<2]
    kyoto=rows(d/'Kyoto-bowl.tsv');kyoto=[v for v in kyoto if float(v['relativeS'])>=7.5]
    ktimes=sorted({float(v['relativeS']) for v in kyoto});inside=lambda col:sum(int(v[col]) for v in kyoto)
    sheets=load(d/'London-reply.json')['samples'];mortar=[r for r in rows(d/'London-mortar.tsv.gz') if .3<=float(r['phase'])<=.7]
    fixture=rows(d/'Tea-inn-shoes-and-kettle.tsv')
    shoe=[float(r['medianSoleHeightMm']) for r in fixture if r['medianSoleHeightMm']]
    passages=[r for r in fixture if int(r['trianglePairs'])>0]
    seattle=[r for r in rows(d/'Footwork/seattleGo.tsv') if r['node']=='seattleGo' and r['action']=='idle']
    hui=[float(r['medianMm']) for r in rows(d/'Huishan-entry.tsv') if r['node']=='salonArrival' and r['role']=='HuishanCompanionRig']
    branches=sum(v['steps'] for v in london['visits'])
    lines=['# 人物站位、鞋底与器物复核','',
      f'验收对象为 {args.label} 解压后的普通 Windows 程序。Unity {native["engine"]}，{native["adapter"]}。下表列出玩家报告过的工位，以及容易发生遮挡或穿插的动作。','',
      f'Windows ZIP SHA-256 `{native["windowsZIP"]}`','',
      f'游戏程序集 SHA-256 `{native["gameplayDLL"]}`','',
      f'用于重建三角表面的网格目录 SHA-256 `{native["meshCatalog"]}`','',
      f'原存档复验 {len(native["cases"])} 组。普通程序经 Unity Input System 接受按键、鼠标射线和选择输入。Blender 依据每帧世界骨矩阵及原网格权重重建蒙皮。独立的七路线鞋底检查包含 {all_feet["nodesWithTestedFootwear"]} 个有可量鞋靴的节点、{len(all_feet["actors"])} 个骨架、{all_feet["nativeFramesWithTestedFootwear"]} 帧以及 {all_feet["bilateralPosePhases"]} 组左右脚。没有可见人脚的科学展台和展柜通过路线验收。 [存档与哈希](native-cases.json) · [全线逐脚数据](All-stations.tsv.gz)','',
      '| 地点和动作 | 实机结果 | 可复核数据 |','| --- | --- | --- |',
      f'| 江南脚夫贴凉罐 | {len(jars)} 帧中全身与陶罐共 {overlaps} 对三角交切。左右五指、掌、前臂进入陶壁 {summ("insideClay")} 点，伸入罐内空腔 {summ("insideHollowBelowRim")} 点。左腕皮肤最近 {range_text([v["minimumSkinToCeramicMm"] for v in wrist])} mm，每帧 {range_text([v["within3mm"] for v in wrist])} 个点在 3 mm 内。脚夫与罐架 {rack} 对。与晾棚的右裤脚局部相交每帧 {range_text([sum(v["pairs"] for v in s["dryingHouseIntersections"].values()) for s in jars])} 对，详见下文石柱础测量。 | [陶壁、内腔、各指和家具](Porter-and-jar.json) |',
      f'| 茶舍回汤 | 茶商两只草鞋最低 10 mm 蒙皮层与实际铺地的中位为 {range_text(shoe)} mm。铜壶、垫布与身体分件中有 {len(passages)} 条交切记录，含握壶的接触，最大截面跨度 {max([float(x["planeSpanMm"]) for x in passages] or [0.]):g} mm。 | [回汤与鞋](Tea-inn-shoes-and-kettle.tsv) |',
      f'| 惠山入口 | 随客站立在新铺石面上，左右鞋底样本中位 {range_text(hui)} mm。 | [入口实测](Huishan-entry.tsv) |',
      f'| 京都低凳授碗 | 授碗 {"、".join(map(str,ktimes))} 秒的指皮中，越过杯口内侧 {inside("insideLipVertices")} 点，进入茶面下 {inside("insideLiquidVertices")} 点。 | [杯口、杯壁和液面](Kyoto-bowl.tsv) |',
      f'| 伦敦烹煮、读报、投信 | {len(london["visits"])} 路、{branches} 次操作，覆盖 {london["nodeCount"]} 个节点及 {london["originalNodeActionPairs"]} 种节点与动作组合。{london["perFootPhases"]} 个单脚姿态中，最深鞋边 {london["worstShoePointMm"]} mm。投稿中检查手与前后襟 {len(sheets)} 次、交切 {sum(v["handTorsoPairs"] for v in sheets)} 对。 | [各支选择](London-all-choices.json) · [鞋底](London-all-choices.tsv) · [投稿](London-reply.json) |',
      f'| 伦敦研磨 | 动作中段的 {len(mortar)} 个测点，持杵手距工具目标误差 {range_text([round(float(r["toolErrorM"])*1000,2) for r in mortar])} mm，扶臼手距握耳目标误差 {range_text([round(float(r["lugErrorM"])*1000,2) for r in mortar])} mm。 | [研磨轨迹](London-mortar.tsv.gz) |',
      f'| 米兰锁柄 | {len(milan)} 帧已落座，滤篮与机头轴线差 {range_text([float(r["rimRadialAxisMm"]) for r in milan])} mm，座面高差 {range_text([float(r["verticalSeatGapMm"]) for r in milan])} mm。右手每帧有 {range_text([int(r["rightHandVerticesWithin3mm"]) for r in milan])} 个皮肤点位于握柄 3 mm 内。 | [实物测量](Milan-filter.tsv) |',
      f'| 西雅图出门 | 门槛处咖啡师、顾客与观察者双侧鞋的最低点距可见地板 {range_text([float(r["minMm"]) for r in seattle])} mm。 | [门槛](Footwork/seattleGo.tsv) |',
      '| 茶篮、封罐、端茶 | 实际存档均从持物、行走进入交付。江南经桥、在岸上候位，惠山从石铺地到画案。三段都保留了摆动脚的离地测点。 | [茶篮](Walking/basketWalk.tsv) · [封罐](Walking/jarWalk.tsv) · [惠山](Walking/salonCarryWalk.tsv) |','',
      '## 如何读接触数据','',
      '外壁、内腔、口沿逐点以实物的径向射线和三角形交点奇偶数求得，0.05 mm 以内的数值噪声按接触处理。腕部另取腕骨半径 50 mm 内真实皮肤。五指按蒙皮权重最大的一节归属。鞋底数据的正数表示高于承托面，负数表示低于承托面。鞋边的最低单点与整片鞋底中位数分别保留。','',
      f'全路线有 {len(all_feet["flaggedPairs"])} 组触发“双脚最低点同时高于 30 mm，或某侧鞋底中位低于 −12 mm”的人工复看阈值。各演员最深单点及相应姿态均可查，包括不平石路、坐姿和移动中的摆动腿。实际时间、网格及姿态按离散帧取样。 [全线摘要](All-stations.json) · [工位分件交切](fixture-intersections.tsv.gz)','',
      '## 较早候选与本次结果','',
      'J 的江南送罐等候点落在溪沟，静止鞋底距水面约 14 cm。西雅图出口的双鞋在高门槛内约 176 mm。后续路线引导人物沿现有桥面到干岸，西雅图按门口实际落脚高度摆位。K 的凉罐工位远离炉与架，但左拇指两节有 418 和 46 个皮肤点进入陶壁。改变掌面朝向后，腕内侧仍靠近罐身。上表所有最终数值均取自本页标注的散列。 [J 全路线](../J-compared/All-stations.json) · [K 旧手型](../K-compared/Porter-and-jar.json)','']
    feet=all_feet["actors"];limits=[]
    if len(passages)==1:
        trace=passages[0]
        limits.append(f'茶舍回汤的局部交切发生在第 {trace["frame"]} 帧，{trace["joint"].strip(", ")} 接触铜壶壶身，截面跨度 {trace["planeSpanMm"]} mm。')
    plinth=[v for s in jars for v in s['dryingHouseIntersections'].values() if 'deepestNormalInsideMm' in v]
    if plinth:
        limits.append(f'冷罐架旁的晾棚石柱础与脚夫右裤脚外缘有局部交叠。每个姿态 {range_text([v["clothVerticesInsideStone"] for v in plinth])} 个裤边顶点位于石面内，沿最近石面的最深距离 {max(v["deepestNormalInsideMm"] for v in plinth):g} mm。身体皮肤与两只草鞋在该处均无三角交叉。')
    for rig,title in [('PorterRig','京都脚夫'),('PoetRig','诗客')]:
        person=feet[rig];sample=person['deepestEdgeLocation']
        if person['lowestEdgeMm']< -10:
            limits.append(f'{title}在石路的鞋缘最深 {person["lowestEdgeMm"]} mm，此时鞋底低于地面 10 mm 的顶点为 {sample["samplesBelow10mm"]}/{sample["samples"]}，整趟中最深一组鞋底的中位为 {person["lowestSolePatchMedianMm"]} mm。')
    flags=all_feet['flaggedPairs']
    if flags:
        counts={}
        for row in flags:counts[row['node']]=counts.get(row['node'],0)+1
        limits.append('阈值触发节点为 '+ '、'.join(f'`{key}` {n} 组' for key,n in counts.items())+'。原始表按左右脚逐帧保留离地距离与命中的实际表面。')
        bridge=d/'Walking/bridge-step-down.tsv'
        if bridge.exists() and all(v['node']=='basketWalk' for v in flags):
            details=rows(bridge);near=[r for r in details if r['role']=='ObserverRig']
            def foot(sample):
                candidates=[float(r['minMm']) for r in near if int(r['sample'])==sample]
                return min(candidates) if candidates else None
            before=[foot(v['sample']-1) for v in flags];after=[foot(v['sample']+1) for v in flags]
            if all(v is not None for v in before+after):
                limits.append(f'这些原存档里的人物正在从木桥迈向泥岸。上一采样的承重脚距桥板 {range_text(before)} mm，下一采样距泥岸 {range_text(after)} mm。 [换步相邻姿态](Walking/bridge-step-down.tsv)')
    if limits:lines[lines.index('## 较早候选与本次结果'):lines.index('## 较早候选与本次结果')]=[''.join(limits),'']
    ankles=[row for file in sorted((d/'Ankles').glob('*.tsv')) for row in rows(file)]
    if ankles:
        above=sum(int(r['skinPairs10To160mmAboveHem']) for r in ankles)
        edge=sum(int(r['edgeSkinPairs']) for r in ankles)
        lines+=['## 江南草鞋与裤边','',
            f'冷罐、过桥、采叶、炒茶等 {len({r["node"] for r in ankles})} 个节点共 {len(ankles)} 条单裤管采样，逐帧另取完整皮肤与两条长裤验证。裤脚下缘 10 mm 内相交 {edge} 对，向上 10–160 mm 的裤管与皮肤相交 {above} 对。脚背与草鞋上方仍可看到裸踝。 [冷罐](Ankles/jarLeaves.tsv) · [送罐](Ankles/jarWalk.tsv) · [采叶](Ankles/gardenArrival.tsv) · [炒茶](Ankles/roastScorch.tsv) · [K 同站旧裤管](../K-compared/trouser-hems.tsv)','']
    picker=[r for p in sorted((d/'Footwear').glob('*.tsv')) if not p.name.startswith('other-') for r in rows(p)]
    if picker:
        before=rows(Path(__file__).resolve().parents[2]/'Evidence/PlacementReview/M-compared/Picker-footbed.tsv')
        lines+=['## 阿禾草鞋','',
            f'以每只鞋承托面的法向投影阿禾足底 45 mm 内实际皮肤，检查射线是否落在三角鞋面上。M 的原表在站定时最大外伸 {max(float(r["greatestPlanarOverhangMm"]) for r in before):.1f} mm。{args.label} 的入场采叶和两叶嫩芽观察各阶段共 {len(picker)} 个单脚姿态，最大外伸 {max(float(r["greatestPlanarOverhangMm"]) for r in picker):g} mm，各姿态外伸超过 1 mm 的顶点最多 {max(int(r["outsideByMoreThan1mm"]) for r in picker)} 个。 [入场、示范](Footwear/gardenArrival.tsv) · [原存档观叶](Footwear/leafCompare.tsv) · [原鞋 M](../M-compared/Picker-footbed.tsv)','']
    sections=[v for p in sorted((d/'SandalSections').glob('*.json')) if p.stem!='AHe-sections' for v in load(p)]
    if sections:
        earlier=load(Path(__file__).resolve().parents[2]/'Evidence/PlacementReview/M-compared/AHe-sections.json')
        now=load(d/'SandalSections/AHe-sections.json')
        area=lambda vals:range_text([round(v['gridEstimatedOutsideAreaPct'],2) for v in vals])
        lines+=['## 站定、坐姿和开放草鞋','',
            '按每只鞋本身的承托面建立坐标，脚踝朝前掌为前、朝另一只脚为内侧。测量足底最低 12 mm 的实际连续表面，用 2 mm 方格估算承托面积。单独计出真实轮廓内的孔洞。草鞋中心有时会让一条射线穿过。','',
            f'旧 M 阿禾的足底面积约 {area(earlier)}% 越出鞋掌，{args.label} 为 {area(now)}%。江南脚夫、茶商、京都三名人物及惠山画友这四个原存档中，{len(sections)} 只旧式开放草鞋的足底面积有 {area(sections)}% 位于鞋缘外。最外点距轮廓 {range_text([round(v["maxMm"],2) for v in sections])} mm，均在大趾内侧。正常低角能看见送罐脚夫的足跟和大部分前脚掌由鞋底托住。表中保留每个采样姿态的区域、越边比例、最近鞋边距及鞋中央的孔洞计数。 [足底投影对照](SandalSections/sole-footprints.jpg) · [脚夫实际低角局部](SandalSections/porter-waiting-actual-pixels.jpg) · [脚夫](SandalSections/jarLeaves.json) · [茶商](SandalSections/returnTea.json) · [京都三人](SandalSections/kyotoGuests.json) · [惠山画友](SandalSections/salonCarryWalk.json)','']
    if args.label in ('M','N'):
        photos=f'../../OverlapReview/Final{args.label}'
        lines+=['## 普通玩家窗口','',
            '封罐的常规视角显示腕贴在罐边、指尖留在罐外。裤口高约 9.7 cm 的柱础接触处，在推荐和侧面照片中被对白、画边或柱身遮住，局部内深来自实机几何。送罐到岸定点的低角另显示两条完整裤管和草鞋上方的裸踝。','',
            f'[脚夫与凉罐]({photos}/Reported/jarLeaves/01-recommended.png) · [同一姿态侧面]({photos}/Reported/jarLeaves/05-left-profile.png) · [候位时两脚和泥岸]({photos}/ClickPaths/jarWalk/waiting-left.png) · [另一侧]({photos}/ClickPaths/jarWalk/waiting-right.png)','',
            f'[茶舍回汤原速]({photos}/Side/TeaRoom/ordinary-1080p30.mp4) · [西雅图门口]({photos}/SeattleDoor/seattleGo/angles.jpg) · [阿禾裤脚]({photos}/GardenCuffs/leafCompare/angles.jpg) · [炒茶师裤脚]({photos}/GardenCuffs/roastTurn/angles.jpg)','']
        if args.label=='N':lines.extend([f'同一存档的桌边俯侧实际画面中，旧鞋掌偏在脚趾外侧，新鞋掌位于趾底、绑绳贴在足面。 [普通玩家原图对照]({photos}/Preview/AHe-sandal-comparison.jpg)',''])
    (d/'README.md').write_text('\n'.join(lines),encoding='utf-8')

if __name__=='__main__':main()

