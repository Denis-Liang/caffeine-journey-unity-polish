using System;
using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class BowlHandSurface
    {
        [SerializeField] SkinnedMeshRenderer workSleeve;
        [SerializeField] Point[] leftSleeve;
        Matrix4x4[] sleeveBind, sleevePose;
        Transform[] sleeveBones;

#if UNITY_EDITOR
        void CapturePorterSleeve()
        {
            if(name!="Porter placement")return;
            foreach(var part in GetComponentsInChildren<SkinnedMeshRenderer>(true)){
                if(part.name!="Workwear continuous sleeve and bodice")continue;
                var joints=part.bones;
                var mesh=part.sharedMesh;
                var weights=mesh.boneWeights;
                var vertices=mesh.vertices;
                var points=new List<Point>();
                for(int i=0;i<weights.Length;i++){
                    var w=weights[i];
                    string joint=joints[w.boneIndex0].name;
                    if(joint!="Forearm.L" && joint!="Hand.L" && joint!="UpperArm.L")continue;
                    points.Add(new Point{vertex=vertices[i],a=w.boneIndex0,b=w.boneIndex1,c=w.boneIndex2,d=w.boneIndex3,
                        weights=new Vector4(w.weight0,w.weight1,w.weight2,w.weight3)});
                }
                if(points.Count==0)throw new InvalidOperationException("Missing left sleeve weights on "+part.name);
                workSleeve=part;
                leftSleeve=points.ToArray();
                return;
            }
            throw new InvalidOperationException("Missing porter's work sleeve");
        }
#endif

        internal float CuffLift(Bounds boards,float margin=.005f)
        {
            if(!workSleeve || leftSleeve==null || leftSleeve.Length==0)return 0;
            if(sleeveBones==null){
                sleeveBones=workSleeve.bones;
                sleeveBind=workSleeve.sharedMesh.bindposes;
                sleevePose=new Matrix4x4[sleeveBind.Length];
            }
            for(int i=0;i<sleeveBones.Length;i++)
                if(sleeveBones[i])sleevePose[i]=sleeveBones[i].localToWorldMatrix*sleeveBind[i];
            Vector3 min=boards.min,max=boards.max;
            float lift=0;
            foreach(var s in leftSleeve){
                Vector3 p=sleevePose[s.a].MultiplyPoint3x4(s.vertex)*s.weights.x;
                if(s.weights.y>0)p+=sleevePose[s.b].MultiplyPoint3x4(s.vertex)*s.weights.y;
                if(s.weights.z>0)p+=sleevePose[s.c].MultiplyPoint3x4(s.vertex)*s.weights.z;
                if(s.weights.w>0)p+=sleevePose[s.d].MultiplyPoint3x4(s.vertex)*s.weights.w;
                if(p.y>max.y+margin || p.y<min.y-.065f)continue;
                float dx=Mathf.Max(min.x-p.x,p.x-max.x);
                float dz=Mathf.Max(min.z-p.z,p.z-max.z);
                float edge=Mathf.Max(dx,dz);
                if(edge>.025f)continue;
                // Anticipate the tabletop over the last two centimetres of the
                // approach; once inside its outline the cuff clears the top face.
                float surface=max.y+margin-.085f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(.005f,.025f,edge));
                lift=Mathf.Max(lift,surface-p.y);
            }
            return lift;
        }
    }
}
