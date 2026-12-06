using UnityEngine;

namespace CaffeineJourney.Remake
{
    // A Chinese brush is supported between the thumb, index and middle finger.
    // Keep each digit's own lengths and closed neutral shape while seating its pad.
    internal sealed class BrushPinch
    {
        readonly Transform[] joints;
        readonly Vector3 localPad;
        readonly Quaternion[] initial;
        readonly Quaternion[] thumbRest;

        public BrushPinch(KyotoGuestSequence.Figure actor,BowlHandSurface surface,string name)
        {
            int count=name=="Thumb"?2:3;
            joints=new Transform[count];initial=new Quaternion[count];
            for(int n=0;n<count;n++)joints[n]=actor.Digit(1,name+(n+1));
            if(name=="Thumb"){
                thumbRest=new Quaternion[count];
                for(int n=0;n<count;n++)thumbRest[n]=joints[n].localRotation;
            }
            var last=joints[count-1];
            localPad=surface.FingerPad(last);
        }
        public Vector3 Position=>joints[joints.Length-1].TransformPoint(localPad);

        public void Seat(Vector3 target,float engage)
        {
            for(int i=0;i<joints.Length;i++){
                if(thumbRest!=null)joints[i].localRotation=thumbRest[i];
                initial[i]=joints[i].localRotation;
            }
            var goal=Vector3.Lerp(Position,target,engage);
            for(int pass=0;pass<5;pass++){
                for(int i=joints.Length-1;i>=0;i--){
                    var joint=joints[i];var from=Position-joint.position;var to=goal-joint.position;
                    if(from.sqrMagnitude<1e-7f || to.sqrMagnitude<1e-7f)continue;
                    var q=Quaternion.FromToRotation(from,to)*joint.rotation;
                    var local=Quaternion.Inverse(joint.parent.rotation)*q;
                    joint.localRotation=Quaternion.RotateTowards(initial[i],local,i==0?52f:58f);
                }
                if((Position-goal).sqrMagnitude<.00000036f)break;
            }
        }
    }
}
