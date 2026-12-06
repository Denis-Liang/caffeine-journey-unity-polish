using System;
using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class BowlHandSurface
    {
        struct LapTriangle
        {
            public Vector3 a,b,c;
            public float invDet;
        }

        const int LapSize=33;
        const float LapCell=.009f;
        readonly List<int>[] lapCells=new List<int>[LapSize*LapSize];
        readonly List<LapTriangle> lapFaces=new();
        [SerializeField] SkinnedMeshRenderer lapGarment;
        [SerializeField] Vector3[] lapRest;
        [SerializeField] BoneWeight[] lapWeights;
        [SerializeField] int[] lapIndices;
        Vector3[] lapVertices;
        Matrix4x4[] lapBind,lapPalette;
        Transform[] lapBones;
        int bakedLapFrame=-1;
        Vector3 lapCentre,lapU,lapV,lapNormal;
        bool[] lapHandBones;
        float seatedSkinMargin;

#if UNITY_EDITOR
        void CaptureGuestLap()
        {
            if(name!="Porter placement" && name!="Poet placement")return;
            foreach(var r in GetComponentsInChildren<SkinnedMeshRenderer>(true)){
                if(r.name!="Workwear pleated overskirt")continue;
                lapGarment=r;lapRest=r.sharedMesh.vertices;
                lapWeights=r.sharedMesh.boneWeights;lapIndices=r.sharedMesh.triangles;
                return;
            }
        }
#endif

        Vector3 LapPoint(Vector3 world)
        {
            var d=world-lapCentre;
            return new Vector3(Vector3.Dot(d,lapU),Vector3.Dot(d,lapV),Vector3.Dot(d,lapNormal));
        }

        static int LapBin(float x)=>Mathf.FloorToInt(x/LapCell+LapSize*.5f);
        public bool PrepareKnee(Vector3 centre,Vector3 normal,Vector3 facing)
        {
            if(!lapGarment || lapRest==null || lapRest.Length==0)return false;
            if(lapVertices==null){
                lapVertices=new Vector3[lapRest.Length];lapBones=lapGarment.bones;
                lapBind=lapGarment.sharedMesh.bindposes;lapPalette=new Matrix4x4[lapBind.Length];
                // Calibrated against the complete deformed hand and outer
                // pleat in both stalls; the two performers have different cuts.
                seatedSkinMargin=name=="Poet placement"?.0074f:0f;
            }
            if(bakedLapFrame!=Time.frameCount){
                // Skin straight into world space. The two imported guests have
                // different, nonuniform scale; their baked local mesh is not
                // related to the bound surface by the ordinary renderer matrix.
                for(int b=0;b<lapBones.Length;b++)lapPalette[b]=lapBones[b].localToWorldMatrix*lapBind[b];
                for(int i=0;i<lapVertices.Length;i++){
                    var w=lapWeights[i];var v=lapRest[i];
                    var p=lapPalette[w.boneIndex0].MultiplyPoint3x4(v)*w.weight0;
                    if(w.weight1>0)p+=lapPalette[w.boneIndex1].MultiplyPoint3x4(v)*w.weight1;
                    if(w.weight2>0)p+=lapPalette[w.boneIndex2].MultiplyPoint3x4(v)*w.weight2;
                    if(w.weight3>0)p+=lapPalette[w.boneIndex3].MultiplyPoint3x4(v)*w.weight3;
                    lapVertices[i]=p;
                }
                bakedLapFrame=Time.frameCount;
            }
            lapCentre=centre;lapNormal=normal;lapU=Vector3.ProjectOnPlane(facing,normal).normalized;
            lapV=Vector3.Cross(lapNormal,lapU);
            foreach(var cell in lapCells)cell?.Clear();
            lapFaces.Clear();
            for(int i=0;i<lapIndices.Length;i+=3){
                var a=LapPoint(lapVertices[lapIndices[i]]);
                var b=LapPoint(lapVertices[lapIndices[i+1]]);
                var c=LapPoint(lapVertices[lapIndices[i+2]]);
                if(Mathf.Max(a.z,Mathf.Max(b.z,c.z))<-.17f || Mathf.Min(a.z,Mathf.Min(b.z,c.z))>.17f)continue;
                int left=Mathf.Max(0,LapBin(Mathf.Min(a.x,Mathf.Min(b.x,c.x))));
                int right=Mathf.Min(LapSize-1,LapBin(Mathf.Max(a.x,Mathf.Max(b.x,c.x))));
                int bottom=Mathf.Max(0,LapBin(Mathf.Min(a.y,Mathf.Min(b.y,c.y))));
                int top=Mathf.Min(LapSize-1,LapBin(Mathf.Max(a.y,Mathf.Max(b.y,c.y))));
                if(left>right||bottom>top)continue;
                b-=a;c-=a;
                float det=b.x*c.y-b.y*c.x;
                if(Mathf.Abs(det)<.00000005f)continue;
                int index=lapFaces.Count;
                lapFaces.Add(new LapTriangle{a=a,b=b,c=c,invDet=1f/det});
                for(int iy=bottom;iy<=top;iy++)for(int ix=left;ix<=right;ix++)
                    (lapCells[iy*LapSize+ix]??=new List<int>(8)).Add(index);
            }
            return lapFaces.Count>0;
        }

        public float KneeContact(int side,float seated)
        {
            UpdateSkinPose();
            if(lapHandBones==null)lapHandBones=Array.ConvertAll(bones,b=>b && !b.name.StartsWith("Forearm",StringComparison.Ordinal));
            float required=float.NegativeInfinity;
            foreach(var sample in side==0?left:right){
                if(!lapHandBones[sample.a])continue;
                var p=LapPoint(Deform(sample));
                int x=LapBin(p.x),y=LapBin(p.y);
                if(x<0||x>=LapSize||y<0||y>=LapSize)continue;
                var faces=lapCells[y*LapSize+x];
                if(faces==null)continue;
                foreach(int i in faces){
                    var f=lapFaces[i];
                    float dx=p.x-f.a.x,dy=p.y-f.a.y;
                    float u=(dx*f.c.y-dy*f.c.x)*f.invDet;
                    float v=(f.b.x*dy-f.b.y*dx)*f.invDet;
                    if(u<0||v<0||u+v>1)continue;
                    float clearance=.0017f+seatedSkinMargin+.003f*(1f-seated);
                    required=Mathf.Max(required,f.a.z+f.b.z*u+f.c.z*v+clearance-p.z);
                }
            }
            return float.IsNegativeInfinity(required)?0:Mathf.Clamp(required,-.032f,.062f);
        }

    }
}

