using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class KyotoGuestSequence
    {
        // The porter's thumb and middle fingertip meet different faces of the split
        // bamboo. These vectors are in the imported hand's bind units. They were fitted
        // to the full deformed palm in the on-shoulder pose, with 1.45 mm of pad clearance.
        static readonly Vector3 BambooInHand=new(-.05582975f,.13071737f,-.06460570f);
        static readonly Vector3 BambooAlongHand=new(.49832871f,-.56645142f,-.61701071f);
        static readonly Vector3 BambooUpInHand=new(.11014505f,.77655452f,-.65273565f);
        static readonly Quaternion ThumbAtBamboo=new(-.15153041f,-.39764696f,.52840590f,.73464459f);
        static readonly Quaternion ThumbEndAtBamboo=new(.34944776f,.13578878f,.01856661f,.92687809f);
        float previousShoulderLift;
        int shoulderLiftFrame=-1;
        float frameShoulderFloor;

        void PlacePorterPoleGrip(float open,float clear,float relax)
        {
            var person=porterRig;
            var axis=RailAxis;
            var up=yoke.up;
            if(shoulderLiftFrame!=Time.frameCount){
                shoulderLiftFrame=Time.frameCount;
                frameShoulderFloor=Mathf.MoveTowards(previousShoulderLift,0,Time.deltaTime*.27f);
            }
            float shoulderLift=person.RegisteredSkin.BambooShoulderLift(yoke.position,axis,up);
            previousShoulderLift=Mathf.Max(frameShoulderFloor,shoulderLift);
            yoke.position+=up*previousShoulderLift;
            float projection=Vector3.Dot(person.Shoulder(1)-yoke.position,axis);
            // Run the bamboo through the crook of the steadying hand as the other
            // end turns onto its stool. Both pressure pads follow the same segment.
            float slide=Mathf.Clamp(projection-.259f,-.48f,.49f);
            var centre=RailPoint(slide);
            var tangent=(RailPoint(slide+.004f)-RailPoint(slide-.004f)).normalized;
            var side=Vector3.Cross(tangent,up).normalized;
            var restDirection=(person.Shoulder(1)-person.Shoulder(0)).normalized;
            // Clear the low hexagonal face before the ring fingertip straightens.
            float unseat=Mathf.SmoothStep(0,1,Mathf.InverseLerp(0,.075f,open));
            var pressure=(up*.00090f-side*.00085f)*(1-open);
            var point=centre+pressure+(side*.0050f-up*.0035f)*unseat+(side*.090f-up*.058f)*clear;
            person.PlaceOnBamboo(point,tangent,up,side,restDirection,open,relax);
            bearingContact=1-open;
        }

        internal sealed partial class Figure
        {
            public void PlaceOnBamboo(Vector3 contact,Vector3 along,Vector3 up,Vector3 side,
                Vector3 outwards,float open,float relax)
            {
                var a=upper[1];var b=fore[1];var c=hand[1];
                var thumbJoint=thumb[1];var thumbTip=Digit(1,"Thumb2");
                if(!a || !b || !c || !thumbJoint || !thumbTip)return;
                Quaternion restA=default,restB=default,restC=default;
                if(relax>0){
                    // The wide divided skirt extends beyond a vertical drop from
                    // this shoulder. Recover in front of its outside seam first.
                    var restedKnuckle=a.position-up*.429f+outwards*.185f+Facing*.17f;
                    Grip(1,restedKnuckle,-up+Facing*.23f,.22f,-outwards);
                    restA=a.localRotation;restB=b.localRotation;restC=c.localRotation;
                }
                var rootRotation=Root.rotation;
                var unrotate=Quaternion.Inverse(rootRotation);
                Vector3 Local(Transform bone)=>Root.InverseTransformPoint(bone.position);
                var localAxis=Root.InverseTransformVector(along);
                var localUp=Root.InverseTransformVector(up);
                var desired=Quaternion.LookRotation(localAxis,localUp)*Quaternion.Inverse(Quaternion.LookRotation(BambooAlongHand,BambooUpInHand));
                c.rotation=rootRotation*desired;
                var wrist=Local(c)+Root.InverseTransformVector(contact-c.TransformPoint(BambooInHand));
                var shoulder=Local(a);
                var fulcrum=Local(b);
                float l1=Vector3.Distance(shoulder,fulcrum),l2=Vector3.Distance(fulcrum,Local(c));
                var reach=wrist-shoulder;
                float length=Mathf.Clamp(reach.magnitude,Mathf.Abs(l1-l2)+.001f,l1+l2-.001f);
                var normal=reach.normalized;
                var foreAxis=b.InverseTransformPoint(c.position).normalized;
                var wristBind=rest[System.Array.IndexOf(skeleton,c)];
                var neutralFore=desired*Quaternion.Inverse(wristBind);
                // Resolve swivel at the elbow and roll at the forearm, preserving
                // the hand frame without asking the wrist to twist around the rail.
                var flex=Vector3.ProjectOnPlane(-(neutralFore*foreAxis),normal);
                var outer=Root.InverseTransformVector(outwards*.45f-up*.65f);
                var pole=Vector3.ProjectOnPlane(flex+outer*.28f,normal).normalized;
                float d=(l1*l1-l2*l2+length*length)/(2*length);
                var elbow=shoulder+normal*d+pole*Mathf.Sqrt(Mathf.Max(0,l1*l1-d*d));
                var upperChange=Quaternion.FromToRotation(fulcrum-shoulder,elbow-shoulder);
                a.rotation=rootRotation*upperChange*unrotate*a.rotation;
                var correctedFore=Quaternion.FromToRotation(neutralFore*foreAxis,shoulder+normal*length-Local(b))*neutralFore;
                b.rotation=rootRotation*correctedFore;
                c.rotation=rootRotation*desired;
                CloseWorkingFingers(1,Mathf.Lerp(.87f,.19f,open),0);
                thumbJoint.localRotation=ThumbAtBamboo;
                thumbTip.localRotation=ThumbEndAtBamboo;
                if(open>0){
                    var vector=thumbTip.position-thumbJoint.position;
                    var release=Quaternion.FromToRotation(vector,vector+(side*.020f-up*.035f)*open);
                    thumbJoint.rotation=release*thumbJoint.rotation;
                }
                if(relax>0){
                    a.localRotation=Quaternion.Slerp(a.localRotation,restA,relax);
                    b.localRotation=Quaternion.Slerp(b.localRotation,restB,relax);
                    c.localRotation=Quaternion.Slerp(c.localRotation,restC,relax);
                    thumbJoint.localRotation=Quaternion.Slerp(thumbJoint.localRotation,rest[System.Array.IndexOf(skeleton,thumbJoint)],relax);
                    thumbTip.localRotation=Quaternion.Slerp(thumbTip.localRotation,rest[System.Array.IndexOf(skeleton,thumbTip)],relax);
                }
            }
        }
    }
}
