"""Write final function and performance reports from the finished and byte-verified ordinary player trials."""
import argparse
import json
from pathlib import Path

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def report(folder):
    def load(p):return read(folder/p)
    original=folder.parents[1]/'ArtRework/0.2.0/Performance'
    metrics={}
    for version,d in [('0.2.0',original),('0.3.0',folder/'Performance')]:
        for chapter in ('Kyoto','Historical'):
            n=d/chapter
            metrics[version,chapter]=(read(n/'frame-summary.json')['overall'],read(n/'chapter-timing.json'),read(n/'session.json'))
    lines=['# 正式 Windows 包性能复测','',
       '游戏来自本次交付的 ZIP。使用 RTX 4080 Laptop、Windows 11、D3D11、1920 × 1080 和程序默认画质。京都从空白重访档用系统键鼠走至结尾档案。历史长线复用两版相同的 121 步原生回放。两趟均关闭录屏、逐帧视角与骨骼记录；本次制作的其他测试、项目构建与渲染均已暂停。','',
       '| 路线 | 版本 | 帧数 | 平均 FPS | P95 帧时 ms | P99 帧时 ms | GPU 帧时中位数 ms | 专用显存峰值 MiB |',
       '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for chapter in ('Kyoto','Historical'):
        for version in ('0.2.0','0.3.0'):
            a,b,s=metrics[version,chapter]
            label='京都重访' if chapter=='Kyoto' else '历史长线'
            lines.append(f"| {label} | {version} | {a['frames']:,} | {a['mean_fps']:.2f} | {a['p95_ms']:.3f} | {a['p99_ms']:.3f} | {a['gpu_median_ms']:.3f} | {s['peak']['dedicatedBytes']/1048576:,.2f} |")
    lines+=['','两版都使用 frame-summary.json 的 overall 样本，包括换站。新玩家的原始逐帧 CSV、按 PID 的显存采样、节点切换及日志保存在每次测试目录。[京都](Performance/Kyoto) · [历史长线](Performance/Historical)','','## 换站','']
    for ver in ('0.2.0','0.3.0'):
        h,c,s=metrics[ver,'Historical']
        peak,src,dest=max((max(e['interval_ms']),e['from'],e['to']) for e in c['entries'] if e['interval_ms'])
        lines.append(f"{ver} 统计了 {len(c['entries'])} 次工作台或地点交接。按每次切换首帧和后三帧计，最慢为 {src} → {dest}，{peak:.3f} 毫秒。整趟最慢一帧 {c['all']['worst_ms']:.3f} 毫秒；排除这批交接样本后，最慢一帧 {c['steady']['worst_ms']:.3f} 毫秒。")
        lines.append('')
    lines+=['[新长线逐站采样](Performance/Historical/chapter-timing.json) · [旧长线逐站采样](../../ArtRework/0.2.0/Performance/Historical/chapter-timing.json)','','## 后台工作量','']
    for city,label in [('Kyoto','京都'),('Historical','长线')]:
        o=load(f'Performance/{city}/concurrent-user-game.json')
        pre=o['preexisting']
        if not pre:lines.append('本次'+label+'测试启动前未检测到其他已打开的同名游戏窗口。');continue
        for pid,info in pre.items():
            active=[v for k,v in o['engines'].items() if k.startswith('pid_'+str(pid)+'_') and k.endswith('engtype_3D')]
            if active:
                v=max(active,key=lambda j:j['meanPct'])
                lines.append(f"{label}测量期间，原已打开的玩家进程 PID {pid} 保持原状，其最活跃的 WDDM 3D 引擎平均使用 {v['meanPct']:.3f}%，峰值 {v['peakPct']:.3f}%。")
    lines+=['','以上为具体进程在单个引擎上的采样。旧版基线没有对应的后台进程记录，无法仅凭两次测试确定美术改动导致的精确性能差值。[京都后台数据](Performance/Kyoto/concurrent-user-game.json) · [长线后台数据](Performance/Historical/concurrent-user-game.json)']
    (folder/'性能复测.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    controls=load('Controls/checks.json');recovery=load('Recovery/checks.json');keys=load('Keyboard/keyboard-result.json')
    identity=load('Package/compared-to-zip.json');movies=load('media-decoding.json');sources=load('launch-sources.json')
    if len(movies)!=26 or len(sources['sessions'])!=29 or not identity['passed'] or any(s['status']!='pass' for s in (controls,recovery,keys)):
        raise ValueError('Incomplete movie ledger, player identity or functional run')
    texts=['# 实机操作与恢复验收','',
        f"使用交付 ZIP 解压后的同一份程序，逐字节核对 {identity['testedFileCount']} 个玩家文件。{len(sources['sessions'])} 次独立进程均记录了该程序的绝对路径。{len(movies)} 条原速影片共 {sum(m['decodedFrames'] for m in movies.values()):,} 帧，均完整解码，带双声道游戏音频。所有窗口取证采用 1920 × 1080、30 FPS。[程序与 ZIP 比对](Package/compared-to-zip.json) · [各次程序来源](launch-sources.json) · [影片解码与音频](media-decoding.json)",'',
        '## 鼠标、键盘与界面','',
        f"- 从空白的京都重访档进入，角色站定后实际连续环视 {controls['observedStandingArcDegrees']:.2f}°。随后按住 W 的同时移动鼠标，确认角色位置和真实相机旋转均发生变化；停手后镜头保持。[连续窗口录像](Controls/free-look-1080p30.mp4)",
        '- V 释放指针后移动鼠标保持相机方向，再按 V 恢复观察。J 打开档案，Esc 关闭档案或切换暂停。系统 Alt+Tab 离开游戏后，点击画面上选项所在区域重新取得焦点，剧情节点与当前选项保持一致。Home 回正，Shift + 右方向键实际转动相机。[逐项读数](Controls/checks.json) · [真实输入记录](Controls/physical-input.jsonl) · [同步中文字幕](Controls/controls.zh.vtt) · [同步英文字幕](Controls/controls.en.vtt)',
        '- 京都分茶、伦敦共读和米兰锁柄都在动作已经开始后输入鼠标移动。每次均在动作结束前实际转动相机。[京都连续操作](Controls/free-look-1080p30.mp4) · [伦敦动作中转头](ActionInput/London/turn-during-action-1080p30.mp4) · [米兰动作中转头](ActionInput/Milan/turn-during-action-1080p30.mp4)','',
        '## 存档、重试与换站','',
        f"独立进程载入分茶后的普通存档，朝向 {recovery['initialLoad']['yaw']}°。从暂停菜单回到备茶检查点，恢复该检查点的朝向 {recovery['retry']['yaw']}°、俯仰 {recovery['retry']['pitch']}°。随后从菜单保存返回封面，再次载入，恢复 {recovery['coverReload']['yaw']}°、{recovery['coverReload']['pitch']}°，以及保存时的自由指针模式。[连续菜单操作](Recovery/ordinary-menu-recovery-1080p30.mp4) · [真实结果](Recovery/checks.json)",'',
        f"从空白个人档只用系统键盘通过全部 {keys['traversedSteps']} 个剧情操作，实际走到 11 个地点和最后展柜。途中切换过中文与英文，使用数字键、E、WASD、方向键和 Esc 处理选择、交接、热锅、对齐及档案。展柜通过实体方括号依次选中 {' → '.join(keys['cabinetSelections'])}。[键盘全过程输入](Keyboard/physical-input.jsonl) · [剧情操作表](Keyboard/verified-steps.json) · [结局截图](Keyboard/ending.png)",'',
        '## 观察材料','',
        '十一处现场各有推荐近景、侧看、背后、上看、下看及回正六张普通游戏原图和一段连续窗口录像。分子结构、受体和展柜是固定展陈位，从观众位置转身；江南、茶室及惠山通过真实走动和滚轮近看。另附炉旁取焦叶、画案落笔、茶室两向倒汤与西雅图转入档案的连续画面。[十一处现场](Stations) · [京都从封面至档案](KyotoFull/ordinary-1080p30.mp4)',
        '三段新旧推荐机位的对照使用同一份真实存档和同一分支。新版侧片保留整段动作；京都在倒汤和接茶之间，经普通鼠标改变位置，图像含斗笠在低头时对指尖的短暂遮挡。[三段推荐](Recommended) · [三段侧面](Side)']
    apparatus=load('Stations/Molecule/physical-apparatus.json')
    if (folder/'log-scan.json').is_file():
        log_scan=load('log-scan.json')
        texts.append(f"共保留 {log_scan['processCount']} 次原生玩家的完整日志。关键词分类记录异常、错误、警告、存档写入及渲染目标释放提示，各类计数和原行号可查。[逐进程扫描](log-scan.json) · [完整日志](process-logs.zip)")
    texts.insert(texts.index('## 存档、重试与换站'),f"在分子台通过 V 切入指针模式，再用鼠标左键拖动真实分子模型。存档中的分子角度先到 {apparatus[0]['angle']}°，反向拖动回到 {apparatus[1]['angle']}°，相机水平角和剧情节点均保持不变。[实物交互采样](Stations/Molecule/physical-apparatus.json)\n")
    (folder/'功能验收.md').write_text('\n'.join(texts).replace('；','。')+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);a=p.parse_args();report(a.evidence.resolve())

