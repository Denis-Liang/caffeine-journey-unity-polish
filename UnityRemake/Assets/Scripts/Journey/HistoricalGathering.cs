using System;
using System.Collections;
using System.Linq;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    public sealed partial class HistoricalGathering : MonoBehaviour
    {
        [SerializeField] Transform companion, barista, customer, equipment;
        Figure friend, server, visitor, reader;
        HistoricalStage stage;
        JourneyRuntime runtime;
        Coroutine lifting;
        string performance="",node="";
        float readingSeconds;
        Vector3 readerAttention,neighbourAttention;
        Transform paper;
        PrintedSheet newspaper;
        Vector3 sheetHome;
        Quaternion sheetRotation;
        static readonly Vector3 readerSide=new Vector3(-.19f,0,-.667f);
        static readonly Vector3 neighbourStart=new Vector3(-.57f,0,-.635f),yieldedSpace=new Vector3(-.75f,0,-.69f);
        static readonly Vector3 friendSeat=new Vector3(2.06f,0,2.68f);
        static readonly Vector3 till=new Vector3(.05f,0,-.515f);
        static readonly Vector3 backCounter=new Vector3(.0f,0,.533f);
        Vector3 eye,focus;
        bool framed;
        public void Configure(Transform other,Transform clerk,Transform guest,Transform props)
        {companion=other;barista=clerk;customer=guest;equipment=props;}
        Vector3 W(Vector3 point)=>transform.TransformPoint(point);
        Vector3 D(Vector3 direction)=>transform.TransformDirection(direction);
        Transform Part(Transform r,string key)=>r.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==key);
        public void Bind(HistoricalStage set)
        {
            stage=set;friend=new Figure(companion);
            if(barista)
            {
                server=new Figure(barista);visitor=new Figure(customer);
                friend.Face(D(Vector3.back));server.Face(D(Vector3.back));visitor.Face(D(Vector3.forward));
                BindService();
            }
            else
            {
                var performer=GetComponent<HistoricalPerformer>();
                var root=performer?performer.Actor("submitReply"):null;
                if(root)reader=new Figure(root);
                var boards=set.GetComponentsInChildren<MeshCollider>(true)
                    .FirstOrDefault(c=>c.transform.parent&&c.transform.parent.name=="RoomArchitecture");
                friend.BindReadingFloor(boards);
                reader?.BindReadingFloor(boards);
                readerChest=reader!=null && reader.chest?reader.chest.localRotation:Quaternion.identity;
                friendChest=friend.chest?friend.chest.localRotation:Quaternion.identity;
                friend.Face(D(new Vector3(.35f,0,.75f)));
                paper=stage.ObjectNamed("PublicSheet");sheetHome=paper.position;sheetRotation=paper.rotation;
                newspaper=GetComponent<PrintedSheet>();if(newspaper)newspaper.Bind(paper,FindFirstObjectByType<JourneyRuntime>());
            }
        }
        static Vector3 Facing(Figure f)=>f.Facing;
        static void Turn(Figure f,Vector3 world)
        {
            var heading=Vector3.ProjectOnPlane(world,Vector3.up);
            if(heading.sqrMagnitude>.0001f)f.Root.Rotate(Vector3.up,Vector3.SignedAngle(Facing(f),heading,Vector3.up),Space.World);
        }
        void Idle(Figure f,Vector3 local,float squat,Vector3 gaze)
        {
            f.Neutral();if(squat>.25f)f.Sit(local,squat);else f.Place(local,squat);
            var p=f.Root.position;
            Vector3 forward=Facing(f),across=Vector3.Cross(Vector3.up,forward);
            // Soft elbow by the flank: standing and seated guests keep wrists below the lower ribs.
            for(int i=0;i<2;i++){
                float side=i==0?-1:1;
                var contact=p+Vector3.up*(.79f+.12f*Mathf.Clamp01(squat/.4f))+forward*(.12f+.42f*squat)+across*(side*.22f);
                f.Grip(i,contact,Vector3.down+forward*.3f,.17f);
            }
            f.Look(gaze,1);
        }
        IEnumerator Motion(float duration,Action<float> change)
        {
            float time=0;
            while(time<duration){if(!runtime.Paused){time=Mathf.Min(duration,time+Time.deltaTime);float t=time/duration;change(t*t*(3-2*t));}yield return null;}
        }
        public void Restore(JourneyRuntime game)
        {
            bool changed=node!=game.CurrentNodeId;
            runtime=game;node=game.CurrentNodeId;performance="";StopPickup();framed=false;
            if(barista){RestoreSeattle();return;}
            if(reader!=null)reader.Root.localPosition=reader.basePosition;
            var visible=node=="londonPublicSheet"||node.StartsWith("londonRead",StringComparison.Ordinal)||node=="londonDiscussion"||node=="londonBlankReply"||node=="londonDraft";
            companion.gameObject.SetActive(visible);if(!visible)return;
            if(changed){
                readingSeconds=0;
                if(reader!=null)readerAttention=reader.head.position+reader.Facing;
                neighbourAttention=friend.head.position+friend.Facing;
            }
            bool shared=node=="londonReadShared" || game.Mark("newspaperUse")=="shared" && node=="londonDiscussion";
            if(newspaper)newspaper.SetFold(.96f);
            var anchor=shared?readerSide:node=="londonReadAlone"?yieldedSpace:neighbourStart;
            Idle(friend,anchor,.065f,paper.position);paper.SetPositionAndRotation(sheetHome,sheetRotation);
            if(node=="londonPublicSheet" && game.State.holding=="periodicalHand")ReadingPose(PickedSheet(),false,.48f);
            if(node=="londonReadShared" || node=="londonReadAlone")ReadingPose(shared?SharedSheet():SoloSheet(),shared,1);
            if(node=="londonDiscussion" && shared)ReadingPose(SharedSheet(),true,.77f);
            if(node=="londonPublicSheet"||node.StartsWith("londonRead",StringComparison.Ordinal))
                FrameReading(shared);
            if(node=="londonReadAlone"||node=="londonReadShared")
            {
                // Let readers see the actual printed recto after the choice's face-to-face action.
                var centre=paper.position;
                eye=centre+D(new Vector3(0,.45f,-.082f));
                focus=centre+D(new Vector3(0,0,-.035f));
            }
        }
        void LateUpdate()
        {
            if(barista){AttendSeattle();return;}
            if(runtime==null||runtime.Busy||!companion||!companion.gameObject.activeInHierarchy ||
                reader==null||lifting!=null||performance!="")return;
            readingSeconds+=Time.deltaTime;
            bool shared=node=="londonReadShared"||node=="londonDiscussion"&&runtime.Mark("newspaperUse")=="shared";
            var article=newspaper.Surface(false,Mathf.Lerp(.34f,.68f,Phase(readingSeconds,.23f,1.74f)),.60f);
            var slip=stage.ObjectNamed("ReplySheet");
            bool writing=node=="londonBlankReply"||node=="londonDraft";
            var interest=writing&&slip?slip.position:article;
            float speakerTurn=(node=="londonDiscussion"?.84f:shared?.33f:0)*
                Phase(readingSeconds,.32f,1.10f)*(1-Phase(readingSeconds,2.9f,3.8f));
            var readerTarget=Vector3.Lerp(interest,friend.head.position,speakerTurn);
            float response=Phase(readingSeconds,.90f,1.65f)*(1-Phase(readingSeconds,2.6f,3.55f));
            var neighbourTarget=shared?Vector3.Lerp(article,reader.head.position,response*.83f):reader.head.position;
            if(writing)neighbourTarget=Vector3.Lerp(reader.head.position,interest,.60f);
            float settle=1-Mathf.Exp(-6f*Time.deltaTime);
            readerAttention=Vector3.Lerp(readerAttention,readerTarget,settle);
            neighbourAttention=Vector3.Lerp(neighbourAttention,neighbourTarget,settle);
            reader.Look(readerAttention,.94f);friend.Look(neighbourAttention,.94f);
            if(shared || node=="londonReadAlone")return;
            // The neighbour waits outside the writer's elbow. He does not
            // gesture over the letter or hold the absent second corner.
            friend.RelaxArm(0,-.24f);
            var outwards=(friend.Shoulder(1)-friend.Shoulder(0)).normalized;
            var palm=friend.Shoulder(1)+outwards*.123f+friend.Facing*(.09f+.045f*response)
                -Vector3.up*(.48f-.045f*response);
            friend.Grip(1,palm,Vector3.down+friend.Facing*.34f,.32f,-outwards);
        }
        Vector3 PickedSheet()=>W(new Vector3(.23f,1.00f,-.28f));
        Vector3 SharedSheet()=>W(new Vector3(.12f,1.066f,-.29f));
        Vector3 SoloSheet()=>W(new Vector3(.43f,1.095f,-.075f));
        void FrameReading(bool shared)
        {
            framed=true;eye=W(shared?new Vector3(-.99f,1.81f,1.08f):new Vector3(-.78f,1.73f,1.09f));
            focus=W(new Vector3(shared?.10f:.36f,1.28f,-.30f));
        }
        Quaternion readerChest,friendChest;
        static float Phase(float time,float a,float b)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,time));
        void ReadBody(Figure actor,Quaternion neutral,Vector3 look,float lean,float turn,float shoulder)
        {
            if(actor==null)return;
            if(actor.chest){
                actor.chest.localRotation=neutral;
                var forward=actor.Facing;
                var across=Vector3.Cross(Vector3.up,forward);
                actor.chest.rotation=Quaternion.AngleAxis(turn,Vector3.up)*Quaternion.AngleAxis(lean,across)
                    *Quaternion.AngleAxis(shoulder,forward)*actor.chest.rotation;
            }
            actor.Look(look,1);
        }
        void ReadingPose(Vector3 centre,bool shared,float raise)
        {
            SetPage(centre,shared,raise,shared?.8f:.35f);
            if(reader==null||!newspaper)return;
            StageReaders(shared,shared?1:0,0,0);
        }
        void SetPage(Vector3 centre,bool shared,float raise,float tension)
        {
            var tilt=Quaternion.AngleAxis((shared?-24f:-22f)*raise,D(Vector3.right));
            paper.SetPositionAndRotation(centre,tilt*sheetRotation);
            if(newspaper)newspaper.SetFold(Mathf.Lerp(.96f,shared?.035f:.075f,raise),tension);
        }
        Vector3 RightPaperGrip()
        {
            // At the table the folded outer margin is on the other side of the crease.
            // Pick up by the exposed spine, then let the hand fan out with the leaf.
            float open=Phase(1-newspaper.Fold,.08f,.66f);
            return newspaper.Surface(true,Mathf.Lerp(.055f,.975f,open),.13f);
        }
        void LowerToPaper()
        {
            float above=Vector3.Dot(paper.position-sheetHome,Vector3.up);
            float bend=.12f*(1-Phase(above,.02f,.16f));
            reader.Place(reader.basePosition,bend/Mathf.Max(.01f,reader.Root.parent.lossyScale.y));
        }
        void StageReaders(bool shared,float receive,float invitation,float remark)
        {
            LowerToPaper();
            var right=RightPaperGrip();
            var left=newspaper.Surface(false,.975f,.15f);
            var article=newspaper.Surface(false,.51f,.61f);
            var readerLook=Vector3.Lerp(article,friend.head.position,invitation);
            var otherLook=Vector3.Lerp(reader.head.position,article,Mathf.Clamp01(.78f*receive+.22f*remark));
            ReadBody(reader,readerChest,readerLook,shared?11:13,shared?-6:-2,shared?-3:1);
            ReadBody(friend,friendChest,otherLook,5+receive*8,3+receive*4,receive*3);
            reader.Grip(1,right+Vector3.up*.007f,D(new Vector3(-.17f,.05f,.84f)),.43f,Vector3.down);
            var desk=W(new Vector3(.32f,.866f,-.19f));
            reader.Grip(0,Vector3.Lerp(left+Vector3.up*.007f,desk+Vector3.up*.009f,shared?receive:0),D(Vector3.forward),.4f-.27f*receive,Vector3.down);
            var rest=friend.Root.position+Vector3.up*.86f+friend.Facing*.10f;
            var side=Vector3.Cross(Vector3.up,friend.Facing);
            friend.Grip(0,Vector3.Lerp(rest-side*.20f,left+Vector3.up*.007f,receive),D(new Vector3(.23f,.03f,.82f)),.16f+.26f*receive,Vector3.down);
            var support=Vector3.Lerp(rest+side*.20f,W(new Vector3(-.19f,.875f,-.25f)),receive);
            friend.Grip(1,Vector3.Lerp(support,article+Vector3.up*.020f,remark),D(Vector3.forward),.09f+.18f*remark,Vector3.down);
        }
        public bool TryView(out Vector3 camera,out Vector3 subject)
        {camera=eye;subject=focus;return framed;}
        public bool Supports(string id)=>barista? id=="makeOrder"||id=="carryToSeat"||id=="carryToDesk"||id=="carryToDoor":
            id=="shareSheet"||id=="readAlone"||id=="returnIssue"||id=="hearReader";
        public void Pickup(string key,JourneyRuntime story)
        {
            runtime=story;StopPickup();
            if(key=="periodicalHand" && paper)lifting=StartCoroutine(LiftSheet());
            if(key=="cityCupHand" && barista)lifting=StartCoroutine(Handoff(IsGo));
        }
        void StopPickup(){if(lifting!=null){StopCoroutine(lifting);lifting=null;}}
        IEnumerator LiftSheet()
        {
            var p=paper.position;
            if(reader==null||!newspaper)yield break;
            var r=new HandApproach(reader,1);var l=new HandApproach(reader,0);
            yield return Motion(.92f,t=>{
                float grasp=Phase(t,.04f,.43f),lift=Phase(t,.40f,1);
                SetPage(Vector3.Lerp(p,PickedSheet(),lift),false,lift*.48f,.28f*lift);
                LowerToPaper();
                ReadBody(reader,readerChest,paper.position,12*grasp,-2*grasp,grasp);
                r.Hold(RightPaperGrip(),D(Vector3.forward-Vector3.right*.15f),Vector3.down,.45f,grasp,.023f);
                l.Hold(newspaper.Surface(false,.975f,.15f),D(Vector3.forward+Vector3.right*.18f),Vector3.down,.40f,grasp,.018f);
                friend.Look(Vector3.Lerp(reader.head.position,paper.position,.58f*Phase(t,.54f,1)),1);
            });
            lifting=null;
        }
        public IEnumerator Perform(string id,JourneyRuntime game)
        {
            runtime=game;
            if(lifting!=null && (id=="shareSheet"||id=="readAlone"||id=="carryToDoor"||id=="carryToSeat"||id=="carryToDesk")){
                yield return lifting;
                lifting=null;
            }else StopPickup();
            performance=id;
            if(barista){yield return id=="makeOrder"?Prepare():Carry(id);performance="";yield break;}
            bool shared=id=="shareSheet"||id=="hearReader";
            FrameReading(shared);
            var start=paper.position;
            float opened=newspaper?Mathf.InverseLerp(.96f,.035f,newspaper.Fold):0;
            var from=companion.localPosition+Vector3.up*.065f;
            var end=id=="returnIssue"?sheetHome:shared?SharedSheet():SoloSheet();
            float duration=id=="shareSheet"?2.92f:id=="hearReader"?1.65f:id=="returnIssue"?1.32f:1.76f;
            float elapsed=0;
            using(var trace=HistoricalMotionEvidence.Open(id,"seconds\tfold01\treaderRightPaperGripM\tneighbourLeftMarginM\treaderHeadHeightM\tneighbourHeadHeightM")){
                while(elapsed<duration){
                    if(!game.Paused){
                        elapsed=Mathf.Min(duration,elapsed+Time.deltaTime);
                        float t=elapsed/duration;
                        if(id=="shareSheet"){
                            float present=Phase(t,.09f,.63f),receive=Phase(t,.47f,.82f);
                            float step=Phase(t,.25f,.70f);
                            friend.Walk(from,readerSide,step);
                            var p=Vector3.Lerp(start,end,present)+Vector3.up*(.035f*Mathf.Sin(present*Mathf.PI)-.005f*Mathf.Sin(receive*Mathf.PI));
                            SetPage(p,true,Mathf.Lerp(opened,1,Phase(t,.14f,.72f)),receive);
                            StageReaders(true,receive,Phase(t,0,.17f)*(1-Phase(t,.37f,.73f)),0);
                        }else if(id=="hearReader"){
                            SetPage(end,true,1,.77f);
                            StageReaders(true,1,.34f*Phase(t,.16f,.37f)*(1-Phase(t,.62f,.85f)),Phase(t,.18f,.51f)*(1-Phase(t,.68f,.94f)));
                        }else{
                            float travel=Phase(t,.12f,.84f);
                            var p=Vector3.Lerp(start,end,travel)+Vector3.up*.023f*Mathf.Sin(travel*Mathf.PI);
                            bool putting=id=="returnIssue";
                            if(!putting)friend.Walk(from,yieldedSpace,Phase(t,.28f,.84f));
                            SetPage(p,false,Mathf.Lerp(opened,putting?0:1,travel),.28f);
                            StageReaders(false,0,.35f*(1-travel),0);
                        }
                        if(trace!=null && newspaper && reader!=null){
                            float near=Vector3.Distance(reader.Knuckle(1),RightPaperGrip());
                            float opposite=Vector3.Distance(friend.Knuckle(0),newspaper.Surface(false,.975f,.15f));
                            trace.WriteLine(FormattableString.Invariant($"{elapsed:F5}\t{newspaper.Fold:F4}\t{near:F6}\t{opposite:F6}\t{reader.head.position.y:F4}\t{friend.head.position.y:F4}"));
                        }
                    }
                    yield return null;
                }
            }
            performance="";
        }
    }
}
