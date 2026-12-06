using System;
using System.Collections;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace CaffeineJourney.Remake
{
    // The baker and the native game share the rig-local Empty used to animate the real stage prop.
    public sealed class HistoricalPerformer : MonoBehaviour
    {
        [Serializable]
        public class Take
        {
            public string action,prop,lip,receiver;
            public GameObject actor;
            public AnimationClip clip;
            public Vector3 stanceOffset;
            [NonSerialized] public Vector3 worldStanceOffset;
            [NonSerialized] public Transform drive;
            [NonSerialized] public AnimationClipPlayable player;
            [NonSerialized] public PlayableGraph graph;
            [NonSerialized] public Vector3 driveHome;
            [NonSerialized] public Quaternion driveRest;
            [NonSerialized] public Vector3 propHome;
            [NonSerialized] public Quaternion propRest;
            [NonSerialized] public Pose locked;
            [NonSerialized] internal HistoricalToolArms arms;
        }
        [SerializeField] Take[] takes;
        Take current;
        Take gardenView;
        Transform leafStudy;
        Quaternion leafStudyHome;
        int appliedLeafAngle=int.MinValue;
        Take attendant;
        Transform watchedItem;
        string attendingBeat;
        float attendingSeconds;
        public void UpdateLeafStudy(JourneyRuntime story)
        {
            if(attendant!=null && !story.Busy && current==null && lifting==null){
                attendingSeconds+=Time.deltaTime;
                if(watchedItem){
                    var person=attendant.arms;
                    float lookAtListener=attendingBeat=="basketWalk"?.68f:
                        Mathf.SmoothStep(0,1,Mathf.InverseLerp(1.65f,2.65f,attendingSeconds))*.65f;
                    person.Attend(Vector3.Lerp(watchedItem.position,person.Listener,lookAtListener),Time.deltaTime);
                    // A-He has not picked the shoot yet. Her free hand waits at her side.
                    if(attendant.action=="watchThumb" && (attendingBeat=="gardenArrival" || attendingBeat=="harvest" || attendingBeat=="basketWalk"))
                        person.RestFreeHand(0,lookAtListener);
                }
            }
            if(!leafStudy||story?.State==null)return;
            int angle=story.State.Number("leafAngle");
            if(appliedLeafAngle==angle)return;
            // Turn about the held stem. Every result is derived from its authored home.
            leafStudy.rotation=Quaternion.AngleAxis(angle,leafStudyHome*Vector3.up)*leafStudyHome;
            appliedLeafAngle=angle;
        }
        HistoricalStage set;
        Transform[] fieldTip=Array.Empty<Transform>();
        public void Configure(Take[] authored) => takes=authored;
        public void Bind(HistoricalStage stage)
        {
            set=stage;
            var bush=set.ObjectNamed("TwoLeafBud");
            if(bush)fieldTip=bush.GetComponentsInChildren<Transform>(true).Where(t=>
                (t.name.StartsWith("Sessile tea blade")||t.name.StartsWith("Raised leaf midrib"))&&t.name.EndsWith("002")).ToArray();
            foreach(var take in takes ?? Array.Empty<Take>())
            {
                take.actor.SetActive(true);
                var animator=take.actor.GetComponent<Animator>();
                if(!animator)animator=take.actor.AddComponent<Animator>();
                animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;animator.applyRootMotion=false;
                take.drive=take.actor.GetComponentsInChildren<Transform>(true).First(t=>t.name=="ServicePropDrive");
                take.graph=PlayableGraph.Create(take.action);
                take.graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                take.player=AnimationClipPlayable.Create(take.graph,take.clip);take.player.SetSpeed(0);
                AnimationPlayableOutput.Create(take.graph,"Historical performer",animator).SetSourcePlayable(take.player);
                take.graph.Play();Pose(take,0);
                take.worldStanceOffset=set.transform.TransformVector(take.stanceOffset);
                take.driveHome=take.drive.position-take.worldStanceOffset;take.driveRest=take.drive.rotation;
                take.arms=new HistoricalToolArms(take.action,take.actor.transform,take.drive,take.worldStanceOffset);
                var prop=set.ObjectNamed(take.prop);
                if(!prop)throw new MissingReferenceException(take.prop);
                take.propHome=prop.position;take.propRest=prop.rotation;
                if(take.action=="lockPortafilter"){
                    Pose(take,LockedAt);
                    take.locked=PropPose(take);
                    Pose(take,0);
                }
            }
        }
        static void Pose(Take t,float time)
        {
            t.player.SetTime(time);t.graph.Evaluate(0);
            t.arms?.Place(time);
        }
        // In the authored 109-frame demonstration the fingers show the paired
        // leaves at frame 63, then lower them to the woven basket at frame 94.
        const float ShowShoot=62f/24f;
        public bool Supports(string action) => takes!=null && Array.Exists(takes,t=>t.action==(action=="placeBud"?"watchThumb":action));
        public Transform Actor(string action)=>Array.Find(takes,t=>t.action==action)?.actor.transform;
        internal Transform SetRoastingPose()
        {
            var take=Array.Find(takes,t=>t.action=="removePinch");
            if(take==null)return null;
            Pose(take,37f/24f);
            return take.actor.transform;
        }
        Coroutine lifting;
        float holdTime;
        // The basket reaches the top stop at frame 84. The opposed ears finish their
        // bayonet turn at frame 119; the group then carries the weight while the hand opens.
        const float LockedAt=118f/24f;
        static Pose PropPose(Take t)
        {
            var delta=t.drive.rotation*Quaternion.Inverse(t.driveRest);
            return new Pose(t.drive.position-t.worldStanceOffset+delta*(t.propHome-t.driveHome),delta*t.propRest);
        }
        static void Drive(Take t,Transform prop,float seconds)
        {
            Pose(t,seconds);
            var mount=t.action=="lockPortafilter"&&seconds>=LockedAt?t.locked:PropPose(t);
            prop.SetPositionAndRotation(mount.position+t.arms.LetterOffset,mount.rotation);
        }
        public void Pickup(string key,JourneyRuntime story)
        {
            if(key!="letterHand")return;
            var take=Array.Find(takes,t=>t.action=="submitReply");
            if(take==null)return;
            if(lifting!=null)StopCoroutine(lifting);
            lifting=StartCoroutine(Lift(take,story));
        }
        IEnumerator Lift(Take take,JourneyRuntime game)
        {
            var prop=set.ObjectNamed(take.prop);current=take;holdTime=0;
            while(holdTime<38f/24){
                if(!game.Paused){holdTime=Mathf.Min(38f/24,holdTime+Time.deltaTime);Drive(take,prop,holdTime);}
                yield return null;
            }
            lifting=null;current=null;
        }
        public void Restore(JourneyRuntime story)
        {
            if(takes==null||story.Current==null)return;
            if(attendingBeat!=story.CurrentNodeId){attendingBeat=story.CurrentNodeId;attendingSeconds=0;}
            attendant=null;watchedItem=null;
            foreach(var part in fieldTip)part.gameObject.SetActive(story.Mark("sawGesture")!="true");
            gardenView=null;leafStudy=null;appliedLeafAngle=int.MinValue;
            bool studying=story.Current.widget?.key=="leafAngle";
            bool shootInHand=studying || story.CurrentNodeId=="shootInHand";
            bool basketHasShoot=story.Mark("tenderTip")=="true";
            if(lifting!=null)StopCoroutine(lifting);lifting=null;holdTime=0;current=null;
            bool readers=story.CurrentNodeId.StartsWith("londonRead",StringComparison.Ordinal) ||
                story.CurrentNodeId=="londonPublicSheet" || story.CurrentNodeId=="londonDiscussion" ||
                story.CurrentNodeId=="londonBlankReply" || story.CurrentNodeId=="londonDraft" || story.CurrentNodeId=="londonSubmitted";
            bool atWorkshop=story.CurrentNodeId=="workshop"||story.CurrentNodeId.StartsWith("roast",StringComparison.Ordinal)||
                story.CurrentNodeId=="dryLeaves"||story.CurrentNodeId=="jarLeaves"||story.CurrentNodeId=="jarWalk";
            var cooledLeaf=set.ObjectNamed("DryLeafSample");var wok=set.ObjectNamed("WokTea");var cooling=set.ObjectNamed("TrayTea");
            bool cooled=story.CurrentNodeId=="dryLeaves"||story.CurrentNodeId=="jarLeaves"||story.CurrentNodeId=="jarWalk";
            if(cooledLeaf)cooledLeaf.gameObject.SetActive(story.CurrentNodeId=="dryLeaves"||story.CurrentNodeId=="roastLift");
            if(wok)wok.gameObject.SetActive(atWorkshop && !cooled && story.CurrentNodeId!="workshop");
            if(cooling)cooling.gameObject.SetActive(cooled);
            foreach(var take in takes)
            {
                if(take.action=="watchThumb" && shootInHand)gardenView=take;
                if(take.action=="removePinch" && atWorkshop && story.CurrentNodeId!="jarWalk")gardenView=take;
                bool show=take.action=="watchThumb"?!atWorkshop:take.action=="removePinch"?atWorkshop && story.CurrentNodeId!="jarLeaves" && story.CurrentNodeId!="jarWalk":
                    take.action=="lockPortafilter" || (take.action=="pourCoffee" ? !readers : readers);
                if(take.action=="watchThumb")
                {
                    var sample=set.ObjectNamed(take.prop);sample.gameObject.SetActive(show);
                    Drive(take,sample,shootInHand?ShowShoot:basketHasShoot?take.clip.length:0);
                    if(studying){
                        foreach(var part in fieldTip)part.gameObject.SetActive(false);
                        leafStudy=sample;leafStudyHome=sample.rotation;UpdateLeafStudy(story);
                    }
                }
                take.actor.SetActive(show);
                if(!show || !take.graph.IsValid())continue;
                if(take.action=="watchThumb"||take.action=="removePinch"||take.action=="pourCoffee"){
                    attendant=take;
                    string target=take.action=="watchThumb"?
                        (attendingBeat=="basketWalk"||attendingBeat=="harvest"?"PickingBasket":shootInHand?"PickedTwoLeaves":"TwoLeafBud"):
                        take.action=="removePinch"?(cooled?"DryLeafSample":"RoastPan"):
                        attendingBeat=="londonCoffeePrep"?"Mortar":attendingBeat=="londonPoured"?"LondonCup":"CopperPot";
                    watchedItem=set.ObjectNamed(target);
                }
                bool seated=take.action=="lockPortafilter" && story.CurrentNodeId!="milanArrival" && story.CurrentNodeId!="milanDose" && story.CurrentNodeId!="milanDosed";
                bool budPlaced=take.action=="watchThumb" && basketHasShoot;
                Pose(take,take.action=="watchThumb" && shootInHand?ShowShoot:seated || budPlaced || story.CurrentNodeId=="londonSubmitted" ? take.clip.length : 0);
                if(take.action=="removePinch" && story.CurrentNodeId=="roastScorch" && story.Mark("panPinchTaken")=="true")
                    Drive(take,set.ObjectNamed(take.prop),take.clip.length);
                if(take.action=="removePinch" && cooledLeaf && cooledLeaf.gameObject.activeSelf){
                    Pose(take,62f/24f);
                    cooledLeaf.position=take.drive.position-set.transform.up*.006f;
                }
                if(take.action=="submitReply" && story.CurrentNodeId=="londonDraft" && story.State.holding=="letterHand")
                {holdTime=38f/24;Drive(take,set.ObjectNamed(take.prop),holdTime);}
                if(seated)
                {
                    set.ObjectNamed(take.prop).SetPositionAndRotation(take.locked.position,take.locked.rotation);
                }
            }
        }
        internal static readonly Vector3 MilanWorkEye=new Vector3(.98f,1.47f,-.66f),MilanWorkFocus=new Vector3(-.24f,1.10f,-.33f);
        // Only for same-camera before/after stills against the 0.3.9 framing.
        internal static readonly bool LegacyBarView=Array.IndexOf(Environment.GetCommandLineArgs(),"-journey-legacy-bar-view")>=0;
        public bool TryView(out Vector3 camera,out Vector3 focus)
        {
            var shot=current??gardenView;
            if(shot==null){camera=focus=Vector3.zero;return false;}
            switch(shot.action)
            {
                case "pourCoffee":camera=new Vector3(1.42f,1.60f,-2.03f);focus=new Vector3(0,1.12f,-.04f);break;
                case "submitReply":camera=new Vector3(1.68f,1.50f,.97f);focus=new Vector3(.5f,1.06f,-.11f);break;
                case "watchThumb":camera=new Vector3(.27f,1.41f,.74f);focus=new Vector3(-.47f,1.16f,-.17f);break;
                case "removePinch":
                    var pan=set.ObjectNamed("RoastPan");
                    camera=pan.position+set.transform.TransformVector(new Vector3(1.16f,1.18f,1.61f));
                    focus=pan.position+set.transform.TransformVector(new Vector3(-.020f,.36f,-.045f));
                    return true;
                // Milan: one side-front medium shot from her working side, holding the right
                // shoulder, elbow, wrist, the handle and the group head through reach, turn and release.
                default:
                    if(LegacyBarView){camera=new Vector3(.69f,1.38f,-1.12f);focus=new Vector3(-.23f,1.10f,-.155f);}
                    else{camera=MilanWorkEye;focus=MilanWorkFocus;}
                    break;
            }
            camera=set.transform.TransformPoint(camera);focus=set.transform.TransformPoint(focus);return true;
        }
        public IEnumerator Perform(string action,JourneyRuntime game,Action<Vector3,Vector3,bool> stream)
        {
            bool basket=action=="placeBud";
            var t=Array.Find(takes,x=>x.action==(basket?"watchThumb":action));
            if(t==null)yield break;
            var prop=set.ObjectNamed(t.prop);
            if(!prop)throw new MissingReferenceException(t.prop+" in "+game.Current.room);
            if(lifting!=null)StopCoroutine(lifting);lifting=null;
            float begin=basket?ShowShoot:action=="submitReply"?holdTime:0;
            float end=action=="watchThumb"?ShowShoot:t.clip.length;
            var inspectedRotation=prop.rotation;
            // Only bridge the unloaded approach. A reply that was picked up
            // before this beat is already registered to the reader's fingers.
            bool joinHands=begin<=0;
            if(joinHands)t.arms.RememberEntry();
            t.actor.SetActive(true);Drive(t,prop,begin);prop.gameObject.SetActive(true);current=t;
            var rotationFromStudy=inspectedRotation*Quaternion.Inverse(prop.rotation);
            if(basket)prop.rotation=inspectedRotation;
            if(joinHands)t.arms.JoinEntry(0);
            var lip=string.IsNullOrEmpty(t.lip)?null:set.ObjectNamed(t.lip);
            var receiver=string.IsNullOrEmpty(t.receiver)?null:set.ObjectNamed(t.receiver);
            float seconds=begin;
            bool locking=action=="lockPortafilter";
            var brewHead=locking?set.ObjectNamed("BrewGroup"):null;var shotCup=locking?set.ObjectNamed("ShotCup"):null;
            if(locking){
                // She finds the handle with her eyes before the hand leaves the counter.
                t.arms.SetGaze(prop.position);
                for(float look=0;look<.46f;){
                    if(!game.Paused){look+=Time.deltaTime;Drive(t,prop,0);t.arms.JoinEntry(look*.44f);t.arms.Attend(prop.position,Time.deltaTime);}
                    yield return null;
                }
                joinHands=false;
            }
            float previousFrame=0;
            var trace=locking?HistoricalMotionEvidence.Open(action,"seconds\tframe24\tactualRimToGroupM\thandToHandleM\tlockedPositionErrorM\tlockedAngleErrorDeg"):null;
            Transform rim=null,grip=null,knuckle=null,group=null;
            if(trace!=null){
                var rig=t.actor.GetComponentsInChildren<Transform>(true);
                rim=Array.Find(rig,x=>x.name=="BasketRimSeat");
                grip=Array.Find(rig,x=>x.name=="ServiceGripR");
                knuckle=Array.Find(rig,x=>x.name=="Middle1.R");group=set.ObjectNamed("BrewGroup");
            }
            try
            {
                while(seconds<end)
                {
                    if(!game.Paused)
                    {
                        seconds=Mathf.Min(end,seconds+Time.deltaTime);Drive(t,prop,seconds);
                        float frame=1+seconds*24;
                        if(basket){
                            float lower=Mathf.SmoothStep(0,1,Mathf.InverseLerp(ShowShoot,87f/24,seconds));
                            prop.rotation=Quaternion.Slerp(rotationFromStudy,Quaternion.identity,lower)*prop.rotation;
                        }
                        if(!locking){
                            var work=t.drive.position-t.worldStanceOffset;
                            if(action=="pourCoffee" && receiver)
                                work=Vector3.Lerp(work,receiver.position,Mathf.SmoothStep(0,1,Mathf.InverseLerp(24,51,frame)));
                            float release=Mathf.SmoothStep(0,1,Mathf.InverseLerp(t.clip.length-.67f,t.clip.length,seconds));
                            t.arms.Attend(Vector3.Lerp(work,t.arms.Listener,release*.60f),Time.deltaTime);
                        }else if(brewHead){
                            // Handle → group head while aligning the ears → the cup once the hand opens.
                            float follow=Mathf.SmoothStep(0,1,Mathf.InverseLerp(24,62,frame));
                            float after=Mathf.SmoothStep(0,1,Mathf.InverseLerp(124,144,frame));
                            var look=Vector3.Lerp(prop.position,brewHead.position+Vector3.down*.03f,follow*.6f);
                            if(shotCup)look=Vector3.Lerp(look,shotCup.position,after*.85f);
                            t.arms.Attend(look,Time.deltaTime);
                            // Seat at the top stop, then the bayonet lock.
                            if(previousFrame<84 && frame>=84)JourneySound.Play("GroupLock",.38f);
                            if(previousFrame<118 && frame>=118)JourneySound.Play("GroupLock",.95f);
                        }
                        previousFrame=frame;
                        if(joinHands)t.arms.JoinEntry(seconds-begin);
                        if(trace!=null && rim && grip && knuckle && group){
                            float gap=Vector3.Distance(rim.position,group.position);
                            float hand=Vector3.Distance(knuckle.position,grip.position);
                            float drift=Vector3.Distance(prop.position,t.locked.position);
                            float angle=Quaternion.Angle(prop.rotation,t.locked.rotation);
                            trace.WriteLine(FormattableString.Invariant($"{seconds:F5}\t{frame:F3}\t{gap:F6}\t{hand:F6}\t{drift:F6}\t{angle:F4}"));
                        }
                        if(action=="watchThumb" && frame>=48)foreach(var part in fieldTip)if(part.gameObject.activeSelf)part.gameObject.SetActive(false);
                        if(lip && receiver)stream(lip.position,receiver.position+Vector3.up*.055f,frame>=54&&frame<=76);
                        if(action=="submitReply" && frame>=95)prop.gameObject.SetActive(false);
                    }
                    yield return null;
                }
            }
            finally{trace?.Dispose();stream(Vector3.zero,Vector3.zero,false);current=null;}
        }
        void OnDestroy(){foreach(var t in takes??Array.Empty<Take>())if(t.graph.IsValid())t.graph.Destroy();}
    }
}
