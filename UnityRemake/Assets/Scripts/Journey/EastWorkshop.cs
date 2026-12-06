using System.Collections;
using System.Collections.Generic;
using UnityEngine;
namespace CaffeineJourney.Remake
{
    public sealed partial class EastWorkshop:MonoBehaviour
    {
        [SerializeField] Transform artist,merchant;
        HistoricalStage room;
        KyotoGuestSequence.Figure acting;
        bool brushStaged;
        MaterialPropertyBlock reveal;
        bool serving;
        bool returningTea;
        bool drawing;
        Transform[] upperArms;
        BowlHandSurface handSurface;
        Vector3[] bowlSide=new Vector3[2],bowlForward=new Vector3[2];
        TeaLiquidSurface basin,brewer;
        Material tea;
        TeaTimingTable timing;
        Vector3 lidHome;
        Quaternion lidRotation;
        bool initialized;
        System.IO.StreamWriter servingTrace;
        void OnDestroy(){servingTrace?.Dispose();basin?.Release();brewer?.Release();timing?.Dispose();if(tea)Destroy(tea);}
        void LateUpdate(){
            timing?.UpdateLanguage();
            if(residentStory==null || residentStory.Overlay || drawing || serving)return;
            if(!residentStory.InSequence || watchingSample)PlayLine(Time.deltaTime);
        }
        public Transform TimingSample(string key)=>timing?.Vessel(key);
        public bool TimingTicketHit(string key,Ray ray)=>timing!=null && timing.TicketHit(key,ray);
        void OpenServingTrace(string action)
        {
            var args=System.Environment.GetCommandLineArgs();
            int i=System.Array.IndexOf(args,"-journey-evidence");
            if(i<0||i+1>=args.Length||!System.IO.Directory.Exists(args[i+1]))return;
            try{
                servingTrace=new System.IO.StreamWriter(System.IO.Path.Combine(args[i+1],"tea-grips-"+action+".tsv"),false);
                servingTrace.WriteLine("seconds\thandleKnuckleM\tsupportKnuckleM\tlipRadialM\tlipAboveCupM\ttiltDeg");
                servingTrace.AutoFlush=true;
            }catch(System.IO.IOException){servingTrace=null;}
        }
        public void Configure(Transform a,Transform m){artist=a;merchant=m;}
        void Awake(){
            room=GetComponent<HistoricalStage>();
            var person=artist?artist:merchant;
            if(person){acting=new KyotoGuestSequence.Figure(person);acting.Face(transform.TransformDirection(new Vector3(.08f,0,-1)));}
            if(merchant){
                handSurface=merchant.GetComponent<BowlHandSurface>();
                var bones=merchant.GetComponentsInChildren<Transform>(true);
                Transform[] Pair(string name)=>new[]{System.Array.Find(bones,b=>b.name==name+".L"),System.Array.Find(bones,b=>b.name==name+".R")};
                upperArms=Pair("UpperArm");
            }
            reveal=new MaterialPropertyBlock();
        }
        public void Restore(JourneyRuntime runtime){
            if(acting==null)return;
            bool entering=residentStory==null;
            bool newBeat=entering || lineNode!=runtime.CurrentNodeId;
            if(entering){
                acting.Neutral();
                acting.Place(acting.basePosition,0);
                acting.RelaxArm(0,-.1f);acting.RelaxArm(1,.1f);
            }
            if(merchant){
                RestoreTea(runtime);
            }
            var brush=room.ObjectNamed("WorkingBrush");
            if(brush && artist && !brushStaged){
                var page=room.ObjectNamed("Sheet");
                var point=room.ObjectNamed("BrushTip");var fingers=room.ObjectNamed("BrushFingers");
                var forward=acting.Facing;var ownRight=Vector3.Cross(Vector3.up,forward);
                var restingAxis=(-forward*.95f+ownRight*.18f+Vector3.up*.055f).normalized;
                brush.rotation=Quaternion.FromToRotation((fingers.position-point.position).normalized,restingAxis)*brush.rotation;
                var beside=page.position+ownRight*.249f+forward*.098f+Vector3.up*.0055f;
                brush.position+=beside-point.position;
                brushStaged=true;
            }
            if(artist && runtime.CurrentNodeId=="salonMade"){
                var spring=room.ObjectNamed(runtime.Mark("salonSketch")=="spring"?"SpringDrawing":"FriendsDrawing");
                if(spring)SetInk(spring,1);
            }
            if(newBeat)StartLine(runtime,entering);
        }
        void RestoreTea(JourneyRuntime runtime)
        {
            var lid=room.ObjectNamed("TeaKettleLid");
            if(!lid)return;
            if(!initialized){
                initialized=true;lidHome=lid.localPosition;lidRotation=lid.localRotation;
                tea=new Material(Shader.Find("Universal Render Pipeline/Lit"));
                tea.SetColor("_BaseColor",new Color(.42f,.20f,.039f));tea.SetFloat("_Smoothness",.85f);tea.SetFloat("_Cull",0);
                basin=new TeaLiquidSurface(room,"InfusionA",tea);brewer=new TeaLiquidSurface(room,"TeaKettle",tea);
            }
            string n=runtime.CurrentNodeId;
            var rest=room.ObjectNamed("TeaKettleLidRest");
            lid.localPosition=lidHome;lid.localRotation=lidRotation;
            bool open=n=="returnTea" || n=="openLeaves" || runtime.Mark("liftedLid")=="true";
            if(open && rest)lid.position=rest.position;
            bool decanted=n=="returnTea";
            basin.Set(decanted?.88f:0);
            brewer.Set(decanted?.03f:.69f);
            bool comparing=n=="cupLens" || n=="cupCompared";
            if(comparing && timing==null)timing=new TeaTimingTable(room);
            timing?.Show(runtime,comparing);
        }
        void SetInk(Transform sheet,float amount){
            foreach(var r in sheet.GetComponentsInChildren<Renderer>(true)){
                r.GetPropertyBlock(reveal);reveal.SetFloat("_DryInk",amount);r.SetPropertyBlock(reveal);
            }
        }
        public bool Handles(string id)=>artist && (id=="salonSpring"||id=="salonFriends") ||
            merchant && (id=="decant"||id=="returnLiquor"||id=="compareShort"||id=="compareLong");
        public bool TryView(out Vector3 eye,out Vector3 look)
        {
            eye=look=Vector3.zero;
            if(timing!=null && timing.View(out eye,out look))return true;
            if(drawing){
                eye=transform.TransformPoint(new Vector3(-.70f,1.57f,-1.27f));
                look=transform.TransformPoint(new Vector3(.030f,1.102f,-.03f));
                return true;
            }
            if(!serving || !room)return false;
            eye=transform.TransformPoint(returningTea?new Vector3(-.601f,1.708f,-.819f):new Vector3(.63f,1.55f,-1.16f));
            look=transform.TransformPoint(returningTea?new Vector3(-.290f,1.135f,.040f):new Vector3(-.035f,1.095f,.024f));
            return true;
        }
        public IEnumerator Perform(string id,JourneyRuntime story)
        {
            if(id=="compareShort" || id=="compareLong"){
                sampleName=id=="compareShort"?"InfusionA":"InfusionB";
                watchingSample=true;
                try{yield return timing.Observe(id=="compareShort"?0:1);}
                finally{watchingSample=false;}
            }
            else if(merchant)yield return Serve(id,story);
            else yield return Draw(id,story);
        }
        static float Ease(float start,float end,float time)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(start,end,time));
        int ServingHand(Transform vessel,Transform lip,Transform grip,Transform rest,Quaternion peakTilt,Vector3 destination)
        {
            var home=vessel.position;var upright=vessel.rotation;
            vessel.rotation=peakTilt;vessel.position+=destination-lip.position;
            float left=(upperArms[0].position-grip.position).sqrMagnitude+(upperArms[1].position-rest.position).sqrMagnitude;
            float right=(upperArms[1].position-grip.position).sqrMagnitude+(upperArms[0].position-rest.position).sqrMagnitude;
            vessel.SetPositionAndRotation(home,upright);
            return left<=right?0:1;
        }
        // Follow the outside of the formed bowl. At each tilt both wrists stay on
        // their own shoulder's side, with fingers running forwards around the belly.
        void HoldReturnBowl(int side,HandApproach approach,Transform grip,Transform aim,Transform foot,Transform top,
            Transform axisR,Transform axisF,float weight,bool support)
        {
            var height=top.position-foot.position;
            var vertical=height.normalized;
            var outward=foot.rotation*bowlSide[side];
            var along=foot.rotation*bowlForward[side];
            var r=axisR.position-top.position;
            var f=axisF.position-top.position;
            float scale=Mathf.Sqrt(Mathf.Pow(Vector3.Dot(r,outward),2)+Mathf.Pow(Vector3.Dot(f,outward),2))/.048f;
            // The vessel is 1.52 by 1.45 times its lathed profile. Its lower side
            // carries the weight, while the opposite thumb steadies the rising rim.
            float h=support?.025f:.040f;
            float radius=support?.040f:.047f;
            var seat=foot.position+height*((h-.014f)/.053f)+outward*(radius*scale+.018f);
            var fingerAim=(along*.91f+vertical*(support?.22f:.18f)-outward*.09f).normalized;
            var normal=(-outward+vertical*(support?.29f:.05f)).normalized;
            grip.position=seat;
            aim.position=seat+fingerAim*.045f;
            approach.Hold(seat,fingerAim,normal,support?.29f:.38f,weight,.027f);
            if(handSurface && weight>.2f){
                float offset=0;
                for(int iteration=0;iteration<5;iteration++){
                    float inside=handSurface.Outside(side,foot.position,height,r,f,outward);
                    if(inside<.0012f)break;
                    offset=Mathf.Min(.155f,offset+inside+.001f);
                    approach.Hold(seat+outward*offset,fingerAim,normal,support?.29f:.38f,weight,.027f);
                }
            }
        }
        // Signed clearance to the *inside* of the formed bowl, in metres.
        // Radii and heights follow the lathed source profile. Samples above the
        // drinking rim or below the well do not count as entering the tea space.
        static float InnerWall(Vector3 point,Transform foot,Transform top,Transform right,Transform forward)
        {
            var height=top.position-foot.position;var u=right.position-top.position;var v=forward.position-top.position;
            float t=Vector3.Dot(point-foot.position,height)/height.sqrMagnitude;
            float h=Mathf.LerpUnclamped(.014f,.067f,t);
            if(h<.013f||h>.071f)return 1;
            float r=h<.032f?Mathf.Lerp(.021f,.037f,Mathf.InverseLerp(.013f,.032f,h)):
                h<.048f?Mathf.Lerp(.037f,.044f,Mathf.InverseLerp(.032f,.048f,h)):
                Mathf.Lerp(.044f,.049f,Mathf.InverseLerp(.048f,.071f,h));
            var ray=point-Vector3.LerpUnclamped(foot.position,top.position,t);
            float x=Vector3.Dot(ray,u)/u.sqrMagnitude*.048f,z=Vector3.Dot(ray,v)/v.sqrMagnitude*.048f;
            float localRadius=Mathf.Sqrt(x*x+z*z);
            return (localRadius-r)*(localRadius>.00001f?ray.magnitude/localRadius:(u.magnitude+v.magnitude)/.096f);
        }
        float HandClearance(int side,Transform foot,Transform top,Transform right,Transform forward)
        {
            var wrist=acting.Wrist(side);var knuckle=acting.Knuckle(side);
            float value=InnerWall(Vector3.Lerp(wrist,knuckle,.60f),foot,top,right,forward);
            foreach(var name in digitSamples){
                var bone=acting.Digit(side,name);if(!bone)continue;
                value=Mathf.Min(value,InnerWall(bone.position,foot,top,right,forward));
            }
            return value;
        }
        static readonly string[] digitSamples={"Thumb2","Thumb3","Index1","Index2","Index3","Middle1","Middle2","Middle3","Ring1","Ring2","Ring3","Little1","Little2","Little3"};
        sealed class BowlSkinReview : System.IDisposable
        {
            readonly Mesh baked=new Mesh();
            readonly List<Vector3> points=new List<Vector3>();
            readonly SkinnedMeshRenderer[] skins;
            readonly System.IO.StreamWriter record;
            float next;
            public BowlSkinReview(Transform actor,System.IO.StreamWriter output)
            {
                record=output;
                skins=System.Array.FindAll(actor.GetComponentsInChildren<SkinnedMeshRenderer>(),s=>
                    s.sharedMesh && (s.name.IndexOf("Skin",System.StringComparison.OrdinalIgnoreCase)>=0 ||
                    s.name.IndexOf("Body",System.StringComparison.OrdinalIgnoreCase)>=0));
            }
            public void Sample(float t,Transform foot,Transform top,Transform right,Transform front)
            {
                if(t<next)return;
                next=t+.095f;
                var u=right.position-top.position;var v=front.position-top.position;var up=top.position-foot.position;
                var x=u*(.048f/u.sqrMagnitude);var z=v*(.048f/v.sqrMagnitude);var y=up*(.053f/up.sqrMagnitude);
                float worst=0;int inside=0,count=0;
                foreach(var s in skins){
                    s.BakeMesh(baked);baked.GetVertices(points);
                    var m=s.localToWorldMatrix;
                    foreach(var point in points){
                        var offset=m.MultiplyPoint3x4(point)-foot.position;
                        if(offset.sqrMagnitude>.0225f)continue;
                        count++;
                        float h=.014f+Vector3.Dot(offset,y);
                        if(h<.013f || h>.071f)continue;
                        float inner=h<.032f?Mathf.Lerp(.021f,.037f,Mathf.InverseLerp(.013f,.032f,h)):
                            h<.048f?Mathf.Lerp(.037f,.044f,Mathf.InverseLerp(.032f,.048f,h)):
                            Mathf.Lerp(.044f,.049f,Mathf.InverseLerp(.048f,.071f,h));
                        float a=Vector3.Dot(offset,x),b=Vector3.Dot(offset,z);
                        float depth=(inner-Mathf.Sqrt(a*a+b*b))*Mathf.Min(u.magnitude,v.magnitude)/.048f;
                        if(depth>.002f)inside++;
                        worst=Mathf.Max(worst,depth);
                    }
                }
                record.WriteLine(System.FormattableString.Invariant($"{t:F4}\t{skins.Length}\t{count}\t{inside}\t{worst:F6}"));
            }
            public void Dispose(){record.Dispose();Object.Destroy(baked);}
        }
        IEnumerator Serve(string id,JourneyRuntime story)
        {
            bool returning=id=="returnLiquor";
            returningTea=returning;
            var pot=room.ObjectNamed(returning?"InfusionA":"TeaKettle");
            var lip=room.ObjectNamed(returning?"ReturningBowlLip":"TeaKettleLip");
            var handle=room.ObjectNamed(returning?"ReturningBowlGripA":"TeaKettleHandleGrip");
            var support=room.ObjectNamed(returning?"ReturningBowlGripB":"TeaKettleSupportGrip");
            var handleAim=room.ObjectNamed(returning?"ReturningBowlAimA":"TeaKettleHandleAim");
            var supportAim=room.ObjectNamed(returning?"ReturningBowlAimB":"TeaKettleSupportAim");
            var cup=room.ObjectNamed(returning?"TeaKettleMouth":"InfusionAFluidTop");
            if(!pot||!lip||!handle||!support||!handleAim||!supportAim||!cup)
                throw new MissingReferenceException("The tea-inn kettle requires its two grips, lip, and receiving bowl.");
            Vector3 home=pot.position, target=cup.position-Vector3.up*.007f;
            Quaternion upright=pot.rotation;serving=true;
            Vector3 stance=acting.basePosition;
            var foot=returning?room.ObjectNamed("InfusionAFluidFoot"):null;
            var top=returning?room.ObjectNamed("InfusionAFluidTop"):null;
            var axisR=returning?room.ObjectNamed("InfusionAFluidR"):null;
            var axisF=returning?room.ObjectNamed("InfusionAFluidF"):null;
            if(returning)for(int side=0;side<2;side++){
                var vertical=(top.position-foot.position).normalized;
                var span=(upperArms[side].position-upperArms[1-side].position).normalized;
                var outward=Vector3.ProjectOnPlane(span-acting.Facing*.16f,vertical).normalized;
                var along=Vector3.Cross(vertical,outward).normalized;
                if(Vector3.Dot(along,acting.Facing)<0)along=-along;
                bowlSide[side]=Quaternion.Inverse(foot.rotation)*outward;
                bowlForward[side]=Quaternion.Inverse(foot.rotation)*along;
            }
            float liftHeight=returning?.155f:.100f;
            var finalAngle=(returning?Quaternion.AngleAxis(-47f,Vector3.up):Quaternion.identity)*
                Quaternion.AngleAxis(returning?58f:-47f,transform.forward)*upright;
            int handleHand=returning?0:ServingHand(pot,lip,handle,support,finalAngle,target+Vector3.up*liftHeight);
            int supportHand=1-handleHand;
            var handleApproach=new HandApproach(acting,handleHand);
            var supportApproach=new HandApproach(acting,supportHand);
            // The second hand starts beside the hip. Reaching to the far face
            // of the copper kettle needs a path around the merchant's waist.
            var outside=Vector3.ProjectOnPlane(acting.Shoulder(supportHand)-acting.Shoulder(handleHand),Vector3.up).normalized;
            var aroundRobe=outside*.165f+acting.Facing*.210f;
            float elapsed=0;
            OpenServingTrace(id);
            var poseTrace=HistoricalMotionEvidence.Open("vessel-"+id,"seconds\treach\tleftIsHandle\thandleErrorM\tsupportErrorM\thandlePalmToInsideM\tsupportPalmToInsideM\tleftWristBendDeg\trightWristBendDeg");
            var skinTrace=returning?HistoricalMotionEvidence.Open("bowl-skin","seconds\tskinRenderers\tverticesNearBowl\tverticesOver2mmInside\tdeepestM"):null;
            var skinReview=skinTrace==null?null:new BowlSkinReview(merchant,skinTrace);
            var leftFore=acting.Digit(0,"Middle1").parent.parent;var rightFore=acting.Digit(1,"Middle1").parent.parent;
            try{
                while(elapsed<3.25f){
                    if(story.Paused){yield return null;continue;}
                    elapsed=Mathf.Min(3.25f,elapsed+Time.deltaTime);
                    float reach=Ease(0,.61f,elapsed)*(1-Ease(2.70f,3.25f,elapsed));
                    float lift=Ease(.64f,1.29f,elapsed)*(1-Ease(2.17f,2.68f,elapsed));
                    float tilt=Ease(1.05f,1.53f,elapsed)*(1-Ease(2.06f,2.37f,elapsed));
                    float lean=Ease(.07f,.62f,elapsed)*(1-Ease(2.69f,3.2f,elapsed));
                    var turn=returning?Quaternion.AngleAxis(-47f*lift,Vector3.up):Quaternion.identity;
                    pot.SetPositionAndRotation(home,turn*Quaternion.AngleAxis((returning?58f:-47f)*tilt,transform.forward)*upright);
                    Vector3 spoutHome=lip.position;
                    pot.position=home+lift*(target+Vector3.up*liftHeight-spoutHome)+Vector3.up*((returning?.127f:.035f)*Mathf.Sin(lift*Mathf.PI));
                    var stanceOffset=returning?new Vector3(Mathf.Lerp(.087f,.015f,lift)*lean,0,.066f*lift):new Vector3(.085f*lift,0,-.018f*lean);
                    acting.PlaceAtWork(stance+stanceOffset,lean*(returning?.072f:.124f));
                    acting.BendOverWork((returning?13f:17f)*lean);
                    if(returning){
                        HoldReturnBowl(handleHand,handleApproach,handle,handleAim,foot,top,axisR,axisF,reach,false);
                        HoldReturnBowl(supportHand,supportApproach,support,supportAim,foot,top,axisR,axisF,reach,true);
                    }else{
                        handleApproach.Hold(handle.position,handleAim.position-handle.position,
                            Vector3.ProjectOnPlane(pot.position-handle.position,Vector3.up),.70f,reach);
                        float arc=4*reach*(1-reach);
                        var workingAim=(supportAim.position-support.position).normalized;
                        var approachAim=(acting.Facing*.84f-outside*.25f+Vector3.down*.12f).normalized;
                        supportApproach.Hold(support.position,Vector3.Slerp(workingAim,approachAim,arc),
                            Vector3.ProjectOnPlane(pot.position-support.position,pot.up),.32f,reach,.053f,null,aroundRobe*arc);
                    }
                    acting.Look(Vector3.Lerp(handle.position,cup.position,Mathf.Max(tilt,Ease(.38f,.96f,elapsed))*.84f),lean*.93f);
                    bool flowing=elapsed>=1.48f && elapsed<=2.06f;
                    float transferred=Ease(1.48f,2.06f,elapsed);
                    basin?.Set(.88f*(returning?1-transferred:transferred));
                    brewer?.Set(Mathf.Lerp(.03f,.69f,returning?transferred:1-transferred));
                    var landing=target;
                    var receiving=returning?brewer:basin;
                    if(receiving!=null)landing.y=receiving.Height;
                    float flow=Ease(1.46f,1.55f,elapsed)*(1-Ease(1.96f,2.08f,elapsed));
                    room.PourStream(lip.position,landing,flowing,flow);
                    skinReview?.Sample(elapsed,foot,top,axisR,axisF);
                    if(poseTrace!=null){
                        float h=returning?HandClearance(handleHand,foot,top,axisR,axisF):1;
                        float s=returning?HandClearance(supportHand,foot,top,axisR,axisF):1;
                        float bendL=Vector3.Angle(acting.Wrist(0)-leftFore.position,acting.Knuckle(0)-acting.Wrist(0));
                        float bendR=Vector3.Angle(acting.Wrist(1)-rightFore.position,acting.Knuckle(1)-acting.Wrist(1));
                        poseTrace.WriteLine(System.FormattableString.Invariant($"{elapsed:F4}\t{reach:F4}\t{(handleHand==0?1:0)}\t{Vector3.Distance(acting.Knuckle(handleHand),handle.position):F6}\t{Vector3.Distance(acting.Knuckle(supportHand),support.position):F6}\t{h:F6}\t{s:F6}\t{bendL:F2}\t{bendR:F2}"));
                    }
                    if(flowing && servingTrace!=null){
                        var gap=lip.position-target;
                        servingTrace.WriteLine(System.FormattableString.Invariant($"{elapsed:F4}\t{Vector3.Distance(acting.Knuckle(handleHand),handle.position):F6}\t{Vector3.Distance(acting.Knuckle(supportHand),support.position):F6}\t{Vector3.ProjectOnPlane(gap,Vector3.up).magnitude:F6}\t{gap.y:F6}\t{tilt*(returning?58:47):F3}"));
                    }
                    yield return null;
                }
            }finally{
                pot.SetPositionAndRotation(home,upright);
                skinReview?.Dispose();poseTrace?.Dispose();servingTrace?.Dispose();servingTrace=null;
                room.PourStream(Vector3.zero,Vector3.zero,false);
                acting.Place(stance,0);
            }
            try{yield return MoveLid(returning,story);}
            finally{serving=false;}
        }
        IEnumerator MoveLid(bool close,JourneyRuntime story)
        {
            var lid=room.ObjectNamed("TeaKettleLid");var rest=room.ObjectNamed("TeaKettleLidRest");
            var knob=room.ObjectNamed("TeaKettleLidKnob");
            if(!lid||!rest||!knob)yield break;
            Vector3 start=lid.position;
            Vector3 end=close?lid.parent.TransformPoint(lidHome):rest.position;
            int side=acting.NearHand(knob.position);
            var approach=new HandApproach(acting,side);
            float clock=0;
            while(clock<.94f){
                if(story.Paused){yield return null;continue;}
                clock=Mathf.Min(.94f,clock+Time.deltaTime);
                float reach=Ease(0,.20f,clock)*(1-Ease(.74f,.94f,clock));
                float move=Ease(.22f,.73f,clock);
                lid.position=Vector3.Lerp(start,end,move)+Vector3.up*(.085f*Mathf.Sin(move*Mathf.PI));
                acting.PlaceAtWork(acting.basePosition,reach*.10f);acting.BendOverWork(14f*reach);
                var top=knob.position+Vector3.up*.008f;
                var facing=acting.Facing;
                approach.Hold(top,facing*.62f-Vector3.up*.55f,Vector3.down,.52f,reach,.045f);
                acting.Look(knob.position,reach*.84f);
                yield return null;
            }
            lid.position=end;acting.Place(acting.basePosition,0);
        }
        IEnumerator Draw(string id,JourneyRuntime story)
        {
            if(acting==null)yield break;
            var brush=room.ObjectNamed("WorkingBrush");
            var point=room.ObjectNamed("BrushTip");var grip=room.ObjectNamed("BrushFingers");
            var paper=room.ObjectNamed("Sheet");
            var sketch=room.ObjectNamed(id=="salonSpring"?"SpringDrawing":"FriendsDrawing");
            if(!brush||!point||!grip||!paper||!sketch)yield break;
            paper.gameObject.SetActive(false);sketch.gameObject.SetActive(true);
            var basePos=brush.position;var baseAngle=brush.rotation;
            Vector3 z=transform.forward,x=transform.right;
            drawing=true;
            var drawingHand=new HandApproach(acting,1);var paperHand=new HandApproach(acting,0);
            var surface=artist.GetComponent<BowlHandSurface>();
            var thumb=new BrushPinch(acting,surface,"Thumb");
            var index=new BrushPinch(acting,surface,"Index");
            var middle=new BrushPinch(acting,surface,"Middle");
            var handForward=acting.Facing;
            var right=Vector3.Cross(Vector3.up,handForward).normalized;
            var trace=HistoricalMotionEvidence.Open("brush-pads","seconds\treach\tthumbToShaftM\tindexToShaftM\tmiddleToShaftM\ttipAbovePaperM");
            // Anchor both soles before the writer shifts toward the far end of the page.
            acting.RememberFeet();
            float time=0;const float duration=4.10f;
            while(time<duration){
                if(!story.Paused)time+=Time.deltaTime;
                float t=Mathf.Clamp01(time/duration),work=Ease(.26f,.72f,t);
                float lift=Ease(.13f,.26f,t)*(1-Ease(.74f,.88f,t));
                Vector3 centre=paper.position;
                Vector3 ink=centre+x*Mathf.Lerp(-.147f,.098f,work)+z*(.043f*Mathf.Sin(work*7*Mathf.PI));
                var aim=(Vector3.up-handForward*.13f+right*.18f).normalized;
                brush.rotation=baseAngle;
                brush.rotation=Quaternion.FromToRotation((grip.position-point.position).normalized,Vector3.Slerp((grip.position-point.position).normalized,aim,lift))*baseAngle;
                brush.position=basePos;
                // The nib follows the upper arc both when picking up and when
                // putting down the brush. The second half may never cross the paper.
                float clearPaper=.038f*Mathf.Sin(Mathf.PI*lift);
                var tipTarget=Vector3.Lerp(point.position,ink+Vector3.up*.0006f,lift)+Vector3.up*clearPaper;
                brush.position+=tipTarget-point.position;
                float reach=Ease(0,.125f,t)*(1-Ease(.89f,1,t));
                float lean=reach*(.35f+.65f*work);
                acting.ShiftWeight(.028f*lean,.021f*lean,.038f*lean,2.5f*lean);
                acting.BendOverWork(12f*lean);
                var shaft=(grip.position-point.position).normalized;
                var radial=Vector3.ProjectOnPlane(right,shaft).normalized;
                var around=Vector3.Cross(shaft,radial).normalized;
                if(Vector3.Dot(around,handForward)<0)around=-around;
                var knuckle=grip.position+radial*.043f-around*.026f+shaft*.016f;
                // Thumb and index oppose across the 11 mm shaft. The middle pad
                // supports it slightly lower. Their visible tips, not their roots,
                // are the contacts used while the nib stays on the drawing.
                var thumbPad=grip.position-around*.0065f+shaft*.006f;
                var indexPad=grip.position+around*.0065f+shaft*.003f;
                var middlePad=grip.position+radial*.007f-shaft*.010f;
                for(int pass=0;pass<5;pass++){
                    drawingHand.Hold(knuckle,around*.75f-radial*.48f-shaft*.39f,-radial,.88f,reach,.036f);
                    thumb.Seat(thumbPad,reach);index.Seat(indexPad,reach);middle.Seat(middlePad,reach);
                    if(reach<.8f)break;
                    var miss=thumbPad-thumb.Position;
                    if(miss.sqrMagnitude<.000004f)break;
                    knuckle+=Vector3.ClampMagnitude(miss,.014f)*.90f;
                }
                paperHand.Hold(centre+x*.237f+z*.113f+Vector3.up*.021f,-z*.94f-x*.18f,Vector3.down,.09f,reach);
                acting.Look(ink,.84f);
                SetInk(sketch,work);
                if(trace!=null){
                    float Gap(Vector3 p)=>Vector3.ProjectOnPlane(p-grip.position,shaft).magnitude-.0055f;
                    trace.WriteLine(System.FormattableString.Invariant($"{time:F4}\t{reach:F3}\t{Gap(thumb.Position):F5}\t{Gap(index.Position):F5}\t{Gap(middle.Position):F5}\t{point.position.y-paper.position.y:F4}"));
                }
                yield return null;
            }
            trace?.Dispose();brush.SetPositionAndRotation(basePos,baseAngle);SetInk(sketch,1);
            acting.ShiftWeight(0,0,0,0);drawing=false;
        }
    }
}

