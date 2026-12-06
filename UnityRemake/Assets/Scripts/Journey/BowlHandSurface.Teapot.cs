using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class BowlHandSurface
    {
        [SerializeField] Point[] middleFinger, ringFinger;
        [SerializeField] Vector3Int[] ringFaces;
        [SerializeField] int[] patchStarts,patchClay;
        const float contactGap=.00055f;
        const float supportedRingGap=.000060f;
        byte[] field;
        int ny,nz,nx;
        Vector3 corner;
        float pitch;
        readonly Transform[] fingerJoints=new Transform[3];
        readonly int[] fingerIndices=new int[3];
        readonly Quaternion[] originalFingerRotations=new Quaternion[3];
        Vector3 originalRoot;
        bool ringShifted;
        Transform ringRoot;
        Vector3 restRingPosition;
        struct Face {public Vector3 a,ab,ac,normal,min,max;}
        Face[] faces;
        int[] firstFace;
        ushort[] nearFaces;
        Vector3[] ringPositions;
        float[] ringDistances;
        int heldPad=-1;
        Vector3 heldSite;
        public void BeginRingContact(){heldPad=-1;}
        readonly Vector3[] clipA=new Vector3[8],clipB=new Vector3[8];

#if UNITY_EDITOR
        void CapturePouringFingers(Vector3[] vertices,BoneWeight[] weights,Transform[] skeleton)
        {
            if(!Array.Exists(GetComponentsInChildren<MeshFilter>(true),part=>part.name=="SideHandle"))return;
            var middle=new List<Point>();var ring=new List<Point>();
            var seen=new HashSet<Vector3>();var byVertex=new Dictionary<Vector3,int>();
            for(int i=0;i<weights.Length;i++){
                var w=weights[i];var bone=skeleton[w.boneIndex0].name;
                if(!bone.EndsWith(".R",StringComparison.Ordinal))continue;
                var samples=bone.StartsWith("Middle",StringComparison.Ordinal)?middle:
                    bone.StartsWith("Ring",StringComparison.Ordinal)?ring:null;
                if(samples==null||!seen.Add(vertices[i]))continue;
                if(samples==ring)byVertex[vertices[i]]=ring.Count;
                samples.Add(new Point{vertex=vertices[i],a=w.boneIndex0,b=w.boneIndex1,c=w.boneIndex2,d=w.boneIndex3,
                    weights=new Vector4(w.weight0,w.weight1,w.weight2,w.weight3)});
            }
            middleFinger=middle.ToArray();ringFinger=ring.ToArray();
            var patchAsset=Resources.Load<TextAsset>("World/KyotoHandleSupport");
            if(!patchAsset)throw new InvalidOperationException("Missing authored Kyoto fingertip contact patch.");
            using(var input=new BinaryReader(new MemoryStream(patchAsset.bytes,false))){
                if(input.ReadInt32()!=0x32504a43)throw new InvalidOperationException("Invalid Kyoto fingertip contact patch.");
                ringFaces=new Vector3Int[input.ReadInt32()];
                patchStarts=new int[ringFaces.Length+1];var clay=new List<int>();
                int Index()=>byVertex[new Vector3(input.ReadSingle(),input.ReadSingle(),input.ReadSingle())];
                for(int j=0;j<ringFaces.Length;j++){
                    ringFaces[j]=new Vector3Int(Index(),Index(),Index());patchStarts[j]=clay.Count;
                    int n=input.ReadInt32();for(int k=0;k<n;k++)clay.Add(input.ReadUInt16());
                }
                patchStarts[ringFaces.Length]=clay.Count;patchClay=clay.ToArray();
            }
        }
#endif

        void BeginFinger(Transform[] tipFirst)
        {
            UpdateSkinPose();
            for(int i=0;i<3;i++){
                fingerJoints[i]=tipFirst[2-i];
                fingerIndices[i]=Array.IndexOf(bones,fingerJoints[i]);
                originalFingerRotations[i]=fingerJoints[i].localRotation;
            }
            originalRoot=fingerJoints[0].position;
        }

        void LoadHandle()
        {
            if(field!=null)return;
            var data=Resources.Load<TextAsset>("World/SideHandleDistance");
            if(!data)throw new InvalidOperationException("Missing Kyoto side-handle contact field.");
            field=data.bytes;
            nx=BitConverter.ToInt32(field,4);ny=BitConverter.ToInt32(field,8);nz=BitConverter.ToInt32(field,12);
            corner=new Vector3(BitConverter.ToSingle(field,16),BitConverter.ToSingle(field,20),BitConverter.ToSingle(field,24));
            pitch=BitConverter.ToSingle(field,28);
            if(field[0]!='C'||field[1]!='J'||field[2]!='K'||field[3]!='2')
                throw new InvalidOperationException("Invalid Kyoto side-handle contact field.");
            using(var read=new BinaryReader(new MemoryStream(field,false))){
                read.BaseStream.Position=32+nx*ny*nz;
                int vertexCount=read.ReadInt32(),faceCount=read.ReadInt32(),nearCount=read.ReadInt32();
                var vertices=new Vector3[vertexCount];
                for(int i=0;i<vertices.Length;i++)vertices[i]=new Vector3(read.ReadSingle(),read.ReadSingle(),read.ReadSingle());
                faces=new Face[faceCount];
                for(int i=0;i<faces.Length;i++){
                    var a=vertices[read.ReadUInt16()];var ab=vertices[read.ReadUInt16()]-a;var ac=vertices[read.ReadUInt16()]-a;
                    var cross=Vector3.Cross(ab,ac);
                    faces[i]=new Face{a=a,ab=ab,ac=ac,normal=cross/Mathf.Max(1e-15f,cross.magnitude),
                        min=Vector3.Min(a,Vector3.Min(a+ab,a+ac)),max=Vector3.Max(a,Vector3.Max(a+ab,a+ac))};
                }
                firstFace=new int[((nx+3)/4)*((ny+3)/4)*((nz+3)/4)+1];nearFaces=new ushort[nearCount];
                for(int i=0;i<firstFace.Length;i++)firstFace[i]=read.ReadInt32();
                for(int i=0;i<nearFaces.Length;i++)nearFaces[i]=read.ReadUInt16();
                if(read.BaseStream.Position!=read.BaseStream.Length)throw new InvalidOperationException("Invalid handle surface index.");
            }
            ringPositions=new Vector3[ringFinger.Length];ringDistances=new float[ringFinger.Length];
        }

        static Vector3 NearestPoint(Face face,Vector3 pt)
        {
            var p=pt-face.a;float d1=Vector3.Dot(face.ab,p),d2=Vector3.Dot(face.ac,p);
            if(d1<=0&&d2<=0)return face.a;
            var b=face.a+face.ab;var pb=pt-b;float d3=Vector3.Dot(face.ab,pb),d4=Vector3.Dot(face.ac,pb);
            if(d3>=0&&d4<=d3)return b;
            float vc=d1*d4-d3*d2;
            if(vc<=0&&d1>=0&&d3<=0)return face.a+face.ab*(d1/(d1-d3));
            var c=face.a+face.ac;var pc=pt-c;float d5=Vector3.Dot(face.ab,pc),d6=Vector3.Dot(face.ac,pc);
            if(d6>=0&&d5<=d6)return c;
            float vb=d5*d2-d1*d6;
            if(vb<=0&&d2>=0&&d6<=0)return face.a+face.ac*(d2/(d2-d6));
            float va=d3*d6-d5*d4;
            if(va<=0&&d4>=d3&&d5>=d6)return b+(c-b)*((d4-d3)/((d4-d3)+(d5-d6)));
            float inv=1/(va+vb+vc);
            return face.a+(face.ab*vb+face.ac*vc)*inv;
        }

        // Clip the skin triangle to the real facet's projected perimeter.
        // On the remaining polygon the signed normal distance is linear, so
        // its minimum is attained at a vertex (including an edge interior).
        static int ClipEdge(Vector3[] src,int count,Vector3[] dst,Vector3 start,Vector3 inward)
        {
            if(count==0)return 0;
            int n=0;var previous=src[count-1];float old=Vector3.Dot(previous-start,inward);
            for(int i=0;i<count;i++){
                var p=src[i];float distance=Vector3.Dot(p-start,inward);
                if((distance>=0)!=(old>=0))dst[n++]=previous+(p-previous)*(old/(old-distance));
                if(distance>=0)dst[n++]=p;
                previous=p;old=distance;
            }
            return n;
        }

        void FitPatch(int index,ref float minimum,ref Point deep,ref Vector3 gradient)
        {
            var t=ringFaces[index];var a=ringPositions[t.x];var b=ringPositions[t.y];var c=ringPositions[t.z];
            var lo=Vector3.Min(a,Vector3.Min(b,c));var hi=Vector3.Max(a,Vector3.Max(b,c));
            for(int i=patchStarts[index];i<patchStarts[index+1];i++){
                var f=faces[patchClay[i]];
                if(Vector3.Dot(gradient,f.normal)<.65f||hi.x<f.min.x-.00025f||hi.y<f.min.y-.00025f||hi.z<f.min.z-.00025f
                    ||lo.x>f.max.x+.00025f||lo.y>f.max.y+.00025f||lo.z>f.max.z+.00025f)continue;
                float da=Vector3.Dot(a-f.a,f.normal),db=Vector3.Dot(b-f.a,f.normal),dc=Vector3.Dot(c-f.a,f.normal);
                if(Mathf.Min(da,Mathf.Min(db,dc))>=minimum)continue;
                clipA[0]=a;clipA[1]=b;clipA[2]=c;
                int n=ClipEdge(clipA,3,clipB,f.a,Vector3.Cross(f.normal,f.ab));
                n=ClipEdge(clipB,n,clipA,f.a+f.ab,Vector3.Cross(f.normal,f.ac-f.ab));
                n=ClipEdge(clipA,n,clipB,f.a+f.ac,Vector3.Cross(f.normal,-f.ac));
                for(int v=0;v<n;v++){
                    var p=clipB[v];float gap=Vector3.Dot(p-f.a,f.normal);
                    if(gap>=minimum || gap<-.001f)continue;
                    minimum=gap;gradient=f.normal;
                    float x=(p-a).sqrMagnitude,y=(p-b).sqrMagnitude,z=(p-c).sqrMagnitude;
                    deep=ringFinger[x<=y&&x<=z?t.x:y<=z?t.y:t.z];
                }
            }
        }

        float ExactDistance(Vector3 p,float fallback,out Vector3 outward,bool extend=false)
        {
            var grid=(p-corner)/(4*pitch);
            int cy=(ny+3)/4,cz=(nz+3)/4;
            bool valid=grid.x>=0&&grid.y>=0&&grid.z>=0&&grid.x<(nx+3)/4&&grid.y<cy&&grid.z<cz;
            if(!valid&&!extend){outward=Vector3.zero;return fallback;}
            int cell=valid?((int)grid.x*cy+(int)grid.y)*cz+(int)grid.z:0;
            float best=extend?.036f*.036f:.008f*.008f;Vector3 delta=Vector3.zero,faceNormal=Vector3.zero;
            int first=extend?0:firstFace[cell],last=extend?faces.Length:firstFace[cell+1];
            for(int i=first;i<last;i++){
                var f=faces[extend?i:nearFaces[i]];
                var box=Vector3.Max(Vector3.zero,Vector3.Max(f.min-p,p-f.max));
                if(box.sqrMagnitude>=best)continue;
                var v=p-NearestPoint(f,p);float sq=v.sqrMagnitude;
                if(sq<best){best=sq;delta=v;faceNormal=f.normal;}
            }
            if(faceNormal==Vector3.zero){outward=Vector3.zero;return fallback;}
            float distance=Mathf.Sqrt(best);float sign=Vector3.Dot(delta,faceNormal)>=0?1:-1;
            outward=distance>.000001f?delta*(sign/distance):faceNormal;
            return sign*distance;
        }

        float Distance(Vector3 p)
        {
            var t=(p-corner)/pitch;
            if(t.x<0||t.y<0||t.z<0||t.x>=nx-1||t.y>=ny-1||t.z>=nz-1)return .014f;
            int x=(int)t.x,y=(int)t.y,z=(int)t.z;
            int k=32+(x*ny+y)*nz+z,ix=ny*nz;
            float a=t.x-x,b=t.y-y,c=t.z-z;
            float Z(int start)=>Mathf.LerpUnclamped(unchecked((sbyte)field[start]),unchecked((sbyte)field[start+1]),c);
            return .0001f*Mathf.LerpUnclamped(Mathf.LerpUnclamped(Z(k),Z(k+nz),b),
                Mathf.LerpUnclamped(Z(k+ix),Z(k+ix+nz),b),a);
        }

        // Exact differential of linear skinning for a rotation about each
        // phalanx, including the proportion of skin still attached to the palm.
        void SeatPoint(Point pt,Vector3 normal,float travel,bool translate,bool distalOnly)
        {
            Vector3 j0=Vector3.zero,j1=Vector3.zero,j2=Vector3.zero;
            float rootWeight=0;
            void Contribution(int index,float weight){
                if(weight<=0)return;
                int level=index==fingerIndices[0]?0:index==fingerIndices[1]?1:index==fingerIndices[2]?2:-1;
                if(level<0)return;
                var p=pose[index].MultiplyPoint3x4(pt.vertex);
                rootWeight+=weight;
                if(!distalOnly)j0+=weight*Vector3.Cross(p-fingerJoints[0].position,normal);
                if(level>=1)j1+=weight*Vector3.Cross(p-fingerJoints[1].position,normal);
                if(level==2)j2+=weight*Vector3.Cross(p-fingerJoints[2].position,normal);
            }
            Contribution(pt.a,pt.weights.x);Contribution(pt.b,pt.weights.y);
            Contribution(pt.c,pt.weights.z);Contribution(pt.d,pt.weights.w);
            const float slideLever=.006f;
            float slide=translate?slideLever*rootWeight:0;
            float denom=j0.sqrMagnitude+j1.sqrMagnitude*.8f+j2.sqrMagnitude*.65f+slide*slide;
            if(denom<.00000015f)return;
            float step=Mathf.Clamp(travel,-.0028f,.0038f)/denom;
            void Turn(int i,Vector3 jacobian,float resistance){
                float length=jacobian.magnitude;
                if(length<.0001f)return;
                var joint=fingerJoints[i];
                float angle=Mathf.Clamp(step*length*resistance*Mathf.Rad2Deg,-7,7);
                var desired=Quaternion.AngleAxis(angle,jacobian/length)*joint.rotation;
                joint.localRotation=Quaternion.RotateTowards(originalFingerRotations[i],Quaternion.Inverse(joint.parent.rotation)*desired,24);
            }
            Turn(0,j0,1);Turn(1,j1,.8f);Turn(2,j2,.65f);
            if(translate){
                var joint=fingerJoints[0];
                var offset=joint.position-originalRoot+normal*(step*slide*slideLever);
                joint.position=originalRoot+Vector3.ClampMagnitude(offset,.0045f);
            }
        }

        public void MiddleAboveWorktop(Transform[] middle,Bounds board)
        {
            if(middleFinger==null||middleFinger.Length==0)return;
            BeginFinger(middle);
            var min=board.min;var max=board.max;
            for(int i=0;i<7;i++){
                float gap=float.PositiveInfinity;Point lowest=default;
                foreach(var pt in middleFinger){
                    var p=Deform(pt);
                    if(p.x<min.x-.001f||p.z<min.z-.001f||p.x>max.x+.001f||p.z>max.z+.001f)continue;
                    if(p.y-max.y<gap){gap=p.y-max.y;lowest=pt;}
                }
                if(gap>contactGap-.0001f)break;
                SeatPoint(lowest,Vector3.up,contactGap-gap,false,false);
                UpdateSkinPose();
            }
        }

        public void UndoRingOffset()
        {
            if(!ringShifted)return;
            ringRoot.localPosition=restRingPosition;
            ringShifted=false;
        }

        public void SeatRingOnHandle(Transform[] ring,Transform handle,float takeFrame,float release)
        {
            if(takeFrame<18||takeFrame>133||ringFinger==null||ringFinger.Length==0)return;
            LoadHandle();BeginFinger(ring);
            ringRoot=fingerJoints[0];restRingPosition=ringRoot.localPosition;ringShifted=true;
            var toLocal=handle.worldToLocalMatrix;
            var toWorldNormal=toLocal.transpose;
            // The last few millimetres of descent roll an oblique crease over
            // a ridge between two clay facets. Let the pad clear that ridge
            // while it continues to bear on the same side of the handle.
            float ridge=Mathf.SmoothStep(0,1,Mathf.InverseLerp(125,126.6f,takeFrame))
                *(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(129.8f,131.5f,takeFrame)));
            float ringGap=supportedRingGap+.000235f*ridge;
            bool loaded=takeFrame>=25 && release<.001f;
            // Retain the last real pad contact as the other fingers begin to
            // open. The transition ends after the pot actually reaches the board.
            if(heldPad>=0 && takeFrame>=127 && release<1){
                // Select the closest pad on this sampled pose. The previous
                // contact limits the search to the same side of the hollow grip.
                int closestId=heldPad;float best=float.PositiveInfinity;
                for(int k=0;k<ringFinger.Length;k++){
                    var sample=ringFinger[k];if(sample.a==fingerIndices[0])continue;
                    var p=toLocal.MultiplyPoint3x4(Deform(sample));
                    float distance=(p-heldSite).sqrMagnitude;
                    if(distance>=best)continue;
                    best=distance;closestId=k;
                }
                var held=ringFinger[closestId];var start=Deform(held);
                var original=toLocal.MultiplyPoint3x4(start);
                float d=ExactDistance(original,.014f,out var outward,true);
                var landing=outward.sqrMagnitude>.5f?original+outward*(ringGap-d):heldSite;
                var target=Vector3.Lerp(handle.TransformPoint(landing),start,release);
                for(int j=0;j<10;j++){
                    var delta=target-Deform(held);var travel=delta.magnitude;
                    if(travel<.00008f)break;
                    SeatPoint(held,delta/travel,travel,true,false);UpdateSkinPose();
                }
            }
            for(int i=0;i<14;i++){
                float broad=.014f,broadTip=.014f;
                for(int k=0;k<ringFinger.Length;k++){
                    var pt=ringFinger[k];
                    var p=toLocal.MultiplyPoint3x4(Deform(pt));float d=Distance(p);
                    ringPositions[k]=p;ringDistances[k]=d;
                    broad=Mathf.Min(broad,d);
                    if(pt.a!=fingerIndices[0])broadTip=Mathf.Min(broadTip,d);
                }
                if(broad>.007f)break;
                float minimum=.014f,distalGap=.014f;Point deep=default,tip=default;int tipId=-1;Vector3 gradient=default,tipNormal=default;
                for(int k=0;k<ringFinger.Length;k++){
                    var pt=ringFinger[k];bool distal=pt.a!=fingerIndices[0];
                    if(ringDistances[k]>(distal?broadTip:broad)+.0007f)continue;
                    float d=ExactDistance(ringPositions[k],ringDistances[k],out var n);
                    if(d<minimum){minimum=d;deep=pt;gradient=n;}
                    if(distal&&d<distalGap){distalGap=d;tip=pt;tipNormal=n;tipId=k;}
                }
                // The curved clay can meet the middle of a flat skin facet
                // before any of its three vertices touch. Measure the actual
                // deformed face, so that this support also follows the ceramic.
                if(ringFaces!=null && minimum>=-.00004f && minimum<.0005f){
                    for(int j=0;j<ringFaces.Length;j++){
                        var tri=ringFaces[j];
                        if(Mathf.Min(ringDistances[tri.x],Mathf.Min(ringDistances[tri.y],ringDistances[tri.z]))>broad+.00065f)continue;
                        FitPatch(j,ref minimum,ref deep,ref gradient);
                    }
                }
                if(loaded&&takeFrame<127 && tipId>=0 && distalGap>=0 && distalGap<ringGap+.00009f){
                    heldPad=tipId;heldSite=ringPositions[tipId]+tipNormal*(ringGap-distalGap);
                }
                bool curl=loaded&&minimum>=ringGap-.00003f&&distalGap>ringGap+.00013f&&distalGap<.007f&&i<10;
                bool close=loaded&&minimum>ringGap+.000045f&&minimum<.007f;
                if(!curl&&!close&&minimum>=ringGap-.00003f)break;
                if(curl){deep=tip;gradient=tipNormal;minimum=distalGap;}
                var normal=toWorldNormal.MultiplyVector(gradient).normalized;
                if(normal.sqrMagnitude<.5f)break;
                float scale=1/Mathf.Max(.01f,toLocal.MultiplyVector(normal).magnitude);
                SeatPoint(deep,normal,(ringGap-minimum)*scale,!curl,curl);
                UpdateSkinPose();
            }
        }
    }
}

