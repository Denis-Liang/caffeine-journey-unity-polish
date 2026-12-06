import sys,math,hashlib,json,zipfile,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from save_art import save_png
import numpy as np
from mh_data import load_mesh
from io import BytesIO
# Execute from a directory containing the official asset ZIP, OBJ and target.gz source files.
root=Path(sys.argv[1]).resolve();d=root/'Production/Characters/Foundations';d.mkdir(exist_ok=True,parents=True)
art=root/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures'
zipfile_path=Path('makehuman_system_assets_cc0.zip')
z=zipfile.ZipFile(zipfile_path);packs={};metadata={}
base=Path('makehuman-base.obj')
from cast_profiles import ROLES,sculpt
station_only='--stations' in sys.argv
outname='StationPortraits' if station_only else 'WorkshopPortraits'
for role,prefix,morph,skin in (ROLES[4:] if station_only else ROLES[:4]):
    points,uv,fs,gs=load_mesh(base,morph+'.target.gz')
    eye=points[list(gs['helper-l-eye'])].mean(0)
    sx=.03283/eye[0];sy=.106 if role=='Seller' else .108;sz=.106 if role=='Seller' else .103
    co=np.column_stack([points[:,0]*sx,-.1218-(points[:,2]-eye[2])*sy,1.5736+(points[:,1]-eye[1])*sz])
    sculpt(role,co)
    selected=[v for g,v in fs if g=='body' and all(co[i,2]>1.365 and (co[i,2]>1.446 or abs(co[i,0])<.105) for i,j in v)]
    inds=sorted(set(i for v in selected for i,j in v));idx={v:i for i,v in enumerate(inds)}
    faces=[tuple(idx[i] for i,j in face) for face in selected]
    fuv=[tuple(uv[j] for i,j in face) for face in selected]; lens=[len(v) for v in faces]; print(role,len(faces),np.min(np.concatenate(fuv),0),np.max(np.concatenate(fuv),0))
    # Crop the region actually touched by the visible head + neck. Full CC0 source
    # remains available from the upstream bundle, preserving only needed artwork here.
    texpath=next(n for n in z.namelist() if n.startswith('skins/'+skin+'/') and n.endswith('.png'))
    im=Image.open(BytesIO(z.read(texpath))).convert('RGB');w,h=im.size
    alluv=np.concatenate(fuv);x0=max(0,int(alluv[:,0].min()*w)-8);x1=min(w,int(alluv[:,0].max()*w)+9);y0=max(0,int((1-alluv[:,1].max())*h)-8);y1=min(h,int((1-alluv[:,1].min())*h)+9)
    mask=Image.new('L',im.size);pen=ImageDraw.Draw(mask)
    for polygon in fuv:pen.polygon([(round(u*w),round((1-v)*h)) for u,v in polygon],fill=255)
    mask=mask.filter(ImageFilter.MaxFilter(9));im=Image.composite(im,Image.new('RGB',im.size,(156,111,87)),mask)
    crop=im.crop((x0,y0,x1,y1))
    # The source scan has strong baked orange shading. Recover approximate unlit
    # reflectance and keep fine wrinkles, lip transitions and pigmentation under URP lighting.
    rgb=np.asarray(crop,dtype=np.float32)
    valid=np.asarray(mask.crop((x0,y0,x1,y1)))>249
    candidate=valid&(rgb[:,:,0]>100)&(rgb[:,:,0]<240)&(rgb[:,:,1]>58)&(rgb[:,:,2]>35)
    src=np.median(rgb[candidate],axis=0);blur=np.asarray(crop.filter(ImageFilter.GaussianBlur(21)),dtype=np.float32)
    goal=np.array([176.,134.,110.]) if role=='Seller' else np.array([174.,132.,107.]) if role=='Porter' else np.array([182.,140.,118.])
    colour=goal+.60*(rgb-src)-.22*(blur-src);colour=np.clip(colour,0,255)
    crop=Image.fromarray(colour.astype('uint8'))
    newuv=np.array([(u*w-x0,y1-(1-v)*h) for u,v in alluv])/np.array([x1-x0,y1-y0])
    if role in ('Observer','Poet','Porter','TeaInnMerchant','LondonKeeperPour','SeattleBarista','MilanBaristaLock','SeattleGuest','AHePick','TeaMakerRoast'):
        from scalp_pigment import paint_head
        blocks=np.split(newuv,np.cumsum(lens)[:-1]);crop=paint_head(crop,co[inds],faces,blocks)
    if station_only:crop.thumbnail((1536,1536),Image.Resampling.LANCZOS)
    save_png(crop,art/(prefix+'Face.png'))
    packs[prefix+'Verts']=co[inds].astype(np.float32);packs[prefix+'FaceSizes']=np.uint8(lens);packs[prefix+'Indices']=np.int32(np.concatenate(faces));packs[prefix+'UV']=newuv.astype(np.float32)
    metadata[role]={'shape':morph,'textureInOfficialCC0Pack':texpath,'cropPx':[x0,y0,x1,y1],'supportProjection':{'eyeReferenceInOriginalUnits':eye.tolist(),'metresPerUnit':[sx,sy,sz]},'sourceTextureSHA256':hashlib.sha256(z.read(texpath)).hexdigest(),'morphSHA256':hashlib.sha256(Path(morph+'.target.gz').read_bytes()).hexdigest()}
np.savez_compressed(d/(outname+'.npz'),**packs)
(d/(outname+'-origin.json')).write_text(json.dumps({'baseObjSHA256':hashlib.sha256(base.read_bytes()).hexdigest(),'packSHA256':hashlib.sha256(zipfile_path.read_bytes()).hexdigest(),'roles':metadata},indent=2)+'\n')
