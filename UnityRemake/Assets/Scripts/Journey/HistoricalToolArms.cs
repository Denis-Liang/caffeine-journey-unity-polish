using System;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    // The Blender take supplies the root, legs, head, timing and object trajectory.
    // Refine its working arms from the actor's bind pose at the contact beats.
    sealed class HistoricalToolArms
    {
        readonly string action;
        readonly Vector3 stanceOffset;
        readonly Figure person;
        readonly Transform drive;
        readonly Transform[] sockets=new Transform[2],hand=new Transform[2],fore=new Transform[2],upper=new Transform[2];
        readonly Transform[][] digits=new Transform[2][];
        readonly Quaternion[][] fingerPose=new Quaternion[2][];
        readonly Transform[] thumbs=new Transform[2],indices=new Transform[2];
        readonly string[] fingerNames={"Thumb","Index","Middle","Ring","Little"};
        readonly Quaternion supportWristBind,supportForeBind;
        readonly Vector3 supportPalmAxis,supportForeAxis;
        readonly Transform[] entryBones;
        readonly Quaternion[] entryPose;
        Vector3 gaze;
        Quaternion previousSprigWrist;
        float previousSprigTime=-1;
        public HistoricalToolArms(string action,Transform root,Transform drive,Vector3 stanceOffset)
        {
            this.action=action;this.drive=drive;this.stanceOffset=stanceOffset;person=new Figure(root);
            var parts=root.GetComponentsInChildren<Transform>(true);
            Transform Find(string n)=>Array.Find(parts,x=>x.name==n);
            var entry=new System.Collections.Generic.List<Transform>();
            foreach(string n in new[]{"Neck","Head","Clavicle.L","Clavicle.R","UpperArm.L","UpperArm.R","Forearm.L","Forearm.R","Hand.L","Hand.R"}){
                var bone=Find(n);if(bone)entry.Add(bone);
            }
            for(int side=0;side<2;side++){
                string suffix=side==0?"L":"R";sockets[side]=Find("ServiceGrip"+suffix);
                hand[side]=Find("Hand."+suffix);fore[side]=Find("Forearm."+suffix);upper[side]=Find("UpperArm."+suffix);
                thumbs[side]=person.Digit(side,"Thumb3") ?? person.Digit(side,"Thumb2");
                indices[side]=person.Digit(side,"Index3");
                var chain=new System.Collections.Generic.List<Transform>();
                foreach(string family in fingerNames)for(int j=1;j<=3;j++){
                    var bone=person.Digit(side,family+j);if(bone)chain.Add(bone);
                }
                digits[side]=chain.ToArray();fingerPose[side]=new Quaternion[chain.Count];
                entry.AddRange(chain);
            }
            entryBones=entry.ToArray();entryPose=new Quaternion[entryBones.Length];
            gaze=person.head.position+person.Facing;
            if(action=="lockPortafilter"){
                spineBone=Find("Spine");loadClavicle=Find("Clavicle.R");
                var bind=new ArmBindPose(root);
                supportWristBind=bind.Local(hand[0]);supportForeBind=bind.Local(fore[0]);
                supportPalmAxis=hand[0].InverseTransformDirection(person.Knuckle(0)-hand[0].position).normalized;
                supportForeAxis=fore[0].InverseTransformDirection(hand[0].position-fore[0].position).normalized;
            }
        }
        static float Phase(float f,float a,float b)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,f));
        public void RememberEntry(){
            for(int i=0;i<entryBones.Length;i++)entryPose[i]=entryBones[i].localRotation;
        }
        public void JoinEntry(float elapsed){
            if(elapsed>=.20f)return;
            float blend=Phase(elapsed,0,.20f);
            for(int i=0;i<entryBones.Length;i++)
                entryBones[i].localRotation=Quaternion.Slerp(entryPose[i],entryBones[i].localRotation,blend);
        }
        public void SetGaze(Vector3 point)=>gaze=point;
        // Additive load on the working side while the bayonet ears bind. The take may
        // or may not re-key these bones every frame, so undo our own last offset first.
        readonly Transform spineBone,loadClavicle;
        readonly Quaternion[] loadLeft=new Quaternion[2],loadAuthored=new Quaternion[2];
        readonly bool[] loadApplied=new bool[2];
        void Offset(int slot,Transform bone,Quaternion world)
        {
            if(!bone)return;
            if(loadApplied[slot] && Quaternion.Angle(bone.localRotation,loadLeft[slot])<.001f)bone.localRotation=loadAuthored[slot];
            loadAuthored[slot]=bone.localRotation;
            bone.rotation=world*bone.rotation;
            loadLeft[slot]=bone.localRotation;loadApplied[slot]=true;
        }
        void BearTwist(float load)
        {
            var facing=person.Facing;var across=Vector3.Cross(Vector3.up,facing).normalized;
            Offset(0,spineBone,Quaternion.AngleAxis(3.2f*load,Vector3.up)*Quaternion.AngleAxis(5.0f*load,across));
            Offset(1,loadClavicle,Quaternion.AngleAxis(-6.5f*load,Vector3.up)*Quaternion.AngleAxis(2.2f*load,facing));
        }
        public void Attend(Vector3 point,float dt){
            gaze=Vector3.Lerp(gaze,point,1-Mathf.Exp(-6.2f*dt));
            person.Look(gaze,.89f);
        }
        public Vector3 Listener=>person.head.position+person.Facing*1.16f+
            (person.Shoulder(0)-person.Shoulder(1)).normalized*.19f;
        public void RestFreeHand(int side,float engagement){
            // Keep the wrist outside the waistcoat, turned to the leg. The
            // invitation comes from a slight elbow bend, not an open palm.
            var outwards=(person.Shoulder(side)-person.Shoulder(1-side)).normalized;
            var target=person.Shoulder(side)+outwards*.11f+person.Facing*(.073f+.064f*engagement)
                -Vector3.up*(.53f-.044f*engagement);
            person.Grip(side,target,Vector3.down+person.Facing*.23f,.33f,-outwards);
        }
        Vector3 letterOffset;
        internal Vector3 LetterOffset=>letterOffset;
        Vector3 Pinch(int side)=>(thumbs[side].position+indices[side].position)*.5f;
        static float Roll(Quaternion q,Vector3 axis)=>Mathf.DeltaAngle(0,2*Mathf.Rad2Deg*Mathf.Atan2(q.x*axis.x+q.y*axis.y+q.z*axis.z,q.w));
        void BraceMilanCounter()
        {
            // The left palm was authored against the countertop. Keep its world
            // transform exactly, transferring shaft rotation into the forearm.
            var palm=hand[0].rotation;var rest=fore[0].localRotation;
            float wrist=Roll(Quaternion.Inverse(supportWristBind)*hand[0].localRotation,supportPalmAxis);
            if(Mathf.Abs(wrist)<24)return;
            float at=Roll(Quaternion.Inverse(supportForeBind)*rest,supportForeAxis);
            float lo=-75-at,hi=75-at;
            float goal=Mathf.Sign(wrist)*24;
            for(int i=0;i<10;i++){
                float mid=(lo+hi)*.5f;
                var trial=fore[0].parent.rotation*rest*Quaternion.AngleAxis(mid,supportForeAxis);
                float residual=Roll(Quaternion.Inverse(supportWristBind)*Quaternion.Inverse(trial)*palm,supportPalmAxis);
                if(residual>goal)lo=mid;else hi=mid;
            }
            fore[0].localRotation=rest*Quaternion.AngleAxis((lo+hi)*.5f,supportForeAxis);
            hand[0].rotation=palm;
        }
        public void Place(float time)
        {
            PlaceAtContact(time);
            if(action!="watchThumb")return;
            var wrist=hand[1];
            float dt=time-previousSprigTime;
            // As the pinch opens above the weave, the unconstrained authored
            // wrist and the anatomical wrist can lie on opposite blend arcs.
            // The sprig is free at frame 88. Unwind from the actual last wrist.
            if(time>=87f/24f && previousSprigTime>=0 && dt>0 && dt<.125f)
                wrist.localRotation=Quaternion.RotateTowards(previousSprigWrist,wrist.localRotation,300f*dt);
            previousSprigTime=time;previousSprigWrist=wrist.localRotation;
        }
        void PlaceAtContact(float time)
        {
            bool portafilter=action=="lockPortafilter",kettle=action=="pourCoffee",sheet=action=="submitReply";
            float f=1+time*24;
            float contact=Phase(f,7,24)*(1-Phase(f,portafilter?118:kettle?98:sheet?80:84,portafilter?138:kettle?113:sheet?96:103));
            float constrained=portafilter?Phase(f,2,10)*(1-Phase(f,136,144)):contact;
            if(sheet){
                // Register the posting hand before solving either arm. Its true wrist
                // and proximal fingers both need to clear the projecting waistcoat.
                float frontMargin=Mathf.Min(Vector3.Dot(hand[1].position-person.chest.position,person.Facing),
                    Vector3.Dot(person.Knuckle(1)-person.chest.position,person.Facing));
                float clearance=Mathf.Clamp(.320f-frontMargin,0,.34f);
                letterOffset=person.Facing*(clearance*(1-Phase(f,65,77)));
                constrained=Mathf.Max(constrained,1-Phase(f,67,78));
            }
            // Frames 84-119: the basket is seated and the ears turn under load.
            float twist=portafilter?Phase(f,78,93)*(1-Phase(f,117,133)):0;
            if(portafilter){
                // Lean into the turn without sliding the braced left palm along the counter.
                var k0=person.Knuckle(0);var a0=(k0-hand[0].position).normalized;var p0=person.PalmNormal(0);
                for(int j=0;j<digits[0].Length;j++)fingerPose[0][j]=digits[0][j].localRotation;
                BearTwist(twist);
                if(twist>.0001f){
                    var lu=upper[0].localRotation;var le=fore[0].localRotation;var lh=hand[0].localRotation;
                    person.Grip(0,k0,a0,0,p0);
                    for(int j=0;j<digits[0].Length;j++)digits[0][j].localRotation=fingerPose[0][j];
                    float hold=Mathf.Clamp01(twist*1.6f);
                    upper[0].localRotation=Quaternion.Slerp(lu,upper[0].localRotation,hold);
                    fore[0].localRotation=Quaternion.Slerp(le,fore[0].localRotation,hold);
                    hand[0].localRotation=Quaternion.Slerp(lh,hand[0].localRotation,hold);
                }
            }
            if(portafilter)BraceMilanCounter();
            if(constrained<=.0001f && !sheet)return;
            for(int side=0;side<2;side++){
                if(portafilter&&side==0)continue;
                var palm=person.PalmNormal(side);
                var goal=person.Knuckle(side);var aim=(goal-hand[side].position).normalized;
                var authoredGoal=goal;var authoredAim=aim;var authoredPalm=palm;
                var u=upper[side].localRotation;var e=fore[side].localRotation;var h=hand[side].localRotation;
                bool pinch=!kettle&&!portafilter && thumbs[side] && indices[side];
                Vector3 anchor=pinch?Pinch(side):Vector3.zero;
                if((action=="removePinch" || action=="submitReply") && side==1){
                    // Keep the posting fingers and the scorched sample in their actual work space.
                    goal-=stanceOffset;anchor-=stanceOffset;
                }
                if(sheet && side==0){
                    // The left hand has no contact with the sheet. Keep it beside
                    // its own hip; no reach across the fastening, even at t=0.
                    var lateral=Vector3.ProjectOnPlane(upper[0].position-upper[1].position,Vector3.up).normalized;
                    var outside=person.Shoulder(0)+lateral*.186f+person.Facing*.092f-Vector3.up*.493f;
                    var along=(-Vector3.up*.90f+person.Facing*.33f+lateral*.09f).normalized;
                    person.Grip(0,outside,along,.29f,-lateral);
                    person.CloseWorkingFingers(0,.38f,.23f);
                    continue;
                }
                if(sheet){goal+=letterOffset;anchor+=letterOffset;}
                if(pinch)for(int j=0;j<digits[side].Length;j++)fingerPose[side][j]=digits[side][j].localRotation;
                float close=.66f;
                if((portafilter||kettle)&&sockets[side]){
                    var grip=sockets[side].position-stanceOffset;
                    if(portafilter){
                        var stem=Vector3.ProjectOnPlane(drive.position-stanceOffset-grip,Vector3.up).normalized;
                        var outside=Vector3.Cross(Vector3.up,stem);
                        if(Vector3.Dot(outside,Vector3.Cross(Vector3.up,person.Facing))<0)outside=-outside;
                        goal=grip+outside*.015f+Vector3.up*.017f;
                        aim=stem*.87f-outside*.19f+Vector3.down*.17f;
                        palm=Vector3.down*.77f-outside*.64f;close=.94f;
                    }else if(side==1){
                        var inside=Vector3.ProjectOnPlane(drive.position-stanceOffset-grip,Vector3.up).normalized;
                        goal=grip-inside*.018f;aim=person.Facing*.83f+inside*.31f+Vector3.down*.22f;
                        palm=inside;close=.94f;
                    }else{
                        goal=grip+Vector3.up*.011f;aim=person.Facing+Vector3.down*.20f;palm=Vector3.down;close=.53f;
                    }
                }
                if(portafilter){
                    // Keep the elbow solution continuous as the fingers let go.
                    // Interpolating two unrelated local wrist rotations during the
                    // 119–135 release can otherwise choose the opposite quaternion arc.
                    goal=Vector3.Lerp(authoredGoal,goal,contact);
                    aim=Vector3.Slerp(authoredAim,aim.normalized,contact);
                    palm=Vector3.Slerp(authoredPalm,palm.normalized,contact);
                }
                // The elbow comes out a little as the forearm rolls the handle.
                person.Grip(side,goal,aim,close,palm,portafilter?.20f*twist:0);
                if(pinch){
                    for(int pass=0;pass<2;pass++){
                        for(int j=0;j<digits[side].Length;j++)digits[side][j].localRotation=fingerPose[side][j];
                        if(pass==0){goal+=anchor-Pinch(side);person.Grip(side,goal,aim,close,palm);}
                    }
                }else{
                    person.CloseWorkingFingers(side,close*contact,.06f);
                }
                upper[side].localRotation=Quaternion.Slerp(u,upper[side].localRotation,constrained);
                fore[side].localRotation=Quaternion.Slerp(e,fore[side].localRotation,constrained);
                hand[side].localRotation=Quaternion.Slerp(h,hand[side].localRotation,constrained);
            }
        }
    }
}
