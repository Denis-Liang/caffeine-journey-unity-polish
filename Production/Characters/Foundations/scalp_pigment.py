"""Register short hair at the atlas boundary to the actual back and sides of the head."""
import numpy as np
from PIL import Image

def hairline(theta):
    a=np.abs(theta)
    return 1.504+.111*np.maximum(0,np.cos(theta))+.045*np.exp(-((a-1.53)/.44)**2)+.005*np.sin(theta*3+.3)

def paint_head(crop,points,faces,uv):
    pixels=np.array(crop,dtype=np.float32);h,w=pixels.shape[:2]
    for face,coord in zip(faces,uv):
        if max(points[i][2] for i in face)<1.494:continue
        for i in range(1,len(face)-1):
            xyz=points[[face[0],face[i],face[i+1]]]
            tri=np.array([coord[0],coord[i],coord[i+1]])*([w,-h]);tri[:,1]+=h
            x0=max(0,int(np.floor(tri[:,0].min())));x1=min(w-1,int(np.ceil(tri[:,0].max())))
            y0=max(0,int(np.floor(tri[:,1].min())));y1=min(h-1,int(np.ceil(tri[:,1].max())))
            if x1<x0 or y1<y0:continue
            v1,v2=tri[1]-tri[0],tri[2]-tri[0];det=v1[0]*v2[1]-v1[1]*v2[0]
            if abs(det)<.01:continue
            yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
            x=xx+.5-tri[0,0];y=yy+.5-tri[0,1]
            b=(x*v2[1]-y*v2[0])/det;c=(v1[0]*y-v1[1]*x)/det;a=1-b-c
            inside=(a>=-.001)&(b>=-.001)&(c>=-.001)
            p=a[:,:,None]*xyz[0]+b[:,:,None]*xyz[1]+c[:,:,None]*xyz[2]
            theta=np.arctan2(p[:,:,0],-(p[:,:,1]+.032))
            z=p[:,:,2];bnd=hairline(theta)
            # The nape ends in sparse short roots. Small non-repeating islands
            # sit in the same UV islands as the skin and continue through the silhouette.
            flow=theta*296+z*415+1.8*np.sin(theta*7+z*58)
            fibers=.5+.5*np.sin(flow)+.12*np.sin(flow*1.77+.8)
            t=np.clip((z-bnd+.0024*np.sin(theta*25)+.0017*np.cos(theta*41+z*42))/.022,0,1)
            t=t*t*(3-2*t)*inside
            target=np.array([49.,42.,38.])[None,None,:]+fibers[:,:,None]*9
            old=pixels[y0:y1+1,x0:x1+1];old[:]=old*(1-t[:,:,None])+target*t[:,:,None]
    return Image.fromarray(np.uint8(np.clip(pixels,0,255)))

