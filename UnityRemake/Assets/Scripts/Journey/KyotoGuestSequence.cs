using System.Collections;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // Two original cups stay attached to their own water, glaze and brushwork throughout.
    public sealed partial class KyotoGuestSequence : MonoBehaviour, IKyotoGuestAction
    {
        [SerializeField] Transform poet, porter, yoke, stool, album, pebble;
        [SerializeField] Transform guestSeat;
        readonly Transform[] bowls=new Transform[2];
        readonly Vector3[] home=new Vector3[2];
        readonly Quaternion[] homeRotation=new Quaternion[2];
        Transform table;
        Transform poleMesh;
        Vector3 poleCentre, poleHalf;
        System.IO.StreamWriter poleTrace;
        PoleHandSurvey poleSkin;
        float bearingContact;
        bool carriedPole;
        Vector3 carryingFacing;
        Quaternion carryingRotation;
        JourneyRuntime activeStory;
        Quaternion loadBindRotation,stoolBindRotation;
        Figure poetRig,porterRig,hostRig;
        Transform hostSkeleton;
        Vector3 hostSkeletonHome;
        Figure poleBearer;
        readonly Vector3 stoolStart=new Vector3(1.74f,0,-.31f);
        readonly Vector3 stoolUnder=new Vector3(1.74f,0,-.52f);

        bool bound;
        string waitingBeat;
        float waitingSeconds;
        [System.Serializable] sealed class LoadSample { public float lateral,forward,drop,turn,shoulder; }
        [System.Serializable] sealed class LoadStudy { public int fps; public LoadSample[] samples; }
        LoadStudy loadStudy;
        public Transform ShotCamera,ShotFocus;
        internal Transform Poet => poet;
        internal Transform Porter => porter;
        internal Transform CarrierLoad => yoke;
        internal Transform SupportStool => stool;
        internal Transform CupRim(int i) => Part(bowls[i], i==0?"CupA_Surface":"CupB_Surface");
        public void Configure(Transform p,Transform c,Transform load,Transform s,Transform book,Transform weight,Transform seat)
        {poet=p;porter=c;yoke=load;stool=s;album=book;pebble=weight;guestSeat=seat;}

        static Transform Part(Transform root,string label)
        {
            if(!root)return null;
            return root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==label);
        }

        internal sealed partial class Figure
        {
            public readonly Transform Root, hips, chest,head;
            public readonly Vector3 basePosition;
            Vector3 anchor;
            readonly Transform[] upper=new Transform[2],fore=new Transform[2],hand=new Transform[2],thumb=new Transform[2];
            readonly Transform[] thigh=new Transform[2],shin=new Transform[2],foot=new Transform[2];
            readonly Vector3[] feet=new Vector3[2],footBind=new Vector3[2];
            readonly Quaternion[] footRest=new Quaternion[2];
            readonly AnatomicalArm[] arms=new AnatomicalArm[2];
            internal readonly BowlHandSurface RegisteredSkin;
            internal float PoleOffset;
            readonly System.Collections.Generic.Dictionary<string,Transform>[] digits=new System.Collections.Generic.Dictionary<string,Transform>[2];
            readonly Transform[] knuckles=new Transform[2];
            readonly Transform[][] fingers=new Transform[2][];
            readonly Quaternion[][] fingerRest=new Quaternion[2][];
            readonly Quaternion bodyRest,headRest,neckRest,spineRest;
            readonly Transform neck,spine,loadClavicle;
            readonly Quaternion clavicleRest;
            readonly Transform[] eyes=new Transform[2];
            readonly Quaternion[] eyeRest=new Quaternion[2];
            readonly Vector3[][] curlAxes=new Vector3[2][];
            readonly Vector3[] supports=new Vector3[2];
            readonly Quaternion[] soleAngles=new Quaternion[2];
            readonly Vector3 hipBind;
            readonly Transform[] skeleton;
            readonly Quaternion[] rest;
            bool Good(int side)=>upper[side] && fore[side] && hand[side] && knuckles[side];
            public Vector3 Facing=>Vector3.ProjectOnPlane(Vector3.Cross(upper[1].position-upper[0].position,Vector3.up),Vector3.up).normalized;
            public Vector3 ReceivingPoint => (upper[0].position+upper[1].position)*.5f+Facing*.245f+Vector3.down*.082f;
            public Vector3 Knuckle(int side)=>knuckles[side].position;
            public Vector3 Wrist(int side)=>hand[side].position;
            public Vector3 Shoulder(int side)=>upper[side].position;
            public Vector3 PalmNormal(int side)=>arms[side].PalmNormal;
            public Transform Digit(int side,string joint)=>digits[side].TryGetValue(joint,out var digit)?digit:null;
            public void OpposeThumb(int side,Vector3 target,float amount)
            {
                var baseJoint=thumb[side]; var pad=Digit(side,"Thumb2");
                if(!baseJoint||!pad)return;
                int slot=System.Array.IndexOf(skeleton,baseJoint);
                if(slot<0)return;
                baseJoint.localRotation=rest[slot];
                var arc=Quaternion.FromToRotation(pad.position-baseJoint.position,target-baseJoint.position);
                baseJoint.rotation=Quaternion.RotateTowards(Quaternion.identity,arc,38*Mathf.Clamp01(amount))*baseJoint.rotation;
            }
            public void SetThumbPad(int side,Vector3 skin,Vector3 target)
            {
                var tip=Digit(side,"Thumb2");var start=thumb[side];
                if(!tip||!start)return;
                var local=tip.InverseTransformPoint(skin);
                void Aim(Transform bone,Vector3 current,float limit)
                {
                    if((current-bone.position).sqrMagnitude<.00004f)return;
                    var change=Quaternion.FromToRotation(current-bone.position,target-bone.position);
                    var desired=Quaternion.Inverse(bone.parent.rotation)*change*bone.rotation;
                    int i=System.Array.IndexOf(skeleton,bone);
                    if(i>=0)bone.localRotation=Quaternion.RotateTowards(rest[i],desired,limit);
                }
                Aim(tip,skin,32);
                Aim(start,tip.TransformPoint(local),43);
            }
            public Vector3 PoleShoulder => upper[1].position+Vector3.up*.045f-Facing*.04f;
            public int NearHand(Vector3 target)=> (upper[0].position-target).sqrMagnitude<(upper[1].position-target).sqrMagnitude?0:1;
            public void Look(Vector3 target,float weight)
            {
                if(!head)return;
                head.localRotation=headRest;
                if(neck)neck.localRotation=neckRest;
                for(int i=0;i<2;i++)if(eyes[i])eyes[i].localRotation=eyeRest[i];
                if(weight<=0)return;
                var forward=Facing;var to=(target-head.position).normalized;
                if(forward.sqrMagnitude<.001f||to.sqrMagnitude<.001f)return;
                float yaw=Mathf.Clamp(Vector3.SignedAngle(forward,Vector3.ProjectOnPlane(to,Vector3.up),Vector3.up),-29,29);
                float pitch=Mathf.Clamp(-Mathf.Asin(Mathf.Clamp(to.y,-1,1))*Mathf.Rad2Deg,-12,32);
                var across=Vector3.Cross(Vector3.up,forward);
                Quaternion Aim(float turn,float nod)=>Quaternion.AngleAxis(yaw*weight*turn,Vector3.up)*Quaternion.AngleAxis(pitch*weight*nod,across);
                if(neck)neck.rotation=Aim(.34f,.39f)*neck.rotation;
                head.rotation=Aim(neck ? .51f : .85f,neck ? .46f : .85f)*head.rotation;
                for(int i=0;i<2;i++)if(eyes[i])eyes[i].rotation=Aim(.15f,.15f)*eyes[i].rotation;
            }
            public Figure(Transform root)
            {
                Root=root;
                RegisteredSkin=root.GetComponent<BowlHandSurface>();
                basePosition=root.localPosition;anchor=basePosition;
                hips=Part(root,"Hips");chest=Part(root,"Chest");head=Part(root,"Head");
                skeleton=root.GetComponentsInChildren<Transform>(true).Where(t=>hips && (t==hips || t.IsChildOf(hips))).ToArray();
                rest=skeleton.Select(t=>t.localRotation).ToArray();
                neck=Part(root,"Neck");spine=Part(root,"Spine");loadClavicle=Part(root,"Clavicle.R");
                clavicleRest=loadClavicle?loadClavicle.localRotation:Quaternion.identity;
                neckRest=neck?neck.localRotation:Quaternion.identity;spineRest=spine?spine.localRotation:Quaternion.identity;
                hipBind=hips?hips.localPosition:Vector3.zero;
                bodyRest=chest?chest.localRotation:Quaternion.identity;
                headRest=head?head.localRotation:Quaternion.identity;
                var bind=new ArmBindPose(root);
                for(int i=0;i<2;i++){
                    string s=i==0?".L":".R";
                    upper[i]=Part(root,"UpperArm"+s);fore[i]=Part(root,"Forearm"+s);hand[i]=Part(root,"Hand"+s);
                    thumb[i]=Part(root,"Thumb1"+s);knuckles[i]=Part(root,"Middle1"+s);
                    thigh[i]=Part(root,"Thigh"+s);shin[i]=Part(root,"Shin"+s);foot[i]=Part(root,"Foot"+s);
                    if(foot[i]){feet[i]=root.parent.InverseTransformPoint(foot[i].position);footBind[i]=root.InverseTransformPoint(foot[i].position);footRest[i]=Quaternion.Inverse(root.rotation)*foot[i].rotation;}
                    fingers[i]=skeleton.Where(t=>t.name.EndsWith(s) && (t.name.StartsWith("Index")||t.name.StartsWith("Middle")||t.name.StartsWith("Ring")||t.name.StartsWith("Little"))).ToArray();
                    fingerRest[i]=fingers[i].Select(bind.Local).ToArray();
                    digits[i]=skeleton.Where(t=>t.name.EndsWith(s) && (t.name.StartsWith("Thumb")||fingers[i].Contains(t)))
                        .ToDictionary(t=>t.name.Substring(0,t.name.Length-2),t=>t);
                    eyes[i]=Part(root,"EyeAim"+s);eyeRest[i]=eyes[i]?eyes[i].localRotation:Quaternion.identity;
                    var index=Part(root,"Index1"+s);var little=Part(root,"Little1"+s);
                    var opposite=Part(root,i==0?"UpperArm.R":"UpperArm.L");
                    if(!Good(i)||!index||!little||!opposite)continue;
                    arms[i]=new AnatomicalArm(bind,upper[i],fore[i],hand[i],knuckles[i],index,little,opposite.position-upper[i].position);
                    var palmLocal=hand[i].InverseTransformDirection(arms[i].PalmNormal);
                    curlAxes[i]=fingers[i].Select(d=>{
                        var segment=d.childCount>0?d.GetChild(0).position-d.position:d.position-d.parent.position;
                        var relative=Quaternion.identity;
                        for(var p=d;p && p!=hand[i];p=p.parent)relative=bind.Local(p)*relative;
                        return Vector3.Cross(d.InverseTransformDirection(segment).normalized,Quaternion.Inverse(relative)*palmLocal).normalized;
                    }).ToArray();
                }
                CostumeSoles.Register(this,foot,hips);
            }
            internal void LiftPlantedShoe(int side,Vector3 endpoint,Quaternion rotation)
            {
                // Preserve the pose's anatomical knee direction across planted and seated stances.
                var a=thigh[side];var b=shin[side];var c=foot[side];if(!a||!b||!c)return;
                var pole=Vector3.ProjectOnPlane(b.position-a.position,(c.position-a.position).normalized);
                Solve(a,b,c,endpoint,pole.sqrMagnitude>.00001f?pole.normalized:Facing);
                c.rotation=rotation;
            }
            public void Face(Vector3 dir)
            {
                if(!Good(0)||!Good(1))return;
                Vector3 side=upper[1].position-upper[0].position;
                Vector3 from=Vector3.Cross(side,Vector3.up);from.y=0;dir.y=0;
                Root.Rotate(Vector3.up,Vector3.SignedAngle(from,dir,Vector3.up),Space.World);
                for(int i=0;i<2;i++)if(foot[i])feet[i]=basePosition+Root.parent.InverseTransformPoint(Root.TransformPoint(footBind[i]))-Root.localPosition;
            }
            public void Neutral() {
                for(int i=0;i<skeleton.Length;i++)skeleton[i].localRotation=rest[i];
                if(hips)hips.localPosition=hipBind;
            }
            public void RememberFeet(){
                for(int i=0;i<2;i++)if(foot[i]){
                    supports[i]=Root.InverseTransformPoint(foot[i].position);
                    soleAngles[i]=Quaternion.Inverse(Root.rotation)*foot[i].rotation;
                }
            }
            public void ShiftWeight(float across,float forward,float lower,float turn){
                if(!hips||!spine)return;
                var side=(upper[0].position-upper[1].position).normalized;
                var facing=Facing;
                hips.localPosition=hipBind+hips.parent.InverseTransformVector(side*across+facing*forward+Vector3.down*lower);
                spine.localRotation=spineRest;
                spine.rotation=Quaternion.AngleAxis(turn,Vector3.up)*Quaternion.AngleAxis(across*90,facing)*spine.rotation;
                for(int i=0;i<2;i++)if(thigh[i]&&shin[i]&&foot[i]){
                    Solve(thigh[i],shin[i],foot[i],Root.TransformPoint(supports[i]),facing);
                    foot[i].rotation=Root.rotation*soleAngles[i];
                }
            }
            public int NearFoot(Vector3 target)=>(foot[0].position-target).sqrMagnitude<(foot[1].position-target).sqrMagnitude?0:1;
            public void DrawStoolWithFoot(int side,Vector3 stretcher,float amount){
                var home=Root.TransformPoint(supports[side]);
                var direction=Vector3.ProjectOnPlane(stretcher-home,Vector3.up).normalized;
                var ankle=stretcher-direction*.100f+Vector3.up*.020f;
                var travel=Vector3.Lerp(home,ankle,amount)+Vector3.up*(.040f*Mathf.Sin(Mathf.PI*amount));
                Solve(thigh[side],shin[side],foot[side],travel,Facing);
                foot[side].rotation=Quaternion.AngleAxis(-5f*amount,Vector3.Cross(Vector3.up,Facing))*Root.rotation*soleAngles[side];
            }
            public void LiftPoleShoulder(float degrees){
                if(!loadClavicle||!upper[1])return;
                loadClavicle.localRotation=clavicleRest;
                var axis=Vector3.Cross(upper[1].position-loadClavicle.position,Vector3.up).normalized;
                if(axis.sqrMagnitude>.001f)loadClavicle.rotation=Quaternion.AngleAxis(degrees,axis)*loadClavicle.rotation;
            }
            public void CloseWorkingFingers(int side,float strength,float precision){
                for(int i=0;i<fingers[side].Length;i++){
                    var digit=fingers[side][i];var name=digit.name;
                    float a=name.StartsWith("Index")?25f:name.StartsWith("Middle")?34f:name.StartsWith("Ring")?42f:49f;
                    if(name.Contains("2."))a*=1.18f;else if(name.Contains("3."))a*=.68f;
                    float angle=Mathf.Lerp(a,a*.57f,precision)*Mathf.Clamp01(strength);
                    digit.localRotation=fingerRest[side][i]*Quaternion.AngleAxis(angle,curlAxes[side][i]);
                }
            }
            public void BearLoad()
            {
                if(!chest)return;
                chest.localRotation=bodyRest;
                var across=(upper[1].position-upper[0].position).normalized;
                chest.rotation=Quaternion.AngleAxis(-3.2f,Facing)*Quaternion.AngleAxis(3.5f,across)*chest.rotation;
            }
            public void Crouch(float amount)
            {
                Root.localPosition=anchor+Vector3.down*amount;
                if(chest)chest.localRotation=bodyRest*Quaternion.AngleAxis(amount*36,Vector3.right);
                if(head)head.localRotation=headRest*Quaternion.AngleAxis(-amount*15,Vector3.right);
                for(int i=0;i<2;i++) if(thigh[i] && shin[i] && foot[i])
                {
                    var ankle=Root.parent.TransformPoint(feet[i]+anchor-basePosition);
                    Vector3 forward=Vector3.Cross(upper[1].position-upper[0].position,Vector3.up).normalized;
                    Solve(thigh[i],shin[i],foot[i],ankle,forward);
                    if(readingFloor)PlantReadingSole(i,0);
                }
            }
            public void Place(Vector3 local,float bend){anchor=local;Crouch(bend);}
            public Vector3 NaturalAnkle(int side)=>feet[side]-basePosition;
            public void SetWorkingStep(int side,Vector3 localAnkle)
            {
                Solve(thigh[side],shin[side],foot[side],Root.parent.TransformPoint(localAnkle),Facing);
                foot[side].rotation=Root.rotation*footRest[side];
            }
            public void PlaceAtWork(Vector3 local,float bend)
            {
                Place(local,bend);
                var front=Facing;
                // Set both ankle position and sole pitch. A bent knee would otherwise
                // pitch the sandal downward even when its ankle is on the paving.
                for(int i=0;i<2;i++)if(thigh[i] && shin[i] && foot[i]){
                    var planted=Root.parent.TransformPoint(feet[i]);
                    Solve(thigh[i],shin[i],foot[i],planted,front);
                    foot[i].rotation=Root.rotation*footRest[i];
                }
            }
            MeshCollider readingFloor;
            readonly float[] readingAnkleHeight=new float[2];

            public void BindReadingFloor(MeshCollider boards)
            {
                if(!boards||!foot[0]||!foot[1])return;
                var shoes=Root.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                    .FirstOrDefault(r=>r.name=="Tailoring_OiledLeather");
                if(!shoes)return;
                var sole=new[]{float.PositiveInfinity,float.PositiveInfinity};
                var baked=new Mesh();
                shoes.BakeMesh(baked);
                foreach(var vertex in baked.vertices){
                    var point=shoes.transform.TransformPoint(vertex);
                    int side=(point-foot[0].position).sqrMagnitude<(point-foot[1].position).sqrMagnitude?0:1;
                    sole[side]=Mathf.Min(sole[side],point.y);
                }
                Object.Destroy(baked);
                if(float.IsInfinity(sole[0])||float.IsInfinity(sole[1]))return;
                readingFloor=boards;
                for(int side=0;side<2;side++)readingAnkleHeight[side]=foot[side].position.y-sole[side];
            }

            void PlantReadingSole(int side,float lift)
            {
                var ankle=foot[side].position;
                float support=float.NegativeInfinity;
                void Probe(Vector3 point)
                {
                    if(readingFloor.Raycast(new Ray(point+Vector3.up*.24f,Vector3.down),out var hit,.65f)
                        &&hit.normal.y>.75f)support=Mathf.Max(support,hit.point.y);
                }
                // The heel can straddle the gap between two oak boards. Sample
                // within the outsole rather than lowering the whole boot into the seam.
                var forward=Facing;
                var across=Vector3.Cross(Vector3.up,forward);
                Probe(ankle);
                Probe(ankle+forward*.095f);
                Probe(ankle-forward*.037f);
                Probe(ankle+across*.031f);
                Probe(ankle-across*.031f);
                if(float.IsNegativeInfinity(support))return;
                ankle.y=support+readingAnkleHeight[side]+lift;
                Solve(thigh[side],shin[side],foot[side],ankle,Facing);
                foot[side].rotation=Root.rotation*footRest[side];
            }

            public void BendOverWork(float degrees)
            {
                if(!spine)return;
                spine.localRotation=spineRest;
                var across=Vector3.Cross(Vector3.up,Facing).normalized;
                spine.rotation=Quaternion.AngleAxis(degrees,across)*spine.rotation;
            }
            public void Sit(Vector3 local,float amount,Vector3? feetAt=null)
            {
                Place(local,amount);
                Vector3 direction=Facing,across=Vector3.Cross(Vector3.up,direction);
                var baseWorld=Root.parent.TransformPoint(feetAt??local);
                for(int i=0;i<2;i++)if(thigh[i]&&shin[i]&&foot[i])
                {
                    var ankle=baseWorld+direction*.23f+across*(i==0?-.13f:.13f)+Vector3.up*.082f;
                    Solve(thigh[i],shin[i],foot[i],ankle,direction);
                    foot[i].rotation=Root.rotation*footRest[i];
                    if(readingFloor)PlantReadingSole(i,0);
                }
            }
            // One cycle contains a left and a right footfall. Both feet share
            // a brief double-support phase at each transfer of weight.
            public static int WalkingCycles(float distance)=>Mathf.Max(1,Mathf.RoundToInt(distance/.78f));
            public void Walk(Vector3 from,Vector3 to,float t){
                float distance=Vector3.Distance(from,to);
                int cycles=WalkingCycles(distance);
                Vector3 Path(float u){
                    u=Mathf.Clamp01(u);var p=Vector3.Lerp(from,to,u);
                    p.z-=Mathf.Sin(Mathf.PI*u)*Mathf.Min(.69f,distance*.4f);return p;
                }
                const float stance=.58f;
                float phase=t*cycles;
                float strideWeight=Mathf.Min(1,distance/.62f)*Mathf.Sin(Mathf.PI*t);
                var forward=Facing;
                var across=Vector3.Cross(Vector3.up,forward);
                anchor=Path(t)+Root.parent.InverseTransformVector(across)*(.013f*Mathf.Sin(phase*2*Mathf.PI)*strideWeight);
                Crouch((.014f+.012f*Mathf.Cos(phase*4*Mathf.PI))*strideWeight);
                Vector3 Footprint(float strike){
                    if(strike<=0)return from;
                    if(strike>=cycles-.5f)return to;
                    return Path((strike+stance*.5f)/cycles);
                }
                for(int i=0;i<2;i++){
                    if(!thigh[i]||!shin[i]||!foot[i])continue;
                    float offset=i*.5f;
                    float strike=Mathf.Floor(phase+offset)-offset;
                    float swing=Mathf.InverseLerp(stance,1,phase-strike);
                    float arc=Mathf.Sin(Mathf.PI*swing);
                    float lift=.058f*arc*arc*strideWeight;
                    var target=Vector3.Lerp(Footprint(strike),Footprint(strike+1),Mathf.SmoothStep(0,1,swing))+feet[i]-basePosition;
                    target.y+=lift;
                    Solve(thigh[i],shin[i],foot[i],Root.parent.TransformPoint(target),forward);
                    foot[i].rotation=Root.rotation*footRest[i];
                    if(readingFloor)PlantReadingSole(i,lift);
                    foot[i].rotation=Quaternion.AngleAxis(7f*Mathf.Sin(swing*2*Mathf.PI)*strideWeight,across)*foot[i].rotation;
                }
            }
            static void Solve(Transform a,Transform b,Transform c,Vector3 end,Vector3 bend)
            {
                float l1=Vector3.Distance(a.position,b.position),l2=Vector3.Distance(b.position,c.position);
                Vector3 ab=end-a.position;
                if(l1<=.0001f || l2<=.0001f || ab.sqrMagnitude<.000001f)return;
                var axis=ab.normalized;
                float dist=Mathf.Clamp(ab.magnitude,Mathf.Abs(l1-l2)+.00001f,l1+l2-.00001f);
                var plane=Vector3.ProjectOnPlane(bend,axis);
                if(plane.sqrMagnitude<.000001f)plane=Vector3.ProjectOnPlane(Vector3.right,axis);
                float along=(l1*l1-l2*l2+dist*dist)/(2*dist);
                var elbow=a.position+axis*along+plane.normalized*Mathf.Sqrt(Mathf.Max(0,l1*l1-along*along));
                a.rotation=Quaternion.FromToRotation(b.position-a.position,elbow-a.position)*a.rotation;
                b.rotation=Quaternion.FromToRotation(c.position-b.position,(a.position+axis*dist)-b.position)*b.rotation;
            }
            public void PlantWalkingFoot(int side,Vector3 ground,Vector3 forward,float phase,float amount)
            {
                if(!thigh[side]||!shin[side]||!foot[side])return;
                const float stride=1.05f,stance=.54f;
                float p=Mathf.Repeat(phase+(side==0?0:.5f),1);
                float swing=Mathf.InverseLerp(stance,1,p);
                float foreAft=p<=stance?(.5f*stance-p)*stride:Mathf.Lerp(-.5f*stance,.5f*stance,Mathf.SmoothStep(0,1,swing))*stride;
                var neutral=Root.TransformPoint(footBind[side]);
                var target=neutral+forward*(foreAft*amount);
                // Probe the heel and the toe at the upcoming footfall, after the gait
                // has moved the ankle forward. The instep can be over the soil while
                // the toe is already on the higher first board of the bridge.
                float support=float.NegativeInfinity;
                for(int end=0;end<3;end++){
                    var probe=target+forward*(end==0?-.065f:end==1?.035f:.142f);
                    probe.y=ground.y+.32f;
                    if(Physics.Raycast(probe,Vector3.down,out var hit,.70f,Physics.AllLayers,QueryTriggerInteraction.Ignore)
                        && hit.normal.y>.60f && !(hit.collider is CharacterController))
                        support=Mathf.Max(support,hit.point.y);
                }
                if(float.IsNegativeInfinity(support))support=ground.y;
                target.y=support+(neutral.y-Root.position.y)+amount*.082f*Mathf.Sin(Mathf.PI*swing);
                Solve(thigh[side],shin[side],foot[side],target,forward);
                float roll=amount*(p<stance?Mathf.Lerp(-6f,9f,Mathf.Clamp01((p-.37f)/.17f)):Mathf.Lerp(9f,-6f,swing));
                foot[side].rotation=Quaternion.AngleAxis(roll,Vector3.Cross(Vector3.up,forward))*Root.rotation*footRest[side];
            }
            public void RelaxArm(int side,float swing)
            {
                if(arms[side]==null)return;
                Vector3 outwards=(upper[side].position-upper[1-side].position).normalized;
                var reach=Vector3.Distance(upper[side].position,fore[side].position)+Vector3.Distance(fore[side].position,hand[side].position);
                var wrist=upper[side].position+Vector3.down*(reach*.958f)+outwards*.044f+Facing*(.024f+.093f*swing);
                var along=Vector3.down+Facing*(.12f+.10f*swing)-outwards*.08f;
                arms[side].PlaceWrist(wrist,along,-outwards,-Facing*.92f+outwards*.18f);
                CloseWorkingFingers(side,.27f,0);
            }
            public void RestAtSide(int side,float forwardReach,float lift)
            {
                if(!Good(side))return;
                var outwards=(Shoulder(side)-Shoulder(1-side)).normalized;
                float reach=Vector3.Distance(upper[side].position,fore[side].position)+Vector3.Distance(fore[side].position,hand[side].position);
                var wrist=Shoulder(side)-Vector3.up*(reach*.91f-lift)+outwards*.060f+Facing*forwardReach;
                var along=(Vector3.down+Facing*.23f-outwards*.11f).normalized;
                arms[side].PlaceWrist(wrist,along,(-outwards+Facing*.19f).normalized,-Facing*.59f+outwards*.34f);
                CloseWorkingFingers(side,.30f,0);
            }

            public void Address(Vector3 target,float turn,float incline)
            {
                if(!spine)return;
                spine.localRotation=spineRest;
                var forward=Facing;
                var toward=Vector3.ProjectOnPlane(target-spine.position,Vector3.up);
                float angle=toward.sqrMagnitude>.0001f?Mathf.Clamp(Vector3.SignedAngle(forward,toward,Vector3.up),-18f,18f)*turn:0;
                spine.rotation=Quaternion.AngleAxis(angle,Vector3.up)*Quaternion.AngleAxis(incline,Vector3.Cross(Vector3.up,forward))*spine.rotation;
            }
            public void RestByKnee(int side,float seated)
            {
                RelaxArm(side,0);
                // Follow the outside of each knee. Resting the arms straight down
                // at seated hip height sends the long distal fingers into the slats.
                var outward=Vector3.ProjectOnPlane(Shoulder(side)-Shoulder(1-side),Vector3.up).normalized;
                var resting=Knuckle(side);
                var target=Shoulder(side)-Vector3.up*.440f+Facing*.156f+outward*.086f;
                var aim=Vector3.Slerp((resting-Wrist(side)).normalized,Facing*.88f+Vector3.down*.39f,seated);
                var palm=Vector3.Slerp(PalmNormal(side),-outward*.46f+Vector3.down*.89f,seated);
                target=Vector3.Lerp(resting,target,seated);
                Grip(side,target,aim,.20f,palm);
                var kneeNormal=(Vector3.up*.74f+outward*.67f).normalized;
                if(RegisteredSkin && RegisteredSkin.PrepareKnee(Knuckle(side),kneeNormal,Facing)){
                    float settle=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.65f,.95f,seated));
                    for(int pass=0;pass<5;pass++){
                        float delta=RegisteredSkin.KneeContact(side,settle);
                        // Clear a fold as soon as the hand approaches it. Only
                        // close a positive air gap when the body takes its seat.
                        if(delta<0)delta*=settle;
                        if(Mathf.Abs(delta)<.00025f)break;
                        target+=kneeNormal*delta;
                        Grip(side,target,aim,.20f,palm);
                    }
                }
            }
            public void Grip(int side,Vector3 contact,Vector3 aim,float closed)
            {
                if(arms[side]==null)return;
                Grip(side,contact,aim,closed,(upper[1-side].position-upper[side].position).normalized);
            }
            public void LiftClearOfKnee(int side,float settled=0)
            {
                var outward=Vector3.ProjectOnPlane(Shoulder(side)-Shoulder(1-side),Vector3.up).normalized;
                var normal=(Vector3.up*.74f+outward*.67f).normalized;
                var target=Knuckle(side);
                if(!RegisteredSkin || !RegisteredSkin.PrepareKnee(target,normal,Facing))return;
                var along=(target-Wrist(side)).normalized;
                var palm=PalmNormal(side);
                for(int i=0;i<5;i++){
                    float lift=RegisteredSkin.KneeContact(side,settled);
                    if(lift<.00025f)break;
                    target+=normal*lift;
                    arms[side].Place(target,along,palm,Vector3.down*.55f+outward*.64f-Facing*.21f);
                }
            }
            public void Grip(int side,Vector3 contact,Vector3 aim,float closed,Vector3 palmNormal,float elbowLift=0)
            {
                if(arms[side]==null)return;
                var outwards=(upper[side].position-upper[1-side].position).normalized;
                arms[side].Place(contact,aim,palmNormal,Vector3.down*(.55f-elbowLift)+outwards*.64f-Facing*.21f);
                CloseWorkingFingers(side,closed,0);
            }
            public void ClearWorktop(int side,Bounds boards,Vector3 cup,Vector3 radial,float cuffMargin=.005f,float elbowLift=0){
                if(!RegisteredSkin || !Good(side))return;
                var away=(upper[side].position-upper[1-side].position).normalized;
                var contact=Knuckle(side);
                var aim=(contact-Wrist(side)).normalized;
                var normal=PalmNormal(side);
                for(int i=0;i<8;i++){
                    float rise=RegisteredSkin.WorktopLift(side,boards,cuffMargin);
                    float wall=Mathf.Max(0,RegisteredSkin.KyotoCupWall(side,cup,radial));
                    if(rise<.00025f && wall<.00025f)break;
                    contact+=Vector3.up*rise+radial*wall;
                    arms[side].Place(contact,aim,normal,Vector3.down*(.55f-elbowLift)+away*.64f-Facing*.21f);
                }
            }
            public void ReceiveAt(int side,Vector3 centre,Vector3 from,float progress,bool underneath,
                Vector3 initialAim=default,Vector3 initialNormal=default,bool seatOnWall=false)
            {
                if(!Good(side))return;
                var outside=(upper[side].position-upper[1-side].position).normalized;
                // The foot is 56 mm across and the rim 112 mm. One palm supports
                // the foot. The other follows the circumference below the rim.
                var seat=centre+outside*(underneath?.029f:.064f)+Vector3.up*(underneath?-.010f:.026f)-Facing*(underneath?.034f:.028f);
                var bearing=Vector3.Lerp(from,seat,progress);
                var direction=(outside*(underneath?-.30f:.46f)+Facing*.89f+Vector3.up*(underneath?-.16f:.04f)).normalized;
                var surface=underneath?Vector3.up:(-outside*.88f+Facing*.48f).normalized;
                if(initialAim.sqrMagnitude>.01f)direction=Vector3.Slerp(initialAim,direction,progress);
                if(initialNormal.sqrMagnitude>.01f)surface=Vector3.Slerp(initialNormal,surface,progress);
                Grip(side,bearing,direction,progress*.5f,surface);
                CloseWorkingFingers(side,progress*(underneath?.22f:.64f),.26f);
                if(RegisteredSkin && progress>.025f){
                    var outward=Vector3.ProjectOnPlane(outside-Facing*.20f,Vector3.up).normalized;
                    // The receiving bowl's rim is 112 mm across. Resolve the posed
                    // fingertips against its flared outside, after their curl is applied.
                    for(int retry=0;retry<3;retry++){
                        float inside=RegisteredSkin.Outside(side,centre+Vector3.up*.014f,Vector3.up*.052f,
                            Vector3.right*.051f,Vector3.forward*.051f,outward);
                        if(inside<.0002f)break;
                        bearing+=outward*Mathf.Min(.042f,inside+.0014f);
                        Grip(side,bearing,direction,progress*.5f,surface);
                        CloseWorkingFingers(side,progress*(underneath?.22f:.64f),.26f);
                    }
                    if(seatOnWall && !underneath && progress>.86f){
                        for(int retry=0;retry<4;retry++){
                            float shift=RegisteredSkin.KyotoCupWall(side,centre,outward);
                            if(Mathf.Abs(shift)<.0003f)break;
                            bearing+=outward*(shift*Mathf.InverseLerp(.86f,1f,progress));
                            Grip(side,bearing,direction,progress*.5f,surface);
                            CloseWorkingFingers(side,progress*.64f,.26f);
                        }
                    }
                }
            }
            public void Cup(Vector3 centre,Vector3[] from=null,float progress=1f,bool seatOnWall=false)
            {
                for(int i=0;i<2;i++)if(Good(i))
                    ReceiveAt(i,centre,from!=null?from[i]:Knuckle(i),progress,i==0,seatOnWall:seatOnWall);
            }
            public void ReleaseBowl(Vector3 centre,float progress)
            {
                for(int i=0;i<2;i++)RelaxArm(i,0);
                for(int i=0;i<2;i++)
                    ReceiveAt(i,centre,Knuckle(i),1f-progress,i==0,(Knuckle(i)-Wrist(i)).normalized,PalmNormal(i));
            }
        }
        public void BindService(Transform station)
        {
            if(station==null||bound||poet==null||porter==null)return;
            table=station;
            loadBindRotation=yoke.localRotation;stoolBindRotation=stool.localRotation;
            var bamboo=yoke.GetComponentsInChildren<MeshFilter>(true).First(m=>m.name.StartsWith("Shoulder pole",System.StringComparison.OrdinalIgnoreCase));
            poleMesh=bamboo.transform;
            var limits=bamboo.sharedMesh.bounds;
            poleCentre=limits.center;
            // The FBX root can scale by 100 and rotate around X. Measure its actual
            // long dimension in object space, then evaluate contacts in world metres.
            var extent=limits.extents;
            poleHalf=extent.x>extent.y && extent.x>extent.z ? Vector3.right*extent.x :
                extent.y>extent.z ? Vector3.up*extent.y : Vector3.forward*extent.z;
            bowls[0]=Part(station,"CupA");bowls[1]=Part(station,"CupB");
            if(!bowls[0]||!bowls[1])return;
            for(int i=0;i<2;i++){home[i]=bowls[i].localPosition;homeRotation[i]=bowls[i].localRotation;}
            poetRig=new Figure(poet);porterRig=new Figure(porter);hostRig=new Figure(station);
            hostSkeleton=hostRig.hips.parent;
            hostSkeletonHome=hostSkeleton.localPosition;
            var clip=Resources.Load<TextAsset>("Performances/KyotoPorterLoad");
            if(!clip)throw new MissingReferenceException("The Kyoto porter's authored load transfer is missing.");
            loadStudy=JsonUtility.FromJson<LoadStudy>(clip.text);
            if(loadStudy?.samples==null||loadStudy.samples.Length<2)throw new System.InvalidOperationException("Kyoto shoulder study has no motion samples.");
            poetRig.Face(transform.TransformDirection(new Vector3(.73f,0,-.58f)));
            porterRig.Face(transform.TransformDirection(new Vector3(-.71f,0,-.60f)));
            var args=System.Environment.GetCommandLineArgs();
            int trace=System.Array.IndexOf(args,"-journey-joints");
            if(trace>=0 && trace+1<args.Length && System.IO.Path.IsPathRooted(args[trace+1]))
            {
                System.IO.Directory.CreateDirectory(args[trace+1]);
                poleSkin=new PoleHandSurvey(args[trace+1]);
                var path=System.IO.Path.Combine(args[trace+1],"kyoto-pole.tsv");
                bool header=!System.IO.File.Exists(path);
                poleTrace=new System.IO.StreamWriter(new System.IO.FileStream(path,System.IO.FileMode.Append,
                    System.IO.FileAccess.Write,System.IO.FileShare.ReadWrite));
                if(header)poleTrace.WriteLine("frame\ttime_s\tnode\tactor\tgrip_weight\twrist_y_minus_bar_y_m\tmiddle_MCP_surface_m\tnearest_finger_bone_surface_m\tthumb_joint_surface_m");
            }
            bound=true;
        }
        Vector3 W(Vector3 local)=>transform.TransformPoint(local);
        Vector3 Rest(int i)=>bowls[i].parent.TransformPoint(home[i]);
        Vector3 Held(bool isPoet){
            var person=isPoet?poetRig:porterRig;
            var point=person.ReceivingPoint+person.Facing*.048f;
            // A seated guest takes the bowl below the jaw; the serving board only
            // constrains the bowl while it is above the board.
            point.y=Mathf.Min(point.y,person.head.position.y-.145f);
            return point;
        }
        readonly Vector3 benchPlace=new Vector3(-.87f,0,-.45f);
        readonly Vector3 porterSeatOffset=new Vector3(-.06f,0,-.06f);
        readonly Vector3 poetSeatOffset=new Vector3(-.075f,0,-.075f);
        static readonly Vector3 porterSeatFacing=Quaternion.AngleAxis(34,Vector3.up)*new Vector3(.98f,0,.22f).normalized;
        readonly Vector3 turnedPlace=new Vector3(-.74f,0,-.65f);
        static readonly Vector3 clearForFirstGuest=new Vector3(-1.12f,0,.56f);
        Vector3 SeatedFeet(bool turned)=>(turned?turnedPlace:benchPlace);
        Vector3 SeatCentre(bool turned){
            var along=(turned?new Vector3(.90f,0,.44f):new Vector3(.98f,0,.22f)).normalized;
            var centre=SeatedFeet(turned)-along*.15f;
            if(!turned)return centre+Vector3.forward*.075f;
            return activeStory?.Mark("support")=="stool"?centre+poetSeatOffset+Vector3.right*.075f:centre;
        }
        Quaternion SeatRotation(bool turned)=>Quaternion.Euler(0,turned?
            (activeStory?.Mark("support")=="stool"?67f:47f):-56f,0);
        void TakeSeat(Figure figure,bool turned,float amount)
        {
            bool porterOnStool=!turned && figure==porterRig && activeStory?.Mark("support")=="stool";
            bool poetOnStool=turned && figure==poetRig && activeStory?.Mark("support")=="stool";
            var place=SeatedFeet(turned)+(porterOnStool?porterSeatOffset:poetOnStool?poetSeatOffset:Vector3.zero);
            figure.Face(transform.TransformDirection(turned?new Vector3(.90f,0,.44f):porterOnStool?porterSeatFacing:new Vector3(.98f,0,.22f)));
            // Leave room for the thickness of the thigh and the folded hem over the seat.
            figure.Sit(place,amount*(.307f/.43f));
        }
        // The front left edge of the service board is within reach from the first stool.
        Vector3 SetDown(bool isPoet)=>W(new Vector3(isPoet?-.39f:-.36f,.843f,-.13f));
        Vector3 FirstBowlRest(bool poetFirst)=>!poetFirst && activeStory.Mark("support")=="stool"?
            W(new Vector3(-.585f,.840f,-.155f)):SetDown(poetFirst);
        Bounds BoardBounds(){
            var boards=Part(table,"CedarPlank0").GetComponent<Renderer>().bounds;
            boards.Encapsulate(Part(table,"CedarPlank1").GetComponent<Renderer>().bounds);
            boards.Encapsulate(Part(table,"CedarPlank2").GetComponent<Renderer>().bounds);
            return boards;
        }
        Vector3 WaitingPlace(bool isPoet)=>isPoet?new Vector3(1.42f,0,-.69f):new Vector3(1.28f,0,-.58f);
        void SupportPole(Figure person)
        {
            if(!carriedPole || poleBearer!=person)
            {
                carryingFacing=person.Facing;
                carryingRotation=RotationForShoulder(person);
            }
            poleBearer=person;
            carriedPole=true;
            person.BearLoad();
            MoveCarriedPole(person);
            SteadyPole(person);
        }
        Quaternion RotationForShoulder(Figure person)
        {
            var level=yoke.parent.rotation*loadBindRotation;
            var rail=level*(Quaternion.Inverse(yoke.rotation)*RailAxis);
            var front=Vector3.Dot(rail,person.Facing)<0?-rail:rail;
            float yaw=Vector3.SignedAngle(front,person.Facing,Vector3.up);
            // Leave a forward part in the carrier's reach when approaching from
            // either side of the table. The hampers remain on opposite rail ends.
            return Quaternion.AngleAxis(Mathf.Sign(yaw)*Mathf.Max(0,Mathf.Abs(yaw)-44),Vector3.up)*level;
        }
        void MoveCarriedPole(Figure person)
        {
            float yaw=Vector3.SignedAngle(carryingFacing,person.Facing,Vector3.up);
            yoke.position=person.PoleShoulder;
            yoke.rotation=Quaternion.AngleAxis(yaw,Vector3.up)*carryingRotation;
        }
        void SteadyPole(Figure person)
        {
            if(person==porterRig && activeStory && activeStory.CurrentNodeId=="kyotoGuests"){
                PlacePorterPoleGrip(0,0,0);
                return;
            }
            HoldPole(person,person.Knuckle(1),1);
        }
        Vector3 RailAxis=>(poleMesh.TransformPoint(poleCentre+poleHalf)-poleMesh.TransformPoint(poleCentre-poleHalf)).normalized;
        Vector3 RailPoint(float distance)
        {
            // The authored parabolic bow drops 60 mm at the two 0.8 m ends.
            return yoke.position+RailAxis*distance-yoke.up*(.060f*distance*distance/(.8f*.8f));
        }
        static Vector3 OutsideCoat(Figure person,Vector3 point)
        {
            var right=person.Shoulder(1);var left=person.Shoulder(0);
            var side=Vector3.ProjectOnPlane(right-left,Vector3.up).normalized;
            var shoulders=(right+left)*.5f;
            var spine=Vector3.Lerp(person.hips.position,shoulders,Mathf.InverseLerp(person.hips.position.y,shoulders.y,point.y));
            float front=Vector3.Dot(point-spine,person.Facing);
            float horizontal=Vector3.Dot(point-spine,side);
            float width=Vector3.Distance(left,right)*.5f+.047f;
            float frontRadius=.22f;
            float u=Mathf.Clamp01(front/frontRadius);
            float minimum=width*Mathf.Sqrt(1-u*u)-.45f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(.20f,.30f,front));
            return point+side*Mathf.Max(0,minimum-horizontal);
        }
        float HoldPole(Figure person,Vector3 resting,float contact,bool receiving=false)
        {
            var outward=(person.Shoulder(1)-person.Shoulder(0)).normalized;
            var axis=RailAxis;
            float forwardEnd=Vector3.Dot(axis,person.Facing);
            float sign=Mathf.Abs(forwardEnd)>.15f?Mathf.Sign(forwardEnd):Mathf.Sign(Vector3.Dot(axis,outward));
            var ideal=person.Shoulder(1)+person.Facing*.245f+outward*.065f;
            float projected=Vector3.Dot(ideal-yoke.position,axis);
            float forwardGrip=Mathf.Clamp(projected*sign,.17f,.55f)*sign;
            // As the rail travels to the stool or the next bearer, let this hand
            // use the reachable part of the physical rail, on either side of centre.
            float atShoulder=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.045f,.24f,Vector3.Distance(yoke.position,person.PoleShoulder)));
            float slide=Mathf.Lerp(Mathf.Clamp(projected,-.66f,.66f),forwardGrip,atShoulder);
            if(receiving){
                // Slide the intended grip along the real bamboo towards the
                // receiving arm's working side while it crosses the gap.
                for(int i=0;i<2;i++){
                    var p=RailPoint(slide);
                    slide=Mathf.Clamp(slide+Vector3.Dot(OutsideCoat(person,p)-p,axis),-.67f,.67f);
                }
            }
            var bar=RailPoint(slide);
            var outside=Vector3.ProjectOnPlane(outward+person.Facing*.32f,axis).normalized;
            var tangent=(Vector3.up*.93f+outside*.20f).normalized;
            var target=bar+outside*.037f-Vector3.up*.018f;
            if(receiving){
                float reach=Vector3.Distance(target,person.Shoulder(1));
                float blocked=Vector3.Distance(target,OutsideCoat(person,target));
                contact*=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.43f,.57f,reach));
                contact*=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.006f,.075f,blocked));
            }
            if(person==poleBearer)bearingContact=contact;
            var free=Vector3.Lerp(resting,target,contact)+outward*(.075f*Mathf.Sin(Mathf.PI*contact));
            if(receiving)free=OutsideCoat(person,free);
            var skin=person.RegisteredSkin;
            float offset=person.PoleOffset;
            float engage=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.65f,1,contact));
            Vector3 pad=bar;float thumbGap=float.PositiveInfinity;
            for(int pass=0;pass<3;pass++)
            {
                person.Grip(1,free+outside*(offset*engage),tangent,.87f*contact,-outside);
                if(!skin||engage<=0)break;
                float correction=skin.PoleClearance(yoke.position,axis,yoke.up,outside,bar,out pad,out thumbGap);
                if(pass==2 || Mathf.Abs(correction)<.0009f)break;
                float next=Mathf.Clamp(offset+correction,-.012f,.054f);
                if(Mathf.Abs(next-offset)<.0005f)break;
                offset=next;
            }
            person.PoleOffset=offset;
            var thumb=person.Digit(1,"Thumb2");
            if(thumb){
                var closest=RailPoint(Mathf.Clamp(Vector3.Dot(thumb.position-yoke.position,axis),-.8f,.8f));
                var thumbPad=closest-outside*.017f+Vector3.up*.013f;
                person.OpposeThumb(1,thumbPad,contact);
            }
            if(skin && engage>.88f){
                for(int i=0;i<2;i++){
                    skin.PoleClearance(yoke.position,axis,yoke.up,outside,bar,out pad,out thumbGap);
                    if(float.IsInfinity(thumbGap)||Mathf.Abs(thumbGap-.0015f)<.002f)break;
                    var centre=RailPoint(Mathf.Clamp(Vector3.Dot(pad-yoke.position,axis),-.8f,.8f));
                    var normal=Vector3.ProjectOnPlane(pad-centre,axis).normalized;
                    if(normal.sqrMagnitude<.01f)normal=-outside;
                    person.SetThumbPad(1,pad,pad-normal*Mathf.Clamp(thumbGap-.0015f,-.024f,.035f));
                }
            }
            return contact;
        }
        void LateUpdate()
        {
            if(bound && activeStory && !activeStory.Busy && activeStory.Current?.room=="kyoto"
                && string.IsNullOrEmpty(activeStory.State.holding))AttendAtStall();
            // The holder can remain in frame for a full conversation after the
            // timed approach ends. Keep the hand supporting the rail throughout.
            if(carriedPole && poleBearer!=null && poleBearer.Root.gameObject.activeInHierarchy)
            {MoveCarriedPole(poleBearer);SteadyPole(poleBearer);}
            if(poleTrace==null||poleBearer==null||!activeStory||!poleBearer.Root.gameObject.activeInHierarchy)return;
            var actor=poleBearer;
            poleSkin.Sample(actor,activeStory.CurrentNodeId,bearingContact,yoke.position,RailAxis,yoke.up);
            Vector3 Closest(Vector3 p)=>RailPoint(Mathf.Clamp(Vector3.Dot(p-yoke.position,RailAxis),-.8f,.8f));
            float Surface(Vector3 p)=>Vector3.Distance(p,Closest(p))-.022f;
            var knuckle=actor.Knuckle(1);
            float nearest=float.MaxValue;
            foreach(string joint in poleDigits)
            {
                var p=actor.Digit(1,joint);
                if(p)nearest=Mathf.Min(nearest,Mathf.Abs(Surface(p.position)));
            }
            var thumbJoint=actor.Digit(1,"Thumb2");
            poleTrace.WriteLine(System.FormattableString.Invariant(
                $"{Time.frameCount}\t{Time.realtimeSinceStartup:F4}\t{activeStory.CurrentNodeId}\t{actor.Root.name}\t{bearingContact:F3}\t{actor.Wrist(1).y-Closest(knuckle).y:F4}\t{Surface(knuckle):F4}\t{nearest:F4}\t{(thumbJoint?Surface(thumbJoint.position):float.NaN):F4}"));
        }
        static readonly string[] poleDigits={"Index1","Index2","Index3","Middle1","Middle2","Middle3","Ring2","Ring3","Little2","Little3"};
        void OnDestroy(){poleTrace?.Dispose();poleSkin?.Dispose();}
        void ShiftUnderPole(Figure person,float time,float weight){
            var keys=loadStudy.samples;float u=Mathf.Clamp01(time)*(keys.Length-1);
            int i=Mathf.Min((int)u,keys.Length-2);float k=u-i;
            var a=keys[i];var b=keys[i+1];
            person.ShiftWeight(Mathf.Lerp(a.lateral,b.lateral,k)*weight,Mathf.Lerp(a.forward,b.forward,k)*weight,
                Mathf.Lerp(a.drop,b.drop,k)*weight,Mathf.Lerp(a.turn,b.turn,k)*weight);
            person.LiftPoleShoulder(Mathf.Lerp(a.shoulder,b.shoulder,k)*weight);
        }
        IEnumerator PassPole(Figure from,Figure to,JourneyRuntime runtime)
        {
            carriedPole=false;
            var nextRotation=Quaternion.Inverse(yoke.parent.rotation)*RotationForShoulder(to);
            var a=yoke.position;var b=to.PoleShoulder;var rotation=yoke.localRotation;
            from.RememberFeet();to.RememberFeet();
            var giverHand=from.Knuckle(1);var receivingHand=to.Knuckle(1);
            var outwards=(to.Shoulder(1)-to.Shoulder(0)).normalized;
            float accepted=0;
            yield return Motion(1.27f,t=>{
                float ready=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.02f,.44f,t));
                float join=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.35f,.78f,t));
                float transfer=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.24f,.82f,t));
                float off=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.75f,1,t));
                float brace=Mathf.Sin(Mathf.PI*transfer);
                ShiftUnderPole(from,t,1f);
                ShiftUnderPole(to,Mathf.Clamp01((t-.18f)/.82f),.56f);
                yoke.position=Vector3.Lerp(a,b,transfer)+Vector3.up*.029f*brace;
                yoke.localRotation=Quaternion.Slerp(rotation,nextRotation,transfer)*Quaternion.AngleAxis(3.3f*brace,Vector3.forward);
                // Lift from the right hip into a waiting position in front of
                // the right shoulder. The bar has to enter that reachable space
                // before the fingers close; the first bearer keeps supporting it.
                var waiting=to.Shoulder(1)+outwards*.079f+to.Facing*.22f-Vector3.up*.14f;
                var loose=Vector3.Lerp(receivingHand,waiting,ready);
                float grasp=HoldPole(to,loose,join,true);
                accepted=Mathf.Max(accepted,Mathf.SmoothStep(0,1,Mathf.InverseLerp(.78f,.98f,grasp)));
                HoldPole(from,giverHand,1-off*accepted);
                from.Look(yoke.position,.65f*(1-off));to.Look(yoke.position,.83f*join);
            },runtime);
            SupportPole(to);
        }
        void LoadAt(float lower)
        {
            yoke.localPosition=stoolUnder+new Vector3(0,Mathf.Lerp(1.353f,1.282f,lower),.66f);
            yoke.localRotation=Quaternion.AngleAxis(90,Vector3.up)*loadBindRotation;
        }
        void ParkProps()
        {
            poleBearer=null;
            carriedPole=false;
            stool.localPosition=stoolStart;stool.localRotation=stoolBindRotation;LoadAt(0);
            album.localPosition=new Vector3(-.37f,.844f,.04f);
            pebble.localPosition=album.localPosition+new Vector3(-.06f,.025f,.035f);
            if(guestSeat){guestSeat.localPosition=SeatCentre(false);guestSeat.localRotation=SeatRotation(false);}
        }
        static bool Reception(string n)=>n=="kyotoGuests"||n=="kyotoFirst"||n=="kyotoSecond"||n=="kyotoBook"||n=="kyotoVerse"||n=="kyotoPack"||n=="kyotoRevisitEnd";
        void AttendAtStall()
        {
            string beat=activeStory.CurrentNodeId;
            if(waitingBeat!=beat){waitingBeat=beat;waitingSeconds=0;}
            waitingSeconds+=Time.deltaTime;
            float Answer(float start,float length)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(start,start+length,waitingSeconds));
            if(!Reception(beat)){
                // The seller checks the next utensil before looking up to explain it.
                var work=beat=="kyotoReady"||beat=="kyotoPoured"?bowls[0].position:table.position+Vector3.up*.85f;
                var visitor=hostRig.head.position+hostRig.Facing*1.3f-Vector3.up*.19f;
                float lookUp=Answer(1.05f,.80f)*(1-Answer(3.25f,1.2f));
                hostRig.Look(Vector3.Lerp(work,visitor,lookUp),.83f);
                return;
            }
            bool poetFirst=activeStory.Mark("invited")=="poet";
            bool aboutPaper=beat=="kyotoBook"||beat=="kyotoVerse";
            bool first=beat=="kyotoFirst";
            var speaker=beat=="kyotoGuests"?(activeStory.Mark("stall")=="eaves"?poetRig:porterRig):
                aboutPaper||((first&&poetFirst)||(!first&&!poetFirst))?poetRig:porterRig;
            var listener=speaker==poetRig?porterRig:poetRig;
            var objectOfInterest=aboutPaper?album.position:beat=="kyotoGuests"?stool.position+Vector3.up*.44f:bowls[first?0:1].position;
            float towardObject=Answer(.80f,.65f)*(1-Answer(2.3f,.93f));
            float reply=Answer(.45f,.83f);
            speaker.Look(Vector3.Lerp(hostRig.head.position,objectOfInterest,towardObject),.89f);
            listener.Look(Vector3.Lerp(objectOfInterest,speaker.head.position,reply),.76f);
            hostRig.Look(Vector3.Lerp(speaker.head.position,objectOfInterest,towardObject*.72f),.87f);
            if(beat=="kyotoGuests"){
                // The poet notices the carrier and yields the place. The album is still on the bench.
                float notice=Answer(.48f,.65f)*(1-Answer(1.86f,.76f));
                poetRig.Address(porterRig.head.position,.48f,1.5f+3.8f*notice);
                poetRig.RestAtSide(0,.097f+.086f*notice,.043f+.055f*notice);
                poetRig.RestAtSide(1,.06f,.016f);
                poetRig.Look(Vector3.Lerp(porterRig.head.position,stool.position+Vector3.up*.42f,notice),.87f);
            }
        }
        public void Restore(JourneyRuntime runtime)
        {
            if(!bound)return;
            activeStory=runtime;
            var n=runtime.CurrentNodeId;
            bool active=Reception(n);
            hostSkeleton.localPosition=hostSkeletonHome+(active?hostSkeleton.parent.InverseTransformVector(transform.forward*.14f):Vector3.zero);
            poet.gameObject.SetActive(active);porter.gameObject.SetActive(active);
            yoke.gameObject.SetActive(active);stool.gameObject.SetActive(active);
            album.gameObject.SetActive(active);pebble.gameObject.SetActive(active);
            if(guestSeat)guestSeat.gameObject.SetActive(active);
            poetRig.Neutral();porterRig.Neutral();poetRig.Place(poetRig.basePosition,0);porterRig.Place(porterRig.basePosition,0);
            poetRig.Face(transform.TransformDirection(new Vector3(.83f,0,-.28f)));
            porterRig.Face(transform.TransformDirection(new Vector3(-.89f,0,-.31f)));
            for(int i=0;i<2;i++){
                poetRig.RelaxArm(i,0);porterRig.RelaxArm(i,0);
                bowls[i].localPosition=home[i];bowls[i].localRotation=homeRotation[i];
            }
            ParkProps();
            if(!active)return;
            bool first=runtime.Mark("invited")=="poet";
            if(runtime.Mark("support")=="stool"){
                stool.localPosition=stoolUnder;LoadAt(1);
            }
            if(n=="kyotoGuests"){
                // The loaded hampers clear the seller's clothes; the poet waits
                // behind the short end with his own sleeve clear of the boards.
                porterRig.Place(porterRig.basePosition+Vector3.right*.40f,0);
                poetRig.Place(poetRig.basePosition+Vector3.left*.20f,0);
                poetRig.RestAtSide(0,.097f,.043f);
                poetRig.RestAtSide(1,.06f,.016f);
                SupportPole(porterRig);return;
            }
            bool second=runtime.Mark("nextInvited")=="true";
            if(second) {
                if(guestSeat){guestSeat.localPosition=SeatCentre(true);guestSeat.localRotation=SeatRotation(true);}
                TakeSeat(first?porterRig:poetRig,true,.43f);
                (first?poetRig:porterRig).Place(WaitingPlace(first),0);
                bowls[0].position=FirstBowlRest(first);bowls[1].position=Held(!first);
                (first?porterRig:poetRig).Cup(bowls[1].position,seatOnWall:!first && runtime.Mark("support")=="stool");
                if(first)SupportPole(poetRig);
                else if(runtime.Mark("support")=="hands")SupportPole(porterRig);
            } else {
                TakeSeat(first?poetRig:porterRig,false,.43f);
                if(first)porterRig.Place(new Vector3(1.15f,0,.48f),0);
                else poetRig.Place(clearForFirstGuest,0);
                bowls[0].position=Held(first);
                (first?poetRig:porterRig).Cup(bowls[0].position,seatOnWall:!first && runtime.Mark("support")=="stool");
                if(first)SupportPole(porterRig);
                else if(runtime.Mark("support")=="hands")SupportPole(hostRig);
            }
        }
        IEnumerator Motion(float duration,System.Action<float> change,JourneyRuntime story)
        {
            float time=0;
            while(time<duration)
            {
                if(!story.Paused)time+=Time.deltaTime;
                float t=Mathf.Clamp01(time/duration);
                change(t*t*(3-2*t));yield return null;
            }
        }
        IEnumerator Serve(int index,bool isPoet,JourneyRuntime runtime)
        {
            var bowl=bowls[index];var start=bowl.position;var end=Held(isPoet);
            var receiver=isPoet?poetRig:porterRig;
            int servingHand=poleBearer==hostRig?0:hostRig.NearHand(end);
            var offered=hostRig.Knuckle(servingHand);
            var ready=new[]{receiver.Knuckle(0),receiver.Knuckle(1)};
            var readyAim=new[]{(ready[0]-receiver.Wrist(0)).normalized,(ready[1]-receiver.Wrist(1)).normalized};
            var readyNormal=new[]{receiver.PalmNormal(0),receiver.PalmNormal(1)};
            var outward=Vector3.ProjectOnPlane(hostRig.Facing,Vector3.up).normalized;
            var hostSide=(hostRig.Wrist(servingHand)-hostRig.Wrist(1-servingHand));
            hostSide=Vector3.Cross(Vector3.up,outward)*Mathf.Sign(Vector3.Dot(hostSide,Vector3.Cross(Vector3.up,outward)));
            var servingOffset=-outward*.043f+hostSide*.031f+Vector3.up*.024f;
            var cupAim=(hostSide*.78f+outward*.61f).normalized;
            var cupNormal=(outward*.79f-hostSide*.52f+Vector3.up*.22f).normalized;
            var offerAim=(offered-hostRig.Wrist(servingHand)).normalized;
            var offerNormal=hostRig.PalmNormal(servingHand);
            receiver.RememberFeet();
            // Settle on the stool and look at the bowl before either receiving hand arrives.
            yield return Motion(.56f,t=>{
                float approach=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.21f,.96f,t));
                receiver.ShiftWeight(.009f*t,.011f*t,.008f*t,-2.6f*t);
                hostRig.Look(start,.76f*t);receiver.Look(start,Mathf.Clamp01(1.8f*t));
                hostRig.Grip(servingHand,Vector3.Lerp(offered,start+servingOffset,approach),Vector3.Slerp(offerAim,cupAim,approach),
                    .66f*approach,Vector3.Slerp(offerNormal,cupNormal,approach));
                hostRig.CloseWorkingFingers(servingHand,.57f*approach,.45f);
            },runtime);
            yield return Motion(1.22f,t=>{
                float glide=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.08f,.92f,t));
                float lead=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.21f,.84f,t));
                float guide=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.46f,.98f,t));
                var p=Vector3.Lerp(start,end,glide)+Vector3.up*.046f*Mathf.Sin(t*Mathf.PI);
                bowl.position=p;
                receiver.ShiftWeight(.009f+.017f*guide,.011f+.012f*lead,.008f+.008f*guide,-2.6f-2f*lead);
                hostRig.Grip(servingHand,p+servingOffset,cupAim,.66f,cupNormal);
                hostRig.CloseWorkingFingers(servingHand,.57f,.45f);
                receiver.ReceiveAt(0,p,ready[0],lead,true,readyAim[0],readyNormal[0]);
                receiver.ReceiveAt(1,p,ready[1],guide,false,readyAim[1],readyNormal[1]);
                receiver.Look(p,.92f);hostRig.Look(p,.78f);
            },runtime);
            yield return Motion(.69f,t=>{
                float open=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.11f,.59f,t));
                float withdraw=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.39f,1f,t));
                receiver.ShiftWeight(.026f*(1-t),.023f*(1-t),.016f*(1-t),-4.6f*(1-t));
                receiver.Cup(end);receiver.Look(end,.92f);
                hostRig.Grip(servingHand,Vector3.Lerp(end+servingOffset,offered,withdraw),Vector3.Slerp(cupAim,offerAim,withdraw),
                    .66f*(1-open),Vector3.Slerp(cupNormal,offerNormal,withdraw));
                hostRig.CloseWorkingFingers(servingHand,.57f*(1-open),.45f);
                hostRig.Look(Vector3.Lerp(end,receiver.head.position,t),.71f);
            },runtime);
        }
        IEnumerator ServeFromBoard(JourneyRuntime story,bool second=false)
        {
            // The porter sits outside the left end of the board. Slide the ceramic foot
            // on the board until his near hand can take its weight before lifting it.
            var receiver=second?poetRig:porterRig;
            Transform bowl=bowls[second?1:0];
            var start=bowl.position;
            var end=Held(second);
            var edge=SetDown(second)+WDirection(-.07f,0,-.19f);edge.y=start.y;
            var boards=BoardBounds();
            var middle=Vector3.Lerp(start,edge,.48f);
            var slide=Vector3.ProjectOnPlane(edge-start,Vector3.up).normalized;
            var back=-hostRig.Facing;
            var rest=new[]{hostRig.Knuckle(0),hostRig.Knuckle(1)};
            var aim=new[]{(rest[0]-hostRig.Wrist(0)).normalized,(rest[1]-hostRig.Wrist(1)).normalized};
            var normal=new[]{hostRig.PalmNormal(0),hostRig.PalmNormal(1)};
            var take=new[]{receiver.Knuckle(0),receiver.Knuckle(1)};
            var takeAim=new[]{(take[0]-receiver.Wrist(0)).normalized,(take[1]-receiver.Wrist(1)).normalized};
            var takeNormal=new[]{receiver.PalmNormal(0),receiver.PalmNormal(1)};
            float Ease(float lo,float hi,float t)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(lo,hi,t));
            void Guide(Figure person,int hand,Vector3 cup,float weight,bool guest=false){
                if(guest && weight<.00001f)return;
                var rim=guest?Vector3.ProjectOnPlane(receiver.hips.position-cup,Vector3.up).normalized:
                    (hand==0?-slide:back).normalized;
                var along=guest?(-rim*.91f+Vector3.Cross(Vector3.up,rim)*.37f).normalized:
                    hand==0?slide:Vector3.ProjectOnPlane(slide*.65f-back*.76f,Vector3.up).normalized;
                var pad=cup+rim*.0495f+Vector3.up*.035f;
                var engaged=pad-along*.085f+Vector3.up*.020f;
                var target=Vector3.Lerp(guest?take[hand]:rest[hand],engaged,weight);
                if(!guest){
                    var high=rest[hand];high.y=Mathf.Max(high.y,boards.max.y+.14f);
                    target=weight<.31f?Vector3.Lerp(rest[hand],high,Ease(0,.31f,weight)):
                        Vector3.Lerp(high,engaged,Ease(.31f,1f,weight));
                }
                if(guest){
                    // Enter over the board from its short end. Going straight
                    // from the seated lap to the bowl passes through the cedar.
                    var corner=W(new Vector3(-.755f,1.015f,-.16f));
                    target=weight<.48f?Vector3.Lerp(take[hand],corner,Ease(0,.48f,weight)):
                        Vector3.Lerp(corner,engaged,Ease(.48f,1,weight));
                }
                void Pose(){
                    person.Grip(hand,target,Vector3.Slerp(guest?takeAim[hand]:aim[hand],along,weight),weight*.25f,
                        Vector3.Slerp(guest?takeNormal[hand]:normal[hand],-rim*.67f+Vector3.down*.74f,weight),
                        guest&&!second?weight*.34f:0);
                    person.CloseWorkingFingers(hand,.30f*weight,.60f);
                }
                Pose();
                if(weight<.01f)return;
                var index=person.Digit(hand,"Index3");
                var tip=index.position+(index.position-index.parent.position)*.57f;
                target+=(pad-tip)*(guest?Ease(.76f,1f,weight):Ease(.42f,1f,weight));
                Pose();
                if(!person.RegisteredSkin)return;
                for(int i=0;i<6;i++){
                    float shift=person.RegisteredSkin.KyotoCupWall(hand,cup,rim);
                    if(weight<.95f)shift=Mathf.Max(0,shift);
                    float rise=person.RegisteredSkin.WorktopLift(hand,boards,guest&&!second?.016f:.005f);
                    if(Mathf.Abs(shift)<.00022f && rise<.00025f)break;
                    target+=rim*shift+Vector3.up*rise;
                    Pose();
                }
            }
            yield return Motion(2.08f,t=>{
                float toMiddle=Ease(.17f,.45f,t),toEdge=Ease(.47f,.78f,t);
                var foot=Vector3.Lerp(start,middle,toMiddle)+toEdge*(edge-middle);
                bowl.position=foot;
                hostRig.BendOverWork(32f*Ease(0,.21f,t));
                Guide(hostRig,0,foot,Ease(0,.17f,t)*(1-Ease(.43f,.60f,t)));
                Guide(hostRig,1,foot,Ease(.24f,.46f,t)*(1-Ease(.72f,.87f,t)));
                float reach=Ease(.70f,.99f,t);
                Guide(receiver,0,foot,reach,true);
                if(reach>0 && reach<.60f)receiver.LiftClearOfKnee(0);
                // The final elbow pose must clear the lip as the wrist leaves the lap.
                if(!second && reach>0 && receiver.RegisteredSkin){
                    var nearSide=Vector3.ProjectOnPlane(receiver.hips.position-foot,Vector3.up).normalized;
                    receiver.ClearWorktop(0,boards,foot,nearSide,.016f,reach*.34f);
                }
                hostRig.Look(foot,.90f);receiver.Look(foot,.90f);
            },story);
            yield return Motion(1.04f,t=>{
                float lift=Ease(.32f,.76f,t),withdraw=Ease(0,.53f,t);
                var foot=Vector3.Lerp(edge,end,lift)+Vector3.up*.035f*Mathf.Sin(Mathf.PI*lift);
                bowl.position=foot;
                hostRig.BendOverWork(32f*(1-withdraw));
                Guide(hostRig,1,edge,0);
                Guide(receiver,0,foot,1,true);
                float reach=Ease(0,.29f,t);
                receiver.ReceiveAt(1,foot,take[1],reach,false,takeAim[1],takeNormal[1],true);
                var farSide=Vector3.ProjectOnPlane(receiver.Shoulder(1)-receiver.Shoulder(0)-receiver.Facing*.1f,Vector3.up).normalized;
                receiver.ClearWorktop(1,boards,foot,farSide);
                if(reach>0 && reach<.60f)receiver.LiftClearOfKnee(1);
                float under=Ease(.58f,1f,t);
                if(under>0){
                    var knuckle=receiver.Knuckle(0);
                    var nearSide=Vector3.ProjectOnPlane(receiver.hips.position-foot,Vector3.up).normalized;
                    var outside=foot+nearSide*.17f-Vector3.up*.028f;
                    var along=(knuckle-receiver.Wrist(0)).normalized;
                    var palm=receiver.PalmNormal(0);
                    if(under<.52f){
                        float travel=Ease(0,.52f,under);
                        receiver.Grip(0,Vector3.Lerp(knuckle,outside,travel),Vector3.Slerp(along,receiver.Facing,travel),
                            .28f,Vector3.Slerp(palm,Vector3.up,travel));
                    } else {
                        receiver.ReceiveAt(0,foot,outside,Ease(.52f,1f,under),true,receiver.Facing,Vector3.up);
                    }
                    receiver.ClearWorktop(0,boards,foot,nearSide);
                    if(!second && receiver.RegisteredSkin && foot.y>boards.max.y+.045f){
                        float turning=Ease(0,.10f,under)*(1-Ease(.88f,1,under));
                        bowl.position=foot+receiver.RegisteredSkin.SupportBowlFromHands(foot)*turning;
                    }
                }
                hostRig.Look(Vector3.Lerp(foot,receiver.head.position,t),.75f);receiver.Look(foot,.90f);
            },story);
        }
        IEnumerator Approach(Figure figure,Vector3 destination,float seconds,JourneyRuntime runtime,Vector3 faceAtArrival=default)
        {
            var start=figure.Root.localPosition;
            var initialFacing=figure.Facing;
            var travel=destination-start;
            float length=travel.magnitude;
            bool firstSeat=(destination-SeatedFeet(false)).sqrMagnitude<.002f;
            bool secondSeat=(destination-SeatedFeet(true)).sqrMagnitude<.002f;
            var finish=faceAtArrival.sqrMagnitude>.001f?faceAtArrival:firstSeat?new Vector3(.98f,0,.22f):secondSeat?new Vector3(.90f,0,.44f):Vector3.zero;
            yield return Motion(Mathf.Max(seconds,length/1.58f),t=>{
                var tangent=travel-Vector3.forward*(Mathf.PI*Mathf.Cos(Mathf.PI*t)*Mathf.Min(.69f,length*.4f));
                var heading=Vector3.Slerp(initialFacing,transform.TransformDirection(tangent).normalized,Mathf.SmoothStep(0,1,Mathf.Clamp01(t/.25f)));
                if(finish.sqrMagnitude>0)heading=Vector3.Slerp(heading,transform.TransformDirection(finish),Mathf.SmoothStep(0,1,Mathf.InverseLerp(.62f,1f,t)));
                figure.Face(heading);
                figure.Walk(start,destination,t);
                float sway=Mathf.Sin(2*Mathf.PI*t*Figure.WalkingCycles(length))*Mathf.Sin(Mathf.PI*t);
                for(int i=0;i<2;i++)figure.RelaxArm(i,(i==0?1:-1)*sway*.65f);
                if(figure.chest)figure.chest.rotation=Quaternion.AngleAxis(sway*(poleBearer==figure?1.1f:2.2f),figure.Facing)*figure.chest.rotation;
                if(poleBearer==figure)SupportPole(figure);
                else figure.Look(figure.head.position+heading*1.25f-Vector3.up*.11f,.77f);
            },runtime);
        }
        IEnumerator LowerLoadToStool(JourneyRuntime story)
        {
            carriedPole=false;
            var oldStool=stool.localPosition;
            var firstCentre=yoke.position;
            var firstRotation=yoke.rotation;
            var feet=porterRig.Root.localPosition;
            var front=porterRig.Facing;
            var shoulderLine=(porterRig.Shoulder(0)+porterRig.Shoulder(1))*.5f;
            var startNormal=Vector3.Cross(Vector3.up,RailAxis).normalized;
            float workingSide=Vector3.Dot(firstCentre-shoulderLine,startNormal)>=0?1:-1;
            float shoulderGap=Mathf.Abs(Vector3.Dot(firstCentre-shoulderLine,startNormal));

            LoadAt(1);
            var parked=yoke.position;
            var parkRotation=yoke.rotation;
            var endNormal=workingSide*Vector3.Cross(Vector3.up,RailAxis).normalized;
            float gap=Vector3.Dot(parked-shoulderLine,endNormal);
            var retreat=endNormal*Mathf.Min(0,gap-.39f);
            // Step down the length of the bamboo as well as off its loading line.
            // That tangent preserves the shoulder clearance without placing the
            // coat beside the tea seller's free cuff while the poet steps aside.
            var along=Vector3.ProjectOnPlane(RailAxis,Vector3.up).normalized;
            along*=Mathf.Sign(Vector3.Dot(along,porterRig.hips.position-hostRig.hips.position));
            var shortEnd=transform.right*.105f;
            var clearFeet=feet+transform.InverseTransformVector(retreat+along*.21f+shortEnd);
            var watching=Quaternion.AngleAxis(-27f,Vector3.up)*endNormal;
            yoke.SetPositionAndRotation(firstCentre,firstRotation);
            porterRig.RememberFeet();
            Vector3 Stretcher()=>stool.TransformPoint(new Vector3(-.232f,.098f,0));
            int foot=porterRig.NearFoot(Stretcher());
            yield return Motion(2.26f,t=>{
                float plant=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.04f,.25f,t));
                float pickUpFoot=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.46f,.57f,t));
                float pull=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.26f,.48f,t));
                float step=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.56f,.90f,t));
                float turn=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.49f,.88f,t));
                float settle=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.48f,.88f,t));
                stool.localPosition=Vector3.Lerp(oldStool,stoolUnder,pull);
                var weight=plant*pickUpFoot;
                porterRig.Face(Vector3.Slerp(front,watching,turn));
                porterRig.ShiftWeight((foot==0?-.045f:.045f)*weight,.014f*weight,.105f*weight,-4.5f*weight);
                if(t<.56f)porterRig.DrawStoolWithFoot(foot,Stretcher(),weight);
                else porterRig.Walk(feet,clearFeet,step);
                porterRig.Look(Vector3.Lerp(Stretcher(),parked,turn),plant);

                yoke.rotation=Quaternion.Slerp(firstRotation,parkRotation,settle);
                var centre=Vector3.Lerp(porterRig.PoleShoulder,parked,settle);
                var railNormal=workingSide*Vector3.Cross(Vector3.up,RailAxis).normalized;
                var shoulders=(porterRig.Shoulder(0)+porterRig.Shoulder(1))*.5f;
                // Sweep the bamboo around the outside of the jacket while the bearer
                // steps off the landing line. The basket still lands on the original stool.
                float radius=Mathf.Lerp(shoulderGap,.273f,settle);
                centre+=railNormal*Mathf.Max(0,radius-Vector3.Dot(centre-shoulders,railNormal));
                yoke.position=centre;
                var open=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.88f,.94f,t));
                var clear=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.915f,.975f,t));
                var relax=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.955f,1,t));
                PlacePorterPoleGrip(open,clear,relax);
            },story);
            LoadAt(1);
            poleBearer=null;
        }

        public IEnumerator Perform(string id,JourneyRuntime runtime)
        {
            if(!bound)yield break;
            bool first=runtime.Mark("invited")=="poet";
            if(id=="lowStool")yield return LowerLoadToStool(runtime);
            if(id=="braceLoad"){
                yield return PassPole(porterRig,hostRig,runtime);
            }
            if(id=="braceLoad"||id=="lowStool"||id=="poetBowl"){
                bool invitedPoet=id=="poetBowl";
                if(invitedPoet)yield return Approach(porterRig,new Vector3(1.15f,0,.48f),.56f,runtime);
                else yield return Approach(poetRig,clearForFirstGuest,.70f,runtime);
                var person=invitedPoet?poetRig:porterRig;
                person.RememberFeet();
                yield return Motion(invitedPoet ? .25f : .36f,t=>{
                    if(!invitedPoet)ShiftUnderPole(person,t,.38f);
                    person.Look(bowls[0].position,Mathf.SmoothStep(.22f,.80f,t));
                },runtime);
                if(id=="lowStool"){
                    // Pass the short end before crossing in front of the three boards.
                    yield return Approach(person,new Vector3(1.02f,0,-.035f),.46f,runtime);
                    yield return Approach(person,new Vector3(1.10f,0,-.78f),.72f,runtime);
                }
                if(id=="lowStool"){
                    var place=SeatedFeet(false)+porterSeatOffset;
                    var facing=porterSeatFacing;
                    var atTheSeat=facing*.12f+Vector3.left*.046f+Vector3.back*.08f;
                    yield return Approach(person,place+atTheSeat,1.65f,runtime,facing);
                    yield return Motion(.66f,t=>{
                        person.Face(transform.TransformDirection(facing));
                        person.Sit(place+atTheSeat*(1-t),.307f*t);
                        for(int i=0;i<2;i++)person.RestByKnee(i,t);
                    },runtime);
                } else {
                    yield return Approach(person,SeatedFeet(false),invitedPoet?.85f:1.65f,runtime);
                    yield return Motion(.66f,t=>TakeSeat(person,false,.43f*t),runtime);
                }
                if(id=="lowStool")yield return ServeFromBoard(runtime);
                else yield return Serve(0,invitedPoet,runtime);
                yield break;
            }
            if(id=="passNext"){
                Vector3 start=bowls[0].position;
                var returnToCorner=!first && runtime.Mark("support")=="stool";
                var landing=FirstBowlRest(first);var boards=BoardBounds();
                var corner=returnToCorner?W(new Vector3(-.55f,.840f,-.391f)):landing;
                void LowerFirstBowl(Vector3 p){
                    bowls[0].position=p;
                    var holder=first?poetRig:porterRig;
                    holder.Cup(p,seatOnWall:returnToCorner);
                    if(returnToCorner)for(int hand=0;hand<2;hand++){
                        var outward=Vector3.ProjectOnPlane(holder.Shoulder(hand)-holder.Shoulder(1-hand),Vector3.up).normalized;
                        holder.ClearWorktop(hand,boards,p,outward);
                    }
                }
                yield return Motion(.68f,t=>LowerFirstBowl(Vector3.Lerp(start,corner,t)+Vector3.up*(.027f*Mathf.Sin(t*Mathf.PI))),runtime);
                // Keep the first bowl supported while it is passed across the boards
                // into its parking place, outside the second guest's approach.
                if(returnToCorner)yield return Motion(.56f,t=>LowerFirstBowl(Vector3.Lerp(corner,landing,t)),runtime);
                var standing=first?poetRig:porterRig;var next=first?porterRig:poetRig;
                if(returnToCorner){
                    var initial=new[]{standing.Knuckle(0),standing.Knuckle(1)};
                    var along=new[]{(initial[0]-standing.Wrist(0)).normalized,(initial[1]-standing.Wrist(1)).normalized};
                    var palms=new[]{standing.PalmNormal(0),standing.PalmNormal(1)};
                    yield return Motion(.54f,t=>{
                        for(int hand=0;hand<2;hand++){
                            standing.RestByKnee(hand,1);
                            var rest=standing.Knuckle(hand);var finalAim=(rest-standing.Wrist(hand)).normalized;
                            var finalPalm=standing.PalmNormal(hand);
                            // Both hands come back over the lip of the board before
                            // dropping to the lap. Keep them on their own side.
                            var gate=transform.InverseTransformPoint(initial[hand]);
                            gate.x=-.775f;gate.y=.972f;gate.z=Mathf.Lerp(gate.z,transform.InverseTransformPoint(rest).z,.42f);
                            var through=W(gate);
                            var handAt=t<.54f?Vector3.Lerp(initial[hand],through,Mathf.SmoothStep(0,1,t/.54f)):
                                Vector3.Lerp(through,rest,Mathf.SmoothStep(0,1,(t-.54f)/.46f));
                            var side=Vector3.ProjectOnPlane(standing.Shoulder(hand)-standing.Shoulder(1-hand),Vector3.up).normalized;
                            standing.Grip(hand,handAt,Vector3.Slerp(along[hand],finalAim,t),.48f*(1-t),Vector3.Slerp(palms[hand],finalPalm,t));
                            standing.ClearWorktop(hand,boards,landing,side);
                            if(t>.54f)standing.LiftClearOfKnee(hand,Mathf.SmoothStep(0,1,Mathf.InverseLerp(.88f,1,t)));
                        }
                    },runtime);
                } else yield return Motion(.39f,t=>standing.ReleaseBowl(bowls[0].position,t),runtime);
                if(returnToCorner){
                    var seated=SeatedFeet(false)+porterSeatOffset;
                    yield return Motion(.55f,t=>{
                        // Lean over the planted feet and stand into the aisle.
                        // The workbench leg is just beyond the left foot.
                        var intoAisle=porterSeatFacing*.22f+Vector3.back*.22f;
                        standing.Sit(seated+intoAisle*t,.307f*(1-t),seated);
                        for(int i=0;i<2;i++)standing.RestByKnee(i,1-t);
                    },runtime);
                    yield return TurnEmptyStool(standing,runtime);
                    yield return Approach(standing,new Vector3(-1.55f,0,-1.25f),.56f,runtime);
                    yield return Approach(standing,new Vector3(-.43f,0,-1.32f),.74f,runtime);
                } else yield return Motion(.63f,t=>{standing.Crouch(.43f*(1-t));for(int i=0;i<2;i++)standing.RelaxArm(i,0);},runtime);
                if(guestSeat && !returnToCorner){
                    yield return Motion(.61f,t=>{
                        guestSeat.localPosition=Vector3.Lerp(SeatCentre(false),SeatCentre(true),t);
                        guestSeat.localRotation=Quaternion.Slerp(SeatRotation(false),SeatRotation(true),t);
                        standing.Crouch(.43f);
                        standing.Grip(1,guestSeat.position+WDirection(.12f,.36f,.04f),transform.forward,.7f);
                    },runtime);
                }
                yield return Approach(standing,WaitingPlace(first),.78f,runtime);
                if(first)yield return PassPole(porterRig,poetRig,runtime);
                else if(runtime.Mark("support")=="hands")yield return PassPole(hostRig,porterRig,runtime);
                if(returnToCorner){
                    var seated=SeatedFeet(true)+poetSeatOffset;
                    var facing=new Vector3(.90f,0,.44f).normalized;
                    // Walk around both projecting ends. Back onto the seat only
                    // after both knees and the coat have reached its open front.
                    yield return Approach(next,new Vector3(-1.65f,0,-.76f),1.07f,runtime);
                    yield return Approach(next,new Vector3(-1.39f,0,-1.40f),.62f,runtime);
                    yield return Approach(next,new Vector3(-.39f,0,-1.26f),.76f,runtime);
                    var aisle=seated+new Vector3(.335f,0,-.055f);
                    yield return Approach(next,aisle,.57f,runtime,facing);
                    yield return Motion(.65f,t=>{
                        next.Face(transform.TransformDirection(facing));
                        next.Sit(Vector3.Lerp(aisle,seated,t),.307f*t);
                        for(int i=0;i<2;i++)next.RestByKnee(i,t);
                    },runtime);
                } else {
                    yield return Approach(next,SeatedFeet(true),1.02f,runtime);
                    yield return Motion(.65f,t=>TakeSeat(next,true,.43f*t),runtime);
                }
                if(!first && runtime.Mark("support")=="stool")yield return ServeFromBoard(runtime,true);
                else yield return Serve(1,!first,runtime);
                yield break;
            }
            if(id=="readTeaBook"||id=="readVerse"||id=="drawGathering"||id=="sketchSeats"){
                var start=album.localRotation;var rest=album.position;
                var point=poetRig.ReceivingPoint;
                // The book stays on the desk. Tilt its edge towards the reader where his
                // working hand can actually reach, including after the two places swap.
                var loc=transform.InverseTransformPoint(point);
                var page=W(new Vector3(Mathf.Clamp(loc.x,-.44f,.40f),.846f,Mathf.Clamp(loc.z,-.16f,.17f)));
                int hand=poleBearer==poetRig?0:poetRig.NearHand(page);
                yield return Motion(1.24f,t=>{
                    float arc=Mathf.Sin(t*Mathf.PI);
                    album.position=Vector3.Lerp(rest,page,arc);
                    album.localRotation=start*Quaternion.Euler(-19f*arc,0,0);
                    var edge=album.position+WDirection(-.082f,.036f,0);
                    poetRig.Grip(hand,edge,poetRig.Facing+Vector3.down*.26f,.42f,-album.up);
                },runtime);
            }
            if(id=="inspectFoot"){
                var q=bowls[0].rotation;var p=bowls[0].position;
                var person=poetRig;int hand=person.NearHand(p);var idle=person.Knuckle(hand);
                yield return Motion(2.05f,t=>{
                    float grip=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.02f,.22f,t))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.82f,1,t)));
                    float lift=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.25f,.48f,t))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.64f,.82f,t)));
                    bowls[0].position=p+Vector3.up*.092f*lift;bowls[0].rotation=q*Quaternion.Euler(64*lift,0,0);
                    person.Look(bowls[0].position,.88f*grip);
                    person.Grip(hand,Vector3.Lerp(idle,bowls[0].position+Vector3.up*.021f,grip),person.Facing+Vector3.up*.28f,.66f*grip);
                    person.CloseWorkingFingers(hand,.62f*grip,.5f);
                },runtime);
            }
        }
        IEnumerator TurnEmptyStool(Figure porter,JourneyRuntime story)
        {
            if(!guestSeat)yield break;
            float Ease(float fromTime,float toTime,float t)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(fromTime,toTime,t));
            var from=SeatCentre(false);var to=SeatCentre(true);
            var start=SeatRotation(false);var end=SeatRotation(true);
            var offset=new Vector3(-.445f,0,-.415f).normalized*.797f;
            Quaternion Rotation(float u)=>Quaternion.Slerp(start,end,u);
            Vector3 Position(float u)=>Vector3.Lerp(from,to,u)+Rotation(u)*offset;
            yield return Approach(porter,Position(0),.76f,story,from-Position(0));
            var ankles=new[]{porter.NaturalAnkle(0),porter.NaturalAnkle(1)};
            var middle=porter.Digit(1,"Middle3");
            var pad=porter.RegisteredSkin?porter.RegisteredSkin.FingerPad(middle):Vector3.zero;
            yield return Motion(1.87f,t=>{
                float slide=Ease(.22f,.79f,t);
                float bend=Ease(0,.21f,t)*(1-Ease(.81f,1,t));
                guestSeat.localPosition=Vector3.Lerp(from,to,slide);
                guestSeat.localRotation=Rotation(slide);
                var beside=Position(slide);
                var forward=transform.TransformDirection((guestSeat.localPosition-beside).normalized);
                porter.Face(forward);porter.Place(beside,.27f*bend);
                // Three short alternating steps around the same corner. Each
                // planted foot stays in world space until its own weight shift.
                for(int i=0;i<2;i++){
                    float phase=i==0?0:.5f;
                    float step=3*slide+phase;
                    float left=Mathf.Clamp01((Mathf.Floor(step)-phase)/3f);
                    float right=Mathf.Clamp01((Mathf.Floor(step)+1-phase)/3f);
                    float lift=Mathf.InverseLerp(.28f,1f,Mathf.Repeat(step,1f));
                    Vector3 Foot(float u)=>Position(u)+Rotation(u)*Quaternion.Inverse(start)*ankles[i];
                    porter.SetWorkingStep(i,Vector3.Lerp(Foot(left),Foot(right),Mathf.SmoothStep(0,1,lift))+
                        Vector3.up*(.036f*Mathf.Sin(Mathf.PI*lift)*Mathf.Sin(slide*Mathf.PI)));
                }
                porter.BendOverWork(60f*bend);
                for(int i=0;i<2;i++)porter.RelaxArm(i,0);
                var contact=guestSeat.TransformPoint(new Vector3(-.171f,.358f,-.113f));
                var hand=porter.Knuckle(1);var aim=(hand-porter.Wrist(1)).normalized;
                var palm=Vector3.Slerp(porter.PalmNormal(1),Vector3.down,bend);
                var target=Vector3.Lerp(hand,contact-forward*.07f+Vector3.up*.015f,bend);
                var along=Vector3.Slerp(aim,forward,bend);
                for(int pass=0;pass<3;pass++){
                    porter.Grip(1,target,along,.44f*bend,palm);
                    if(bend<.01f)break;
                    target+=(contact-middle.TransformPoint(pad))*bend;
                }
                // Press the lowest finger cushion against the horizontal slat.
                // Indexing the middle fingertip alone lets the ring finger enter
                // the wood when the palm turns during the last sideways step.
                if(porter.RegisteredSkin && bend>.01f){
                    for(int p=0;p<5;p++){
                        float lift=porter.RegisteredSkin.KyotoStoolPalmHeight(guestSeat.worldToLocalMatrix);
                        if(lift<0)lift*=Mathf.InverseLerp(.87f,1f,bend);
                        if(Mathf.Abs(lift)<.0002f)break;
                        target+=Vector3.up*lift;
                        porter.Grip(1,target,along,.44f*bend,palm);
                    }
                }
            },story);
        }
        Vector3 WDirection(float x,float y,float z)=>transform.TransformDirection(new Vector3(x,y,z));
    }
}

