using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

namespace CaffeineJourney.Remake
{
    // Tea and utensils are metres in world space. Only one operation may own them at a time.
    public sealed partial class KyotoPreparation : MonoBehaviour
    {
        JourneyRuntime story;
        Transform service,pot,lid,lidGrip,scoop,scoopGrip,scoopLip,dry,pitcher,pitcherGrip,pitcherLip,board,boardL,boardR;
        Transform cupA,cupB,leavesInPot,scoopSurface,loopSurface,sideHandle;
        Renderer[] counterPlanks;
        Bounds counterSurface;
        KyotoGuestSequence.Figure host;
        LineRenderer water;
        Material waterMat;
        bool pressedUtensil;
        Vector2 pressedAt;
        Vector3 restLidOffset, restScoop,restPitcher,restBoard,startCupA,startCupB,leavesHome;
        Quaternion rotScoop,rotPitcher,rotBoard;
        static Transform Part(Transform parent,string n)=>parent.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==n);
        public void Bind(Transform teaStation,JourneyRuntime runtime)
        {
            story=runtime;service=teaStation;
            Transform S(string n)=>Part(service,n);
            Transform P(string n)=>Part(transform,n);
            scoop=P("Scoop");scoopGrip=P("ScoopGrip");scoopLip=P("ScoopLip");dry=P("DryLeaves");
            pitcher=P("WaterPitcher");pitcherGrip=P("PitcherGrip");pitcherLip=P("PitcherLip");
            scoopSurface=P("Split culm, pared opening");loopSurface=P("Pulled handle");
            board=P("ServingBoard");boardL=P("BoardLeft");boardR=P("BoardRight");
            pot=S("PotRoot");lid=S("Lid");lidGrip=S("LidGrip");cupA=S("CupA");cupB=S("CupB");
            sideHandle=S("SideHandle");
            counterPlanks=Enumerable.Range(0,3).Select(i=>S("CedarPlank"+i).GetComponent<Renderer>()).ToArray();
            if(!scoop||!pitcher||!board||!pot||!lid||!cupA||!cupB)throw new InvalidOperationException("The Kyoto preparation kit lost a socket.");
            var old=S("ScoopShaft");if(old)old.gameObject.SetActive(false);
            startCupA=cupA.localPosition;startCupB=cupB.localPosition;
            restLidOffset=lid.localPosition;
            leavesHome=dry.localPosition;
            // FBX studio exports share the same Blender/Unity axis conversion as the service.
            rotScoop=Quaternion.AngleAxis(165,Vector3.up)*scoop.rotation*Quaternion.Euler(0,-35,0);
            rotPitcher=Quaternion.AngleAxis(96,Vector3.up)*pitcher.rotation;rotBoard=board.rotation;
            leavesInPot=Instantiate(dry,pot,false);leavesInPot.name="Spent sencha";leavesInPot.localScale=dry.localScale;
            host=new KyotoGuestSequence.Figure(service);
            var bind=new ArmBindPose(service);
            prepHands=new[]{new UtensilHand(host,0,bind),new UtensilHand(host,1,bind)};
            BindServingLegs();
            var o=new GameObject("Hot water");o.transform.SetParent(transform,false);
            water=o.AddComponent<LineRenderer>();water.positionCount=14;water.numCapVertices=3;water.widthMultiplier=.005f;
            waterMat=new Material(Shader.Find("Universal Render Pipeline/Lit")){color=new Color(.65f,.73f,.67f)};
            waterMat.SetFloat("_Smoothness",.95f);water.sharedMaterial=waterMat;water.enabled=false;
        }
        public void Restore(string beat)
        {
            pressedUtensil=false;water.enabled=false;
            counterSurface=counterPlanks[0].bounds;
            for(int i=1;i<counterPlanks.Length;i++)counterSurface.Encapsulate(counterPlanks[i].bounds);
            if(beat=="kyotoPrepare" || beat=="kyotoSteep" || beat=="kyotoReady" || beat=="kyotoPoured")RestAtCounter();
            Vector3 datum=service.position;
            // The loaded end rests on cedar; just the end of the scoop handle
            // projects over the seller's edge, with room for the opposing thumb.
            restScoop=datum+new Vector3(-.285f,.844f,.029f);
            restPitcher=datum+new Vector3(-.501f,.841f,-.090f);
            var a=cupA.parent.TransformPoint(startCupA);var b=cupB.parent.TransformPoint(startCupB);
            restBoard=(a+b)*.5f-Vector3.up*.005f;
            scoop.SetPositionAndRotation(restScoop,rotScoop);
            pitcher.SetPositionAndRotation(restPitcher,rotPitcher);
            board.SetPositionAndRotation(restBoard,rotBoard);
            bool prepared=story.Mark("senchaLeaves")=="true";
            dry.gameObject.SetActive(!prepared);
            dry.localPosition=leavesHome;
            leavesInPot.gameObject.SetActive(prepared);leavesInPot.position=pot.position+Vector3.up*.050f;
            lid.localPosition=restLidOffset;
            if(beat=="kyotoPrepare" || beat=="kyotoSteep")
                lid.position+=new Vector3(.150f,-.127f,.021f); // the unglazed foot rests on the cedar on the seller's left
            if(story.Mark("senchaOnStands")=="true")
            {
                var arrival=TrayDestination();
                board.position=arrival;
                if(beat=="kyotoGuests")
                {
                    cupA.position=a+(arrival-restBoard);
                    cupB.position=b+(arrival-restBoard);
                }
            }
        }
        Vector3 TrayDestination()=>restBoard+new Vector3(.22f,.0f,.09f);
        void RestAtCounter()
        {
            // The FBX's first keys already reach into the worktop. Before work,
            // both hands hang on the seller's side of the back edge.
            host.Neutral();
            for(int side=0;side<2;side++)host.RestAtSide(side,-.018f,.024f);
        }
        static float Ease(float t)=>t*t*(3-2*t);
        static float Segment(float t,float a,float b)=>Ease(Mathf.InverseLerp(a,b,t));
        IEnumerator Timed(float seconds,Action<float> pose)
        {
            float t=0;pose(0);
            while(t<1)
            {
                if(!story.Paused){t=Mathf.Min(1,t+Time.deltaTime/seconds);pose(t);}
                yield return null;
            }
        }
        static void Align(Transform obj,Transform socket,Vector3 target,Quaternion rot)
        {obj.rotation=rot;obj.position+=target-socket.position;}
        IEnumerator Handle(Transform item,Transform grip,Transform lip,string id)
        {
            bool leaf=id=="addSenchaLeaf";int side=1;
            Vector3 counter=item.position;Quaternion flat=item.rotation;
            host.RememberFeet();
            BeginHandWork();
            var workingHand=prepHands[side];
            Vector3 gripAtRest=grip.position;
            Vector3 target=pot.position+Vector3.up*(leaf?.198f:.233f);
            Vector3 originalLip=lip.position;
            Vector3 toVessel=Vector3.ProjectOnPlane(lip.position-gripAtRest,Vector3.up).normalized;
            Vector3 axle=Vector3.Cross(Vector3.up,toVessel).normalized;
            // The culm is banked in its resting position. Its true lip edges sit
            // at different heights; a horizontal imaginary pinch misses one edge.
            var piece=leaf?scoopSurface:loopSurface;
            var across=piece.TransformVector(leaf?Vector3.right:Vector3.up).normalized;
            float indexSide=workingHand.IndexSide(across);
            Quaternion angled=Quaternion.AngleAxis(leaf?52:44,axle)*flat;
            Vector3 lidHome=lid.position;
            Vector3 lidRested=lid.parent.TransformPoint(restLidOffset);
            yield return Timed(leaf?3.15f:4.4f,t=>{
                float glance=Segment(t,.0f,.105f);float grasp=Segment(t,.025f,.188f);float lift=Segment(t,.218f,.34f);
                float endPour=leaf?.65f:.69f;
                float pour=Segment(t,.30f,.47f),upright=Segment(t,endPour+.020f,.81f);
                float handBack=Segment(t,.87f,1);
                float carryTurn=Segment(t,leaf?.30f:.22f,leaf?.43f:.38f)*(1-Segment(t,.73f,leaf?.805f:.85f));
                var workingYaw=Quaternion.AngleAxis((leaf?-165f:-96f)*carryTurn,Vector3.up);
                Quaternion rotation=workingYaw*Quaternion.Slerp(flat,angled,pour*(1-upright));
                Vector3 lipRaised=originalLip+Vector3.up*(leaf?.145f:.174f);
                Vector3 aboveOpening=target+Vector3.up*(leaf?.045f:.062f);
                Vector3 pos=Vector3.Lerp(originalLip,lipRaised,lift);
                pos=Vector3.Lerp(pos,aboveOpening,Segment(t,.31f,.43f));
                pos=Vector3.Lerp(pos,target,Segment(t,.43f,.49f));
                pos=Vector3.Lerp(pos,aboveOpening,Segment(t,endPour,endPour+.045f));
                pos=Vector3.Lerp(pos,lipRaised,Segment(t,endPour+.035f,.80f));
                pos=Vector3.Lerp(pos,originalLip,Segment(t,.80f,.87f));
                Align(item,lip,pos,rotation);
                host.Neutral();
                float weight=grasp*(1-handBack);
                host.ShiftWeight(-.017f*weight,.014f*weight,.009f*weight,-2.6f*weight);
                host.RestAtSide(1-side,-.018f,.024f);
                host.Look(Vector3.Lerp(grip.position,target,Segment(t,.24f,.40f)),glance*(1-handBack));
                var turn=rotation*Quaternion.Inverse(flat);
                // These are metre-space points on the actual exported culm walls
                // or on the maker-facing bight of the 21 mm pulled handle.
                Vector3 pinch=leaf?piece.TransformPoint(new Vector3(0,-.068f,.0144f)):
                    piece.TransformPoint(new Vector3(.1155f,0,.0495f));
                workingHand.PickUp(pinch,turn*toVessel,turn*(across*indexSide),leaf?.0188f:.0105f,weight,
                    leaf?.64f:.94f,leaf,leaf?.005f:0,false);
                if(!leaf){
                    workingHand.FoldOutsideCooler(loopSurface,weight);
                    // Only the free middle finger approaches the cedar when the
                    // foot is still on the worktop. Keep both load-bearing pads.
                    float supported=1-Segment(t,.218f,.27f)+Segment(t,.815f,.87f);
                    workingHand.LiftFreeFingers(Vector3.up*(counterSurface.max.y+.008f),weight*supported,1);
                }
                JoinHandWork(Segment(t,0,.10f)*(1-Segment(t,.90f,1)));
                workingHand.ClearOnApproach(counterSurface,1-Segment(weight,.86f,1));
                if(!leaf && (t<.30f || t>.78f))workingHand.ClearMiddleSkin(counterSurface);
                if(leaf)
                {
                    if(t>.50f && t<.65f)
                    {
                        dry.gameObject.SetActive(true);
                        dry.position=Vector3.Lerp(lip.position,pot.position+Vector3.up*.066f,Segment(t,.50f,.65f));
                    }
                    if(t>=.65f){dry.gameObject.SetActive(false);leavesInPot.gameObject.SetActive(true);leavesInPot.position=pot.position+Vector3.up*.05f;}
                }
                else
                {
                    water.enabled=t>=.47f && t<=.69f;
                    if(water.enabled)
                    {
                        for(int i=0;i<water.positionCount;i++)
                        {
                            float u=i/(float)(water.positionCount-1);var end=pot.position+Vector3.up*.09f;
                            var q=Vector3.Lerp(lip.position,end,u);q.y=Mathf.Lerp(lip.position.y,end.y,u*u);water.SetPosition(i,q);
                        }
                    }
                }
            });
            item.SetPositionAndRotation(counter,flat);
            if(!leaf)
            {
                BeginHandWork();
                var lidHand=prepHands[0];
                var lidAcross=Vector3.Cross(Vector3.up,host.Facing).normalized;
                lidAcross*=lidHand.IndexSide(lidAcross);
                yield return Timed(1.3f,t=>{
                    float grasp=Segment(t,0,.24f), move=Segment(t,.25f,.76f), release=Segment(t,.77f,1);
                    lid.position=Vector3.Lerp(lidHome,lidRested,move)+Vector3.up*.100f*Mathf.Sin(Mathf.PI*move);
                    host.Neutral();
                    host.RestAtSide(1,-.018f,.024f);
                    host.Look(lid.position,grasp*(1-release));
                    Vector3 knob=lid.position+(lidGrip.position-lidRested);
                    lidHand.PickUp(knob-Vector3.up*.004f,host.Facing,lidAcross,.0095f,grasp*(1-release),.94f,false,0,true);
                    lidHand.LiftFreeFingers(knob,grasp*(1-release));
                    JoinHandWork(Segment(t,0,.14f)*(1-Segment(t,.82f,1)));
                    lidHand.ClearOnApproach(counterSurface,1-Segment(grasp*(1-release),.86f,1));
                });
                lid.position=lidRested;
            }
            water.enabled=false;RestAtCounter();
        }
        public IEnumerator Perform(string id)
        {
            if(id=="addSenchaLeaf" || id=="steepSencha")
            {
                if(id=="addSenchaLeaf")yield return Handle(scoop,scoopGrip,scoopLip,id);
                else yield return Handle(pitcher,pitcherGrip,pitcherLip,id);
            }
            else if(id=="bringSenchaTray")
            {
                host.RememberFeet();
                BeginHandWork();
                var a=cupA.position;var b=cupB.position;
                var hands=new[]{new HandApproach(host,0),new HandApproach(host,1)};
                float normal=(host.Wrist(0)-boardL.position).sqrMagnitude+(host.Wrist(1)-boardR.position).sqrMagnitude;
                float swapped=(host.Wrist(0)-boardR.position).sqrMagnitude+(host.Wrist(1)-boardL.position).sqrMagnitude;
                var edges=normal<=swapped?new[]{boardL,boardR}:new[]{boardR,boardL};
                var end=TrayDestination();var start=board.position;
                yield return Timed(2.75f,t=>{
                    float grip=Segment(t,0,.22f),lift=Segment(t,.22f,.40f),pass=Segment(t,.4f,.7f),lower=Segment(t,.70f,.86f),release=Segment(t,.86f,1);
                    Vector3 delta=(end-start)*pass+Vector3.up*.075f*lift*(1-lower);
                    board.position=start+delta;cupA.position=a+delta;cupB.position=b+delta;host.Neutral();
                    float work=grip*(1-release);
                    host.ShiftWeight(.021f*pass*work,.020f*work,.013f*work,3.3f*pass*work);
                    host.Look(board.position,Mathf.Min(1,grip*1.65f)*(1-release));
                    for(int i=0;i<2;i++)
                    {
                        var across=(edges[1-i].position-edges[i].position).normalized;
                        float close=Segment(t,i==0?.0f:.055f,i==0?.18f:.22f);
                        hands[i].Hold(edges[i].position-across*.011f+Vector3.down*.008f,
                            across+host.Facing*.42f,Vector3.up,.57f,close*(1-release),.018f);
                        host.CloseWorkingFingers(i,close*(1-release)*.62f,.58f);
                    }
                    JoinHandWork(Segment(t,0,.12f));
                });
                host.Neutral();
            }
        }
        public void Pointer(Camera camera)
        {
            if(!gameObject.activeInHierarchy || !story || story.State==null || story.Busy || story.TextFocus || !story.CanUsePointer || !camera || Mouse.current==null){pressedUtensil=false;return;}
            var m=Mouse.current;
            if(!m.leftButton.wasPressedThisFrame && !m.leftButton.wasReleasedThisFrame)return;
            var xy=m.position.ReadValue();
            string beat=story.CurrentNodeId;
            if(JourneyPointer.OverUI(story,xy)){pressedUtensil=false;return;}
            bool Near(Vector3 a,Vector3 b,float metres)=>JourneyPointer.NearSegment(camera,xy,a,b,metres);
            bool Pot()=>Near(pot.position,pot.position+Vector3.up*.13f,.106f);
            bool Tray()=>Near(boardL.position,boardR.position,.09f) ||
                         Near(cupA.position,cupB.position,.07f);
            if(m.leftButton.wasPressedThisFrame)
            {
                pressedAt=xy;
                pressedUtensil=beat switch {
                    "kyotoPrepare"=>Near(scoopGrip.position,scoopLip.position,.04f),
                    "kyotoSteep"=>Near(pitcherGrip.position,pitcherLip.position,.065f),
                    "kyotoReady"=>Pot(),
                    "kyotoPoured"=>Tray(),
                    _=>false
                };
            }
            if(!m.leftButton.wasReleasedThisFrame || !pressedUtensil)return;
            pressedUtensil=false;
            bool tap=Vector2.Distance(pressedAt,xy)<=Screen.height*.013f;
            switch(beat){
                case "kyotoPrepare": case "kyotoSteep":
                    if(tap||Pot())story.Choose(beat=="kyotoPrepare"?"addSenchaLeaf":"steepSencha");
                    else story.ShowInteractionHint("Release over the teapot, or click the utensil once.", "拖到茶壶再松开，也可以直接点击器具。");
                    break;
                case "kyotoReady":
                    if(tap||Pot()||Tray())story.Choose("divideSencha");
                    else story.ShowInteractionHint("Release over a bowl, or click the teapot to pour.", "拖到茶碗再松开，也可以直接点击茶壶分茶。");
                    break;
                case "kyotoPoured":
                    if(tap||Tray()||Near(TrayDestination(),TrayDestination()+Vector3.up*.05f,.12f))story.Choose("bringSenchaTray");
                    else story.ShowInteractionHint("Click the tray to carry both bowls to the guests.", "点击托盘，把两碗茶送到来客手边。");
                    break;
            }
        }
        void OnDestroy(){if(waterMat!=null)Destroy(waterMat);}
    }
}
