"""Assemble the native DCC acceptance sheets and rig/UV evidence for the clothing revision."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def font(size):
    try:return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)
    except OSError:return ImageFont.load_default(size=size)

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def write(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

parser=argparse.ArgumentParser(description=__doc__)
for arg in ['project','previous','candidate','output']:parser.add_argument(arg,type=Path)
parser.add_argument('--comparison-directory',type=Path)
args=parser.parse_args()
root,old,new,out=args.project,args.previous,args.candidate,args.output;out.mkdir(exist_ok=True,parents=True)
fit=[];full=[];images=[]
for f in sorted(new.glob('*/fit.json')):
    data=read(f);role=f.parent.name;source=root/data['source']
    data['sourceSHA256']=digest(source)
    if 'fbx' in data:
        ct=read(f.parent/'contract.json');fbx=root/data['fbx']
        if digest(fbx)!=ct['new']['sha256'] or not all(ct['checks'].values()):
            raise ValueError(f'Unverified deployed FBX for {role}')
        data['fbxSHA256']=ct['new']['sha256'];data['runtimeContract']=ct['checks']
        raw=f.parent/'FinalReview';dest=out/'Actors'/role;dest.mkdir(exist_ok=True,parents=True)
        for pose in ('rest','work'):shutil.copy2(raw/(pose+'.jpg'),dest/(pose+'.jpg'))
        images.append((role,dest))
        full.append(ct)
    fit.append(data)
write(out/'editable-and-fbx.json',fit)
write(out/'fbx-contracts.json',full)
for page in range((len(images)+3)//4):
    chunk=images[page*4:page*4+4];sheet=Image.new('RGB',(1240,363*len(chunk)),(242,242,236));draw=ImageDraw.Draw(sheet)
    for i,(role,where) in enumerate(chunk):
        y=i*363;draw.text((22,y+13),role,font=font(22),fill=(35,43,43))
        original=old/role/'BaselineReview'/'work.jpg'
        choices=[(where/'rest.jpg','Fitted | bind pose'),(where/'work.jpg','Fitted | work pose')]
        if original.exists():choices.append((original,'0.3.3 | same work pose'))
        for j,(path,label) in enumerate(choices):
            im=Image.open(path).convert('RGB');im.thumbnail((391,287))
            x=20+j*405;sheet.paste(im,(x+(391-im.width)//2,y+46));draw.text((x+(391-im.width)//2,y+337),label,font=font(15),fill=(50,56,60))
    sheet.save(out/f'cast-{page+1}.jpg',quality=92)
for role in ('TeaMakerRoast','TeaInnMerchant','MilanBaristaLock','SeattleGuest'):
    oldpath=old/role/'BaselineReview'/'work.jpg';newpath=new/role/'FinalReview'/'work.jpg'
    pair=Image.new('RGB',(1400,766),(40,45,45));pair.paste(Image.open(oldpath),(0,46));pair.paste(Image.open(newpath),(700,46))
    draw=ImageDraw.Draw(pair);draw.text((17,11),'0.3.3  |  '+role,font=font(23),fill='white')
    draw.text((716,11),'0.3.4  |  '+role,font=font(23),fill='white');pair.save(out/(role+'-old-new.jpg'),quality=94)
sample_dir=args.comparison_directory or new/'TeaInnMerchant/Patterns';pairs=[]
for f in sorted(sample_dir.glob('before-*.json'),key=lambda p:int(p.stem.split('-')[-1])):
    a=read(f);b=read(f.with_name(f.name.replace('before','after')))
    def stats(s):
        r=s['played']['topGroups']
        return {'pairs':s['played']['pairs'],'maxSpanMM':max(g['maxSpanMM'] for g in r),'groups':r}
    pairs.append(dict(seq=a['seq'],nativeFrame=a['frame'],action=a['action'],initial=stats(a),fitted=stats(b)))
write(out/'merchant-native-matrix-comparison.json',{'method':'The same captured Unity 0.3.4 iteration-A final bone matrices were applied to both actual editable cloth meshes with four normalized weights. Local DCC triangulation can differ from the imported Unity catalog. Counted nonadjacent crossing triangle pairs on the same mesh beyond 0.30mm. The plane-span statistic is not a penetration-volume measurement.','samples':pairs})
print('Archived',len(fit),'sources,',len(full),'reimported FBXs,',len(images)*2,'Cycles stills and',len(pairs),'game skeleton configurations.')

