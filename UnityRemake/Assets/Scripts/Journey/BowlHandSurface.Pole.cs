using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class BowlHandSurface
    {
        // Six real flats on the split bamboo, 17 rings along its 1.6 m span.
        static readonly Vector2[] BambooFaces = {
            new(.8660254f,.5f), new(0,1), new(-.8660254f,.5f),
            new(-.8660254f,-.5f), new(0,-1), new(.8660254f,-.5f)
        };
        bool[] thumbBones;
        [System.Serializable] struct RigidReference { public int index,bone; public Vector3 vertex; }
        [SerializeField] RigidReference[] rigidReferences;
        [SerializeField] SkinnedMeshRenderer carryingCoat;
        [SerializeField] Point[] carryingShoulder;
        Transform[] coatBones;
        Matrix4x4[] coatBind,coatPose;
#if UNITY_EDITOR
        void CaptureRigidReferences(Vector3[] vertices,BoneWeight[] weights)
        {
            CaptureCarryingShoulder();
            var picked=new System.Collections.Generic.List<RigidReference>();
            // Unmixed vertices have an exact world position given by one skinning
            // matrix. Pick widely separated points to resolve a non-uniform parent
            // scale without fitting to the hand or the bamboo.
            for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){
                if(x==0&&y==0&&z==0)continue;
                var direction=new Vector3(x,y,z);float best=float.NegativeInfinity;int at=-1;
                for(int i=0;i<vertices.Length;i++){
                    if(weights[i].weight0<.99999f)continue;
                    float score=Vector3.Dot(vertices[i],direction);
                    if(score>best){best=score;at=i;}
                }
                if(at>=0&&!picked.Exists(r=>r.index==at))
                    picked.Add(new RigidReference{index=at,bone=weights[at].boneIndex0,vertex=vertices[at]});
            }
            rigidReferences=picked.ToArray();
        }
        void CaptureCarryingShoulder()
        {
            if(name!="Porter placement")return;
            foreach(var garment in GetComponentsInChildren<SkinnedMeshRenderer>(true)){
                if(garment.name!="Workwear continuous sleeve and bodice")continue;
                carryingCoat=garment;
                var mask=System.Array.ConvertAll(garment.bones,b=>b && (b.name=="Chest" || b.name=="Neck" || b.name=="Clavicle.R" || b.name=="UpperArm.R"));
                var vertices=garment.sharedMesh.vertices;
                var weights=garment.sharedMesh.boneWeights;
                var points=new System.Collections.Generic.List<Point>();
                for(int i=0;i<vertices.Length;i++){
                    var w=weights[i];
                    if(mask[w.boneIndex0])points.Add(new Point{vertex=vertices[i],a=w.boneIndex0,b=w.boneIndex1,c=w.boneIndex2,d=w.boneIndex3,
                        weights=new Vector4(w.weight0,w.weight1,w.weight2,w.weight3)});
                }
                carryingShoulder=points.ToArray();
                break;
            }
        }
#endif
        public float BambooShoulderLift(Vector3 centre,Vector3 axis,Vector3 up)
        {
            if(!carryingCoat || carryingShoulder==null || carryingShoulder.Length==0)return 0;
            if(coatBones==null){
                coatBones=carryingCoat.bones;coatBind=carryingCoat.sharedMesh.bindposes;coatPose=new Matrix4x4[coatBones.Length];
            }
            for(int i=0;i<coatBones.Length;i++)if(coatBones[i])coatPose[i]=coatBones[i].localToWorldMatrix*coatBind[i];
            var across=Vector3.Cross(axis,up).normalized;
            float lift=0;
            foreach(var s in carryingShoulder){
                var point=coatPose[s.a].MultiplyPoint3x4(s.vertex)*s.weights.x;
                if(s.weights.y>0)point+=coatPose[s.b].MultiplyPoint3x4(s.vertex)*s.weights.y;
                if(s.weights.z>0)point+=coatPose[s.c].MultiplyPoint3x4(s.vertex)*s.weights.z;
                if(s.weights.w>0)point+=coatPose[s.d].MultiplyPoint3x4(s.vertex)*s.weights.w;
                var d=point-centre;
                float x=Vector3.Dot(d,axis),side=Mathf.Abs(Vector3.Dot(d,across));
                if(Mathf.Abs(x)>.29f || side>.022f)continue;
                float crown=-.060f*x*x/.64f;
                // The underside is flat for the middle 22 mm, then has two
                // bevel faces up to the measured 44 mm width.
                float underside=crown-Mathf.Min(.01905256f,(.022f-side)*1.732051f);
                lift=Mathf.Max(lift,Vector3.Dot(d,up)-underside-.0004f);
            }
            return Mathf.Min(.085f,lift);
        }
        Vector3[] measured,rigidWorld;
        public Matrix4x4 SkinSurveyMatrix(System.Collections.Generic.List<Vector3> baked,out float originalError,out float calibratedError)
        {
            var ordinary=skin.transform.localToWorldMatrix;
            originalError=calibratedError=float.NaN;
            if(rigidReferences==null||rigidReferences.Length<6)return ordinary;
            if(bones==null){bones=skin.bones;binds=skin.sharedMesh.bindposes;pose=new Matrix4x4[bones.Length];}
            int n=rigidReferences.Length;
            if(measured==null){measured=new Vector3[n];rigidWorld=new Vector3[n];}
            float initial=0;
            for(int i=0;i<n;i++){
                var r=rigidReferences[i];measured[i]=baked[r.index];
                rigidWorld[i]=(bones[r.bone].localToWorldMatrix*binds[r.bone]).MultiplyPoint3x4(r.vertex);
                initial=Mathf.Max(initial,Vector3.Distance(rigidWorld[i],ordinary.MultiplyPoint3x4(measured[i])));
            }
            originalError=initial;
            if(initial<.00025f){calibratedError=initial;return ordinary;}
            int i1=0,i2=0,i3=0;float best=0;
            for(int i=1;i<n;i++){float v=(measured[i]-measured[0]).sqrMagnitude;if(v>best){best=v;i1=i;}}
            var axis=(measured[i1]-measured[0]).normalized;best=0;
            for(int i=1;i<n;i++){float v=Vector3.Cross(axis,measured[i]-measured[0]).sqrMagnitude;if(v>best){best=v;i2=i;}}
            var normal=Vector3.Cross(axis,measured[i2]-measured[0]).normalized;best=0;
            for(int i=1;i<n;i++){float v=Mathf.Abs(Vector3.Dot(normal,measured[i]-measured[0]));if(v>best){best=v;i3=i;}}
            Matrix4x4 Frame(Vector3[] v){
                var m=Matrix4x4.identity;
                m.SetColumn(0,v[i1]-v[0]);m.SetColumn(1,v[i2]-v[0]);m.SetColumn(2,v[i3]-v[0]);
                m.SetColumn(3,new Vector4(v[0].x,v[0].y,v[0].z,1));return m;
            }
            var fitted=Frame(rigidWorld)*Frame(measured).inverse;
            float residual=0;
            for(int i=0;i<n;i++)residual=Mathf.Max(residual,Vector3.Distance(fitted.MultiplyPoint3x4(measured[i]),rigidWorld[i]));
            calibratedError=residual;
            return residual<.002f?fitted:ordinary;
        }
        public float PoleClearance(Vector3 centre,Vector3 rail,Vector3 up,Vector3 outward,Vector3 grip,
            out Vector3 thumbSkin,out float thumbGap)
        {
            if(bones==null){bones=skin.bones;binds=skin.sharedMesh.bindposes;pose=new Matrix4x4[bones.Length];}
            if(thumbBones==null){
                thumbBones=new bool[bones.Length];
                for(int i=0;i<bones.Length;i++)thumbBones[i]=bones[i] && bones[i].name.StartsWith("Thumb");
            }
            for(int i=0;i<bones.Length;i++)if(bones[i])pose[i]=bones[i].localToWorldMatrix*binds[i];
            var across=Vector3.Cross(up,rail).normalized;
            var direction=new Vector2(Vector3.Dot(outward,across),Vector3.Dot(outward,up));
            float shift=0,nearest=float.PositiveInfinity;
            thumbGap=float.PositiveInfinity;thumbSkin=grip;
            foreach(var s in right){
                var p=pose[s.a].MultiplyPoint3x4(s.vertex)*s.weights.x;
                if(s.weights.y>0)p+=pose[s.b].MultiplyPoint3x4(s.vertex)*s.weights.y;
                if(s.weights.z>0)p+=pose[s.c].MultiplyPoint3x4(s.vertex)*s.weights.z;
                if(s.weights.w>0)p+=pose[s.d].MultiplyPoint3x4(s.vertex)*s.weights.w;
                if((p-grip).sqrMagnitude>.018f)continue;
                var q=p-centre;
                float x=Vector3.Dot(q,rail);
                if(Mathf.Abs(x)>.77f)continue;
                float ring=Mathf.Clamp((x+.8f)*10,0,15.99999f);
                float a=Mathf.Floor(ring)*.1f-.8f,b=a+.1f;
                float h=-.060f*Mathf.Lerp(a*a,b*b,ring-Mathf.Floor(ring))/.64f;
                float tilt=-.060f*(a+b)/.64f;
                var point=new Vector2(Vector3.Dot(q,across),(Vector3.Dot(q,up)-h)/Mathf.Sqrt(1+tilt*tilt));
                float gap=float.NegativeInfinity,escape=float.PositiveInfinity;
                foreach(var face in BambooFaces){
                    float distance=Vector2.Dot(point,face)-.01905256f;
                    gap=Mathf.Max(gap,distance);
                    float moving=Vector2.Dot(direction,face);
                    if(moving>.001f)escape=Mathf.Min(escape,(.0005f-distance)/moving);
                }
                if(thumbBones[s.a]){
                    if(gap<thumbGap){thumbGap=gap;thumbSkin=p;}
                }else{
                    if(Vector2.Dot(point,direction)>0)nearest=Mathf.Min(nearest,gap);
                    if(gap<.0005f)shift=Mathf.Max(shift,escape);
                }
            }
            if(shift>0)return Mathf.Min(.048f,shift);
            return nearest<.030f?-Mathf.Clamp(nearest-.0015f,0,.009f):0;
        }
    }
}
