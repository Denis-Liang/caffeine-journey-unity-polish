using System;
using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed class QuietBlink:MonoBehaviour
    {
        readonly List<(SkinnedMeshRenderer renderer,int shape)> lids=new List<(SkinnedMeshRenderer,int)>();
        float next,start=-1;
        System.Random timing;
        void Awake()
        {
            timing=new System.Random(GetInstanceID());
            foreach(var renderer in GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if(!renderer.name.StartsWith("UpperLid",StringComparison.Ordinal))continue;
                var mesh=renderer.sharedMesh;if(!mesh)continue;
                for(int i=0;i<mesh.blendShapeCount;i++)
                {
                    string n=mesh.GetBlendShapeName(i);
                    if(n=="Blink"||n.EndsWith(".Blink",StringComparison.OrdinalIgnoreCase))lids.Add((renderer,i));
                }
            }
            Schedule();
            enabled=lids.Count>0;
        }
        void Schedule(){next=Time.time+2.1f+(float)timing.NextDouble()*4.5f;}
        void Start(){if(GetComponentInChildren<FacialPerformance>(true))enabled=false;}
        void LateUpdate()
        {
            float now=Time.time;
            if(start<0){if(now<next)return;start=now;}
            float t=now-start;
            float weight=t<.073f?Mathf.SmoothStep(0,1,t/.073f):1-Mathf.SmoothStep(0,1,(t-.073f)/.125f);
            foreach(var lid in lids)lid.renderer.SetBlendShapeWeight(lid.shape,100*weight);
            if(t>=.198f){start=-1;Schedule();}
        }
    }
}

