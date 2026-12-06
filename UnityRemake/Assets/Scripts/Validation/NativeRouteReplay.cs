using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace CaffeineJourney.Remake.Validation
{
    // Same executable for acceptance and normal play. No host or input device is created
    // unless both test arguments are explicitly supplied and point to an isolated profile.
    public sealed partial class NativeRouteReplay : MonoBehaviour
    {
        [Serializable] sealed class Plan { public string source; public Visit[] cases; public bool probe, inspectCabinet, inspectLondon, inspectControls; }
        [Serializable] sealed class Visit { public string name, mode; public Step[] steps; }
        [Serializable] sealed class Step {
            public string node,action,to,evidence,draft; public bool align; public Mark[] set;
        }
        [Serializable] sealed class Result {
            public string status,error,unity,gpu,source,activeVisit,lastStep,input,scope;
            public int completedSteps,completeVisits,bilingualReads,saveReloads,pointerActions,heldResumes,pourPauses;
            public string[] visited,actions,recordTabs,checkedCases;
        }
        readonly HashSet<string> visited=new(),actions=new(),tabs=new();
        readonly HashSet<string> heldChecks=new();
        readonly List<string> completed=new();
        readonly Result result=new();
        JourneyRuntime runtime;JourneyWorld world;UIDocument hud;Keyboard keys;Mouse pointer;
        string profile,planPath,directory;StreamWriter trace; Plan plan;int generation;
        bool languageBefore, filmHighlights, filmMilan, repeatLock, repeatedLock;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Activate()
        {
            string[] args=Environment.GetCommandLineArgs();
            int p=Array.IndexOf(args,"-journey-replay"),s=Array.IndexOf(args,"-journey-qa-profile");
            if(p<0||s<0||p+1>=args.Length||s+1>=args.Length)return;
            if(!Path.IsPathRooted(args[p+1])||!Path.IsPathRooted(args[s+1]))return;
            string profile=Path.GetFullPath(args[s+1]).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar);
            string saves=Path.GetFullPath(Path.Combine(Application.persistentDataPath,"HumanisticSaves")).TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar);
            if(string.Equals(profile,saves,StringComparison.OrdinalIgnoreCase)||!File.Exists(args[p+1]))return;
            var host=new GameObject("Opt-in native story replay");
            var instance=host.AddComponent<NativeRouteReplay>();
            instance.planPath=Path.GetFullPath(args[p+1]);instance.profile=profile;
            int film=Array.IndexOf(args,"-journey-film-route");
            instance.filmHighlights=film>=0 && film+1<args.Length && args[film+1]=="highlights";
            instance.filmMilan=film>=0 && film+1<args.Length && args[film+1]=="milan";
            instance.repeatLock=Array.IndexOf(args,"-journey-repeat-lock")>=0;
        }
        IEnumerator Start()
        {
            directory=Path.GetDirectoryName(profile);
            Directory.CreateDirectory(directory);
            trace=new StreamWriter(Path.Combine(directory,"input-trace.tsv")){AutoFlush=true};
            if(File.Exists(Path.Combine(profile,"personal.json")))File.Copy(Path.Combine(profile,"personal.json"),Path.Combine(directory,"seed-personal.json"),true);
            trace.WriteLine("frame\tvisit\tnode\taction\treached");
            Application.runInBackground=true; QualitySettings.vSyncCount=0;Application.targetFrameRate=60;
            InputSystem.settings.backgroundBehavior=InputSettings.BackgroundBehavior.IgnoreFocus;
            keys=InputSystem.AddDevice<Keyboard>("JourneyReplayKeyboard");
            pointer=InputSystem.AddDevice<Mouse>("JourneyReplayPointer");
            runtime=FindFirstObjectByType<JourneyRuntime>();world=FindFirstObjectByType<JourneyWorld>();
            hud=runtime.GetComponent<UIDocument>();
            result.input="Unity Input System virtual keyboard and spatial mouse raycasts, with UI Toolkit submit events and editable TextField. No OS foreground takeover.";
            result.scope=(Debug.isDebugBuild?"Development Player":"Release Player")+", normal-time gameplay from a frozen-source route plan. Behavioural acceptance only.";
            var sequence=new Stack<IEnumerator>();sequence.Push(Run());
            while(sequence.Count>0){
                object yielded=null;Exception failure=null;
                try{
                    var top=sequence.Peek();
                    if(!top.MoveNext()){sequence.Pop();continue;}
                    yielded=top.Current;
                    if(yielded is IEnumerator nested){sequence.Push(nested);continue;}
                }catch(Exception e){failure=e;}
                if(failure!=null){Finish(false,failure.ToString());yield break;}
                yield return yielded;
            }
            Finish(true,null);
        }
        void Finish(bool pass,string error)
        {
            if(!pass && runtime?.Current!=null) {
                try{CaptureCamera("failure-"+runtime.CurrentNodeId);}catch(Exception capture){Debug.LogWarning(capture.Message);}
            }
            result.status=pass?"pass":"fail";result.error=error;result.unity=Application.unityVersion;
            result.gpu=SystemInfo.graphicsDeviceName;result.visited=visited.OrderBy(v=>v).ToArray();
            result.actions=actions.OrderBy(v=>v).ToArray();result.recordTabs=tabs.OrderBy(v=>v).ToArray();
            result.checkedCases=completed.ToArray();
            File.WriteAllText(Path.Combine(directory,"native-result.json"),JsonUtility.ToJson(result,true));
            trace.Dispose();Debug.Log("CJ_NATIVE_REPLAY "+result.status+" steps="+result.completedSteps+" "+error);
            if(keys!=null)InputSystem.RemoveDevice(keys);
            if(pointer!=null)InputSystem.RemoveDevice(pointer);
            if(!(filmMilan && pass))Application.Quit(pass?0:13);
        }
        static void Check(bool condition,string text) {if(!condition)throw new InvalidDataException(text);}
        IEnumerator Run()
        {
            yield return null;yield return null;
            Check(runtime!=null&&runtime.Graph!=null,"Native story failed to load: "+runtime?.SetupError);
            plan=JsonUtility.FromJson<Plan>(File.ReadAllText(planPath));
            result.source=plan.source;languageBefore=runtime.Chinese;
            runtime.NodeChanged+=s=>{generation++;if(s!=null)visited.Add(s);};
            if(plan.inspectControls){yield return InspectControls();yield break;}
            for(int n=0;n<plan.cases.Length;n++){
                Visit visit=plan.cases[n];result.activeVisit=visit.name;
                if(runtime.State!=null)runtime.Cover();
                yield return Press(visit.mode=="kyoto"?Key.Digit3:visit.mode=="classroom"?Key.Digit2:Key.Digit1);
                Check(runtime.CurrentMode==visit.mode,"Three-entry cover did not accept "+visit.mode);
                if(!plan.probe && (runtime.CurrentNodeId!=visit.steps[0].node || runtime.State.seen.Count>1))runtime.StartSlot(visit.mode,true);
                // Switch in each direction while the original lines and actions are live.
                bool before=runtime.Chinese;var node=runtime.Current;
                string first=runtime.Read(node.line);
                yield return Press(Key.L);
                Check(runtime.Chinese!=before && first!=runtime.Read(node.line),"Language switch failed");result.bilingualReads++;
                foreach(var step in visit.steps)yield return Execute(step);
                if(plan.probe && plan.inspectLondon)
                {
                    string readingNode=runtime.CurrentNodeId;
                    Check(readingNode=="londonReadAlone" || readingNode=="londonReadShared","Inspection requires a real London reading save");
                    for(int language=0;language<2;language++)
                    {
                        yield return new WaitForSecondsRealtime(3f);
                        string label="London-"+readingNode+"-"+(runtime.Chinese?"zh":"en");
                        CaptureCamera(label);
                        if(!Application.isBatchMode)
                        {
                            string fullFrame=Path.Combine(directory,label+"-HUD.png");
                            ScreenCapture.CaptureScreenshot(fullFrame);
                            yield return Until(()=>File.Exists(fullFrame),"Full player screenshot did not save",8);
                            yield return null;
                        }
                        if(language==0)yield return Press(Key.L);
                    }
                }
                if(plan.probe && !plan.inspectCabinet){completed.Add(visit.name);result.completeVisits++;continue;}
                Check(runtime.CurrentNodeId=="cabinetArrival","Visit did not reach the cabinet");
                yield return ReadPending();
                yield return CheckCabinet(n,visit.mode);
                completed.Add(visit.name);result.completeVisits++;
            }
            if(runtime.Chinese!=languageBefore)yield return Press(Key.L);
            if(!plan.probe){
                Check(visited.Count==101,"Expected 101 independently visited original beats, saw "+visited.Count);
                Check(tabs.Count==32,"Expected all 32 record tabs, saw "+tabs.Count);
            }
        }
        IEnumerator Press(Key key)
        {
            InputSystem.QueueStateEvent(keys,new KeyboardState(key));yield return null;yield return null;
            InputSystem.QueueStateEvent(keys,new KeyboardState());yield return null;yield return null;
        }
        IEnumerator Until(Func<bool> ok,string message,float timeout=15)
        {
            float deadline=Time.realtimeSinceStartup+timeout;
            while(!ok()){
                Check(Time.realtimeSinceStartup<deadline,message+" / node="+runtime.CurrentNodeId+" / "+runtime.Notice);
                yield return null;
            }
        }
        IEnumerator WalkToStand(Step step)
        {
            float deadline=Time.realtimeSinceStartup+18;
            while(!world.WithinReach(step.node,step.action)){
                Vector3 delta=world.WalkObjective-world.WalkPosition;
                Check(Time.realtimeSinceStartup<deadline,"Cannot reach "+step.node+" at "+world.WalkPosition+" target "+world.WalkObjective);
                delta=Quaternion.Euler(0,-world.WalkHeading,0)*delta;
                var direction=new List<Key>();
                if(Mathf.Abs(delta.x)>.1f)direction.Add(delta.x>0?Key.D:Key.A);
                if(Mathf.Abs(delta.z)>.1f)direction.Add(delta.z>0?Key.W:Key.S);
                InputSystem.QueueStateEvent(keys,new KeyboardState(direction.ToArray()));
                yield return null;
            }
            InputSystem.QueueStateEvent(keys,new KeyboardState());yield return null;yield return null;
        }
        IEnumerator SpatialAction(string startName,string endName=null,float dragPixels=0)
        {
            Camera lens=Camera.main;
            Vector2 Target(string id){
                Physics.SyncTransforms();
                var targets=FindObjectsByType<SphereCollider>(FindObjectsSortMode.None)
                    .Where(o=>o.name=="Interact "+id && o.gameObject.activeInHierarchy).ToArray();
                foreach(var target in targets){
                    Vector3 point=lens.WorldToScreenPoint(target.bounds.center);
                    if(point.z>0 && lens.pixelRect.Contains(point) && !JourneyPointer.OverUI(runtime,point))
                        return point;
                }
                throw new InvalidDataException("No visible physical pick target "+id+" at "+runtime.CurrentNodeId+
                    ". Candidates "+string.Join("; ",targets.Select(t=>t.bounds.center+" screen="+lens.WorldToScreenPoint(t.bounds.center))));
            }
            for(int i=0;i<32;i++)yield return null;
            Vector2 start=startName==null?new Vector2(Screen.width*.52f,Screen.height*.68f):Target(startName);
            Vector2 end=endName==null?start+Vector2.right*dragPixels:Target(endName);
            yield return MouseStroke(start,end);
        }
        IEnumerator MouseStroke(Vector2 start,Vector2 end)
        {
            InputSystem.QueueStateEvent(pointer,new MouseState{position=start});yield return null;yield return null;
            InputSystem.QueueStateEvent(pointer,new MouseState{position=start}.WithButton(MouseButton.Left));yield return null;yield return null;
            if(start!=end)for(int i=1;i<=10;i++){
                InputSystem.QueueStateEvent(pointer,new MouseState{position=Vector2.Lerp(start,end,i/10f)}.WithButton(MouseButton.Left));yield return null;
            }
            InputSystem.QueueStateEvent(pointer,new MouseState{position=end});yield return null;yield return null;
            result.pointerActions++;
        }
        IEnumerator KyotoUtensil(string action)
        {
            for(int i=0;i<45;i++)yield return null;
            var stage=FindFirstObjectByType<KyotoPreparation>();
            var sockets=FindObjectsByType<Transform>(FindObjectsSortMode.None);
            Vector2 ScreenPoint(string name,Vector3 offset){
                var part=sockets.First(t=>t.name==name && t.gameObject.activeInHierarchy);
                var point=Camera.main.WorldToScreenPoint(part.position+offset);
                Check(point.z>0 && Camera.main.pixelRect.Contains(point) && !JourneyPointer.OverUI(runtime,point),
                      "Covered tea utensil "+name+" at "+point);
                return point;
            }
            Check(stage!=null,"Missing tea preparation stage");
            if(action=="addSenchaLeaf")
                yield return MouseStroke(ScreenPoint("ScoopGrip",Vector3.zero),ScreenPoint("PotRoot",Vector3.up*.075f));
            else if(action=="steepSencha"){
                var lip=ScreenPoint("PitcherLip",Vector3.zero);
                yield return MouseStroke(lip,lip);
            }else if(action=="divideSencha"){
                var pot=ScreenPoint("PotRoot",Vector3.up*.075f);
                yield return MouseStroke(pot,pot);
            }else{
                var tray=ScreenPoint("BoardRight",Vector3.zero);
                yield return MouseStroke(tray,tray);
            }
        }
        void CaptureCamera(string name)
        {
            // A headless window's screen buffer can be black. Explicitly render through the same
            // game camera and URP renderer; these diagnostic plates do not include overlay UI.
            var sensor=Camera.main;
            var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32);
            var previous=RenderTexture.active;
            Texture2D texture=null;
            try{
                var request=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};
                Check(RenderPipeline.SupportsRenderRequest(sensor,request),"No camera-backed render request");
                RenderPipeline.SubmitRenderRequest(sensor,request);
                RenderTexture.active=rt;
                texture=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
                texture.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);texture.Apply();
                var pixels=texture.GetPixels32();
                int lo=765,hi=0;
                for(int i=0;i<pixels.Length;i+=191){var c=pixels[i];int light=c.r+c.g+c.b;lo=Math.Min(lo,light);hi=Math.Max(hi,light);}
                Check(hi-lo>48,"Blank diagnostic camera plate "+name);
                File.WriteAllBytes(Path.Combine(directory,"Camera-"+name+".jpg"),texture.EncodeToJPG(90));
            }finally{ RenderTexture.active=previous;RenderTexture.ReleaseTemporary(rt);if(texture!=null)Destroy(texture);}
        }
        IEnumerator ReadPending()
        {
            if(!runtime.Reading)yield break;
            string id=runtime.ActiveRecord;var record=runtime.Graph.FindRecord(id);
            for(int i=0;i<record.tabs.Length;i++){
                var tab=record.tabs[i];var tag=id+"/"+tab.id;
                if(!tabs.Add(tag))continue;
                runtime.SetTab(i);yield return null;
                Check(runtime.Tab==i&&tab.rows.Length>0&&tab.rows.All(r=>r.en!=null&&r.zh!=null),"Archive text missing "+tag);
            }
            string node=runtime.CurrentNodeId;
            Check(runtime.State.readRecords.Contains(id),"Opened archive absent from read history "+id);
            yield return Press(Key.Escape);
            Check(!runtime.Reading&&runtime.CurrentNodeId==node,"Archive return lost native beat "+id);
        }
        IEnumerator Execute(Step step)
        {
            if(filmHighlights && result.completeVisits==0 && (step.node=="londonReadAlone" || step.node=="londonReadShared"))
                yield return new WaitForSecondsRealtime(3.4f);
            // A classroom take: give the viewer the bar first, then a breath between actions.
            if(filmMilan)yield return new WaitForSecondsRealtime(result.completedSteps==0?3.3f:step.node=="milanRunning"?2.6f:1.1f);
            yield return ReadPending();Check(runtime.CurrentNodeId==step.node,"Expected "+step.node+", found "+runtime.CurrentNodeId);
            result.lastStep=step.node+"/"+step.action;
            if(result.completeVisits==0 && step.node=="leafReveal"){
                int before=runtime.State.Number("leafAngle");
                yield return SpatialAction(null,null,30f/.47f);
                Check(runtime.State.Number("leafAngle")==((before+30)%360),"Bud inspection did not turn the shoot");
            }
            if(step.align){
                if(result.completeVisits==0){
                    int angle=runtime.State.Number("alignment",90);
                    if(angle!=0)yield return SpatialAction(null,null,-Mathf.DeltaAngle(0,angle)/.47f);
                }else{
                    int attempts=0;
                    while(runtime.State.Number("alignment",90)!=0 && attempts++<8)yield return Press(Key.LeftArrow);
                }
                Check(runtime.Mark("alignment")=="0","Could not align tracings by input");
            }
            if(!string.IsNullOrEmpty(step.draft)){
                yield return WithEditor(field=>field.value=step.draft);
                Check(runtime.Mark("londonReplyText")==step.draft,"Written response was not preserved");
            }
            var choices=runtime.Choices();int ix=Array.FindIndex(choices,a=>a.id==step.action);
            Check(ix>=0&&ix<3,"Unavailable planned "+result.lastStep+" options="+string.Join(",",choices.Select(a=>a.id)));
            Key activate=(Key)((int)Key.Digit1+ix);
            int serial=generation;
            if(step.node=="basketWalk"||step.node=="jarWalk"||step.node=="salonCarryWalk"){
                yield return Press(activate);
                Check(generation==serial,"Delivered before reaching appointed stand");
                yield return WalkToStand(step);
            }
            if(runtime.Current.widget?.type=="handoff" && !HistoricalPointerProof.Requested(step.action)){
                yield return Press(activate);
                Check(generation==serial&&string.IsNullOrEmpty(runtime.State.holding),"Handoff succeeded with empty hands");
                yield return Press(Key.E);
                Check(runtime.State.holding==runtime.Current.widget.key,"Pickup via E failed");
                if(heldChecks.Add(runtime.Current.widget.key)){
                    string key=runtime.State.holding,mode=runtime.CurrentMode;
                    runtime.Cover();runtime.StartSlot(mode);
                    Check(runtime.State.holding==key && runtime.CurrentNodeId==step.node,"Held item lost after real slot reload "+key);
                    serial=generation;result.heldResumes++;
                }
            }
            if(result.completeVisits==0 && (step.action=="splitShot" || step.action=="addWater" ||
                    step.node=="signalAdenosine" && step.action=="testCaffeine" ||
                    step.node=="signalCaffeine" && step.action=="testAdenosine")){
                string target=step.action=="splitShot"?"glassB":step.action=="addWater"?"glassA":
                    step.node=="signalAdenosine"?"testAdenosine":"testCaffeine";
                yield return SpatialAction(target);
                Check(generation==serial && runtime.CurrentNodeId==step.node && !runtime.InSequence &&
                    !string.IsNullOrWhiteSpace(runtime.Notice),"Missing feedback for clicking "+target+" in "+step.node);
                File.AppendAllText(Path.Combine(directory,"science-feedback.tsv"),
                    $"{step.node}\t{target}\t{runtime.Notice}\n");
            }
            if(HistoricalPointerProof.Requested(step.action)){
                yield return HistoricalPointerProof.Play(runtime,pointer,step.action,directory);
                result.pointerActions++;
            }else if(step.action=="turnPan"||step.action=="removePinch"){
                yield return Press(Key.UpArrow);yield return Press(Key.DownArrow);
                Check(runtime.State.Number("panTurns")==1,"First pan stroke was not committed");
                yield return Press(Key.UpArrow);yield return Press(Key.DownArrow);
            }else if(result.completeVisits==0 && (step.action=="addSenchaLeaf"||step.action=="steepSencha"||
                    step.action=="divideSencha"||step.action=="bringSenchaTray")){
                yield return KyotoUtensil(step.action);
            }else if(result.completeVisits==0 && (step.action=="touchO"||step.action=="touchN"||
                  step.action=="testAdenosine"||step.action=="testCaffeine"||step.action=="splitShot"||step.action=="addWater"||
                  step.action=="compare"&&step.node=="chemArrival")){
                if(step.action=="splitShot"||step.action=="addWater")yield return SpatialAction("jug",step.action=="splitShot"?"glassA":"glassB");
                else if(step.action.StartsWith("test",StringComparison.Ordinal))yield return SpatialAction(step.action,"site");
                else yield return SpatialAction(step.action);
            }else yield return Press(activate);
            if(result.pourPauses==0 && step.action=="splitShot"){
                yield return Press(Key.Escape);
                Check(runtime.Paused && runtime.InSequence,"Could not pause a live pour");
                var grip=FindObjectsByType<SphereCollider>(FindObjectsSortMode.None).First(o=>o.name=="Interact jug");
                Vector3 frozen=grip.transform.position;
                yield return Press(activate);
                for(int i=0;i<8;i++)yield return null;
                Check(runtime.CurrentNodeId==step.node && runtime.InSequence && Vector3.Distance(frozen,grip.transform.position)<.0001f,
                    "The jug, route or action changed while paused");
                yield return Press(Key.Escape);
                Check(!runtime.Paused,"Could not resume a live pour");result.pourPauses++;
            }
            yield return Until(()=>generation>serial&&!runtime.InSequence,"Timed out after "+result.lastStep,35);
            Check(runtime.CurrentNodeId==step.to,"Wrong native destination from "+result.lastStep+": "+runtime.CurrentNodeId);
            foreach(var item in step.set??Array.Empty<Mark>())
                Check(runtime.Mark(item.key)==item.value,"Wrong original state assignment "+item.key+" after "+result.lastStep);
            if(!string.IsNullOrEmpty(step.evidence))Check(runtime.State.evidence.Contains(step.evidence),"Missing original receipt "+step.evidence);
            trace.WriteLine(Time.frameCount+"\t"+result.activeVisit+"\t"+step.node+"\t"+step.action+"\t"+runtime.CurrentNodeId);
            actions.Add(result.lastStep);result.completedSteps++;
            if(repeatLock && !repeatedLock && step.action=="lockPortafilter"){
                // Second take in the same session: reload the untouched milanDosed slot and lock again.
                repeatedLock=true;string mode=runtime.CurrentMode;
                runtime.Cover();// Cover stores the live slot first; restore the seed after it.
                File.Copy(Path.Combine(directory,"seed-personal.json"),Path.Combine(profile,"personal.json"),true);
                runtime.StartSlot(mode);yield return null;yield return null;
                Check(runtime.CurrentNodeId==step.node,"Repeat reload did not return to "+step.node);
                yield return Execute(step);
            }
            if(result.completeVisits==0 && (step.to=="milanDiluted"||step.to=="signalAdenosine"||step.to=="chemIdentical"||
                  step.to=="leafReveal"||step.to=="cabinetArrival")){
                for(int i=0;i<18;i++)yield return null;
                CaptureCamera(step.to);
            }
            if(step.to=="seattleOrder"||step.to=="kyotoReady"||step.to=="londonDraft"){
                string mode=runtime.CurrentMode,old=JsonUtility.ToJson(runtime.State);
                runtime.Cover();runtime.StartSlot(mode);
                Check(old==JsonUtility.ToJson(runtime.State),"Real file save+resume diverged at "+step.to);
                result.saveReloads++;
            }
        }
        Button Control(string text)=>hud.rootVisualElement.Query<Button>().ToList().FirstOrDefault(b=>b.text==text && b.panel!=null);
        TextField EditorField()
        {
            var field=hud.rootVisualElement.Q<TextField>();
            return field?.panel!=null && field.enabledInHierarchy && field.resolvedStyle.display!=DisplayStyle.None ? field : null;
        }
        IEnumerator WithEditor(Action<TextField> use)
        {
            // A narrative action completes in its coroutine after the interface's Update.
            // Wait for the attached control of the new view, then use it without yielding.
            yield return null;
            yield return Until(()=>EditorField()!=null,"Editable input never appeared for "+result.lastStep,8);
            use(EditorField());yield return null;
        }
        IEnumerator Submit(string en,string zh)
        {
            yield return null;
            string label=runtime.Lang(en,zh);
            yield return Until(()=>Control(label)?.enabledInHierarchy==true,"Missing enabled cabinet control "+label,8);
            var button=Control(label);
            using(var e=NavigationSubmitEvent.GetPooled()){e.target=button;button.SendEvent(e);}
            yield return null;yield return null;
        }
        IEnumerator CheckCabinet(int index,string mode)
        {
            yield return null;yield return null;
            var groups=runtime.Graph.cabinetCases;
            var expected=mode=="kyoto"?new[]{"tea"}:new[]{"tea","print","city"};
            foreach(var c in groups){
                string id=c.id;
                string title=runtime.Read(c.name);
                bool enabled=Array.Exists(expected,k=>k==id);
                yield return Until(()=>Control(title)?.enabledInHierarchy==enabled,"Wrong acquired/empty cabinet control "+id,8);
            }
            var bench=FindFirstObjectByType<MolecularBench>();
            var mounts=bench.GetComponentsInChildren<Transform>(true);
            void Present(string name,bool required){
                var obj=mounts.Single(t=>t.name==name);
                Check(obj.gameObject.activeInHierarchy==required,"Wrong 3D display state "+name);
            }
            Present("SketchRoll",mode!="kyoto");Present("SenchaBowl",true);
            Present("LondonPapers",mode!="kyoto");
            Present("SeattleCup",mode!="kyoto" && runtime.Mark("cityUse")!="commute");
            Present("SeattleSleeve",mode!="kyoto" && runtime.Mark("cityUse")=="commute");
            if(mode!="kyoto"){
                yield return Submit("Compare the three cultural outcomes","并排比较三种文化影响");
                Check(runtime.Mark("galleryCompared")=="true","Three-case comparison failed to open");
                string thesis=runtime.Graph.thesis.Read(runtime.Chinese);
                yield return Until(()=>hud.rootVisualElement.Query<UnityEngine.UIElements.Label>().ToList().Any(l=>l.text==thesis),"Frozen thesis missing from the full cabinet",8);
                if(index==0 && filmHighlights)yield return new WaitForSecondsRealtime(4.2f);
            }
            string selected=expected[index%expected.Length];
            var entry=groups.First(g=>g.id==selected);var pair=entry.name.First(v=>JourneyGraph.Matches(v.when,runtime.State));
            yield return Submit(pair.en,pair.zh);
            yield return Submit("Rotate 0°","旋转 0°");Check(runtime.State.Number("objectRotation")==45,"Object did not turn");
            yield return Submit("Put this object first","把这件放到首位");Check(runtime.Mark("openingObject")==selected,"Reorder failed");
            yield return Until(()=>Control(runtime.Lang("First in the cabinet","已放在首位"))?.enabledInHierarchy==false,"Already-first object is still reorderable",8);
            yield return Submit("Write my interpretation","题一句自己的解读");
            string caption="A visitor's interpretation "+index+" · 参观题记";
            yield return WithEditor(field=>field.value=caption);
            yield return Submit("Attach caption","保存题记");Check(runtime.Mark("caption."+selected)==caption,"Detached caption");
            Check(runtime.Mark("personalCaption")==caption && runtime.Mark("openingHistory").Split(',').Last()==selected,"Lost cabinet opening history or inscription");
            if(index==0){
                yield return Submit("Write my interpretation","题一句自己的解读");
                yield return WithEditor(field=>{Check(field.value==caption,"Cannot revisit an existing caption");field.value="";});
                runtime.Cover();runtime.StartSlot(mode);yield return null;yield return null;
                yield return Until(()=>Control(runtime.Lang("Write my interpretation","题一句自己的解读"))!=null,"Cabinet did not redraw after slot loading",8);
                if(EditorField()==null)yield return Submit("Write my interpretation","题一句自己的解读");
                yield return WithEditor(field=>Check(field.value=="","Empty saved draft was replaced by the old caption"));
                yield return Submit("Attach caption","保存题记");
                Check(runtime.Mark("caption."+selected)=="" && runtime.Mark("personalCaption")=="","Clearing an inscription did not persist");
                yield return Submit("Write my interpretation","题一句自己的解读");
                yield return WithEditor(field=>field.value=caption);
                yield return Submit("Attach caption","保存题记");
            }
            yield return Submit("Finish my visit","完成本次参观");
            Check(runtime.Reading&&runtime.ActiveRecord=="cabinet","Finishing did not open cabinet archive");
            yield return ReadPending();
            string previous=JsonUtility.ToJson(runtime.State);
            runtime.Cover();runtime.StartSlot(mode);
            Check(previous==JsonUtility.ToJson(runtime.State),"Cabinet save+resume lost reading, order or inscription");
            result.saveReloads++;
        }
    }
}

