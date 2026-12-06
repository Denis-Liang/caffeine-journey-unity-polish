using System;
using System.Collections.Generic;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    [DefaultExecutionOrder(800)]
    public sealed class CostumeSoles:MonoBehaviour
    {
        Figure actor;
        Transform[] feet;
        readonly Vector3[][] pads=new Vector3[2][];
        readonly Vector3[] soleUp=new Vector3[2];
        internal static void Register(Figure actor,Transform[] feet,Transform hips)
        {
            if(!hips||!feet[0]||!feet[1]||hips.GetComponent<CostumeSoles>())return;
            var sole=hips.gameObject.AddComponent<CostumeSoles>();
            sole.actor=actor;sole.feet=feet;
            var points=new[]{new List<Vector3>(),new List<Vector3>()};
            var temp=new Mesh();
            foreach(var skin in actor.Root.GetComponentsInChildren<SkinnedMeshRenderer>(true)){
                var n=skin.name;
                if(n!="Tailoring_OiledLeather"&&!n.StartsWith("LeatherWelt",StringComparison.Ordinal)&&!n.StartsWith("WovenSandal.",StringComparison.Ordinal))continue;
                var bones=skin.bones;
                if(Array.IndexOf(bones,feet[0])<0&&Array.IndexOf(bones,feet[1])<0)continue;
                skin.BakeMesh(temp);
                foreach(var vertex in temp.vertices){
                    var p=skin.transform.TransformPoint(vertex);
                    int side=(p-feet[0].position).sqrMagnitude<(p-feet[1].position).sqrMagnitude?0:1;
                    if((p-feet[side].position).sqrMagnitude<.118f)points[side].Add(p);
                }
            }
            Destroy(temp);
            for(int side=0;side<2;side++){
                var samples=points[side];if(samples.Count==0){sole.enabled=false;return;}
                float low=float.PositiveInfinity;foreach(var p in samples)low=Mathf.Min(low,p.y);
                var candidates=samples.FindAll(p=>p.y<=low+.012f);
                var support=new List<Vector3>();var floorPoint=candidates[0];
                foreach(var p in candidates)if(p.y<floorPoint.y)floorPoint=p;
                support.Add(feet[side].InverseTransformPoint(floorPoint));
                // Keep the full sole outline and the lowest vertex in each half of the tread.
                for(int k=0;k<12;k++){
                    var direction=new Vector3(Mathf.Cos(k*Mathf.PI/6),0,Mathf.Sin(k*Mathf.PI/6));
                    var edge=candidates[0];float score=float.NegativeInfinity;
                    foreach(var p in candidates){
                        float value=Vector3.Dot(direction,p-feet[side].position)-(p.y-low)*1.5f;
                        if(value>score){edge=p;score=value;}
                    }
                    var local=feet[side].InverseTransformPoint(edge);if(!support.Contains(local))support.Add(local);
                }
                sole.pads[side]=support.ToArray();sole.soleUp[side]=feet[side].InverseTransformDirection(Vector3.up);
            }
        }
        float Lift(StageFloor floor,int side)
        {
            float distance=0;
            foreach(var local in pads[side]){
                var p=feet[side].TransformPoint(local);
                if(floor.Support(p,out var top))distance=Mathf.Max(distance,top-p.y);
            }
            return distance;
        }
        void LateUpdate()
        {
            var floor=StageFloor.Current;if(!floor||actor==null)return;
            for(int side=0;side<2;side++){
                var foot=feet[side];float lift=Lift(floor,side);if(lift<.002f)continue;
                var orientation=foot.rotation;
                if(lift>.012f){
                    var up=foot.TransformDirection(soleUp[side]);
                    orientation=Quaternion.FromToRotation(up,Vector3.up)*orientation;
                    foot.rotation=orientation;
                    lift=Lift(floor,side);
                }
                if(lift>.0001f)actor.LiftPlantedShoe(side,foot.position+Vector3.up*(lift+.0005f),orientation);
            }
        }
    }
}
