using System.Linq;
using UnityEngine;
namespace CaffeineJourney.Remake
{
    public sealed class NaturalBlink:MonoBehaviour
    {
        SkinnedMeshRenderer[] lids;
        int[] shape;
        float clock,interval,start=-1;
        void Awake()
        {
            lids=GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(r=>r.name=="UpperLid0"||r.name=="UpperLid1").ToArray();
            shape=lids.Select(r=>Enumerable.Range(0,r.sharedMesh.blendShapeCount).Where(i=>r.sharedMesh.GetBlendShapeName(i).EndsWith("Blink")).DefaultIfEmpty(-1).First()).ToArray();
            interval=2.2f+Mathf.Abs(GetInstanceID()%263)/97f;
        }
        void Start(){if(GetComponentInChildren<FacialPerformance>(true))enabled=false;}
        void LateUpdate()
        {
            clock+=Time.deltaTime;
            if(clock>interval && start<0)start=clock;
            if(start<0)return;
            float t=(clock-start)/.19f;
            float amount=t<.40f?Mathf.SmoothStep(0,100,t/.40f):Mathf.SmoothStep(100,0,(t-.40f)/.60f);
            for(int i=0;i<lids.Length;i++)if(shape[i]>=0)lids[i].SetBlendShapeWeight(shape[i],amount);
            if(t>=1){start=-1;clock=0;interval=3.06f+Mathf.Abs(Mathf.Sin(Time.time*1.7f+GetInstanceID()))*2.13f;}
        }
    }
}
