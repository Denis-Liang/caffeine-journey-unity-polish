using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    public sealed partial class HistoricalGathering
    {
        Transform porcelain,paperCup,saucer,lid,espresso,foam,coffeeJug,milkJug;
        Vector3 handleLocal;
        Quaternion porcelainForward;
        readonly Dictionary<Transform,Pose> home=new Dictionary<Transform,Pose>();
        bool IsGo=>runtime.Mark("cityUse")=="commute";
        bool IsLatte=>runtime.Mark("cityDrink")=="latte";
        Transform ActiveCup=>IsGo?paperCup:porcelain;
        void BindService()
        {
            var oldMeet=stage.ObjectNamed("Meet table");if(oldMeet)oldMeet.gameObject.SetActive(false);
            porcelain=stage.ObjectNamed("DineIn");paperCup=stage.ObjectNamed("TakeAway");
            saucer=Part(equipment,"SaucerSocket");lid=Part(equipment,"LidSocket");
            espresso=Part(equipment,"BlackCoffee");foam=Part(equipment,"LatteFoam");
            coffeeJug=Part(equipment,"CoffeeMeasure");milkJug=Part(equipment,"MilkMeasure");
            foreach(var tr in new[]{porcelain,paperCup,lid,saucer,espresso,foam,coffeeJug,milkJug})
                if(!tr)throw new MissingReferenceException("Seattle tableware is incomplete");
            porcelain.position+=Vector3.up*.008f;
            var ear=Array.Find(porcelain.GetComponentsInChildren<Renderer>(true),r=>r.name.StartsWith("Loop handle",StringComparison.Ordinal));
            var earCentre=ear?ear.bounds.center:porcelain.position+D(new Vector3(.086f,.054f,0));
            handleLocal=porcelain.InverseTransformPoint(earCentre);
            porcelainForward=porcelain.rotation;
            coffeeJug.position=W(new Vector3(-.31f,.852f,.163f));milkJug.position=W(new Vector3(.18f,.852f,.158f));
            foreach(var tr in new[]{porcelain,paperCup,lid,saucer,espresso,foam,coffeeJug,milkJug})home[tr]=new Pose(tr.position,tr.rotation);
        }
        void Return(Transform item){var pose=home[item];item.SetPositionAndRotation(pose.position,pose.rotation);}
        Vector3 CustomerHand(Vector3 forward)
        {
            var side=Vector3.Cross(Vector3.up,forward);
            return visitor.Root.position+Vector3.up*1.055f+forward*.275f+side*(IsGo?.095f:0);
        }
        static Vector3 FingerPad(Figure actor,int side)
        {
            // Distal index and middle pads support the rolled edge of the saucer.
            Vector3 Pad(string digit){
                var n=actor.Digit(side,digit+"3");var before=actor.Digit(side,digit+"2");
                return n.position+n.rotation*Quaternion.Inverse(before.rotation)*(n.position-before.position)*.51f;
            }
            return (Pad("Index")+Pad("Middle"))*.5f;
        }
        void CupSeat(Figure actor,Vector3 position,bool go,int side,out Vector3 pad,out Vector3 along,out Vector3 palm)
        {
            bool bar=actor==server;
            var forward=Facing(actor);var across=Vector3.Cross(Vector3.up,forward);
            var radial=(across*(side==0?-1:1)-forward*(bar?.72f:.42f)).normalized;
            if(go){
                pad=position+radial*.043f+Vector3.up*(bar?.048f:.087f);
                along=forward*.78f-radial*.34f+Vector3.down*.08f;palm=-radial;
            }else if(!bar && side==HandleSide(actor)){
                // The outer bend is solid porcelain. The render bounds' centre is inside the loop.
                var ear=porcelain.TransformVector(handleLocal);
                var outwards=Vector3.ProjectOnPlane(ear,Vector3.up).normalized;
                pad=position+ear+outwards*.020f;
                along=forward*.72f-outwards*.36f+Vector3.down*.32f;palm=-outwards;
            }else{
                if(!bar)radial=(across*(side==0?-.52f:.52f)-forward*.87f).normalized;
                pad=position+radial*(bar?.091f:.082f)+Vector3.up*(bar?.004f:.001f);
                along=forward*.72f-radial*.46f+Vector3.down*(bar?.24f:.31f);
                palm=(Vector3.up-radial*(bar?.82f:.27f)).normalized;
            }
        }
        int HandleSide(Figure actor)=>Vector3.Dot(Vector3.Cross(Vector3.up,actor.Facing),porcelain.TransformVector(handleLocal))>=0?1:0;
        void HoldCup(Figure actor,Vector3 position,bool go,HandApproach[] approach=null,float weight=1)
        {
            for(int side=0;side<2;side++){
                if(go&&side==0)continue;
                CupSeat(actor,position,go,side,out var pad,out var along,out var palm);
                along.Normalize();float curl=go?.70f:actor==server?.36f:side==HandleSide(actor)?.66f:.34f;
                var target=pad-along*.056f;var correction=Vector3.zero;
                for(int pass=0;pass<5;pass++){
                    if(approach==null)actor.Grip(side,target+correction,along,curl,palm);
                    else approach[side].Hold(target+correction,along,palm,curl,weight,.027f);
                    if(weight<.01f||pass==4)break;
                    var miss=pad-FingerPad(actor,side);
                    if(miss.sqrMagnitude<.00000036f)break;
                    correction=Vector3.ClampMagnitude(correction+miss*weight,.094f);
                }
            }
        }
        float CupGap(Figure actor,Vector3 position,bool go){
            float worst=0;
            for(int side=go?1:0;side<2;side++){
                CupSeat(actor,position,go,side,out var pad,out _,out _);
                worst=Mathf.Max(worst,Vector3.Distance(FingerPad(actor,side),pad));
            }
            return worst;
        }
        Vector3 Parked(Transform jug)=>W(new Vector3(jug==coffeeJug?-.625f:.615f,.852f,.16f));
        static HandApproach[] HandStarts(Figure figure)=>new[]{new HandApproach(figure,0),new HandApproach(figure,1)};
        void CarryYaw(Vector3 forward)
        {
            if(!IsGo)porcelain.rotation=Quaternion.AngleAxis(Vector3.SignedAngle(D(Vector3.forward),forward,Vector3.up),Vector3.up)*porcelainForward;
        }
        void Contents(Vector3 at,bool go,float amount,bool latte,bool capped)
        {
            saucer.gameObject.SetActive(!go);if(!go)saucer.position=at-Vector3.up*.008f;
            lid.gameObject.SetActive(go);
            if(go)lid.position=capped?at+Vector3.up*.131f:home[paperCup].position+D(new Vector3(.16f,.004f,.045f));
            var surface=latte?foam:espresso;var inactive=latte?espresso:foam;inactive.gameObject.SetActive(false);surface.gameObject.SetActive(amount>.001f);
            if(amount>.001f){
                surface.position=at+Vector3.up*Mathf.Lerp(.015f,go?(latte?.112f:.038f):(latte?.078f:.04f),amount);
                // These model sockets have a Blender-root scale. Preserve their authored vertical axis.
                var size=go?(latte?.78f:.65f):(latte?1.08f:.91f);
                surface.localScale=Vector3.one*size*Mathf.Lerp(.82f,1f,amount);
            }
        }
        void CupAt(Vector3 p,bool full=true)
        {
            ActiveCup.position=p;Contents(p,IsGo,full?1:0,IsLatte,IsGo&&full);
        }
        static readonly Vector3 meetFeet=new Vector3(2.0f,0,1.337f),workFeet=new Vector3(-2.2f,0,1.01f),doorFeet=new Vector3(1.43f,0,-1.86f);
        Vector3 Delivered(string n)=>W(n=="seattleStay"?new Vector3(1.95f,.728f,1.82f):new Vector3(-2.17f,.748f,1.43f));
        float counterSeconds;
        HandApproach[] seatedHands;
        // Give the waiting customer's forearms space on the public side of the counter.
        static Vector3 PickupWaitingFeet=>till+new Vector3(0,0,-.092f);
        void WaitForPickup()
        {
            visitor.Place(PickupWaitingFeet,.044f);
            visitor.RestAtSide(0,.031f,.006f);
            visitor.RestAtSide(1,.076f,.025f);
        }
        void RestoreSeattle()
        {
            counterSeconds=0;
            seatedHands=null;
            Return(porcelain);Return(paperCup);Return(coffeeJug);Return(milkJug);
            bool chosen=node!="seattleArrival";
            porcelain.gameObject.SetActive(chosen&&!IsGo);paperCup.gameObject.SetActive(chosen&&IsGo);
            Idle(friend,friendSeat,.277f,W(new Vector3(2,1.03f,1.54f)));
            Idle(server,backCounter,.11f,W(new Vector3(0,1.02f,-.30f)));
            Turn(visitor,D(Vector3.forward));Idle(visitor,till,.11f,W(new Vector3(0,1.30f,.53f)));
            if(!chosen){foreach(var obj in new[]{saucer,lid,espresso,foam})obj.gameObject.SetActive(false);return;}
            bool full=runtime.Mark("cityPrepared")=="true" || node=="seattlePickup" || node=="seattleStay" || node=="seattleGo" || node=="seattleWork";
            if(full){coffeeJug.position=Parked(coffeeJug);milkJug.position=Parked(milkJug);}
            CupAt(ActiveCup.position,full);
            if(node=="seattlePickup"){
                if(runtime.State.holding=="cityCupHand"){
                    CupAt(CustomerHand(D(Vector3.forward)));HoldCup(visitor,ActiveCup.position,IsGo);
                }else{
                    WaitForPickup();
                }
            }
            if(node=="seattleStay"||node=="seattleWork"){
                bool meeting=node=="seattleStay";Idle(visitor,meeting?meetFeet:workFeet,.277f,meeting?friend.head.position:W(new Vector3(-2.42f,.75f,1.54f)));
                CupAt(Delivered(node));HoldCup(visitor,ActiveCup.position,false);
                seatedHands=HandStarts(visitor);EndingFrame(meeting?meetFeet:workFeet);
            } else if(node=="seattleGo"){
                Turn(visitor,D(Vector3.back));Idle(visitor,doorFeet,.01f,W(new Vector3(2.76f,1.78f,-3.12f)));
                CupAt(CustomerHand(D(Vector3.back)));HoldCup(visitor,ActiveCup.position,true);EndingFrame(doorFeet);
            } else {
                framed=true;eye=W(new Vector3(-1.32f,1.61f,-2.02f));focus=W(new Vector3(.05f,1.22f,-.05f));
            }
        }
        void AttendSeattle()
        {
            if(runtime==null||runtime.Busy||performance!=""||lifting!=null||node==null)return;
            counterSeconds+=Time.deltaTime;
            float Arrive(float from,float to)=>Phase(counterSeconds,from,to);
            bool seated=node=="seattleStay"||node=="seattleWork";
            bool occupied=runtime.State.holding=="cityCupHand";
            if(seated){
                bool meeting=node=="seattleStay";
                if(seatedHands==null)return;
                // Leave the ear of the grounded cup last. Clear the near edge
                // before settling onto the knees, with one hand leading the other.
                for(int side=0;side<2;side++){
                    float withdraw=side==HandleSide(visitor)?Arrive(.80f,1.86f):Arrive(.23f,1.28f);
                    visitor.RestByKnee(side,1);
                    var knee=visitor.Knuckle(side);
                    var along=(knee-visitor.Wrist(side)).normalized;
                    var through=Vector3.Lerp(seatedHands[side].Start,knee,.73f);
                    through.y=Mathf.Max(through.y,ActiveCup.position.y+.105f);
                    seatedHands[side].Hold(knee,along,visitor.PalmNormal(side),.23f,withdraw,.018f,through);
                }
                var subject=meeting?friend.head.position:W(new Vector3(-2.42f,.76f,1.62f));
                visitor.Look(Vector3.Lerp(ActiveCup.position,subject,Arrive(.39f,1.22f)),.95f);
                if(meeting){
                    float acknowledgement=Arrive(.75f,1.23f)*(1-Arrive(1.84f,2.45f));
                    friend.Address(visitor.head.position,.46f,2.4f+3.4f*acknowledgement);
                    friend.RestByKnee(0,1);friend.RestByKnee(1,1);
                    friend.Look(visitor.head.position-Vector3.up*.105f*acknowledgement,.93f);
                }
                return;
            }
            if(node=="seattleGo")return;
            var cupPoint=ActiveCup.position;
            bool arriving=node=="seattleArrival";
            bool serving=node=="seattlePickup"||node=="seattleReady";
            float indicate=Arrive(.48f,1.19f)*(1-Arrive(2.10f,3.16f));
            float checkOrder=node=="seattleMismatch"?Arrive(.3f,.85f)*(1-Arrive(1.6f,2.3f)):0;
            server.Address(visitor.head.position,.35f,2.3f+indicate*(serving?4.7f:1.7f));
            server.RestAtSide(0,.049f,.015f);
            server.RestAtSide(1,.094f+indicate*(serving?.113f:.062f),.037f+indicate*.087f);
            server.Look(Vector3.Lerp(visitor.head.position,cupPoint,serving?indicate*.88f:checkOrder*.78f),.92f);
            if(!occupied){
                if(serving){
                    WaitForPickup();
                }else{
                    visitor.Address(server.head.position,.42f,1.6f+checkOrder*3.2f);
                    visitor.RestAtSide(0,.061f,.024f);
                    visitor.RestAtSide(1,.097f+.045f*checkOrder,.034f);
                }
                var focus=Vector3.Lerp(server.head.position,cupPoint,serving?Arrive(.65f,1.49f)*.87f:0);
                visitor.Look(focus,.88f);
            }
            if(arriving)friend.Look(Vector3.Lerp(W(new Vector3(2.02f,1.05f,1.54f)),visitor.head.position,
                Arrive(1.1f,1.84f)*(1-Arrive(2.29f,3.3f))),.65f);
        }
        void EndingFrame(Vector3 basePoint)
        {
            framed=true;Vector3 origin=W(basePoint);
            if(basePoint==doorFeet){eye=origin+D(new Vector3(.92f,1.48f,-1.41f));focus=origin+D(new Vector3(.14f,1.16f,-.07f));}
            else{eye=origin+D(new Vector3(basePoint==meetFeet?-1.94f:1.53f,1.43f,.55f));focus=origin+D(new Vector3(.01f,1.09f,.45f));}
        }
        // Opt-in release-Player proof. Sample the posed hand, forearm and cuff
        // vertices against the actually authored 1.95 x .85 m joined tabletop.
        sealed class CounterSkinReview : IDisposable
        {
            readonly Figure guest;
            readonly Transform stage;
            readonly SkinnedMeshRenderer[] skins;
            readonly List<Vector3> vertices=new List<Vector3>();
            readonly Mesh baked=new Mesh();
            readonly System.IO.StreamWriter report;
            readonly Transform[] elbows=new Transform[2];
            float next;
            public CounterSkinReview(Figure actor,Transform root,System.IO.StreamWriter output){
                guest=actor;stage=root;report=output;skins=actor.Root.GetComponentsInChildren<SkinnedMeshRenderer>();
                for(int side=0;side<2;side++)elbows[side]=actor.Digit(side,"Middle1").parent.parent;
            }
            public void Sample(float time,string phase){
                if(time<next)return;
                next=time+.083f;
                var wrist=new[]{stage.InverseTransformPoint(guest.Wrist(0)),stage.InverseTransformPoint(guest.Wrist(1))};
                var forearm=new[]{stage.InverseTransformPoint(elbows[0].position)-wrist[0],stage.InverseTransformPoint(elbows[1].position)-wrist[1]};
                int checkedVertices=0,inside=0;float minimum=.99f;
                foreach(var mesh in skins){
                    if(!mesh.enabled||mesh.bounds.min.y>stage.TransformPoint(new Vector3(0,1.40f,0)).y)continue;
                    mesh.BakeMesh(baked);baked.GetVertices(vertices);
                    var toStage=stage.worldToLocalMatrix*mesh.localToWorldMatrix;
                    foreach(var vertex in vertices){
                        var p=toStage.MultiplyPoint3x4(vertex);
                        if(p.z<-.262f||p.z>.262f||Mathf.Abs(p.x)>.974f||p.y<.56f||p.y>1.37f)continue;
                        for(int side=0;side<2;side++){
                            var fromWrist=p-wrist[side];var arm=forearm[side];
                            float u=Mathf.Clamp01(Vector3.Dot(arm,fromWrist)/Mathf.Max(.0001f,arm.sqrMagnitude));
                            if((fromWrist-arm*u).sqrMagnitude>.009f && fromWrist.sqrMagnitude>.0256f)continue;
                            float clearance=p.y-.85f;minimum=Mathf.Min(minimum,clearance);checkedVertices++;
                            if(clearance<-.002f)inside++;break;
                        }
                    }
                }
                report.WriteLine(FormattableString.Invariant($"{time:F4}\t{phase}\t{checkedVertices}\t{inside}\t{minimum:F6}"));
            }
            public void Dispose(){report.Dispose();UnityEngine.Object.Destroy(baked);}
        }
        IEnumerator Handoff(bool go)
        {
            var start=ActiveCup.position;
            var end=CustomerHand(D(Vector3.forward));
            // Hands meet over the working area of the narrower service counter.
            // Lift clear of the board before a palm enters below.
            var edge=transform.InverseTransformPoint(start);edge.x=Mathf.Lerp(edge.x,till.x,.73f);edge.z=-.070f;
            var slideTo=W(edge)+Vector3.up*.116f;
            var serverRest=HandStarts(server);
            var guestRest=HandStarts(visitor);
            Vector3 ReachStep(Figure actor,Vector3 target){
                var forward=actor.Facing;
                var move=Vector3.ProjectOnPlane(target-actor.head.position,Vector3.up)-forward*.29f;
                return actor.Root.parent.InverseTransformVector(Vector3.ClampMagnitude(move,.18f));
            }
            var serverStep=ReachStep(server,Vector3.Lerp(start,slideTo,.56f));serverStep.z=Mathf.Max(-.026f,serverStep.z);
            // Keep the customer's elbows outside the front apron while reaching.
            var guestStep=ReachStep(visitor,slideTo);guestStep.z=Mathf.Min(guestStep.z,.025f);
            float started=Time.time;
            var reviewFile=Array.IndexOf(Environment.GetCommandLineArgs(),"-journey-handoff-skin")>=0?HistoricalMotionEvidence.Open("seattle-countertop","seconds\tphase\tarmAndSleeveVerticesOverWood\tverticesBelowTop2mm\tminimumClearanceM"):null;
            using(var skinReview=reviewFile!=null?new CounterSkinReview(visitor,transform,reviewFile):null)
            using(var trace=HistoricalMotionEvidence.Open("seattle-handoff","seconds\tphase\ttrayAboveCounterM\tserverFingertipToGripM\tguestFingertipToGripM\tguestLeftWristAboveWoodM\tguestRightWristAboveWoodM")){
                void Record(string phase){
                    if(trace==null)return;
                    skinReview?.Sample(Time.time-started,phase);
                    var p=ActiveCup.position;
                    var tableTop=home[porcelain].position.y-.008f;
                    trace.WriteLine(FormattableString.Invariant($"{Time.time-started:F4}\t{phase}\t{p.y-start.y:F6}\t{CupGap(server,p,go):F6}\t{CupGap(visitor,p,go):F6}\t{visitor.Wrist(0).y-tableTop:F6}\t{visitor.Wrist(1).y-tableTop:F6}"));
                }
                yield return Motion(.44f,t=>{
                    server.Place(backCounter+serverStep*t,.11f+.11f*t);server.BendOverWork(12f*t);
                    visitor.Place(PickupWaitingFeet,.044f+.015f*t);
                    server.Look(start,1);visitor.Look(Vector3.Lerp(server.head.position,start,t),.88f);
                    HoldCup(server,start,go,serverRest,t);
                    // Follow the server with the eyes. The hands only turn to the
                    // saucer once it actually travels within reach of the customer.
                    for(int side=go?1:0;side<2;side++){
                        float sign=side==0?-1:1;
                        var reserve=W(new Vector3(till.x+.203f*sign,.975f,-.447f));
                        var along=(visitor.Facing*.65f+Vector3.down*.27f).normalized;
                        var inward=-D(Vector3.right)*sign;
                        guestRest[side].Hold(reserve,along,inward,.24f,t,.045f);
                    }
                    Record("reach");
                });
                var guestReady=HandStarts(visitor);
                yield return Motion(.69f,t=>{
                    var p=Vector3.Lerp(start,slideTo,t);p.y=Mathf.Lerp(start.y,slideTo.y,Phase(t,.04f,.66f));
                    CupAt(p);HoldCup(server,p,go);
                    float reach=Phase(t,.19f,.97f);
                    visitor.Place(Vector3.Lerp(PickupWaitingFeet,till+guestStep,reach),Mathf.Lerp(.059f,.045f,reach));
                    visitor.BendOverWork(9f*reach);
                    HoldCup(visitor,p,go,guestReady,reach);
                    visitor.Look(p,1);server.Look(p,1);Record("present-at-edge");
                });
                // The customer seats one hand on the cup ear and the other under
                // the saucer. Both actors maintain the load during this overlap.
                yield return Motion(.30f,t=>{
                    HoldCup(server,slideTo,go);HoldCup(visitor,slideTo,go);
                    server.Look(Vector3.Lerp(slideTo,visitor.head.position,.38f*t),1);
                    Record("both-at-rim");
                });
                yield return Motion(.39f,t=>{
                    HoldCup(visitor,slideTo,go);
                    server.Place(backCounter+serverStep*(1-t),.11f+.11f*(1-t));server.BendOverWork(12f*(1-t));
                    HoldCup(server,slideTo,go,serverRest,1-t);
                    Record("guest-supports-release");
                });
                yield return Motion(.73f,t=>{
                    visitor.Place(till+guestStep*(1-t),.11f-.065f*(1-t));
                    var desired=Vector3.Lerp(slideTo,end,t)+Vector3.up*(.029f*Mathf.Sin(Mathf.PI*t));
                    HoldCup(visitor,desired,go);
                    // Centre the cup on the customer's actual finger pads. Any
                    // reach limit can now only shorten the lift, never detach it.
                    var sum=Vector3.zero;int count=0;
                    for(int side=go?1:0;side<2;side++){
                        CupSeat(visitor,desired,go,side,out var seat,out _,out _);
                        sum+=FingerPad(visitor,side)-seat;count++;
                    }
                    var held=desired+sum/count;held.y=Mathf.Max(start.y,held.y);
                    CupAt(held);visitor.Look(held,1);Record("customer-lift");
                });
            }
        }
        IEnumerator Prepare()
        {
            bool go=IsGo,latte=IsLatte;var cup=ActiveCup;var target=cup.position;
            foreach(var jug in latte?new[]{coffeeJug,milkJug}:new[]{coffeeJug})
            {
                bool milk=jug==milkJug;var lip=Part(jug,(milk?"MilkMeasure":"CoffeeMeasure")+"Lip");var grip=Part(jug,(milk?"MilkMeasure":"CoffeeMeasure")+"Grip");
                Pose rest=home[jug];
                var holding=new HandApproach(server,server.NearHand(grip.position));
                void JugHand(float reach){
                    var inward=Vector3.ProjectOnPlane(jug.position-grip.position,Vector3.up).normalized;
                    holding.Hold(grip.position-inward*.012f,server.Facing*.76f+inward*.23f+Vector3.down*.16f,inward,.77f,reach);
                }
                yield return Motion(.32f,JugHand);
                yield return Motion(1.48f,t=>{
                    float lift=Mathf.Clamp01(Mathf.Min(t/.35f,(1-t)/.24f));lift=Mathf.SmoothStep(0,1,lift);
                    jug.SetPositionAndRotation(rest.position,Quaternion.AngleAxis(48*lift,D(Vector3.forward))*rest.rotation);
                    jug.position+=((target+Vector3.up*(go?.21f:.17f))-lip.position)*lift;
                    jug.position+=(Parked(jug)-rest.position)*Phase(t,.72f,1);
                    JugHand(1);
                    stage.PourStream(lip.position,target+Vector3.up*(milk?.075f:.037f),t>.37f&&t<.72f);
                    float dose=Mathf.Clamp01((t-.34f)/.41f);
                    Contents(target,go,milk?.35f+.65f*dose:dose*(latte?.43f:1f),milk,false);
                });stage.PourStream(Vector3.zero,Vector3.zero,false);jug.SetPositionAndRotation(Parked(jug),rest.rotation);
                yield return Motion(.30f,t=>JugHand(1-t));
            }
            if(go){
                var start=lid.position;var closed=target+Vector3.up*.131f;
                var press=new HandApproach(server,server.NearHand(start));
                yield return Motion(1.18f,t=>{
                    float reach=Phase(t,0,.21f)*(1-Phase(t,.79f,1)),lift=Phase(t,.22f,.77f);
                    lid.position=Vector3.Lerp(start,closed,lift)+Vector3.up*.065f*Mathf.Sin(Mathf.PI*lift);
                    press.Hold(lid.position+Vector3.up*.019f,server.Facing+Vector3.down*.15f,Vector3.down,.34f,reach);
                });
            }
        }
        IEnumerator Carry(string id)
        {
            bool go=id=="carryToDoor",meeting=id=="carryToSeat";string ending=meeting?"seattleStay":"seattleWork";
            var hand=CustomerHand(D(Vector3.forward));var start=ActiveCup.position;
            yield return Motion(.43f,t=>{CupAt(Vector3.Lerp(start,hand,t));HoldCup(visitor,ActiveCup.position,go);});
            var goal=go?doorFeet:meeting?meetFeet:workFeet;
            var path=go?new[]{till,new Vector3(.84f,0,-1.00f),new Vector3(1.38f,0,-1.63f),goal}:
                new[]{till,new Vector3(meeting?1.23f:-1.20f,0,-.68f),new Vector3(meeting?1.42f:-1.78f,0,.60f),goal};
            for(int i=1;i<path.Length;i++)
            {
                Vector3 a=path[i-1],b=path[i],heading=D((b-a).normalized);
                var initial=visitor.Facing;
                var next=i+1<path.Length?D((path[i+1]-b).normalized):go?D(Vector3.back):D(Vector3.forward);
                yield return Motion(Vector3.Distance(a,b)/1.24f,t=>{
                    var forward=Vector3.Slerp(initial,heading,Phase(t,0,.54f));
                    forward=Vector3.Slerp(forward,next,.47f*Phase(t,.59f,1));
                    Turn(visitor,forward);visitor.Walk(a,b,t);
                    var p=CustomerHand(forward);CarryYaw(forward);CupAt(p);HoldCup(visitor,p,go);
                    var lookout=W(b)+Vector3.up*1.41f+next*.5f;
                    visitor.Look(Vector3.Lerp(p,lookout,.50f+.40f*Phase(t,.05f,.43f)),1);
                    framed=true;var actor=visitor.Root.position;
                    eye=actor+D(new Vector3(-1.21f,1.57f,-1.79f));focus=actor+D(new Vector3(0,1.10f,.22f));
                });
            }
            if(go){
                var heading=visitor.Facing;
                yield return Motion(.46f,t=>{
                    var f=Vector3.Slerp(heading,D(Vector3.back),t);Turn(visitor,f);
                    var p=CustomerHand(f);CupAt(p);HoldCup(visitor,p,true);
                    visitor.Look(W(new Vector3(2.76f,1.78f,-3.12f)),1);EndingFrame(goal);
                });
                yield break;
            }
            var lastHeading=visitor.Facing;var from=ActiveCup.position;var target=Delivered(ending);
            yield return Motion(.88f,t=>{
                Turn(visitor,Vector3.Slerp(lastHeading,D(Vector3.forward),Phase(t,0,.57f)));
                visitor.Sit(goal,.277f*t);visitor.Look(Vector3.Lerp(target,meeting?friend.head.position:W(new Vector3(-2.42f,.75f,1.54f)),Phase(t,.45f,1)),1);
                if(meeting)friend.Look(Vector3.Lerp(visitor.head.position,target,.5f*(1-t)),1);
                var p=Vector3.Lerp(from,target,t)+Vector3.up*.025f*Mathf.Sin(t*Mathf.PI);
                CarryYaw(visitor.Facing);CupAt(p);HoldCup(visitor,p,false);EndingFrame(goal);
            });
        }
    }
}
