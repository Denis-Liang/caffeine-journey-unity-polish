"""Place numbered editorial callouts on copies of the untouched baseline screenshots."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
NOTES={
'Kyoto':('02-side','京都 · 行走侧视',[((.59,.10,.99,.46),'从竹篱往右，地面和天空在直线处相接，远处的道路没有空间过渡。'),((.37,.15,.56,.58),'摊主的手、袖口和脖颈以硬接缝相连；侧向移动可看到完整轮廓。')]),
'Garden':('01-entry','茶园 · 入口',[((.07,.10,.80,.35),'远山以几层等色斜面结束；和近景树、田垄之间缺中景。'),((.07,.39,.90,.65),'树丛形成成排重复点阵，田垄与作业动线缺少变化。')]),
'TeaRoom':('02-action','茶室 · 回汤',[((.45,.29,.76,.67),'壶被抬起倾倒，持壶手与把手之间仍有可见间隙。'),((.70,.15,.98,.72),'窗边空墙、地面、窄桌腿与惠山样貌相近，使用痕迹较少。')]),
'Huishan':('01-entry','惠山 · 入场',[((.07,.14,.57,.55),'格窗和桌面的布置与上一站茶室相似，读不出这里的聚会如何举行。'),((.64,.20,.99,.77),'右墙和地面占据较大画幅，远处缺乏支撑画案与坐席的物件。')]),
'London':('03-before-lifting-paper','伦敦 · 取报纸前',[((.01,.10,.45,.55),'入口外可见整块灰平台和远处黑色重复窗面。'),((.48,.17,.98,.71),'两位读者的头发、五官和衣袖转折过硬，后方服务通道缺少细节。')]),
'Milan':('03-lock-contact','米兰 · 锁入手柄',[((.40,.26,.85,.74),'锁柄动作中冲煮头和滴水盘轮廓明确，壳体、支撑与嵌合构件较少。'),((.11,.09,.44,.65),'白色工装袖部连成数个近球形体块，近距离容易看到肘关节。')]),
'Seattle':('01-entry','西雅图 · 咖啡馆入口',[((.80,.13,.99,.68),'人物身后大片近黑墙面，板牌与服务设备的用途难辨。'),((.08,.17,.64,.54),'后排绿椅和窗扇形体重复，座位、取餐与工作流的区别不够清楚。')]),
'Molecule':('01-entry','茶叶里的分子 · 初见',[((.14,.13,.81,.70),'分子居中，靠低对比绿底和直杆外形辨认。环境与后面的机制板高度相似。')]),
'Chemistry':('01-entry','结构对照 · 初见',[((.20,.16,.76,.73),'前后两套结构重叠，近处模型和后方参考线依赖轮廓与颜色分离。')]),
'Receptor':('02-action','受体 · 占位',[((.32,.22,.76,.62),'A、C 与插口同平面展示；背景格线、相近材质和灯光压低图形层次。')]),
'Cabinet':('01-entry','结尾展柜 · 原始展位',[((.18,.36,.83,.66),'茶碗、印刷品和咖啡杯共用一条窄底板，竖向空间大部分为空。'),((.62,.52,.98,.91),'档案面板位于右下。新柜体、杯柄和字卡需要在同构图下保留清晰度。')])}
def run(source,dest):
    dest.mkdir(parents=True,exist_ok=True);regular=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19);bold=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',21)
    for station,(image_id,title,notes) in NOTES.items():
        original=Image.open(source/station/(image_id+'.png')).convert('RGB')
        if original.size!=(1920,1080):raise ValueError(str(original.size))
        display=original.resize((1280,720),Image.Resampling.LANCZOS);sheet=Image.new('RGB',(1280,785+34*len(notes)),(26,30,29));sheet.paste(display);pen=ImageDraw.Draw(sheet)
        for i,(rect,caption) in enumerate(notes,1):
            x,y,r,b=(round(rect[0]*1280),round(rect[1]*720),round(rect[2]*1280),round(rect[3]*720))
            pen.rectangle((x,y,r,b),outline='#ffe48a',width=3);pen.rectangle((x,y,x+30,y+29),fill='#ffe48a');pen.text((x+9,y-1),str(i),font=bold,fill='#22201e')
            pen.text((21,773+(i-1)*34),f'{i}   {caption}',font=regular,fill='#e5eae4')
        pen.text((20,732),title+'     ·     v0.1.0',font=bold,fill='#ffe48a')
        sheet.save(dest/(station+'.jpg'),quality=92,subsampling=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('originals',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.originals,a.output)
