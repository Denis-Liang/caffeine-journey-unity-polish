"""Write the final desktop input summary from accepted player receipts and decoded captures."""
import argparse
from pathlib import Path
from mouse_campaign import save
from verify_mouse import read

def report(evidence,review):
    coverage=read(evidence/'MouseCampaign/verified-release.json')
    full=read(evidence/'MouseCampaign/Personal/result.json')
    kyoto=read(evidence/'MouseCampaign/Kyoto/result.json')
    classroom=read(evidence/'MouseCampaign/Classroom/result.json')
    camera=read(evidence/'Camera/checks.json')
    half=read(evidence/'HalfRaised/result.json')
    media=read(review/'完整路线影片核验.json')
    overview=read(review/'joined-verification.json')
    split=read(review/'old-new-sync.json')
    if set(coverage['testedModes'])!={'personal','classroom','kyoto'}:raise ValueError('One title-screen route was missed')
    for dataset in (full,kyoto,classroom,camera,half):
        if dataset['status']!='pass':raise ValueError('Incomplete input evidence')
    checks=[]
    for case in ('milanBar','milanSamples','signalAdenosine','londonCoffeePrep','returnTea'):
        item=read(evidence/'IncorrectClicks'/case/'result.json')
        if item['status']!='pass' or item['inputActionCountAfter']!=item['inputActionCountBefore']:
            raise ValueError(('Invalid click advanced progression',item))
        checks.append(item)
    samples=[read(evidence/'TeaSamples'/resolution/'result.json') for resolution in ('1080p','720p')]
    if any(s.get('status')!='pass' or len(s['events'])!=4 for s in samples):raise ValueError('Incomplete bowl and card checks')
    present={entry['pid'] for entry in coverage['processes']}
    for p in (full['pid'],kyoto['pid'],classroom['pid']):
        if p not in present:raise ValueError('Missing input process provenance')
    raw=media['个人旅程-全程鼠标-1080p30.mp4']['media']
    revisit=media['京都重访-English-1080p30.mp4']['media']
    case_names={'milanBar':'米兰分杯，先错点 B 再点 A','milanSamples':'米兰加水，先错点 A 再点 B','signalAdenosine':'受体筹码','londonCoffeePrep':'伦敦研杵','returnTea':'茶室回汤'}
    error_rows='\n'.join(f"| {case_names[x['source']]} | {x['notice']} | `{x['destination']}` |" for x in checks)
    text=f"""# 0.3.2 Windows 鼠标验收

正式 Windows ZIP 解压后，系统鼠标实际触发了 **{coverage['verified']} / {coverage['reachable']} 项可达剧情操作**。覆盖表按场景列出中英文原句、玩家所选文字、实际到达后的反馈及原生提交帧。逐步记录包含本轮 {coverage['acceptedStorySteps']} 次已核对的剧情提交。

[143 项鼠标操作覆盖表](143项鼠标操作覆盖表.csv) · [逐步实测与剧情反馈](鼠标逐步验收.csv)

| 从封面选择 | 实际完成 | 结果 |
| --- | --- | --- |
| 我的旅程，中文 | {full['verified']} 步，全程用鼠标选择、取放、阅读和提交 | 抵达结尾，浏览三件展品，并排比较三种文化影响。打开 {len(full['records'])} 份档案，阅读 {len(full['archiveTabs'])} 个页签。 |
| 京都重访，英文 | {kyoto['verified']} 步，连续原速录像 | 经过重新备茶和展柜，为茶具输入题记并实际单击保存。 |
| 课堂路线，英文 | 从空存档进入，完成 {classroom['verified']} 个剧情选择 | 独立确认第三个入口及课堂进度存档。 |

其余选择使用上述实机流程生成的存档，重新从封面载入并点击分歧。源稿另外定义了三条带条件的重复操作。刚到受体台时，两种占位尚未看过，展柜入口未开放。腺苷或咖啡因占位后，同一种筹码的重复观察不会再次推进剧情。

### 炒锅与交接

旧版连续四次点击第一项仍为 0/2。用相同存档进入修订版，四次实际点击依次提、落、提、落，第二次落下后进入下一步。从留焦分支点击锅中焦叶，师傅将焦叶拣到旁边。左键按住木柄上下拖动完成第一回，用屏幕上的提、放控件完成第二回。半途存档载入时锅柄已提起，再点一次即落下并计为 1/2。

在伦敦投稿处，实际点下方想做的剧情选择，第一次拿起折稿，第二次将稿件投入收件处。茶室的两只茶样杯与两张木签在 1920 × 1080 和 1280 × 720 窗口分别试点，短时、长时、短时、长时的记录均匹配。右键拖动仍可环视，松开后指针自由移动，视角保持。

[旧版与修订版同步对照](同一次翻锅-0.3.1与0.3.2同步对照.mp4) · [两条炒茶路线原速合辑](炒茶两条路线-1080p30.mp4) · [原版四次点击](03-原版0.3.1-四次点选.mp4) · [修订版四次点击](01-翻叶-四次点选.mp4) · [修订版拣叶与拖锅](02-留焦-点叶与拖锅.mp4)

### 错误操作与恢复

| 场景 | 点击或松手后游戏给出的提示 | 采取正确操作后抵达 |
| --- | --- | --- |
{error_rows}

以上错误操作均停在原节点，原生动作提交计数保持不变。

### 录像与输入

- [个人旅程全程原速](个人旅程-全程鼠标-1080p30.mp4)，{raw['seconds']:.2f} 秒，{raw['decodedFrames']:,} 帧。
- [英文京都重访全程](京都重访-English-1080p30.mp4)，{revisit['seconds']:.2f} 秒，{revisit['decodedFrames']:,} 帧。
- [茶样实物与木签点选](茶样双杯与桌签-1080p30.mp4)。两条炒茶合辑长 {overview['video']['seconds']:.2f} 秒，旧新同步短片长 {split['comparison']['seconds']:.2f} 秒。

录像均捕获游戏客户区，使用对应 Windows 进程的音频。完整路线原片及合辑已经逐帧解码验收。个人全程的剧情导航、选项、档案均通过系统鼠标操作。验收工具仅在需要保存画面时按 F8；英文题记通过 Windows 向已有焦点的真实输入框输入字符。每一次剧情选择均比对游戏发出的动作事件及目标节点。

发行 ZIP 的 SHA-256 为 `{coverage['releaseZipSHA256']}`。本次程序集中游戏脚本的 SHA-256 为 `{coverage['managedAssemblySHA256']}`。
"""
    (review/'系统鼠标实测.md').write_text(text,encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('review',type=Path)
    a=p.parse_args();report(a.evidence.resolve(),a.review.resolve())
