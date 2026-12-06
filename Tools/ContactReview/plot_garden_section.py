"""Plot a common horizontal section of the in-game stone and animated cuff."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
import numpy as np


def crossings(first,second):
    def det(a,b):
        return a[0]*b[1]-a[1]*b[0]
    hits=[]
    for p,q in first:
        for a,b in second:
            u,v=q-p,b-a
            divisor=det(u,v)
            if abs(divisor)<1e-8:
                continue
            t=det(a-p,v)/divisor
            s=det(a-p,u)/divisor
            if 0<=t<=1 and 0<=s<=1:
                hits.append(p+t*u)
    return np.array(hits)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("old",type=Path)
    cli.add_argument("new",type=Path)
    cli.add_argument("out",type=Path)
    args=cli.parse_args()
    font=FontProperties(fname=str(Path("C:/Windows/Fonts/msyh.ttc")))
    plt.rcParams["axes.unicode_minus"]=False
    fig,axes=plt.subplots(1,2,figsize=(10.4,5.55))
    fig.patch.set_facecolor("#fcfbf6")
    fig.subplots_adjust(left=.065,right=.97,top=.79,bottom=.13,wspace=.12)
    fig.text(.065,.94,"江南脚夫的右裤脚与石柱座",fontproperties=font,fontsize=21,color="#172d2b")
    fig.text(.065,.875,"同一封罐姿态的水平截面，离地 9.72 厘米。两图使用相同比例。",fontproperties=font,fontsize=11,color="#3e514c")
    for ax,filename,version in zip(axes,(args.old,args.new),("0.3.4","0.3.5")):
        data=json.loads(filename.read_text(encoding="utf8"))
        if abs(data["cutHeightM"]-.0972)>1e-6:raise ValueError("Unexpected cutting plane")
        centre=np.array(data["stoneCentreXZ"])
        stone=(np.array(data["stone"])-centre)*100
        cuff=(np.array(data["cuff"])-centre)*100
        pts=np.unique(stone.reshape(-1,2),axis=0)
        pts=pts[np.argsort(np.arctan2(pts[:,1],pts[:,0]))]
        ax.fill(pts[:,0],pts[:,1],facecolor="#d0c5b1",edgecolor="#695d4b",linewidth=1)
        ax.add_collection(LineCollection(cuff,colors="#00655c",linewidths=1.8))
        hits=crossings(cuff,stone)
        if len(hits):ax.scatter(hits[:,0],hits[:,1],s=29,color="#b43f25",zorder=5)
        ax.text(0,0,"石柱座",ha="center",va="center",fontproperties=font,fontsize=13,color="#4b493e")
        ax.text(-22.0,27.5,"右裤脚",fontproperties=font,fontsize=11,color="#00655c")
        ax.set(xlim=(-29,18),ylim=(-17,32),aspect="equal")
        ax.set_title(version,loc="left",fontsize=14,fontweight="bold",color="#223c37",pad=4)
        ax.set_facecolor("#fcfbf6");ax.set_axis_off()
    axes[1].plot([8,13],[-13,-13],color="#233c35",linewidth=2.3)
    axes[1].text(10.5,-15.5,"5 cm",ha="center",fontsize=9,color="#233c35")
    fig.legend(handles=[Line2D([],[],color="#00655c",linewidth=2,label="裤脚截线"),
                        Line2D([],[],marker="o",markersize=6,linewidth=0,color="#b43f25",label="两者截线的交点")],
               loc="lower left",bbox_to_anchor=(.06,.022),frameon=False,ncol=2,prop=font)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(args.out,dpi=145)
    plt.close(fig)

if __name__=="__main__":
    main()
