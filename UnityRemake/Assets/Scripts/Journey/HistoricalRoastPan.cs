using System.Collections.Generic;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    // The authored handle, the loose tea and the character share a single physical pan.
    sealed class HistoricalRoastPan
    {
        readonly Transform pan,leaves,pinch;
        readonly HistoricalPerformer performer;
        readonly Pose home,leafHome,pinchHome;
        readonly Vector3 gripLocal,handleDirection;
        readonly Queue<bool> strokes=new Queue<bool>();
        readonly Figure maker;
        bool interactive,raised,handsOn,atRest=true;
        float time;
        int hand;
        public bool Settled=>atRest && strokes.Count==0;
        public Vector3 Grip=>pan.TransformPoint(gripLocal);
        public float HandGap=>maker==null?0:Vector3.Distance(maker.Knuckle(hand),Grip);
        public float Lift {get;private set;}

        public HistoricalRoastPan(HistoricalStage stage,HistoricalPerformer actor)
        {
            performer=actor;
            var body=actor?actor.Actor("removePinch"):null;
            if(body)maker=new Figure(body);
            pan=stage.ObjectNamed("RoastPan");leaves=stage.ObjectNamed("WokTea");pinch=stage.ObjectNamed("ScorchedPinch");
            var handle=stage.ObjectNamed("Wok handle").GetComponent<Renderer>();
            home=new Pose(pan.localPosition,pan.localRotation);
            leafHome=new Pose(leaves.localPosition,leaves.localRotation);
            pinchHome=new Pose(pinch.localPosition,pinch.localRotation);
            var outward=Vector3.ProjectOnPlane(handle.bounds.center-pan.position,Vector3.up).normalized;
            handleDirection=pan.parent.InverseTransformDirection(outward);
            // Middle knuckle lies over the wooden grip, 32 mm outboard of its centre.
            gripLocal=pan.InverseTransformPoint(handle.bounds.center+outward*.032f+Vector3.up*.024f);
        }

        public void Restore(bool working,bool isRaised)
        {
            interactive=working;raised=isRaised&&working;Lift=raised?1:0;atRest=true;strokes.Clear();handsOn=false;
            pan.localPosition=home.position;pan.localRotation=home.rotation;
            leaves.localPosition=leafHome.position;leaves.localRotation=leafHome.rotation;
            pinch.SetParent(pan,false);pinch.localPosition=pinchHome.position;pinch.localRotation=pinchHome.rotation;
        }

        public void WorkingHands()
        {
            if(!interactive || maker==null || !performer.SetRoastingPose())return;
            handsOn=true;hand=maker.NearHand(Grip);
            Apply(Lift,0);
        }

        public void DetachPinch(){pinch.SetParent(pan.parent,true);}
        public void ReleaseHands(){handsOn=false;}
        public void SetRaised(bool up)
        {
            if(interactive)strokes.Enqueue(up);
        }
        public void Tick(float seconds)
        {
            if(!interactive || seconds<=0)return;
            if(atRest){
                if(strokes.Count==0)return;
                raised=strokes.Dequeue();time=0;atRest=false;
            }
            float duration=raised?.28f:.34f;
            time=Mathf.Min(time+seconds,duration);
            float progress=time/duration;
            float curve=Mathf.SmoothStep(0,1,progress);
            Lift=raised?curve:1-curve;
            // The loose leaves carry on over the bowl as the iron comes down.
            float toss=raised?0:Mathf.Sin(progress*Mathf.PI);
            Apply(Lift,toss);
            atRest=time>=duration;
        }
        void Apply(float lift,float toss)
        {
            Vector3 outward=pan.parent.TransformDirection(handleDirection).normalized;
            var origin=pan.parent.TransformPoint(home.position);
            var support=origin-outward*.137f+Vector3.up*.022f;
            var turn=Quaternion.AngleAxis(18f*lift,Vector3.Cross(outward,Vector3.up));
            pan.SetPositionAndRotation(support+turn*(origin-support)+Vector3.up*.026f*lift,turn*pan.parent.rotation*home.rotation);
            leaves.localPosition=leafHome.position+pan.InverseTransformVector(-outward*(.031f*lift+.027f*toss)+Vector3.up*(.042f*toss+.012f*lift));
            if(!handsOn)return;
            maker.Look(Grip-outward*.16f, .79f);
            var direction=(maker.Facing*.89f-outward*.17f-Vector3.up*.19f).normalized;
            maker.Grip(hand,Grip,direction,.91f,(turn*Vector3.down-outward*.15f).normalized);
            maker.CloseWorkingFingers(hand,.97f,.12f);
            int free=1-hand;
            // The free hand hovers over the far lip, clear of the hot iron.
            maker.Grip(free,origin-outward*.17f+Vector3.up*(.26f+.022f*lift)-maker.Facing*.05f,
                maker.Facing*.74f-Vector3.up*.19f,.14f,Vector3.down);
        }
    }
}
