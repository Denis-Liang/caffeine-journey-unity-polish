"""Render the local, no-network photo index for the wardrobe review."""
import argparse
import hashlib
import json
import shutil
from html import escape
from pathlib import Path


def write_page(output: Path, receipt: dict) -> None:
    selected = [
        ('旅行者背带', '送罐到达茶房，比较背带中段的皮面与斜向缝线。', 'Travelling-sling.png', 'sling.json'),
        ('京都诗人肩线', '迎客时从侧背面看宽袖与肩部的过渡。', 'Kyoto-poet-shoulder.png', None),
        ('西雅图柜台', '从低后方看吧员左臀、外衣边缘和身后的储物格。', 'Seattle-rear-counter.png', 'seattlePickup-counter.json'),
        ('六位男演员的草鞋', '同一坐标和比例投影实际足底、鞋床边缘与承重采样。', 'Footbeds.jpg', 'kyotoGuests-soles.json'),
        ('茶商倾盏', '从推荐、侧面、低角查看宽袖屈折处的外观。下排是上排同一帧的原像素裁切。', 'Tea-merchant-sleeve.jpg', 'returnTea-low.json'),
        ('惠山画友执笔', '从三个角度观察拇指根与袖口在作画动作中的接触。', 'Huishan-brush-sleeve.jpg', 'salonCompose-side.json'),
    ]
    ankles = output/'Windows/ankles.json'
    verified_ankles = ankles.is_file() and json.loads(ankles.read_bytes())['windowsZIP']==receipt['windowsZIP']
    if verified_ankles:
        selected.extend([
            ('京都诗客走向矮凳', '早先的脚踝断边在 H 版可见，右侧是同一换客动作中新版迈步时的原像素。', 'Poet-ankle.png', 'ankle-poet-eaves.json'),
            ('茶商倾盏时的小腿', '同一前侧高机位，可看到黑袍下方的脚踝与鞋面。', 'Tea-merchant-ankle.png', 'ankle-merchant.json'),
            ('惠山画友脚下的青袍', '画友伸手执笔，足踝在袍口之内保持连贯。', 'Huishan-ankle.png', 'ankle-painter.json'),
        ])
    hardware = output/'Windows/hardware-inputs.json'
    if hardware.is_file() and json.loads(hardware.read_bytes())['windowsZIP']==receipt['windowsZIP']:
        selected.extend([
            ('送罐抵达茶房', '玩家从封罐开始，携罐行走并完成送达。从正常背视检查肩带的全身画面。', 'Traveller-arrival.png', None),
            ('江南脚夫双足', '封罐前，用鼠标从侧上方看两只草鞋和各自的绑绳。', 'Workman-sandals.png', None),
        ])
    cards = []
    for name, description, photo, measure in selected:
        href = 'Windows/' + photo
        if not (output / href).is_file():
            raise FileNotFoundError(output / href)
        links = f'<a href="{href}">打开原图</a>'
        if measure:
            path = 'Measurements/' + measure
            if not (output / path).is_file():
                raise FileNotFoundError(output / path)
            links += f' <a href="{path}">查阅几何采样</a>'
        cards.append(f'<section><h2>{escape(name)}</h2><p>{escape(description)}</p><a href="{href}"><img alt="{escape(name)}" loading="lazy" src="{href}"></a><nav>{links}</nav></section>')
    page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>人物衣着与鞋底 · 咖啡因之旅</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f3e9;color:#1c3026;font:16px/1.65 "Microsoft YaHei",system-ui,sans-serif}
main{width:min(100%,1080px);margin:auto;padding:clamp(18px,4vw,58px)}header{border-bottom:2px solid #344f3d;padding-bottom:22px}
h1,h2{font-family:"Source Han Serif SC","Songti SC",SimSun,serif;font-weight:600;line-height:1.25;letter-spacing:.02em}
h1{font-size:clamp(32px,5vw,58px);margin:0 0 18px}h2{margin:0 0 8px}
article{display:grid;gap:30px 26px;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));padding:32px 0}
section{min-width:0;display:flex;flex-direction:column}p{margin:0 0 12px}section>p{min-height:3.3em}
section>a{display:flex;align-items:center;justify-content:center;background:#20332a;height:clamp(220px,28vw,320px)}
img{width:100%;height:100%;object-fit:contain}nav{margin-top:10px;display:flex;flex-wrap:wrap;gap:16px}
a{color:#215b43;text-underline-offset:3px}footer{border-top:1px solid #a3ada0;padding-top:16px}
code{overflow-wrap:anywhere;font-size:13px}@media(max-width:650px){section>p{min-height:0}}
</style><main><header><h1>人物衣着与鞋底</h1>"""
    page += f'<p>《咖啡因之旅》0.3.5 的 Windows 游戏实拍。六位男演员的十二只脚共检查 {receipt["plantarVertices"]:,} 个皮肤样点，脚部取自四个自然存档，衣着与手势共做了十一次动作和机位复演。</p>'
    page += '<nav><a href="README.md">中文详细报告</a><a href="windows-verification.json">发行包与存档校验</a><a href="Footbeds-FBX.json">Blender 独立回读</a></nav></header>'
    if verified_ankles:
        page += '<nav><a href="ankles.md">足踝修复与落座时的衣褶</a></nav>'
    page += '<article>' + ''.join(cards) + '</article>'
    page += f'<footer><p>Windows ZIP SHA-256　<code>{escape(receipt["windowsZIP"])}</code></p></footer></main></html>'
    (output/'index.html').write_text(page + '\n',encoding='utf8')


def attach_player_photos(package: Path, campaign: Path, output: Path) -> None:
    finish=json.loads((package/'extracted.json').read_bytes())
    actor=json.loads((output/'windows-verification.json').read_bytes())
    if finish['sha256']!=actor['windowsZIP']:
        raise ValueError('Photos and the existing wardrobe guide must share a Windows ZIP.')
    player=(package/'Windows/Caffeine Journey/Caffeine Journey.exe').resolve()
    survey=campaign.with_name(campaign.name+'-Survey')
    walk=json.loads((survey/'verified.json').read_bytes())
    feet=json.loads((campaign/'Stone/verified.json').read_bytes())
    if (Path(walk['player']).resolve()!=player or Path(feet['player']).resolve()!=player
            or walk['exitCode']!=0 or walk['assembly'].lower()!=finish['assembly'].lower()):
        raise ValueError('The two ordinary Windows captures do not belong to this package.')
    angle=next(v for v in feet['views'] if v['yaw']==140 and v['pitch']==52)
    records=[]
    for source,name,run in [(survey/'teaDoor-rear.png','Traveller-arrival.png',walk),
                            (campaign/'Stone'/angle['file'],'Workman-sandals.png',feet)]:
        dest=output/'Windows'/name
        shutil.copyfile(source,dest)
        records.append(dict(image=name,source=source.name,pid=run['pid'],saveSHA256=run['saveSHA256'],
                            imageSHA256=hashlib.sha256(dest.read_bytes()).hexdigest()))
    proof=dict(windowsZIP=finish['sha256'],assemblySHA256=finish['assembly'],photos=records)
    (output/'Windows/hardware-inputs.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    write_page(output,actor)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Attach two completed physical mouse and keyboard stills from the same signed package.')
    for name in ('package','campaign','output'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    attach_player_photos(args.package,args.campaign,args.output)
