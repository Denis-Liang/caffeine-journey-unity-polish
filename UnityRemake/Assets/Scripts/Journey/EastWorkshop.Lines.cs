using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class EastWorkshop
    {
        enum WorkCue { Listen, Invite, IndicateLid, InspectTea, ReserveCup, Compare, PresentPaper, StudyPage }
        JourneyRuntime residentStory;
        WorkCue cue;
        string lineNode, sampleName;
        float lineSeconds;
        Vector3 gaze,quickGaze;
        Transform[] eyes;
        readonly HandApproach[] entryHands=new HandApproach[2];
        Transform subject;
        bool watchingSample;

        void StartLine(JourneyRuntime story,bool entering)
        {
            residentStory=story;lineNode=story.CurrentNodeId;lineSeconds=0;
            if(entering){
                quickGaze=gaze=acting.head.position+acting.Facing;
                eyes=System.Array.FindAll(acting.Root.GetComponentsInChildren<Transform>(true),
                    b=>b.name=="EyeAim.L"||b.name=="EyeAim.R");
            }
            for(int side=0;side<2;side++)entryHands[side]=new HandApproach(acting,side);
            switch(lineNode){
                case "merchantWater": case "addLeaves": case "openLeaves":
                    cue=WorkCue.IndicateLid;subject=room.ObjectNamed("TeaKettleLid");break;
                case "decantTea": case "returnTea": case "offerCup":
                    cue=WorkCue.InspectTea;subject=room.ObjectNamed("InfusionA");break;
                case "afterSip":
                    cue=WorkCue.ReserveCup;subject=room.ObjectNamed("InfusionB");break;
                case "cupLens": case "cupCompared":
                    cue=WorkCue.Compare;sampleName=story.Mark("teaCompareTime")=="long"?"InfusionB":"InfusionA";
                    subject=null;break;
                case "salonArrival": case "salonCup":
                    cue=WorkCue.Invite;subject=room.ObjectNamed("SalonCup");break;
                case "salonDesk": case "salonPaper": case "salonCompose":
                    cue=WorkCue.PresentPaper;subject=room.ObjectNamed("Sheet");break;
                case "salonMade": case "salonSheetHeld":
                    cue=WorkCue.StudyPage;subject=room.ObjectNamed("Sheet");break;
                default:
                    cue=WorkCue.Listen;subject=null;break;
            }
            PlayLine(0);
        }

        void PlayLine(float dt)
        {
            lineSeconds+=dt;
            float t=lineSeconds;
            var forward=acting.Facing;
            var across=Vector3.Cross(Vector3.up,forward);
            // The traveller stands on the shop side of the table. Keep the gaze
            // in this encounter even when the spectator orbits behind the merchant.
            var listener=acting.head.position+forward*1.35f-across*(artist?.28f:.17f)-Vector3.up*.04f;
            var objectOfAttention=cue==WorkCue.Compare?TimingSample(sampleName):subject;
            var item=objectOfAttention?objectOfAttention.position:listener;
            bool offering=cue==WorkCue.ReserveCup || cue==WorkCue.Invite || cue==WorkCue.PresentPaper;
            bool inspecting=cue==WorkCue.InspectTea || cue==WorkCue.IndicateLid || cue==WorkCue.StudyPage;
            float lookDown=offering?Ease(.14f,.62f,t)*(1f-.80f*Ease(2.5f,3.4f,t)):
                inspecting?(.74f+.22f*Ease(.23f,1.3f,t)) : cue==WorkCue.Compare?1 : 0;
            if(cue==WorkCue.ReserveCup)
                lookDown=.84f*Ease(.10f,.48f,t)*(1f-.95f*Ease(1.50f,2.23f,t));
            var look=Vector3.Lerp(listener,item,lookDown);
            if(cue==WorkCue.Listen)look+=Vector3.down*(.060f*Ease(.75f,1.0f,t)*(1-Ease(1.0f,1.45f,t)));
            quickGaze=Vector3.Lerp(quickGaze,look,1-Mathf.Exp(-16f*dt));
            gaze=Vector3.Lerp(gaze,look,1-Mathf.Exp(-(cue==WorkCue.ReserveCup?4.8f:5.9f)*dt));
            float emphasis=offering||inspecting?Ease(.38f,.96f,t)*(1-Ease(2.32f,3.45f,t)):0;
            if(cue==WorkCue.StudyPage)emphasis*=.45f;
            float breath=Mathf.Sin(t*1.25f);
            acting.BendOverWork((artist?2.7f:1.5f)+.65f*breath+emphasis*(offering?3.2f:1.8f));
            int lead=acting.NearHand(item);
            for(int side=0;side<2;side++){
                var outward=(side==0?-1:1)*across;
                var shoulder=acting.Shoulder(side);
                bool expressive=side==lead && (offering||inspecting);
                // Fingers hang along the hem; the nearer wrist is already a little
                // forward. Only the hand presenting this particular object rises.
                var rest=shoulder+outward*(artist?.091f:.102f)+forward*(side==0?.11f:.068f)
                    -Vector3.up*(side==0?.51f:.548f);
                var along=(Vector3.down+forward*.18f-outward*.10f).normalized;
                var palm=(-outward+forward*.10f).normalized;
                var target=rest;
                if(expressive){
                    var belowRim=Vector3.ProjectOnPlane(item-shoulder,Vector3.up);
                    var reach=Vector3.ClampMagnitude(belowRim,.38f);
                    var above=shoulder+reach+outward*.035f;
                    above.y=Mathf.Clamp(item.y+(offering?.195f:.15f),shoulder.y-.32f,shoulder.y-.17f);
                    var direction=(Vector3.ProjectOnPlane(item-above,Vector3.up)+forward*.12f).normalized;
                    if(cue==WorkCue.ReserveCup){
                        // Leave the cup visible between wrist and guest. The
                        // finger leads to the spare rim, rather than the tabletop.
                        above-=forward*.062f+outward*.055f;
                        direction=(item+Vector3.up*.049f-above).normalized;
                    }
                    target=Vector3.Lerp(rest,above,emphasis);
                    along=Vector3.Slerp(along,cue==WorkCue.ReserveCup?direction:direction+Vector3.down*.24f,emphasis);
                    palm=Vector3.Slerp(palm,Vector3.down*.84f-outward*.37f,emphasis);
                }
                entryHands[side].Hold(target,along,palm,.23f-.10f*emphasis*(expressive?1:0),
                    Ease(0,.52f,t),.019f);
                if(expressive && cue==WorkCue.ReserveCup && emphasis>.001f){
                    var first=acting.Digit(side,"Index1");var second=acting.Digit(side,"Index2");
                    var third=acting.Digit(side,"Index3");
                    var i1=first.localRotation;var i2=second.localRotation;var i3=third.localRotation;
                    acting.CloseWorkingFingers(side,.23f+.46f*emphasis,0);
                    first.localRotation=i1;second.localRotation=i2;third.localRotation=i3;
                }
            }
            acting.Look(gaze,.94f);
            if(cue==WorkCue.ReserveCup){
                // Figure.Look restores the neutral ocular rotation before aiming.
                // The small extra saccade therefore vanishes as the neck catches up.
                var headRay=(gaze-acting.head.position).normalized;
                var eyeRay=(quickGaze-acting.head.position).normalized;
                var extra=Quaternion.RotateTowards(Quaternion.identity,Quaternion.FromToRotation(headRay,eyeRay),5.5f);
                foreach(var eye in eyes)eye.rotation=extra*eye.rotation;
            }
        }
    }
}
