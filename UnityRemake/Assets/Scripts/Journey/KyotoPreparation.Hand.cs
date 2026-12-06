using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    public sealed partial class KyotoPreparation
    {
        // The bamboo spoon is gripped between the pads at its narrow end. Asking the
        // whole hand to point from the end of the spoon to its bowl sharply bends the
        // wrist when the spoon is horizontal. Lead this reach with the elbow instead.
        sealed class UtensilHand
        {
            readonly Figure actor;
            readonly int side;
            readonly Transform upper,fore,wrist,index,thumb,middle;
            readonly Quaternion neutralWrist;
            readonly AnatomicalArm arm;
            readonly Transform[] joints;
            readonly Quaternion[] entry;
            readonly Vector3 indexPad,thumbPad;
            readonly Transform[] thumbChain,indexChain;
            readonly Quaternion[] thumbStart=new Quaternion[2],indexStart=new Quaternion[3];
            readonly Transform[] ringChain;
            readonly Quaternion[] ringStart=new Quaternion[3];
            readonly Vector3 ringPad;
            readonly Transform[][] freeDigits;
            readonly Vector3[] freePads;
            float swivel;
            Vector3 from,initialAim,initialPalm,entryIndex,entryThumb;
            Vector3 entryWrist,entryElbow;
            Quaternion entryHand,entryFore;
            float handLength,upperLength,lowerLength;

            public UtensilHand(Figure actor,int side,ArmBindPose bind)
            {
                this.actor=actor;this.side=side;
                string suffix=side==0?".L":".R";
                upper=Part(actor.Root,"UpperArm"+suffix);fore=Part(actor.Root,"Forearm"+suffix);
                wrist=Part(actor.Root,"Hand"+suffix);middle=actor.Digit(side,"Middle1");
                neutralWrist=bind.Local(wrist);
                index=actor.Digit(side,"Index3");thumb=actor.Digit(side,"Thumb2");
                arm=new AnatomicalArm(bind,upper,fore,wrist,middle,actor.Digit(side,"Index1"),
                    actor.Digit(side,"Little1"),actor.Shoulder(1-side)-upper.position,22,12,52);
                joints=upper.GetComponentsInChildren<Transform>(true);
                entry=new Quaternion[joints.Length];
                handLength=Vector3.Distance(wrist.position,middle.position);
                upperLength=Vector3.Distance(upper.position,fore.position);
                lowerLength=Vector3.Distance(fore.position,wrist.position);
                indexPad=actor.RegisteredSkin.FingerPad(index,side);thumbPad=actor.RegisteredSkin.FingerPad(thumb,side);
                indexChain=new[]{index,actor.Digit(side,"Index2"),actor.Digit(side,"Index1")};
                thumbChain=new[]{thumb,actor.Digit(side,"Thumb1")};
                ringChain=new[]{actor.Digit(side,"Ring3"),actor.Digit(side,"Ring2"),actor.Digit(side,"Ring1")};
                ringPad=actor.RegisteredSkin.FingerPad(ringChain[0],side);
                freeDigits=new[]{new[]{actor.Digit(side,"Middle3"),actor.Digit(side,"Middle2"),middle},
                    ringChain,new[]{actor.Digit(side,"Little3"),actor.Digit(side,"Little2"),actor.Digit(side,"Little1")}};
                freePads=new[]{actor.RegisteredSkin.FingerPad(freeDigits[0][0],side),ringPad,
                    actor.RegisteredSkin.FingerPad(freeDigits[2][0],side)};
            }

            Vector3 IndexPad=>index.TransformPoint(indexPad);
            Vector3 ThumbPad=>thumb.TransformPoint(thumbPad);
            Vector3 Outward=>(upper.position-actor.Shoulder(1-side)).normalized;
            public void Remember()
            {
                for(int i=0;i<joints.Length;i++)entry[i]=joints[i].localRotation;
                from=middle.position;initialAim=(from-wrist.position).normalized;initialPalm=arm.PalmNormal;
                entryIndex=IndexPad;entryThumb=ThumbPad;
                entryWrist=wrist.position;entryElbow=fore.position;
                entryHand=wrist.rotation;entryFore=fore.rotation;
                swivel=0;
            }

            public void JoinOriginal(float weight)
            {
                if(weight>=1)return;
                for(int i=0;i<joints.Length;i++)
                    joints[i].localRotation=Quaternion.Slerp(entry[i],joints[i].localRotation,weight);
            }

            Vector3 ReachDirection(Vector3 contact,Vector3 pole)
            {
                var v=contact-upper.position;var reach=v.normalized;
                float lower=lowerLength+handLength;
                float length=Mathf.Clamp(v.magnitude,Mathf.Abs(upperLength-lower)+.001f,upperLength+lower-.001f);
                float along=(upperLength*upperLength-lower*lower+length*length)/(2*length);
                var bend=Vector3.ProjectOnPlane(pole,reach).normalized;
                var elbow=upper.position+reach*along+bend*Mathf.Sqrt(Mathf.Max(0,upperLength*upperLength-along*along));
                return (contact-elbow).normalized;
            }

            static void BendToPad(Transform[] chain,Quaternion[] relaxed,Vector3 pad,Vector3 goal,float amount,bool isThumb)
            {
                for(int pass=0;pass<4;pass++){
                    if((goal-chain[0].TransformPoint(pad)).sqrMagnitude<.00000036f)break;
                    for(int i=0;i<chain.Length;i++){
                        var digit=chain[i];var current=chain[0].TransformPoint(pad)-digit.position;
                        if(current.sqrMagnitude<.000001f)continue;
                        var arc=Quaternion.FromToRotation(current,goal-digit.position);
                        var wanted=Quaternion.Inverse(digit.parent.rotation)*arc*digit.rotation;
                        // Only the thumb root opposes across the palm. The finger
                        // knuckles share the closure, with less travel at the tip.
                        float limit=isThumb?(i==0?46:59):(i==0?29:i==1?44:35);
                        digit.localRotation=Quaternion.RotateTowards(relaxed[i],wanted,amount*limit);
                    }
                }
            }

            public void PickUp(Vector3 grip,Vector3 axis,Vector3 across,float width,float weight,float closed,bool leaf,float thumbOffset,bool fromAbove)
            {
                var pole=(fromAbove?Vector3.up*.79f:Vector3.down*.49f)+Outward*.71f-actor.Facing*.27f;
                var aim=ReachDirection(grip,pole);
                var normal=Vector3.Slerp(initialPalm,(-Outward+Vector3.down*.32f).normalized,weight);
                var along=Vector3.Slerp(initialAim,aim,weight);
                actor.CloseWorkingFingers(side,Mathf.Lerp(.23f,closed,weight),leaf?.57f:.20f);
                var indexTarget=grip+across*width;
                var thumbTarget=grip-across*width+axis*thumbOffset;
                var arcSide=Outward*.095f*Mathf.Sin(Mathf.PI*weight);
                var indexGoal=ReachOverCounter(entryIndex,indexTarget,weight)+arcSide;
                var thumbGoal=ReachOverCounter(entryThumb,thumbTarget,weight)+arcSide;
                for(int i=0;i<thumbChain.Length;i++)thumbStart[i]=thumbChain[i].localRotation;
                for(int i=0;i<indexChain.Length;i++)indexStart[i]=indexChain[i].localRotation;
                // Centre the two pads before closing either one. The thumb is
                // shorter and cannot bridge a gap left by aligning the index alone.
                var target=ReachOverCounter(from,grip-(Vector3.Lerp(IndexPad,ThumbPad,.67f)-middle.position),weight)+arcSide;
                for(int pass=0;pass<6;pass++)
                {
                    arm.Place(target,along,normal,pole);
                    BendToPad(thumbChain,thumbStart,thumbPad,thumbGoal,weight,true);
                    BendToPad(indexChain,indexStart,indexPad,indexGoal,weight,false);
                    var eThumb=thumbGoal-ThumbPad;var eIndex=indexGoal-IndexPad;
                    if(Mathf.Max(eThumb.sqrMagnitude,eIndex.sqrMagnitude)<.00000064f)break;
                    var miss=Vector3.Lerp(eIndex,eThumb,.67f);
                    target+=Vector3.ClampMagnitude(miss,.047f);
                }
            }

            public float IndexSide(Vector3 across)=>Vector3.Dot(IndexPad-ThumbPad,across)>=0?1:-1;
            public void FoldOutsideCooler(Transform mesh,float weight)
            {
                if(weight<.03f)return;
                var pad=ringChain[0].TransformPoint(ringPad);
                var p=mesh.InverseTransformPoint(pad);
                if(p.z<-.008f || p.z>.113f)return;
                var radius=new Vector2(p.x,p.y);
                float wall=Mathf.Lerp(.058f,.086f,Mathf.InverseLerp(.012f,.071f,p.z))+.011f;
                if(radius.sqrMagnitude>=wall*wall || radius.sqrMagnitude<.00001f)return;
                for(int j=0;j<ringChain.Length;j++)ringStart[j]=ringChain[j].localRotation;
                radius=radius.normalized*wall;
                BendToPad(ringChain,ringStart,ringPad,mesh.TransformPoint(new Vector3(radius.x,radius.y,p.z)),weight,false);
            }

            public void ClearMiddleSkin(Bounds board)=>actor.RegisteredSkin.MiddleAboveWorktop(freeDigits[0],board);
            public void SettleRing(Transform handle,float frame,float release)=>actor.RegisteredSkin.SeatRingOnHandle(ringChain,handle,frame,release);

            public void LiftFreeFingers(Vector3 knob,float weight,int digits=3)
            {
                if(weight<.002f)return;
                for(int n=0;n<digits;n++){
                    var chain=freeDigits[n];var p=chain[0].TransformPoint(freePads[n]);
                    float low=Mathf.Min(p.y,Mathf.Min(chain[0].position.y,chain[1].position.y));
                    float rise=Mathf.Max(0,knob.y+.011f-low);
                    if(rise<.001f)continue;
                    for(int j=0;j<3;j++)ringStart[j]=chain[j].localRotation;
                    BendToPad(chain,ringStart,freePads[n],p+Vector3.up*rise+Outward*.009f,weight,false);
                }
            }

            static Vector3 ReachOverCounter(Vector3 start,Vector3 end,float weight)
            {
                var p=Vector3.Lerp(start,end,Segment(weight,.16f,.91f));
                p.y=Mathf.Lerp(start.y,end.y,weight)+.123f*Mathf.Sin(weight*Mathf.PI);
                return p;
            }

            public void ClearOnApproach(Bounds counter,float amount)
            {
                if(amount<.001f)return;
                for(int n=0;n<4;n++){
                    float rise=actor.RegisteredSkin.WorktopLift(side,counter,.002f)*amount;
                    if(rise<.00075f)break;
                    var handRotation=wrist.rotation;
                    MoveWrist(wrist.position+Vector3.up*rise,fore.position,0,fore.rotation,wrist.position-fore.position);
                    wrist.rotation=handRotation;
                }
            }

            // Offsets in millimetres on the native clay handle. These fit the
            // actual outer rings during closure, load, tilt, and the last release.
            static readonly Vector4[] handleClearance={
                new(12,0,0,0),new(16,2,12,-1),new(18,3,16,-1.1f),new(19,12,18,-1.5f),new(20,18,17,-3),new(22,11,13,-2.4f),
                new(25,4.3f,6,4.7f),new(28,5,6,5),new(30,6,7,6),new(32,5.7f,9,3),new(35,1,2,0),
                new(39,.5f,7.9f,1.2f),new(49,-1.8f,5.2f,-3.1f),new(57,2,5.9f,-4),new(64,.7f,5.2f,-1.5f),
                new(72,3,7,1.5f),new(78,0,3,-.45f),new(87,4.85f,2.4f,-2.45f),new(98,5.5f,3.4f,-2.45f),
                new(111,0,1,-.45f),new(122,0,2,0),new(127,0,4,0),new(129,10,10,-2.8f),
                new(131,3.3f,3.5f,-.8f),new(132,.8f,1,0),new(134,0,0,0)};

            static Vector3 HandleOffset(float frame)
            {
                for(int i=1;i<handleClearance.Length;i++){
                    if(frame>handleClearance[i].x)continue;
                    var value=Vector4.Lerp(handleClearance[i-1],handleClearance[i],
                        Segment(frame,handleClearance[i-1].x,handleClearance[i].x));
                    return new Vector3(value.y,value.z,value.w)*.001f;
                }
                return Vector3.zero;
            }

            public void FollowAuthoredGrip(float frame,Transform handle)
            {
                // Preserve the sculpted grasp as one rigid hand, including the
                // thumb web and every digit. Swivel the elbow around the shoulder-
                // wrist line to straighten the wrist without dragging the palm
                // across the hollow handle or losing the lid.
                float loaded=Segment(frame,1,18)*(1-Segment(frame,132,145));
                var handRotation=Quaternion.Slerp(entryHand,wrist.rotation,loaded);
                var sampledFore=fore.rotation;
                var foreRotation=Quaternion.Slerp(entryFore,sampledFore,loaded);
                var a=upper.position;var b=fore.position;var c=wrist.position;
                var sourceAxis=c-b;
                var goal=Vector3.Lerp(entryWrist,c,loaded)+(Vector3.up*.17f+Outward*.09f-actor.Facing*.065f)*Mathf.Sin(Mathf.PI*loaded);
                if(side==1){
                    var closure=new Vector3(7,13,-1)*Segment(frame,14.8f,16)*(1-Segment(frame,18.4f,19.1f))
                        +new Vector3(3,4,0)*Segment(frame,18.4f,19.1f)*(1-Segment(frame,20.8f,21.3f))
                        +new Vector3(5.5f,8.8f,-2)*Segment(frame,20.8f,21.3f)*(1-Segment(frame,23.7f,25))
                        +new Vector3(8.3f,9,-2)*Segment(frame,127,128.6f)*(1-Segment(frame,130.2f,131.8f));
                    goal+=handle.TransformVector(HandleOffset(frame)+closure*.001f);
                }
                var axis=(c-a).normalized;
                var radial=Vector3.ProjectOnPlane(b-a,axis).normalized;
                var ideal=Vector3.ProjectOnPlane(c-middle.position,axis);
                float wanted=Vector3.SignedAngle(radial,ideal,axis);
                if(side==1 && Mathf.Abs(wanted)>112)wanted=-Mathf.Abs(wanted);
                swivel=Mathf.MoveTowards(swivel,Mathf.Clamp(wanted,-80,80),Time.deltaTime*170);
                var foreLine=foreRotation*(Quaternion.Inverse(sampledFore)*sourceAxis);
                MoveWrist(goal,Vector3.Lerp(entryElbow,b,loaded),swivel*loaded,foreRotation,foreLine);
                wrist.rotation=handRotation;
                if(side==1){
                    var little=freeDigits[2][2];
                    float open=Segment(frame,80,85)*(1-Segment(frame,94,100));
                    little.localRotation*=Quaternion.AngleAxis(-14f*open,Vector3.forward);
                }
                if(loaded<1)for(int i=0;i<joints.Length;i++)
                    if(joints[i]!=upper&&joints[i]!=fore&&joints[i]!=wrist)
                        joints[i].localRotation=Quaternion.Slerp(entry[i],joints[i].localRotation,loaded);
            }

            void MoveWrist(Vector3 goal,Vector3 pole,float turn,Quaternion foreRotation,Vector3 foreAxis)
            {
                var a=upper.position;var b=fore.position;var axis=(goal-a).normalized;
                float reach=Mathf.Clamp((goal-a).magnitude,Mathf.Abs(upperLength-lowerLength)+.0001f,upperLength+lowerLength-.0001f);
                goal=a+axis*reach;
                float along=(upperLength*upperLength-lowerLength*lowerLength+reach*reach)/(2*reach);
                var radial=Vector3.ProjectOnPlane(pole-a,axis).normalized;
                var elbow=a+axis*along+Quaternion.AngleAxis(turn,axis)*radial*Mathf.Sqrt(Mathf.Max(0,upperLength*upperLength-along*along));
                upper.rotation=Quaternion.FromToRotation(b-a,elbow-a)*upper.rotation;
                fore.rotation=Quaternion.FromToRotation(foreAxis,goal-elbow)*foreRotation;
            }

            public void LimitUnloadedWrist(float frame)
            {
                // Orient the unloaded palm relative to its current forearm. A
                // world-space interpolation on the approach alone permits the
                // wrist itself to bend eighty degrees while the elbow rises.
                if(frame>=21 && frame<=132)return;
                float contact=Segment(frame,14.2f,19.8f)*(1-Segment(frame,132,137.4f));
                float maximum=Mathf.Lerp(21,62,contact);
                wrist.localRotation=Quaternion.RotateTowards(neutralWrist,wrist.localRotation,maximum);
            }

            public void KeepGripAsBodyMoves(Vector3 offset,float elbowTurn)
            {
                var heldRotation=wrist.rotation;
                var originalElbow=fore.position-offset;
                var originalWrist=wrist.position-offset;
                MoveWrist(originalWrist,originalElbow,elbowTurn,fore.rotation,wrist.position-fore.position);
                wrist.rotation=heldRotation;
            }
        }
        UtensilHand[] prepHands;
        readonly Transform[] servingLegs=new Transform[6];
        readonly Quaternion[] authoredLegs=new Quaternion[6];
        Vector3 authoredHip;
        bool balanced;

        public void ResetSetdown()
        {
            if(host!=null && host.RegisteredSkin)host.RegisteredSkin.UndoRingOffset();
            if(!balanced)return;
            host.hips.localPosition=authoredHip;
            for(int i=0;i<servingLegs.Length;i++)servingLegs[i].localRotation=authoredLegs[i];
            balanced=false;
        }

        void BindServingLegs()
        {
            for(int i=0;i<2;i++){
                string s=i==0?".L":".R";
                servingLegs[3*i]=Part(service,"Thigh"+s);
                servingLegs[3*i+1]=Part(service,"Shin"+s);
                servingLegs[3*i+2]=Part(service,"Foot"+s);
            }
        }

        void BalanceAtSetdown(float frame)
        {
            // After the second stream has stopped, let the hips take the seller's
            // weight on the non-pouring side. Preserve both foot plants, the lid,
            // and the authored grip while the working elbow passes the jacket.
            float weight=Segment(frame,108,118)*(1-Segment(frame,133,143));
            if(weight<.0001f)return;
            var left=Vector3.ProjectOnPlane(host.Shoulder(0)-host.Shoulder(1),Vector3.up).normalized;
            Vector3 shift=(left*.072f-host.Facing*.094f-Vector3.up*.011f)*weight;
            for(int n=0;n<servingLegs.Length;n+=3){
                var hip=servingLegs[n].position;
                var knee=servingLegs[n+1].position;
                var foot=servingLegs[n+2].position;
                float length=Vector3.Distance(hip,knee)+Vector3.Distance(knee,foot);
                float span=Vector3.ProjectOnPlane(hip+shift-foot,Vector3.up).sqrMagnitude;
                float maxRise=Mathf.Sqrt(Mathf.Max(0,length*length-span));
                shift.y=Mathf.Min(shift.y,foot.y+maxRise-hip.y);
            }
            authoredHip=host.hips.localPosition;
            for(int i=0;i<servingLegs.Length;i++)authoredLegs[i]=servingLegs[i].localRotation;
            balanced=true;
            host.hips.position+=shift;
            for(int n=0;n<servingLegs.Length;n+=3){
                var hip=servingLegs[n];var shin=servingLegs[n+1];var foot=servingLegs[n+2];
                var originalKnee=shin.position;var end=foot.position-shift;var rotation=foot.rotation;
                var reach=end-hip.position;var axis=reach.normalized;
                float upperSq=(originalKnee-hip.position).sqrMagnitude,lowerSq=(foot.position-originalKnee).sqrMagnitude;
                float along=(upperSq-lowerSq+reach.sqrMagnitude)/(2*reach.magnitude);
                var bend=Vector3.ProjectOnPlane(originalKnee-shift-hip.position,axis).normalized;
                var knee=hip.position+axis*along+bend*Mathf.Sqrt(Mathf.Max(0,upperSq-along*along));
                hip.rotation=Quaternion.FromToRotation(originalKnee-hip.position,knee-hip.position)*hip.rotation;
                shin.rotation=Quaternion.FromToRotation(foot.position-shin.position,end-shin.position)*shin.rotation;
                foot.rotation=rotation;
            }
            prepHands[0].KeepGripAsBodyMoves(shift,0);
            float turn=Mathf.Lerp(-24,18,Segment(frame,133,138));
            prepHands[1].KeepGripAsBodyMoves(shift,turn*weight);
        }
        void BeginHandWork(){foreach(var h in prepHands)h.Remember();}
        void JoinHandWork(float weight){foreach(var h in prepHands)h.JoinOriginal(weight);}
        float restKettleY,landedFrame;
        public void BeginDivision()
        {
            BeginHandWork();restKettleY=pot.position.y;landedFrame=-1;
            host.RegisteredSkin.BeginRingContact();
        }
        public void FollowDivision(float frame)
        {
            foreach(var h in prepHands)h.FollowAuthoredGrip(frame,sideHandle);
            // At both ends the pot is supported by the counter. Enter the take
            // from the actual waiting pose and finish at that same supported pose.
            if(frame<=1.001f || frame>=144.99f)JoinHandWork(0);
            float free=1-Segment(frame,17,25)+Segment(frame,126,133);
            foreach(var h in prepHands)h.ClearOnApproach(counterSurface,free);
            foreach(var h in prepHands)h.LimitUnloadedWrist(frame);
            BalanceAtSetdown(frame);
            if(frame>118 && landedFrame<0 && pot.position.y<=restKettleY+.00015f)landedFrame=frame;
            float release=landedFrame<0?0:Segment(frame,landedFrame,landedFrame+2.6f);
            prepHands[1].SettleRing(sideHandle,frame,release);
        }
    }
}
