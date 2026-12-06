using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace CaffeineJourney.Remake
{
    public interface IKyotoGuestAction
    {
        IEnumerator Perform(string id,JourneyRuntime runtime);
        void Restore(JourneyRuntime runtime);
    }
    public sealed class JourneyWorld : MonoBehaviour
    {
        [SerializeField] Camera lens;
        [SerializeField] GameObject setting, station, traveller;
        [SerializeField] AnimationClip pour;
        [SerializeField] MolecularBench bench;
        JourneyRuntime story;
        Transform spout, cupA, cupB, fillA, fillB;
        LineRenderer stream, teaRipple;
        PlayableGraph pourGraph;
        AnimationClipPlayable pouringTake;
        Material tea, fallingTea;
        GameObject guestSet,location;
        Light studioLight;
        KyotoPreparation preparation;
        HistoricalStage history;
        JourneyWalker walker;
        public Vector3 WalkObjective=>walker!=null?walker.Objective:Vector3.zero;
        public Vector3 WalkPosition=>walker!=null?walker.transform.position:Vector3.zero;
        public bool Delivery=>walker!=null && walker.IsDelivery;
        public bool ApproachingDock=>walker!=null && walker.AutomaticApproach;
        public int DistanceToDock=>Delivery?Mathf.CeilToInt(Vector3.Distance(WalkPosition,WalkObjective)):0;
        public void Approach()=>walker?.Approach();
        JourneyView view;
        StoryProgress activeVisit;
        public bool PointerAvailable => view?.AcceptPointer ?? true;
        public bool PointerRequested => view?.PointerRequested ?? false;
        public bool Looking => view?.Looking ?? false;
        public bool OffCentre => view?.OffCentre ?? false;
        public float ViewYaw => view?.Yaw ?? 0;
        public float ViewPitch => view?.Pitch ?? 0;
        public float WalkHeading => view?.WalkHeading ?? 0;
        public void ReadViewInput(Keyboard keyboard) => view?.Tick(story, keyboard);
        public void WindowFocus(bool focused) => view?.Focus(focused);
        public void CaptureWalk(StoryProgress progress) { walker?.Capture(progress); view?.Save(progress); }
        IKyotoGuestAction guestAction;
        string lastRoom="";
        string room, beat, action = "";
        float fillAmountA, fillAmountB;
        Vector3 focus, cameraPosition, stationHome;
        Quaternion angle;
        bool first=true;
        public void Configure(Camera camera,GameObject environment,GameObject service,AnimationClip clip,MolecularBench lab,GameObject walkingActor)
        { lens=camera; setting=environment; station=service; pour=clip; bench=lab; traveller=walkingActor; }
        public void Bind(JourneyRuntime runtime)
        {
            story=runtime; story.NodeChanged+=Show;
            if(lens==null) lens=Camera.main;
            walker=new GameObject("Travelling observer controller").AddComponent<JourneyWalker>();walker.Bind(traveller);
            view = new JourneyView(lens, walker.transform);
            var ground=new GameObject("Walkable ground").AddComponent<BoxCollider>();
            ground.transform.SetParent(transform,false);ground.center=new Vector3(0,-.12f,0);ground.size=new Vector3(85,.24f,85);
            var set=Resources.Load<GameObject>("World/KyotoGuests");
            if(set!=null)
            {
                guestSet=Instantiate(set,transform);
                guestAction=guestSet.GetComponentsInChildren<MonoBehaviour>(true).OfType<IKyotoGuestAction>().FirstOrDefault();
                if(guestAction is KyotoGuestSequence guests && station!=null)guests.BindService(station.transform);
            }
            studioLight=new GameObject("Window light").AddComponent<Light>();
            studioLight.transform.SetParent(transform,false);
            studioLight.transform.rotation=Quaternion.Euler(42,-33,0);
            studioLight.type=LightType.Directional;studioLight.intensity=1.8f;
            studioLight.shadows=LightShadows.Soft;
            if(station!=null)
            {
                if(pour!=null)
                {
                    var animator=station.GetComponent<Animator>();
                    if(animator==null)animator=station.AddComponent<Animator>();
                    animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;
                    animator.applyRootMotion=false;
                    pourGraph=PlayableGraph.Create("Kyoto service manual take");
                    pourGraph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                    pouringTake=AnimationClipPlayable.Create(pourGraph,pour);
                    pouringTake.SetSpeed(0);
                    AnimationPlayableOutput.Create(pourGraph,"Service and pot",animator).SetSourcePlayable(pouringTake);
                    pourGraph.Play();SampleTake(0);
                }
                var kit=Resources.Load<GameObject>("World/KyotoPreparation");
                if(kit!=null)
                {
                    var tools=Instantiate(kit,station.transform.parent,false);
                    preparation=tools.AddComponent<KyotoPreparation>();preparation.Bind(station.transform,story);
                }
                stationHome=station.transform.position;
                spout=Anchor("SpoutTip"); cupA=Anchor("CupA_Surface"); cupB=Anchor("CupB_Surface");
                tea=new Material(Shader.Find("Universal Render Pipeline/Lit"));
                tea.color=new Color(.48f,.34f,.12f); tea.SetFloat("_Smoothness",.91f);
                fillA=MakeLiquid(cupA); fillB=MakeLiquid(cupB);
                var go=new GameObject("Tea stream");go.transform.SetParent(transform,false);
                fallingTea=new Material(Resources.Load<Shader>("TeaFlow"));
                stream=go.AddComponent<LineRenderer>();stream.sharedMaterial=fallingTea;
                stream.textureMode=LineTextureMode.Stretch;
                stream.widthCurve=AnimationCurve.Linear(0,1,1,.71f);
                stream.widthMultiplier=.0051f;stream.numCapVertices=3;stream.positionCount=14;stream.enabled=false;
                var ring=new GameObject("Receiving bowl surface wave");
                ring.transform.SetParent(transform,false);
                teaRipple=ring.AddComponent<LineRenderer>();
                teaRipple.sharedMaterial=fallingTea;teaRipple.loop=true;teaRipple.positionCount=32;
                teaRipple.widthMultiplier=.00085f;teaRipple.enabled=false;
            }
            if(bench!=null)bench.Build();
            Show(null);
        }
        Transform Anchor(string n) => station.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==n);
        Transform MakeLiquid(Transform socket)
        {
            if(socket==null)return null;
            var obj=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Destroy(obj.GetComponent<Collider>());
            obj.name="Tea inside "+socket.name; obj.transform.SetParent(socket,true);
            obj.GetComponent<Renderer>().sharedMaterial=tea;
            obj.SetActive(false);return obj.transform;
        }
        void Liquid(Transform disk,Transform socket,float amount)
        {
            if(disk==null || socket==null)return;
            disk.gameObject.SetActive(amount>.002f);
            if(amount<=.002f)return;
            float diameter=Mathf.Lerp(.043f,.080f,Mathf.Sqrt(amount));
            disk.position=socket.position-Vector3.up*Mathf.Lerp(.029f,.002f,amount);
            disk.rotation=Quaternion.identity;
            Vector3 s=socket.lossyScale;
            disk.localScale=new Vector3(diameter/Mathf.Max(Mathf.Abs(s.x),.001f),.00075f/Mathf.Max(Mathf.Abs(s.y),.001f),diameter/Mathf.Max(Mathf.Abs(s.z),.001f));
        }
        void Show(string id)
        {
            walker.Release();
            beat=id??"";
            room=story.Current?.room ?? "kyoto";
            string shot=story.Current?.shot ?? "wide";
            string exhibit=shot=="molecule" || shot=="chem" || shot=="signalBench" ? shot :
                id=="milanBar" || id=="milanSamples" || id=="milanDiluted" || id=="milanCheck" ? "dilution" :
                id=="cabinetArrival" ? "cabinet" : id=="leafReveal" ? "teaBud" : null;
            bool isMolecule=exhibit!=null;
            if(setting!=null)setting.SetActive(room=="kyoto" || (id==null));
            if(station!=null)station.SetActive(room=="kyoto");
            if(studioLight!=null){
                studioLight.enabled=room!="kyoto";
                bool readingRoom=room=="londonCoffee" && !isMolecule;
                bool city=room=="seattle" && !isMolecule;
                studioLight.transform.rotation=Quaternion.Euler(readingRoom?39:city?43:46,readingRoom?61:city?-52:-31,0);
                studioLight.intensity=readingRoom?1.18f:city?1.46f:isMolecule?1.5f:1.76f;
                studioLight.shadowStrength=room=="teaRoom"?.60f:readingRoom||city||room=="salon"?.70f:.80f;
                studioLight.color=readingRoom?new Color(1f,.91f,.77f):city?new Color(.89f,.94f,1f):new Color(1f,.96f,.88f);
            }
            if(room!=lastRoom)
            {
                history=null;
                if(location){location.SetActive(false);Destroy(location);location=null;}
                if(room!="kyoto")
                {
                    var prefab=Resources.Load<GameObject>("World/"+room);
                    if(prefab!=null){location=Instantiate(prefab,transform);history=location.GetComponent<HistoricalStage>();}
                }
                lastRoom=room;
            }
            if(location!=null)location.SetActive(!isMolecule);
            if(history!=null && !isMolecule)history.Restore(story);
            if(bench!=null)bench.Show(exhibit,id,story);
            if(station!=null)station.transform.position=stationHome+(story.Mark("stall")=="road"?new Vector3(1.6f,0,-.15f):Vector3.zero);
            if(room=="kyoto")SampleTake(0);
            if(guestSet!=null)
            {
                guestSet.SetActive(room=="kyoto" && id!=null);
                if(guestSet.activeSelf) {guestSet.transform.position=station!=null?station.transform.position:Vector3.zero;guestAction?.Restore(story);}
            }
            if(preparation!=null)
            {preparation.gameObject.SetActive(room=="kyoto");if(room=="kyoto")preparation.Restore(id);}
            bool filled=story.State!=null && story.State.Number("senchaServings")==2;
            fillAmountA=fillAmountB=filled?1:0;
            string stage = isMolecule ? "exhibit/" + exhibit : room;
            view.Select(id, stage, story.State, !ReferenceEquals(activeVisit, story.State));
            activeVisit = story.State;
            var anchors=room=="kyoto" ? (setting?setting.transform:null) : (location?location.transform:null);
            walker.Begin(id,shot=="wide" && !isMolecule,anchors,room=="kyoto"&&station!=null?station.transform.position:Vector3.zero,story.State);
            if(walker.IsDelivery && location!=null)
            {
                string item=id=="basketWalk"?"PickingBasket":id=="jarWalk"?"DryLeafJar":"SalonCup";
                var carry=location.GetComponentsInChildren<Transform>(true).FirstOrDefault(s=>s.name==item);
                walker.Carry(carry);
            }
            bool guestShot=guestSet!=null && room=="kyoto" && (id=="kyotoGuests" || id=="kyotoFirst" || id=="kyotoSecond" || id=="kyotoBook" || id=="kyotoVerse" || id=="kyotoPack");
            Frame(id==null || shot=="wide" ? "wide" : isMolecule?"lab":guestShot?"guests":room=="kyoto" ? "tea" : "other");
        }
        void Frame(string framing)
        {
            Vector3 datum=station!=null ? station.transform.position : Vector3.zero;
            if(framing=="lab") { focus=new Vector3(0,1.24f,0);cameraPosition=new Vector3(0,1.37f,-3.6f); }
            else if(framing=="guests")
            {
                var anchors=guestSet.GetComponentsInChildren<Transform>(true);
                focus=anchors.FirstOrDefault(t=>t.name=="ShotFocus")?.position??datum+new Vector3(.65f,1.1f,.25f);
                cameraPosition=anchors.FirstOrDefault(t=>t.name=="ShotCamera")?.position??datum+new Vector3(-.27f,1.52f,-2.4f);
            }
            else if(framing=="wide") {focus=datum+new Vector3(.05f,1.05f,.1f);cameraPosition=datum+new Vector3(-1.7f,1.58f,-3.8f);}
            else if(framing=="tea")
            {
                Vector3 bowls=cupA!=null&&cupB!=null ?(cupA.position+cupB.position)*.5f : datum+new Vector3(.08f,.9f,-.15f);
                focus=Vector3.Lerp(datum+Vector3.up*1.38f,bowls,.65f);
                cameraPosition=focus+new Vector3(-.72f,.44f,-1.46f);
            }
            else
            {
                var marks=location!=null?location.GetComponentsInChildren<Transform>(true):Array.Empty<Transform>();
                focus=marks.FirstOrDefault(m=>m.name=="ShotFocus")?.position??new Vector3(0,1,0);
                cameraPosition=marks.FirstOrDefault(m=>m.name=="ShotCamera")?.position??new Vector3(-1.1f,1.5f,-3.3f);
            }
            angle=Quaternion.LookRotation(focus-cameraPosition);
            if(first && lens!=null){lens.transform.SetPositionAndRotation(cameraPosition,angle);first=false;}
        }
        public bool WithinReach(string node,string id)
        {
            if(node=="basketWalk" || node=="jarWalk" || node=="salonCarryWalk")return walker!=null && walker.CanDock;
            return true;
        }
        public void Pickup(string key) { if(history)history.Pickup(key,story); }
        public IEnumerator Perform(string id)
        {
            action=id;
            if(id=="divideSencha" && station!=null && pour!=null && spout!=null && cupA!=null && cupB!=null)
            {
                if(preparation)preparation.BeginDivision();
                float duration=pour.length, t=0;
                if(duration>.01f)
                while(t<duration)
                {
                    if(!story.Paused)
                    {
                        t=Mathf.Min(duration,t+Time.deltaTime);
                        SampleTake(t);
                        float frame=1+t*24;
                        if(preparation)preparation.FollowDivision(frame);
                        fillAmountA=Mathf.Clamp01((frame-49)/19);
                        fillAmountB=Mathf.Clamp01((frame-87)/21);
                        Transform bowl=frame>=49 && frame<=68?cupA:frame>=87 && frame<=108?cupB:null;
                        if(stream!=null)
                        {
                            stream.enabled=bowl!=null;
                            teaRipple.enabled=stream.enabled;
                            if(bowl!=null)
                            {
                                float amount=bowl==cupA?fillAmountA:fillAmountB;
                                float pulse=Mathf.Repeat(t*4.7f,1);
                                var start=spout.position;
                                var end=bowl.position-Vector3.up*Mathf.Lerp(.029f,.002f,amount);
                                stream.widthMultiplier=.0049f*(.83f+.17f*Mathf.Sin(Mathf.PI*amount));
                                for(int i=0;i<stream.positionCount;i++)
                                {
                                    float u=i/(float)(stream.positionCount-1);
                                    var v=Vector3.Lerp(start,end,u);
                                    v.y=Mathf.Lerp(start.y,end.y,.23f*u+.77f*u*u);
                                    stream.SetPosition(i,v);
                                }
                                float radius=Mathf.Lerp(.003f,.016f+.016f*Mathf.Sqrt(amount),pulse);
                                for(int i=0;i<teaRipple.positionCount;i++){
                                    float a=i*2*Mathf.PI/teaRipple.positionCount;
                                    teaRipple.SetPosition(i,end+new Vector3(Mathf.Cos(a)*radius,.00065f,Mathf.Sin(a)*radius));
                                }
                            }
                        }
                    }
                    yield return null;
                }
                if(stream!=null){stream.enabled=false;teaRipple.enabled=false;}
            }
            else if(preparation!=null && (id=="addSenchaLeaf" || id=="steepSencha" || id=="bringSenchaTray"))
                yield return preparation.Perform(id);
            else if(bench!=null && (id=="splitShot" || id=="addWater" || id=="testAdenosine" || id=="testCaffeine" || id=="revealBud"))
                yield return bench.Perform(id,story);
            else if(room=="kyoto" && guestAction!=null)yield return guestAction.Perform(id,story);
            else if(history!=null)yield return history.Perform(id,story);
            else yield return null;
            action="";
        }
        void LateUpdate()
        {
            if(story==null || lens==null)return;
            if(preparation!=null)preparation.Pointer(lens);
            var key=Keyboard.current;
            Vector3? walkingCentre = null;
            if(walker.IsTravelling && key!=null)
            {
                walker.ShowFigure(string.IsNullOrEmpty(action)||walker.IsDelivery);
                walker.Step(key,!story.Busy && !story.TextFocus,WalkHeading,PointerAvailable,story);
                var eye=walker.transform.position+Vector3.up*1.02f;
                walkingCentre=eye;
                focus=eye+new Vector3(.38f,-.04f,.8f);
                cameraPosition=eye+new Vector3(-.72f,.65f,-2.06f);
            }
            if(bench!=null)bench.Sync(story);
            var end=cameraPosition;
            var look=focus;
            if(history!=null && history.isActiveAndEnabled && history.TryActionView(out var actionEye,out var subject))
            {end=actionEye;look=subject;walkingCentre=null;}
            Vector3? workCentre=null;
            if(history!=null && history.isActiveAndEnabled && !walkingCentre.HasValue)
            {
                if(room=="milan" && (beat=="milanDose" || beat=="milanDosed" || beat=="milanLocked"))
                    workCentre=history.transform.TransformPoint(new Vector3(-.23f,1.24f,-.33f));
                if(room=="londonCoffee" && (beat=="londonPublicSheet" || beat=="londonReadShared" ||
                    beat=="londonReadAlone" || beat=="londonDiscussion"))
                    workCentre=history.transform.TransformPoint(new Vector3(.04f,1.23f,-.39f));
            }
            view.Pose(end,look,walkingCentre,workCentre,bench!=null && bench.gameObject.activeInHierarchy);
            if(room=="kyoto") {Liquid(fillA,cupA,fillAmountA);Liquid(fillB,cupB,fillAmountB);}
        }
        void SampleTake(float time)
        {
            if(!pourGraph.IsValid())return;
            if(preparation)preparation.ResetSetdown();
            pouringTake.SetTime(time);
            pourGraph.Evaluate(0);
        }
        void OnDestroy() { view?.Release(); if(pourGraph.IsValid())pourGraph.Destroy();if(tea!=null)Destroy(tea);if(fallingTea!=null)Destroy(fallingTea); }
    }
}
