using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed class HistoricalStage: MonoBehaviour
    {
        [SerializeField] string room;
        [SerializeField] Transform model;
        readonly Dictionary<string,Transform> objects=new Dictionary<string,Transform>();
        readonly Dictionary<string,Pose> rest=new Dictionary<string,Pose>();
        Material liquor;
        TeaPourJet teaJet;
        LineRenderer jet;
        JourneyRuntime current;
        HistoricalPerformer performer;
        HistoricalGathering gathering;
        BarService bar;
        EastWorkshop east;
        HistoricalRoastPan roast;
        GardenJarPorter deliveryPorter;
        public Vector3 PanGrip=>roast?.Grip??Vector3.zero;
        public float PanLift=>roast?.Lift??0;
        public float PanHandGap=>roast?.HandGap??0;
        public Transform InteractionObject(string id)=>east?.TimingSample(id) ?? bar?.Tool(id) ?? ObjectNamed(id);
        public bool TimingTicketHit(string id,Ray ray)=>east && east.TimingTicketHit(id,ray);
        public bool TryActionView(out Vector3 eye,out Vector3 look)
        {eye=look=Vector3.zero;return deliveryPorter && deliveryPorter.TryView(out eye,out look) || performer && performer.TryView(out eye,out look) || east && east.TryView(out eye,out look) || bar && bar.TryView(out eye,out look) || gathering && gathering.TryView(out eye,out look);}
        bool performing;
        public void Configure(string id,Transform imported){room=id;model=imported;}
        public Transform ObjectNamed(string id)=>objects.TryGetValue(id,out var found)?found:null;
        void Awake()
        {
            foreach(var tr in model.GetComponentsInChildren<Transform>(true))if(!objects.ContainsKey(tr.name))
            {objects.Add(tr.name,tr);rest.Add(tr.name,new Pose(tr.localPosition,tr.localRotation));}
            var specimen=transform.Find("PickedTwoLeaves");
            if(specimen)objects.Add(specimen.name,specimen);
            var pickingBasket=transform.Find("PickingBasket");
            if(pickingBasket)objects[pickingBasket.name]=pickingBasket;
            var fluid=new GameObject("Coffee or tea stream");fluid.transform.SetParent(transform,false);jet=fluid.AddComponent<LineRenderer>();
            liquor=new Material(Shader.Find("Universal Render Pipeline/Lit"));
            liquor.SetColor("_BaseColor",room=="teaRoom"?new Color(.55f,.34f,.11f):new Color(.19f,.084f,.034f));
            if(room=="teaRoom"){
                teaJet=new TeaPourJet(transform,liquor);
                liquor.SetColor("_BaseColor",new Color(.78f,.36f,.066f));
                liquor.SetFloat("_Metallic",.16f);
                liquor.EnableKeyword("_EMISSION");liquor.SetColor("_EmissionColor",new Color(.31f,.12f,.018f));
            }
            liquor.SetFloat("_Smoothness",.82f);jet.sharedMaterial=liquor;jet.useWorldSpace=true;jet.widthMultiplier=.0045f;
            jet.positionCount=8;jet.numCapVertices=3;jet.enabled=false;
            if(room=="garden"){
                var charred=ObjectNamed("ScorchedPinch");
                // The FBX stores the seven charred leaves in scene coordinates, with a zero object origin.
                var mount=new GameObject("Scorched leaf grip").transform;
                mount.position=charred.GetComponent<Renderer>().bounds.center;
                mount.SetParent(ObjectNamed("RoastPan"),true);charred.SetParent(mount,true);
                objects["ScorchedPinch"]=mount;
            }
            performer=GetComponent<HistoricalPerformer>();if(performer)performer.Bind(this);
            if(room=="garden"){roast=new HistoricalRoastPan(this,performer);deliveryPorter=GetComponent<GardenJarPorter>();}
            gathering=GetComponent<HistoricalGathering>();if(gathering)gathering.Bind(this);
            bar=GetComponent<BarService>();if(bar)bar.Bind(this);
            east=GetComponent<EastWorkshop>();
        }
        void OnDestroy(){if(current && roast!=null)current.PanPoseChanged-=roast.SetRaised;teaJet?.Release();if(liquor)Destroy(liquor);}
        void Visibility(string key,bool show){var o=ObjectNamed(key);if(o)o.gameObject.SetActive(show);}
        void Home(string key){var tr=ObjectNamed(key);if(tr){tr.localPosition=rest[key].position;tr.localRotation=rest[key].rotation;}}
        void AttachAt(string key,string socket,Vector3 offset){var o=ObjectNamed(key);var s=ObjectNamed(socket);if(o&&s)o.position=s.position+offset;}
        void MoveTo(string key,Vector3 point){var o=ObjectNamed(key);if(o)o.position=transform.TransformPoint(point);}
        static bool Any(string value,params string[] choices)=>Array.IndexOf(choices,value)>=0;
        public void Restore(JourneyRuntime story)
        {
            if(roast!=null && current!=story){
                if(current)current.PanPoseChanged-=roast.SetRaised;
                if(story)story.PanPoseChanged+=roast.SetRaised;
            }
            current=story;if(story?.Current==null)return;
            if(east)east.Restore(story);
            string n=story.CurrentNodeId;
            jet.enabled=false;teaJet?.Hide();
            if(room=="milan"){
                Home("Portafilter");Home("ShotCup");
                bool installed=!Any(n,"milanArrival","milanDose","milanDosed");
                bool cupUnder=Any(n,"milanCup","milanRunning","milanStopped");
                if(installed)AttachAt("Portafilter","BrewGroup",Vector3.down*.036f);
                if(cupUnder)AttachAt("ShotCup","CoffeeJet",Vector3.down*.093f);
                Visibility("EspressoMachine",!Any(n,"milanSamples","milanDiluted","milanCheck"));
            }
            if(room=="salon"){
                bool completed=n=="salonMade";
                Visibility("SpringDrawing",completed&&story.Mark("salonSketch")=="spring");
                Visibility("FriendsDrawing",completed&&story.Mark("salonSketch")=="friends");
                Visibility("Sheet",!completed&&Any(n,"salonSheetHeld","salonCompose","salonPaper","salonDesk"));
                Home("SalonCup");if(Any(n,"salonHeld","salonCarryWalk","salonDesk"))MoveTo("SalonCup",new Vector3(-.15f,1.06f,-.61f));
            }
            if(room=="seattle"){
                bool go=story.Mark("cityUse")=="commute" || n=="seattleGo";
                Visibility("DineIn",!go);Visibility("TakeAway",go);
                if(n=="seattleStay")MoveTo("DineIn",new Vector3(2,.723f,2));
                if(n=="seattleWork")MoveTo("DineIn",new Vector3(-2.2f,.743f,1.55f));
            }
            if(roast!=null){
                roast.Restore(n=="roastTurn"||n=="roastScorch",story.PanRaised);
                Visibility("ScorchedPinch",n=="roastScorch");Visibility("HarvestShoot",!Any(n,"jarWalk","jarLeaves"));
                if(n=="roastScorch" && story.Mark("panPinchTaken")=="true")roast.DetachPinch();
            }
            if(room=="londonCoffee"){Home("ReplySheet");Visibility("ReplySheet",Any(n,"londonDiscussion","londonBlankReply","londonDraft"));Home("PublicSheet");}
            if(performer)performer.Restore(story);
            if(deliveryPorter)deliveryPorter.Restore(n);
            roast?.WorkingHands();
            if(gathering)gathering.Restore(story);
            if(bar)bar.Restore(story);
        }
        public void Pickup(string key,JourneyRuntime story){if(gathering)gathering.Pickup(key,story);if(performer)performer.Pickup(key,story);}
        public void PourStream(Vector3 from,Vector3 to,bool flowing,float strength=1)
        {
            if(teaJet!=null){teaJet.Draw(from,to,flowing,strength);return;}
            Stream(from,to,flowing);
        }
        IEnumerator Animate(float seconds,Action<float> apply)
        {
            float t=0;while(t<seconds){if(current!=null&&!current.Paused)t+=Time.deltaTime;float u=Mathf.Clamp01(t/seconds);apply(u*u*(3-2*u));yield return null;}
        }
        IEnumerator Relocate(string key,Vector3 destination,float arc,float seconds)
        {
            var t=ObjectNamed(key);if(!t)yield break;
            var start=t.position;
            yield return Animate(seconds,u=>t.position=Vector3.Lerp(start,destination,u)+Vector3.up*(arc*Mathf.Sin(u*Mathf.PI)));
        }
        void Stream(Vector3 start,Vector3 end,bool visible){
            if(bar)bar.ReceiveStream(visible);
            jet.enabled=visible;if(!visible)return;
            for(int i=0;i<8;i++){float u=i/7f;var q=Vector3.Lerp(start,end,u);q.y=Mathf.Lerp(start.y,end.y,u*u);jet.SetPosition(i,q);}
        }
        void LateUpdate()
        {
            if(current && !current.Overlay){
                roast?.Tick(Time.deltaTime);
                if(!performing && performer)performer.UpdateLeafStudy(current);
            }
            if(current==null||performing)return;
            if(room=="milan"&&(!bar||!bar.OwnsPump)&&current.CurrentNodeId=="milanRunning"){
                var a=ObjectNamed("CoffeeJet");var b=ObjectNamed("ShotCup");
                if(a&&b)Stream(a.position,b.position+Vector3.up*.035f,true);
            }
        }
        IEnumerator Pour(string pot,string lip,string receiver)
        {
            var p=ObjectNamed(pot);var l=ObjectNamed(lip);var cup=ObjectNamed(receiver);if(!p||!l||!cup)yield break;
            var pos=p.position;var rotation=p.rotation;var target=cup.position+Vector3.up*.055f;
            var initial=p.position;
            yield return Animate(2.15f,u=>{
                float lift=Mathf.Clamp01(Mathf.Min(u/.27f,(1-u)/.24f));
                lift=Mathf.SmoothStep(0,1,lift);
                p.rotation=Quaternion.AngleAxis(-42*lift,transform.forward)*rotation;
                p.position=initial;
                var targetPosition=pos+(target+Vector3.up*.09f-l.position);
                p.position=Vector3.Lerp(pos,targetPosition,lift);
                Stream(l.position,target,u>.28f&&u<.75f);
            });p.SetPositionAndRotation(pos,rotation);jet.enabled=false;
        }
        public IEnumerator Perform(string id,JourneyRuntime story)
        {
            current=story;performing=true;
            try{
                if(roast!=null && (id=="turnPan"||id=="lingerPan"||id=="removePinch"||id=="inspectScorchedPinch")){
                    while(!roast.Settled)yield return null;
                    if(id=="turnPan")yield break;
                    if(id=="removePinch" && story.Mark("panPinchTaken")=="true")yield break;
                    if(id=="inspectScorchedPinch"||id=="removePinch"){
                        roast.ReleaseHands();roast.DetachPinch();
                        yield return performer.Perform("removePinch",story,Stream);
                        if(id=="inspectScorchedPinch")roast.WorkingHands();
                        yield break;
                    }
                }
                if(east && east.Handles(id)){yield return east.Perform(id,story);yield break;}
                if(performer && performer.Supports(id)){yield return performer.Perform(id,story,Stream);yield break;}
                if(gathering && gathering.Supports(id)){yield return gathering.Perform(id,story);yield break;}
                if(bar && bar.Supports(id)){yield return bar.Perform(id,story);yield break;}
                switch(id)
                {
                    case "grindBeans":
                        var crank=ObjectNamed("Crank");if(crank){var q=crank.rotation;yield return Animate(1.05f,t=>crank.rotation=Quaternion.AngleAxis(720*t,Vector3.up)*q);}break;
                    case "pourCoffee":yield return Pour("CopperPot","CopperPotLip","LondonCup");break;
                    case "decant":case "returnLiquor":yield return Pour("TeaKettle","TeaKettleLip",id=="decant"?"InfusionA":"InfusionB");break;
                    case "submitReply":
                        var slot=ObjectNamed("PostingSlot");
                        if(slot){yield return Relocate("ReplySheet",slot.position-transform.forward*.09f,.12f,.77f);yield return Relocate("ReplySheet",slot.position+transform.forward*.07f,0,.37f);Visibility("ReplySheet",false);}break;
                    case "shareSheet":yield return Relocate("PublicSheet",transform.TransformPoint(new Vector3(-.29f,.94f,-.12f)),.07f,.89f);break;
                    case "lockPortafilter":
                        var group=ObjectNamed("BrewGroup");var handle=ObjectNamed("Portafilter");if(group&&handle){
                            yield return Relocate("Portafilter",group.position+Vector3.down*.036f,.025f,.69f);
                            var q=handle.rotation;yield return Animate(.42f,t=>handle.rotation=Quaternion.AngleAxis(42*t,Vector3.up)*q);
                        }break;
                    case "placeCup":var tip=ObjectNamed("CoffeeJet");if(tip)yield return Relocate("ShotCup",tip.position+Vector3.down*.093f,.09f,.72f);break;
                    case "liftShot":yield return Relocate("ShotCup",transform.TransformPoint(new Vector3(.23f,1.03f,-.24f)),.056f,.86f);break;
                    case "salonLift":yield return Relocate("SalonCup",transform.TransformPoint(new Vector3(-.15f,1.06f,-.61f)),.09f,.69f);break;
                    case "salonSetCup":yield return Relocate("SalonCup",transform.TransformPoint(new Vector3(-.46f,.85f,-.16f)),.037f,.66f);break;
                    case "carryToSeat":case "carryToDesk":case "carryToDoor":
                        string key=id=="carryToDoor"?"TakeAway":"DineIn";
                        var p=id=="carryToSeat"?new Vector3(2,.723f,2):id=="carryToDesk"?new Vector3(-2.2f,.743f,1.55f):new Vector3(.95f,1.01f,-.81f);
                        yield return Relocate(key,transform.TransformPoint(p),.18f,1.2f);break;
                    case "lingerPan":
                        // The player deliberately leaves the leaves against the heated rim.
                        yield return Animate(.48f,t=>{});break;
                    case "removePinch":var pinch=ObjectNamed("ScorchedPinch");if(pinch)yield return Relocate("ScorchedPinch",pinch.position+transform.right*.22f,.09f,.6f);break;
                }
            }finally{performing=false;jet.enabled=false;teaJet?.Hide();}
        }
    }
}

