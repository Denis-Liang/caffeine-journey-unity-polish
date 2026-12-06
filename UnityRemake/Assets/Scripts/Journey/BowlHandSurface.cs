using System;
using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // A sampled subset of the actual forearm, palm and digit skin, with the same
    // bind matrices and four effective weights as the renderer.
    public sealed partial class BowlHandSurface : MonoBehaviour
    {
        [Serializable] struct Point
        {
            public Vector3 vertex;
            public int a,b,c,d;
            public Vector4 weights;
        }
        [SerializeField] SkinnedMeshRenderer skin;
        [SerializeField] Point[] left,right;
        Transform[] bones;
        Matrix4x4[] binds,pose;

#if UNITY_EDITOR
        public void Capture(SkinnedMeshRenderer renderer)
        {
            skin=renderer;
            CaptureGuestLap();
            CapturePorterSleeve();
            var mesh=skin.sharedMesh;
            var vertices=mesh.vertices;
            var weights=mesh.boneWeights;
            CaptureRigidReferences(vertices,weights);
            var joints=skin.bones;
            CapturePouringFingers(vertices,weights,joints);
            var picked=new[]{new List<Point>(),new List<Point>()};
            var cells=new[]{new HashSet<Vector3Int>(),new HashSet<Vector3Int>()};
            for(int i=0;i<vertices.Length;i++){
                var w=weights[i];var joint=joints[w.boneIndex0];
                if(!joint)continue;
                string name=joint.name;
                if(name.StartsWith("Upper")||name.StartsWith("Clavicle"))continue;
                var ancestor=joint;
                while(ancestor && !ancestor.name.StartsWith("Forearm",StringComparison.Ordinal))ancestor=ancestor.parent;
                if(!ancestor)continue;
                int side=ancestor.name.EndsWith(".L",StringComparison.Ordinal)?0:1;
                var metres=skin.transform.TransformPoint(vertices[i]);
                var cell=Vector3Int.RoundToInt(metres/.0038f);
                if(!cells[side].Add(cell))continue;
                picked[side].Add(new Point{vertex=vertices[i],a=w.boneIndex0,b=w.boneIndex1,c=w.boneIndex2,d=w.boneIndex3,
                    weights=new Vector4(w.weight0,w.weight1,w.weight2,w.weight3)});
            }
            left=picked[0].ToArray();right=picked[1].ToArray();
            if(left.Length<100||right.Length<100)throw new InvalidOperationException("Missing forearm skin samples on "+skin.name);
        }
#endif
        void UpdateSkinPose()
        {
            if(bones==null){bones=skin.bones;binds=skin.sharedMesh.bindposes;pose=new Matrix4x4[bones.Length];}
            for(int i=0;i<bones.Length;i++)if(bones[i])pose[i]=bones[i].localToWorldMatrix*binds[i];
        }
        Vector3 Deform(Point s){
            var q=pose[s.a].MultiplyPoint3x4(s.vertex)*s.weights.x;
            if(s.weights.y>0)q+=pose[s.b].MultiplyPoint3x4(s.vertex)*s.weights.y;
            if(s.weights.z>0)q+=pose[s.c].MultiplyPoint3x4(s.vertex)*s.weights.z;
            if(s.weights.w>0)q+=pose[s.d].MultiplyPoint3x4(s.vertex)*s.weights.w;
            return q;
        }
        // Lower outside contour of the authored 112 mm Kyoto cup, in metres.
        static readonly Vector2[] footSection={
            new Vector2(.0000f,.0280f),new Vector2(.009f,.0280f),new Vector2(.012f,.030f),
            new Vector2(.017f,.037f),new Vector2(.024f,.044f),new Vector2(.034f,.050f),
            new Vector2(.045f,.053f),new Vector2(.054f,.055f),new Vector2(.058f,.056f),
            new Vector2(.0613f,.054f)};
        public float KyotoCupWall(int side,Vector3 bottom,Vector3 away)
        {
            UpdateSkinPose();
            float shift=float.NegativeInfinity;
            var tangent=Vector3.Cross(Vector3.up,away);
            foreach(var pt in side==0?left:right){
                var q=Deform(pt)-bottom;
                if(q.y<.002f || q.y>.0626f)continue;
                float x=Vector3.Dot(q,away),z=Vector3.Dot(q,tangent);
                if(x<-.060f || x>.111f)continue;
                int k=1;
                while(k<footSection.Length-1 && q.y>footSection[k].x)k++;
                var a=footSection[k-1];var b=footSection[k];
                // Skin samples are spaced on a 3.8 mm grid. Protect the strip
                // of porcelain between the two sampled pads as the hand turns.
                float r=Mathf.Lerp(a.y,b.y,Mathf.InverseLerp(a.x,b.x,q.y))+.0026f;
                if(z*z>=r*r || (x<0 && x*x+z*z>=r*r))continue;
                shift=Mathf.Max(shift,Mathf.Sqrt(r*r-z*z)-x);
            }
            return float.IsNegativeInfinity(shift)?0:Mathf.Clamp(shift,-.009f,.034f);
        }
        public Vector3 SupportBowlFromHands(Vector3 bottom)
        {
            UpdateSkinPose();
            // Let the lightweight bowl follow the nearest skin while the near
            // palm turns. Keep the finger bones and their settled roll intact.
            const float allowance=.0038f;
            float closest=.024f*.024f;
            Vector3 towardPad=Vector3.zero;
            for(int side=0;side<2;side++){
                foreach(var sample in side==0?left:right){
                    var p=Deform(sample)-bottom;
                    if(p.y<-.024f||p.y>.086f||p.x*p.x+p.z*p.z>.081f*.081f)continue;
                    float radius=Mathf.Sqrt(p.x*p.x+p.z*p.z);
                    var radial=radius>.0001f?new Vector3(p.x/radius,0,p.z/radius):Vector3.right;
                    var section=new Vector2(p.y,radius);
                    // Include the underside when the supporting hand arrives.
                    var a=Vector2.zero;
                    foreach(var b in footSection){
                        var segment=b-a;
                        var delta=section-(a+segment*Mathf.Clamp01(Vector2.Dot(section-a,segment)/segment.sqrMagnitude));
                        a=b;
                        float squared=delta.sqrMagnitude;
                        if(squared<=allowance*allowance)return Vector3.zero;
                        if(squared>=closest)continue;
                        closest=squared;
                        towardPad=Vector3.up*delta.x+radial*delta.y;
                    }
                }
            }
            float gap=towardPad.magnitude;
            return gap>allowance?towardPad*(Mathf.Min(.007f,gap-allowance)/gap):Vector3.zero;
        }
        public float WorktopLift(int side,Bounds boards,float cuffMargin=.005f)
        {
            UpdateSkinPose();
            var min=boards.min;var max=boards.max;
            float rise=0;
            foreach(var pt in side==0?left:right){
                var p=Deform(pt);
                if(p.y>max.y+.003f || p.y<min.y-.24f)continue;
                float dx=Mathf.Max(0,Mathf.Max(min.x-p.x,p.x-max.x));
                float dz=Mathf.Max(0,Mathf.Max(min.z-p.z,p.z-max.z));
                float edge=Mathf.Sqrt(dx*dx+dz*dz);
                if(edge>.094f)continue;
                float surface=max.y+.003f-Mathf.SmoothStep(0,.29f,edge/.094f);
                rise=Mathf.Max(rise,surface-p.y);
            }
            if(side==0)rise=Mathf.Max(rise,CuffLift(boards,cuffMargin));
            return Mathf.Min(.085f,rise);
        }
        public float KyotoStoolPalmHeight(Matrix4x4 worldToStool)
        {
            UpdateSkinPose();
            float correction=float.NegativeInfinity;
            foreach(var pt in right){
                var p=worldToStool.MultiplyPoint3x4(Deform(pt));
                if(p.y<.24f || p.y>.55f)continue;
                // Three cedar slats are 460 x 105 mm, on 111 mm centres. The
                // imported stool wrapper already accounts for its depth scale.
                float centre=Mathf.Clamp(Mathf.Round(p.z/.111f),-1f,1f)*.111f;
                float dx=Mathf.Max(0,Mathf.Abs(p.x)-.224f);
                float dz=Mathf.Max(0,Mathf.Abs(p.z-centre)-.0465f);
                float edge=dx*dx+dz*dz;
                if(edge>.006f*.006f)continue;
                float wood=.352f+Mathf.Sqrt(.006f*.006f-edge);
                correction=Mathf.Max(correction,wood+.0008f-p.y);
            }
            return float.IsNegativeInfinity(correction)?0:Mathf.Clamp(correction,-.024f,.040f);
        }
        public float Outside(int side,Vector3 foot,Vector3 height,Vector3 radiusX,Vector3 radiusZ,Vector3 outward)
        {
            UpdateSkinPose();
            var x=radiusX*(.048f/radiusX.sqrMagnitude);var z=radiusZ*(.048f/radiusZ.sqrMagnitude);
            var y=height*(.053f/height.sqrMagnitude);
            float dx=Vector3.Dot(outward,x),dz=Vector3.Dot(outward,z),aa=dx*dx+dz*dz;
            float shift=0;
            foreach(var s in side==0?left:right){
                var q=Deform(s);
                q-=foot;
                if(q.sqrMagnitude>.04f)continue;
                float h=.014f+Vector3.Dot(q,y);
                if(h<0 || h>.073f)continue;
                float radius=h<.011f?.032f:h<.032f?Mathf.Lerp(.032f,.044f,Mathf.InverseLerp(.011f,.032f,h)):
                    Mathf.Lerp(.044f,.054f,Mathf.InverseLerp(.032f,.065f,h));
                float a=Vector3.Dot(q,x),b=Vector3.Dot(q,z),dist=a*a+b*b;
                if(dist>=radius*radius)continue;
                float dot=a*dx+b*dz;
                shift=Mathf.Max(shift,(-dot+Mathf.Sqrt(dot*dot+aa*(radius*radius-dist)))/aa);
            }
            return shift;
        }
    }
}
