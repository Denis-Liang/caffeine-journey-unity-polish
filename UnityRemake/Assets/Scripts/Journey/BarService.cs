using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;
namespace CaffeineJourney.Remake
{
    // Additional station implements use the same period-specific grip and prop sockets as the long takes.
    public sealed class BarService : MonoBehaviour
    {
        [SerializeField] string room;
        [SerializeField] Transform kit;
        HistoricalStage stage;
        JourneyRuntime story;
        readonly Dictionary<string,Transform> parts=new Dictionary<string,Transform>();
        readonly Dictionary<Transform,Pose> rest=new Dictionary<Transform,Pose>();
        readonly LineRenderer[] flow=new LineRenderer[2];
        Material material;
        Figure hands;
        Transform vessel,cup,measure,switchLever,bed,shot,lid,cupLiquid;
        bool running,pouring;float shotLevel;string working;
        float waitingSeconds;
        string waitingBeat;
        Vector3 W(Vector3 v)=>transform.TransformPoint(v);
        Transform Get(string key)=>parts.TryGetValue(key,out var t)?t:null;
        internal Transform Tool(string key)=>Get(key);
        static void On(Transform t,bool show){if(t)t.gameObject.SetActive(show);}
        public void Configure(string city,Transform implements){room=city;kit=implements;}
        public void Bind(HistoricalStage set)
        {
            stage=set;
            foreach(var t in kit.GetComponentsInChildren<Transform>(true)){if(!parts.ContainsKey(t.name))parts.Add(t.name,t);rest[t]=new Pose(t.position,t.rotation);}
            if(room=="londonCoffee"){
                foreach(var key in new[]{"Mortar","Pestle"}){
                    var mill=Get(key);
                    if(mill){
                        mill.position+=transform.forward*.207f;
                        rest[mill]=new Pose(mill.position,mill.rotation);
                    }
                }
                var water=Get("WaterJug");
                if(water){
                    // Park the jug beside the tools, clear of the keeper's hips and the hot pot.
                    water.position+=transform.TransformVector(new Vector3(.33f,0,-.18f));
                    rest[water]=new Pose(water.position,water.rotation);
                }
            }
            measure=Get("GroundsMeasure");
            var actor=set.GetComponent<HistoricalPerformer>().Actor(room=="milan"?"lockPortafilter":"pourCoffee");
            if(actor)hands=new Figure(actor);
            if(hands!=null&&room=="londonCoffee")
                hands.BindReadingFloor(set.GetComponentsInChildren<MeshCollider>(true)
                    .FirstOrDefault(c=>c.transform.parent&&c.transform.parent.name=="RoomArchitecture"));
            if(room=="milan"){
                vessel=set.ObjectNamed("Portafilter");cup=set.ObjectNamed("ShotCup");switchLever=set.ObjectNamed("PumpSwitch");
                rest[switchLever]=new Pose(switchLever.position,switchLever.rotation);bed=Get("BasketCoffee");shot=Get("FinishedShot");
                bed.SetParent(vessel,true); // The measured bed remains in the basket through its bayonet turn.
                PaintMachineEnamel();
            }else{
                vessel=set.ObjectNamed("CopperPot");cup=set.ObjectNamed("LondonCup");rest[vessel]=new Pose(vessel.position,vessel.rotation);rest[cup]=new Pose(cup.position,cup.rotation);
                lid=Get("PotLid");cupLiquid=Get("LondonBrew");
                foreach(var r in set.ObjectNamed("BeanMill").GetComponentsInChildren<Renderer>(true))r.enabled=false;
            }
            material=new Material(Shader.Find("Universal Render Pipeline/Lit"));
            material.SetFloat("_Smoothness",.76f);
            for(int n=0;n<flow.Length;n++){
                var root=new GameObject("Brew stream "+(n+1));root.transform.SetParent(transform,false);
                var line=root.AddComponent<LineRenderer>();line.sharedMaterial=material;line.useWorldSpace=true;line.positionCount=10;
                line.widthMultiplier=.0038f;line.numCapVertices=3;line.enabled=false;flow[n]=line;
            }
        }
        Material enamel;
        void PaintMachineEnamel()
        {
            // The bar's machine panels in the green of the first version's machine; only this room's
            // merged architecture is touched, the shared EnamelRed asset stays as it is.
            var shell=stage.GetComponentsInChildren<Renderer>(true).FirstOrDefault(r=>r.name=="RoomArchitecture");
            if(!shell)return;
            var mats=shell.sharedMaterials;
            for(int i=0;i<mats.Length;i++){
                if(!mats[i]||mats[i].name!="EnamelRed")continue;
                enamel=new Material(mats[i]){name="MilanEnamelGreen"};
                enamel.SetColor("_BaseColor",new Color(.10f,.33f,.25f));
                enamel.SetFloat("_Metallic",.16f);enamel.SetFloat("_Smoothness",.84f);
                mats[i]=enamel;
            }
            shell.sharedMaterials=mats;
        }
        void ResetPose(Transform t){var p=rest[t];t.SetPositionAndRotation(p.position,p.rotation);}
        void Line(int n,Vector3 from,Vector3 to,bool enabled,Color colour){
            var l=flow[n];l.enabled=enabled;if(!enabled)return;
            material.SetColor("_BaseColor",colour);
            for(int i=0;i<l.positionCount;i++){float u=i/(float)(l.positionCount-1);var v=Vector3.Lerp(from,to,u);v.y=Mathf.Lerp(from.y,to.y,u*u);l.SetPosition(i,v);}
        }
        void LidAttached(bool present){
            foreach(var t in vessel.GetComponentsInChildren<Transform>(true))
                if(t.name=="Domed lid"||t.name=="Turned finial")On(t,present);
            On(lid,!present);
        }
        public void Restore(JourneyRuntime game)
        {
            story=game;working=null;pouring=false;cupFill=0;foreach(var f in flow)f.enabled=false;running=false;
            string node=game.CurrentNodeId;ResetPose(measure);
            if(node!=waitingBeat){waitingBeat=node;waitingSeconds=0;}
            if(hands!=null)hands.Root.localPosition=hands.basePosition;
            On(Get("SpoonCoffee"),room=="milan" && node=="milanDose");
            if(room=="milan"){
                On(bed,game.Mark("espressoDosed")=="true"||node=="milanDosed");running=node=="milanRunning";
                bool served=node=="milanStopped"||node=="milanBar"||game.Mark("espressoStopped")=="true";
                shotLevel=running?.35f:served?1:0;ShowShot();ResetPose(switchLever);if(running)switchLever.Rotate(transform.right,19,Space.World);
                return;
            }
            ResetPose(vessel);ResetPose(cup);ResetPose(Get("Pestle"));ResetPose(Get("WaterJug"));ResetPose(lid);
            bool ground=game.Mark("londonGround")=="true"||node!="londonCoffeePrep" && node!="londonCoffeeArrival";
            On(Get("WholeBeans"),!ground);On(Get("GroundsInMortar"),ground&&node=="londonGround");
            bool hot=node=="londonGroundsInPot"||node=="londonInfusing";
            bool brew=game.Mark("londonWet")=="true"||node=="londonInfusing"||node=="londonBrewed";
            bool closed=node=="londonBrewed"||game.Mark("londonBrewed")=="true";
            if(hot)vessel.position=BrazierTop();
            LidAttached(closed);On(Get("WaterInPot"),brew&&!closed);Get("WaterInPot").position=vessel.position+Vector3.up*.169f;
            bool poured=node=="londonPoured"||game.Mark("londonPoured")=="true" || game.Mark("londonCupOnTable")=="true";
            if(node=="londonCoffeePrep")AtMortar();
            if(game.Mark("londonCupOnTable")=="true")cup.position=ReadingSpot();
            On(cupLiquid,poured);cupLiquid.position=cup.position+Vector3.up*.046f;
        }
        Vector3 BrazierTop()=>Get("Brazier").position+Vector3.up*.084f;
        Vector3 ReadingSpot()=>W(new Vector3(-.07f,.852f,-.20f));
        void ShowShot(){
            if(!shot)return;
            On(shot,shotLevel>.006f);
            shot.position=cup.position+Vector3.up*Mathf.Lerp(.012f,.049f,shotLevel);
        }
        void LateUpdate()
        {
            if(story==null||!isActiveAndEnabled)return;
            if(room=="milan"){
                if(hands!=null && !story.Busy && string.IsNullOrEmpty(working) && hands.Root.gameObject.activeInHierarchy)
                    AttendMachine(story.CurrentNodeId);
                if(running && !story.Paused)shotLevel=Mathf.Min(.94f,shotLevel+Time.deltaTime*.17f);
                ShowShot();
                if(running){
                    var end=shot.position;var col=Color.Lerp(new Color(.12f,.045f,.013f),new Color(.51f,.255f,.068f),shotLevel*.66f);
                    for(int i=0;i<2;i++)Line(i,Get(i==0?"JetLeft":"JetRight").position,end+transform.right*((i==0?-1:1)*.013f),true,col);
                }
            }else if(pouring&&cupLiquid){On(cupLiquid,true);cupLiquid.position=cup.position+Vector3.up*.044f;}
        }
        void AttendMachine(string beat)
        {
            waitingSeconds+=Time.deltaTime;
            bool dial=beat=="milanLocked"||beat=="milanCup";
            bool drawing=beat=="milanRunning";
            bool served=beat=="milanStopped"||beat=="milanBar";
            var target=served||drawing?cup.position:dial?switchLever.position:vessel.position;
            float check=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.28f,.92f,waitingSeconds));
            float lifted=Mathf.SmoothStep(0,1,Mathf.InverseLerp(1.85f,2.73f,waitingSeconds));
            var customer=hands.head.position+hands.Facing*1.22f+Across*.42f-Vector3.up*.09f;
            float lean=drawing?8.0f:dial?4.0f:2.2f;
            hands.Address(target,(drawing?.58f:.34f)*check,lean*check);
            var gaze=Vector3.Lerp(customer,target,Mathf.Lerp(check,drawing?.98f:served?.25f:.72f,lifted));
            hands.Look(gaze,.95f);
            int ready=hands.NearHand(target);
            hands.RestAtSide(1-ready,.047f,.023f);
            // Once locked in the group the handle supports itself. Leave the
            // working hand free to indicate the switch and then watch the shot.
            float mark=(dial||served)?check*(1-lifted):0;
            hands.RestAtSide(ready,.096f+mark*.11f,.042f+mark*.096f);
        }
        public bool OwnsPump=>room=="milan";
        float cupFill;
        public void ReceiveStream(bool active)
        {
            if(room!="londonCoffee"||story==null||story.CurrentNodeId!="londonBrewed")return;
            if(!active){if(cupFill<.001f)On(cupLiquid,false);return;}
            cupFill=Mathf.Clamp01(cupFill+Time.deltaTime*1.03f);
            On(cupLiquid,true);cupLiquid.position=cup.position+Vector3.up*Mathf.Lerp(.012f,.046f,cupFill);
        }
        public bool Supports(string id)=>room=="milan"?id=="doseGrounds"||id=="startPump"||id=="stopPump"||id=="placeCup"||id=="liftShot":
            id=="grindBeans"||id=="tipGrounds"||id=="addHotWater"||id=="liftFromHeat"||id=="layCup";
        public bool TryView(out Vector3 camera,out Vector3 focus)
        {
            camera=focus=Vector3.zero;
            bool drawing=room=="milan" && story!=null && story.CurrentNodeId=="milanRunning" && !HistoricalPerformer.LegacyBarView;
            if(string.IsNullOrEmpty(working) && !drawing)return false;
            bool london=room=="londonCoffee";
            if(london){camera=W(new Vector3(-1.02f,1.54f,-1.21f));focus=W(new Vector3(-.28f,1.12f,.03f));}
            else if(HistoricalPerformer.LegacyBarView){camera=W(new Vector3(.86f,1.45f,-1.18f));focus=W(new Vector3(-.24f,1.075f,-.15f));}
            else if(drawing || working=="startPump" || working=="stopPump"){
                // Close on the spout: cup under the jets, the switch hand above.
                camera=W(new Vector3(.40f,1.27f,-.63f));focus=W(new Vector3(-.19f,1.03f,-.07f));
            }
            else{camera=W(HistoricalPerformer.MilanWorkEye);focus=W(HistoricalPerformer.MilanWorkFocus+new Vector3(.04f,-.04f,.03f));}
            return true;
        }
        IEnumerator Move(float duration,Action<float> update){
            float t=0;while(t<duration){if(!story.Paused){t=Mathf.Min(t+Time.deltaTime,duration);var x=t/duration;update(x*x*(3-2*x));}yield return null;}
        }
        Vector3 Across=>Vector3.Cross(Vector3.up,hands.Facing);
        Vector3 CounterStep(Vector3 job,float distance,float limit)
        {
            var horizontal=Vector3.ProjectOnPlane(job-hands.head.position,Vector3.up);
            var move=Vector3.ClampMagnitude(horizontal-hands.Facing*distance,limit);
            return hands.Root.parent.InverseTransformVector(move);
        }
        // The gathered apron projects 23–30 cm in front of the restored hip at
        // counter height. Set the feet before the reach and take the remainder
        // from the upper trunk, keeping the hem clear of the counter moulding.
        void PlaceOperator(Vector3 feet,float dip,float lean)
        {
            hands.Place(feet,dip);
            float hip=transform.InverseTransformPoint(hands.hips.position).z;
            float safe=room=="milan"?Mathf.Min(hip,-.757f):Mathf.Max(hip,.634f);
            if(Mathf.Abs(safe-hip)>.0001f)
                hands.Place(feet+hands.Root.parent.InverseTransformVector(transform.forward*(safe-hip)),dip);
            hands.BendOverWork(lean);
        }
        Vector3 mortarStance;
        void AtMortar()
        {
            var mortar=Get("Mortar");var shaft=Get("PestleGrip");
            mortarStance=hands.basePosition+CounterStep(mortar.position,.52f,.54f);
            PlaceOperator(mortarStance,.064f,8f);
            int side=hands.NearHand(shaft.position);float sign=side==0?-1:1;
            // The keeper is already attending the mortar when the player accepts
            // the grinding task, with both hands on this side of the copper pot.
            var across=Across;
            var toolRest=shaft.position+across*(sign*.085f)-hands.Facing*.11f+Vector3.up*.107f;
            var braceRest=mortar.position-across*(sign*.13f)-hands.Facing*.105f+Vector3.up*.185f;
            hands.Grip(side,toolRest,hands.Facing+Vector3.down*.29f,.35f,Vector3.down);
            hands.Grip(1-side,braceRest,hands.Facing+Vector3.down*.25f,.35f,Vector3.down);
        }
        static void WrapSegment(Transform bone,Vector3 endpoint,Vector3 axisPoint,Vector3 axis,float winding,float amount)
        {
            var origin=bone.position;var segment=endpoint-origin;
            var flat=Vector3.ProjectOnPlane(origin-axisPoint,axis);
            float radius=flat.magnitude,length=segment.magnitude;
            if(radius<.007f||length<.004f)return;
            float drop=Mathf.Clamp(Vector3.Dot(segment,axis),-length*.39f,length*.32f);
            float chord=Mathf.Sqrt(Mathf.Max(.00001f,length*length-drop*drop));
            // Account for the straight bones between outer knuckle pads: their
            // chord, as well as their endpoints, must stay outside the wood.
            float seat=Mathf.Max(.024f,Mathf.Sqrt(.021f*.021f+chord*chord*.25f));
            seat=Mathf.Clamp(seat,Mathf.Abs(radius-chord)+.0001f,radius+chord-.0001f);
            float cosine=Mathf.Clamp((radius*radius+seat*seat-chord*chord)/(2*radius*seat),-1,1);
            var bearing=Quaternion.AngleAxis(winding*Mathf.Acos(cosine)*Mathf.Rad2Deg,axis)*flat.normalized;
            var next=origin-flat+axis*drop+bearing*seat;
            var bend=Quaternion.FromToRotation(segment,next-origin);
            bone.rotation=Quaternion.RotateTowards(Quaternion.identity,bend,62f*amount)*bone.rotation;
        }
        IEnumerator Grind()
        {
            var pestle=Get("Pestle");var grip=Get("PestleGrip");var mortar=Get("Mortar");var at=rest[pestle];
            int workingSide=hands.NearHand(grip.position);int supportSide=1-workingSide;
            var tool=new HandApproach(hands,workingSide);var brace=new HandApproach(hands,supportSide);
            var side=Across*(supportSide==0?-1:1);
            var near=(-hands.Facing-side*.32f).normalized;
            // Reach the opposite bronze lug from outside. Its upper bar is 79 mm
            // above the foot. The hand on the pestle circles the vertical shaft.
            var lug=mortar.position+side*.093f+Vector3.up*.091f;
            var step=CounterStep(mortar.position,.32f,.07f);
            // The copper pot stands between the left sleeve and the mortar. First
            // carry the hand sideways on the keeper's side of the bench, then reach in.
            var detour=mortar.position-hands.Facing*.116f+side*.126f+Vector3.up*.20f;
            var thumb=hands.Digit(workingSide,"Thumb1");var thumbEnd=hands.Digit(workingSide,"Thumb2");
            var index=hands.Digit(workingSide,"Index3");var middle=hands.Digit(workingSide,"Middle3");
            var thumbRest=thumb.localRotation;
            var stance=mortarStance;
            using(var log=HistoricalMotionEvidence.Open("grind-contact","phase\tweight\ttoolErrorM\tlugErrorM\tknuckleToShaftM\tbraceHeightAboveBoardM\tthumbToShaftM\tmiddleToShaftM\tthumbFingerOppositionCos\ttoolPalmUpDot\tbraceToCopperShellM"))
            {
                yield return Move(2.63f,t=>{
                    float reach=Mathf.SmoothStep(0,1,Mathf.InverseLerp(0,.22f,t))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.79f,1,t)));
                    float turn=Mathf.InverseLerp(.23f,.77f,t),envelope=Mathf.Sin(turn*Mathf.PI);
                    float cycle=turn*Mathf.PI*7f;
                    PlaceOperator(stance+step*reach,Mathf.Lerp(.064f,.101f,reach),Mathf.Lerp(8f,16f,reach));
                    hands.Look(mortar.position+Vector3.up*.085f,reach);
                    pestle.position=at.position+(transform.right*(Mathf.Cos(cycle)*.022f)+Vector3.up*(Mathf.Abs(Mathf.Sin(turn*Mathf.PI*4))*.039f)+transform.forward*(Mathf.Sin(cycle)*.017f))*envelope;
                    pestle.rotation=Quaternion.AngleAxis(12*envelope*Mathf.Cos(cycle),transform.forward)*at.rotation;
                    var shaft=pestle.rotation*Quaternion.Inverse(at.rotation)*Vector3.up;
                    var target=grip.position+near*.031f+shaft*.022f;
                    var along=(hands.Facing*.80f+side*.34f-shaft*.34f).normalized;
                    var inward=(-near*.92f-shaft*.39f).normalized;
                    var shift=Vector3.zero;
                    Vector3 ToShaft(Vector3 world)=>Vector3.ProjectOnPlane(world-grip.position,shaft);
                    for(int pass=0;pass<4;pass++){
                        tool.Hold(target+shift,along,inward,.99f,reach);
                        thumb.localRotation=thumbRest;
                        var fingerSide=ToShaft((middle.position+index.position)*.5f).normalized;
                        var thumbTarget=grip.position-fingerSide*.027f+shaft*Vector3.Dot(thumbEnd.position-grip.position,shaft);
                        var turnThumb=Quaternion.FromToRotation(thumbEnd.position-thumb.position,thumbTarget-thumb.position);
                        thumb.rotation=Quaternion.RotateTowards(Quaternion.identity,turnThumb,35*reach)*thumb.rotation;
                        if(pass<2)shift-=Vector3.ClampMagnitude(ToShaft((thumbEnd.position+middle.position)*.5f),.035f)*reach;
                        if(pass<3){
                            var outward=Vector3.ProjectOnPlane(near,shaft).normalized;
                            float depth=Vector3.Dot(ToShaft(target+shift),outward);
                            shift+=outward*Mathf.Max(0,.033f-depth);
                            float palmMiss=0;
                            void KeepPalm(Vector3 pt){
                                var flat=ToShaft(pt);float elevation=Vector3.Dot(pt-grip.position,shaft);
                                if(elevation<-.085f||elevation>.079f)return;
                                var lateral=flat-outward*Vector3.Dot(flat,outward);
                                if(lateral.magnitude>=.027f)return;
                                palmMiss=Mathf.Max(palmMiss,Mathf.Sqrt(.027f*.027f-lateral.sqrMagnitude)-Vector3.Dot(flat,outward));
                            }
                            KeepPalm(hands.Knuckle(workingSide));KeepPalm(Vector3.Lerp(hands.Wrist(workingSide),hands.Knuckle(workingSide),.5f));
                            foreach(var family in gripFamilies)KeepPalm(hands.Digit(workingSide,family+"1").position);
                            shift+=outward*Mathf.Clamp(palmMiss,0,.036f)*reach;
                        }
                    }
                    float winding=Vector3.Dot(Vector3.Cross(shaft,near),side)>0?1:-1;
                    foreach(var family in gripFamilies){
                        var d1=hands.Digit(workingSide,family+"1");var d2=hands.Digit(workingSide,family+"2");var d3=hands.Digit(workingSide,family+"3");
                        WrapSegment(d1,d2.position,grip.position,shaft,winding,reach);
                        WrapSegment(d2,d3.position,grip.position,shaft,winding,reach);
                        var tip=d3.position+d3.rotation*Quaternion.Inverse(d2.rotation)*(d3.position-d2.position)*.68f;
                        WrapSegment(d3,tip,grip.position,shaft,winding,reach);
                    }
                    WrapSegment(thumb,thumbEnd.position,grip.position,shaft,-winding,reach);
                    var thumbPad=thumbEnd.position+thumbEnd.rotation*Quaternion.Inverse(thumb.rotation)*(thumbEnd.position-thumb.position)*.63f;
                    WrapSegment(thumbEnd,thumbPad,grip.position,shaft,-winding,reach);
                    // Fit the turned handle in the gap between the actual thumb
                    // pad and metacarpals. The bronze bore easily allows this offset.
                    var woodSide=Vector3.ProjectOnPlane(near,shaft).normalized;
                    pestle.position-=(woodSide*.0118f+Vector3.Cross(shaft,woodSide)*.0062f)*reach;
                    var guard=Vector3.zero;var away=Vector3.ProjectOnPlane(mortar.position-vessel.position,Vector3.up).normalized;
                    for(int pass=0;pass<3;pass++){
                        brace.Hold(lug,(hands.Facing*.79f-side*.28f-Vector3.up*.12f).normalized,(-side*.8f+Vector3.down*.45f).normalized,.74f,reach,.038f,detour,guard);
                        if(pass==2||reach<.01f||reach>.99f)break;
                        float chestGap=1,copperGap=1;
                        void Clear(Vector3 pt){
                            var centre=Vector3.Lerp(hands.hips.position,hands.chest.position,Mathf.InverseLerp(hands.hips.position.y,hands.chest.position.y,pt.y));
                            var fromCore=pt-centre;float lateral=Mathf.Abs(Vector3.Dot(fromCore,Across));
                            if(pt.y>hands.hips.position.y-.20f && lateral<.245f){
                                float breast=.174f*Mathf.Sqrt(1-Mathf.Pow(lateral/.245f,2))+.027f;
                                chestGap=Mathf.Min(chestGap,Vector3.Dot(fromCore,hands.Facing)-breast);
                            }
                            var diff=pt-vessel.position;var flat=Vector3.ProjectOnPlane(diff,Vector3.up);
                            if(diff.y>-.01f&&diff.y<.25f&&flat.magnitude<.117f)
                                copperGap=Mathf.Min(copperGap,Vector3.Dot(flat,away)-.119f);
                        }
                        Clear(hands.Wrist(supportSide));Clear(hands.Knuckle(supportSide));
                        foreach(var name in braceJoints)Clear(hands.Digit(supportSide,name).position);
                        if(chestGap>=0&&copperGap>=0)break;
                        guard+=hands.Facing*Mathf.Clamp(-chestGap,0,.17f)+away*Mathf.Clamp(-copperGap,0,.10f);
                    }
                    if(turn>.55f){On(Get("WholeBeans"),false);On(Get("GroundsInMortar"),true);}
                    if(log!=null){
                        var k=hands.Knuckle(workingSide);var b=hands.Knuckle(supportSide);
                        float copper=1;
                        foreach(var joint in braceJoints){
                            var finger=hands.Digit(supportSide,joint);if(!finger)continue;
                            var relative=finger.position-vessel.position;
                            if(relative.y>-.006f && relative.y<.220f)
                                copper=Mathf.Min(copper,Vector3.ProjectOnPlane(relative,Vector3.up).magnitude-.091f);
                        }
                        var th=ToShaft(thumbEnd.position);var mid=ToShaft(middle.position);
                        log.WriteLine(FormattableString.Invariant($"{t:F4}\t{reach:F4}\t{Vector3.Distance(k,target+shift):F6}\t{Vector3.Distance(b,lug):F6}\t{ToShaft(k).magnitude:F6}\t{b.y-mortar.position.y:F6}\t{th.magnitude:F6}\t{mid.magnitude:F6}\t{Vector3.Dot(th.normalized,mid.normalized):F4}\t{Vector3.Dot(hands.PalmNormal(workingSide),Vector3.up):F4}\t{copper:F6}"));
                    }
                });
            }
            ResetPose(pestle);PlaceOperator(stance,.064f,8f);
        }
        static readonly string[] gripFamilies={"Index","Middle","Ring","Little"};
        static readonly string[] braceJoints={"Thumb2","Index1","Index2","Index3","Middle1","Middle2","Middle3","Ring2","Ring3","Little2","Little3"};
        // The player sees the hand land before the tool moves. A single pose is
        // sampled through approach, transport, set-down and withdrawal.
        IEnumerator WorkTool(Func<Vector3> centre,Func<Vector3> aim,Func<Vector3> normal,
            float curl,float duration,Action<float> move,Action<float> support=null)
        {
            int side=hands.NearHand(centre());var hold=new HandApproach(hands,side);
            var stance=hands.basePosition;var headStart=hands.head.position;var forward=hands.Facing;
            void Frame(float reach){
                var job=centre();var delta=Vector3.ProjectOnPlane(job-headStart,Vector3.up);
                float depth=Vector3.Dot(delta,forward);
                var sideways=Vector3.ClampMagnitude(delta-forward*depth,.71f);
                var shift=sideways+forward*Mathf.Clamp(depth-.33f,-.07f,.050f);
                PlaceOperator(stance+hands.Root.parent.InverseTransformVector(shift)*reach,.073f*reach,reach*13f);
                hold.Hold(job,aim(),normal(),curl,reach);
                support?.Invoke(reach);hands.Look(job,.84f*reach);
            }
            yield return Move(.43f,t=>Frame(t));
            yield return Move(duration,t=>{move(t);Frame(1);});
            yield return Move(.37f,t=>Frame(1-t));
            hands.Place(stance,0);
        }
        IEnumerator Dose(bool london)
        {
            var target=vessel.position+Vector3.up*(london?.225f:.053f);
            var g=Get("MeasureGrip");Vector3 s=measure.position;Quaternion q=measure.rotation;
            var spoonContents=Get("SpoonCoffee");On(spoonContents,true);
            var pan=london?Get("GroundsInMortar"):null;
            yield return WorkTool(()=>g.position+Vector3.up*.016f,()=>hands.Facing*.83f+transform.right*.25f,
                ()=>Vector3.down,.79f,1.58f,t=>{
                    float pick=Mathf.SmoothStep(0,1,Mathf.Clamp01(t/.45f));
                    float settle=Mathf.SmoothStep(0,1,Mathf.Clamp01((t-.76f)/.24f));
                    float tilt=Mathf.Clamp01(Mathf.Min((t-.38f)/.18f,(.86f-t)/.15f));
                    measure.position=Vector3.Lerp(s,target,pick*(1-settle))+Vector3.up*.048f*Mathf.Sin(t*Mathf.PI);
                    measure.rotation=Quaternion.AngleAxis(-70*tilt,transform.forward)*q;
                    if(t>.59f){On(spoonContents,false);if(london)On(pan,false);else On(bed,true);}
                });
            ResetPose(measure);
        }
        IEnumerator MoveCopper(Vector3 to,bool lidded)
        {
            var start=vessel.position;
            Vector3 Grip()=>vessel.position-transform.right*.151f+Vector3.up*.123f;
            int handle=hands.NearHand(Grip());
            var cover=new HandApproach(hands,1-handle);
            yield return WorkTool(Grip,()=>hands.Facing*.79f+transform.right*.29f+Vector3.down*.18f,()=>transform.right,
                .92f,.78f,t=>vessel.position=Vector3.Lerp(start,to,t)+Vector3.up*(.069f*Mathf.Sin(t*Mathf.PI)),
                lidded?(Action<float>)(reach=>cover.Hold(vessel.position+Vector3.up*.281f,hands.Facing+Vector3.down*.14f,Vector3.down,.46f,reach)):null);
        }
        IEnumerator CarryCup(Vector3 to,float lift)
        {
            var start=cup.position;
            var loop=Array.Find(cup.GetComponentsInChildren<Renderer>(true),r=>r.name.StartsWith("Loop handle",StringComparison.Ordinal));
            var offset=loop?loop.bounds.center-start:transform.right*(room=="milan"?.058f:.067f)+Vector3.up*.041f;
            var outwards=Vector3.ProjectOnPlane(offset,Vector3.up).normalized;
            bool landed=room!="milan";
            yield return WorkTool(()=>cup.position+offset+outwards*.009f,()=>hands.Facing*.86f-outwards*.27f+Vector3.down*.10f,
                ()=>-outwards,.76f,.84f,t=>{
                    cup.position=Vector3.Lerp(start,to,t)+Vector3.up*(lift*Mathf.Sin(t*Mathf.PI));
                    // Porcelain foot meets the drip tray (or the counter after the shot).
                    if(!landed && t>=.985f){landed=true;JourneySound.Play("KilnBowl",.74f);}
                });
        }
        public IEnumerator Perform(string id,JourneyRuntime game)
        {
            story=game;working=id;
            try{
                if(id=="grindBeans"){yield return Grind();yield break;}
                if(id=="tipGrounds"||id=="doseGrounds"){
                    yield return Dose(room=="londonCoffee");
                    if(room=="londonCoffee")yield return MoveCopper(BrazierTop(),false);
                    yield break;
                }
                if(id=="addHotWater"){
                    var jug=Get("WaterJug");var lip=Get("WaterJugLip");var grip=Get("WaterJugGrip");var head=Get("WaterInPot");
                    var p=rest[jug];var to=vessel.position+Vector3.up*.166f;On(head,true);
                    Vector3 Inward()=>Vector3.ProjectOnPlane(jug.position-grip.position,Vector3.up).normalized;
                    yield return WorkTool(()=>grip.position-Inward()*.012f,()=>hands.Facing*.83f+Inward()*.25f-Vector3.up*.14f,Inward,.8f,1.83f,t=>{
                        float h=Mathf.SmoothStep(0,1,Mathf.Clamp01(Mathf.Min(t/.33f,(1-t)/.20f)));
                        jug.SetPositionAndRotation(p.position,Quaternion.AngleAxis(41*h,transform.forward)*p.rotation);
                        jug.position+=(to+Vector3.up*.159f-lip.position)*h;
                        head.position=vessel.position+Vector3.up*Mathf.Lerp(.075f,.166f,Mathf.InverseLerp(.26f,.72f,t));
                        Line(0,lip.position,head.position,t>.29f&&t<.78f,new Color(.59f,.64f,.61f));
                    });ResetPose(jug);yield break;
                }
                if(id=="liftFromHeat"){
                    var a=lid.position;var b=vessel.position+Vector3.up*.213f;
                    yield return WorkTool(()=>lid.position+Vector3.up*.061f,()=>hands.Facing+Vector3.down*.17f,()=>Vector3.down,
                        .50f,.65f,t=>lid.position=Vector3.Lerp(a,b,t)+Vector3.up*.056f*Mathf.Sin(t*Mathf.PI));
                    LidAttached(true);On(Get("WaterInPot"),false);
                    yield return MoveCopper(rest[vessel].position,true);yield break;
                }
                if(id=="layCup"){pouring=true;yield return CarryCup(ReadingSpot(),.103f);yield break;}
                if(id=="placeCup"||id=="liftShot"){
                    yield return CarryCup(id=="placeCup"?stage.ObjectNamed("CoffeeJet").position+Vector3.down*.093f:
                        W(new Vector3(.23f,1.03f,-.24f)),id=="placeCup"?.074f:.056f);
                    yield break;
                }
                if(id=="startPump"||id=="stopPump"){
                    bool start=id=="startPump";var p=rest[switchLever];
                    var contact=switchLever.GetComponent<Renderer>();var half=contact?contact.bounds.extents.z:.010f;
                    Vector3 Face()=>contact?contact.bounds.center-hands.Facing*(half+.012f):switchLever.position;
                    yield return WorkTool(Face,()=>hands.Facing+Vector3.up*.12f,()=>hands.Facing,.21f,.54f,t=>{
                        switchLever.rotation=Quaternion.AngleAxis(19*(start?t:1-t),transform.right)*p.rotation;
                        if(t>.48f)running=start;
                    });
                    if(start)shotLevel=.02f;else shotLevel=1;
                }
            }finally{working="";pouring=false;foreach(var f in flow)f.enabled=false;}
        }
        void OnDestroy(){if(material)Destroy(material);if(enamel)Destroy(enamel);}
    }
}
