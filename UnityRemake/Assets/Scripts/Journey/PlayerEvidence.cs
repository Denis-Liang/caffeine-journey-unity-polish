using System;
using System.IO;
using System.Globalization;
using System.Linq;
using System.Diagnostics;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.UIElements;
using Cursor = UnityEngine.Cursor;

namespace CaffeineJourney.Remake
{
    // Opt-in observer for acceptance testing a real Windows Player.
    // It never chooses an action or changes progression.
    [DefaultExecutionOrder(900)]
    public sealed class PlayerEvidence : MonoBehaviour
    {
        [Serializable] sealed class Snapshot
        {
            public string version,gpu,api,os,node,mode,record,notice,setupError,widget,holding;
            public bool busy,reading,shelf,paused,sequence,chinese;
            public int width,height,frame,focus;
            public string[] choices,seen,receipts;
        }
        JourneyRuntime runtime;
        UIDocument document;
        string previousControls;
        string lastAction,lastSource;
        int startedActions;
        [Serializable] sealed class StartedAction
        {
            public int count,frame;
            public string source,action;
        }
        [Serializable] sealed class Control
        {
            public string type, text;
            public bool enabled, visible;
            public float x,y,width,height;
        }
        [Serializable] sealed class ControlPage
        {
            public string node, record, holding, notice;
            public bool reading,shelf,paused,sequence,chinese,panRaised;
            public int archiveTab,panTurns,alignment,startedActions;
            public string lastAction,lastSource;
            public Control[] controls;
            public Control[] props;
        }
        string directory,lastState;
        long lastTick;
        int frames,screenshot;
        StreamWriter timing, viewTrace;
        JourneyWorld world;
        Camera lens;
        readonly Stopwatch clock=Stopwatch.StartNew();
        readonly FrameTiming[] stats=new FrameTiming[1];
        float nextWrite;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            var args=Environment.GetCommandLineArgs();
            int index=Array.IndexOf(args,"-journey-evidence");
            if(Application.isEditor||index<0||index+1>=args.Length)return;
            var host=new GameObject("Player acceptance observer");
            var instance=host.AddComponent<PlayerEvidence>();
            instance.directory=Path.GetFullPath(args[index+1]);
        }
        void Start()
        {
            runtime=FindFirstObjectByType<JourneyRuntime>();
            if(runtime && Array.IndexOf(Environment.GetCommandLineArgs(),"-journey-ui-trace")>=0)
            {
                document=runtime.GetComponent<UIDocument>();
                runtime.ActionStarted+=ObserveStartedAction;
            }
            world=FindFirstObjectByType<JourneyWorld>();
            lens=Camera.main;
            Directory.CreateDirectory(directory);
            gameObject.AddComponent<CaffeineJourney.Remake.Validation.GuestContactEvidence>().SetDirectory(directory);
            timing=new StreamWriter(Path.Combine(directory,"frames.csv"),false);
            timing.WriteLine("frame,elapsed_ms,present_interval_ms,cpu_ms,gpu_ms,node");
            if (Array.IndexOf(Environment.GetCommandLineArgs(),"-journey-view-trace") >= 0)
            {
                viewTrace=new StreamWriter(Path.Combine(directory,"view.csv"),false);
                viewTrace.WriteLine("frame,elapsed_ms,node,sequence,overlay,focused,pointer,locked,yaw,pitch,cx,cy,cz,qx,qy,qz,qw,walk_x,walk_z");
            }
            lastTick=clock.ElapsedTicks;
        }
        void LateUpdate()
        {
            if(timing==null||runtime==null)return;
            long tick=clock.ElapsedTicks;
            double interval=1000d*(tick-lastTick)/Stopwatch.Frequency;lastTick=tick;
            FrameTimingManager.CaptureFrameTimings();
            bool measured=FrameTimingManager.GetLatestTimings(1,stats)>0;
            timing.WriteLine(string.Format(CultureInfo.InvariantCulture,"{0},{1:F3},{2:F3},{3:F3},{4:F3},{5}",
                ++frames,clock.Elapsed.TotalMilliseconds,interval,measured?stats[0].cpuFrameTime:0,measured?stats[0].gpuFrameTime:0,runtime.CurrentNodeId??"cover"));
            if(viewTrace!=null && lens && world)
            {
                var eye=lens.transform.position;
                var rot=lens.transform.rotation;
                var walk=world.WalkPosition;
                viewTrace.WriteLine(FormattableString.Invariant($"{Time.frameCount},{clock.Elapsed.TotalMilliseconds:F2},{runtime.CurrentNodeId??"cover"},{runtime.InSequence},{runtime.Overlay},{Application.isFocused},{world.PointerRequested},{Cursor.lockState},{world.ViewYaw:F3},{world.ViewPitch:F3},{eye.x:F4},{eye.y:F4},{eye.z:F4},{rot.x:F5},{rot.y:F5},{rot.z:F5},{rot.w:F5},{walk.x:F4},{walk.z:F4}"));
                if(frames%15==0)viewTrace.Flush();
            }
            if(frames%120==0)timing.Flush();
            if(Keyboard.current?.f8Key.wasPressedThisFrame==true)
                ScreenCapture.CaptureScreenshot(Path.Combine(directory,string.Format("{0:D3}-{1}.png",++screenshot,runtime.CurrentNodeId??"cover")));
            if(Time.unscaledTime<nextWrite)return;
            nextWrite=Time.unscaledTime+.12f;
            if(document) ObserveControls();
            var state=new Snapshot{
                version=Application.unityVersion,gpu=SystemInfo.graphicsDeviceName,api=SystemInfo.graphicsDeviceType.ToString(),os=SystemInfo.operatingSystem,
                width=Screen.width,height=Screen.height,node=runtime.CurrentNodeId??"cover",mode=runtime.CurrentMode??"",record=runtime.ActiveRecord??"",
                notice=runtime.Notice,setupError=runtime.SetupError,widget=runtime.Current?.widget?.type??"",holding=runtime.State?.holding??"",
                busy=runtime.Busy,paused=runtime.Paused,shelf=runtime.ShelfOpen,sequence=runtime.InSequence,reading=runtime.Reading,chinese=runtime.Chinese,
                focus=runtime.FocusIndex,choices=runtime.Choices().Select(x=>x.id).ToArray(),seen=runtime.State?.seen?.ToArray(),receipts=runtime.State?.evidence?.ToArray()
            };
            string signature=JsonUtility.ToJson(state);
            if(signature==lastState)return;
            lastState=signature;state.frame=Time.frameCount;
            string json=JsonUtility.ToJson(state,true);
            string path=Path.Combine(directory,"state.json");
            File.WriteAllText(path+".tmp",json);
            if(File.Exists(path))File.Replace(path+".tmp",path,null);
            else File.Move(path+".tmp",path);
            File.AppendAllText(Path.Combine(directory,"transitions.jsonl"),JsonUtility.ToJson(state)+Environment.NewLine);
        }
        // Read the actual rendered panel, including clipping and overlapping widgets. Returned
        // points use top-left Windows client pixels; this observer never dispatches input.
        void ObserveControls()
        {
            var root=document.rootVisualElement;
            var panel=root?.panel;
            if(panel==null)return;
            var origin=RuntimePanelUtils.ScreenToPanel(panel,Vector2.zero);
            var corner=RuntimePanelUtils.ScreenToPanel(panel,new Vector2(Screen.width,Screen.height));
            var size=corner-origin;
            if(size.x<=0||size.y<=0)return;
            Vector2 Pixels(Vector2 pos)=>new Vector2((pos.x-origin.x)*Screen.width/size.x,(pos.y-origin.y)*Screen.height/size.y);
            Control Describe(VisualElement item,string type,string label)
            {
                var b=item.worldBound;var centre=Pixels(b.center);
                var control=new Control{type=type,text=label,enabled=item.enabledInHierarchy,
                    x=centre.x,y=centre.y,width=b.width*Screen.width/size.x,height=b.height*Screen.height/size.y};
                if(!float.IsFinite(control.x)||!float.IsFinite(control.y))return new Control{type=type,text=label};
                foreach(var dy in new[]{.5f,.25f,.75f,.1f,.9f})
                foreach(var dx in new[]{.5f,.25f,.75f})
                {
                    var pos=new Vector2(b.xMin+b.width*dx,b.yMin+b.height*dy);
                    var screen=Pixels(pos);
                    if(screen.x<0||screen.x>=Screen.width||screen.y<0||screen.y>=Screen.height)continue;
                    var hit=panel.Pick(pos);
                    if(hit!=item&&(hit==null||!item.Contains(hit)))continue;
                    control.visible=true;control.x=screen.x;control.y=screen.y;return control;
                }
                return control;
            }
            var buttons=root.Query<Button>().ToList().Select(b=>Describe(b,"button",b.text));
            var fields=root.Query<TextField>().ToList().Select(f=>Describe(f,"text",f.value));
            var state=runtime.State;
            var output=new ControlPage{node=runtime.CurrentNodeId??"cover",record=runtime.ActiveRecord??"",
                holding=state?.holding??"",notice=runtime.Notice,reading=runtime.Reading,shelf=runtime.ShelfOpen,
                paused=runtime.Paused,sequence=runtime.InSequence,chinese=runtime.Chinese,archiveTab=runtime.Tab,
                panRaised=runtime.PanRaised,panTurns=state?.Number("panTurns")??0,alignment=state?.Number("alignment",90)??90,
                startedActions=startedActions,lastAction=lastAction,lastSource=lastSource,
                controls=buttons.Concat(fields).ToArray(),props=ProjectWorkshopProps()};
            string json=JsonUtility.ToJson(output);
            if(json==previousControls)return;
            previousControls=json;
            string path=Path.Combine(directory,"ui.json");
            File.WriteAllText(path+".tmp",json);
            if(File.Exists(path))File.Replace(path+".tmp",path,null);else File.Move(path+".tmp",path);
        }
        Control[] ProjectWorkshopProps()
        {
            if(!lens)return Array.Empty<Control>();
            string[] parts;
            switch(runtime.CurrentNodeId)
            {
                case "roastTurn":case "roastScorch":parts=new[]{"Wok handle","ScorchedPinch"};break;
                case "cupLens":case "cupCompared":parts=new[]{"InfusionA","InfusionB"};break;
                default:return Array.Empty<Control>();
            }
            var stage=FindFirstObjectByType<HistoricalStage>();
            if(!stage)return Array.Empty<Control>();
            return parts.Select(name=>{
                var part=stage.InteractionObject(name);
                var meshes=part?part.GetComponentsInChildren<Renderer>().Where(r=>r.enabled).ToArray():Array.Empty<Renderer>();
                if(meshes.Length==0)return new Control{type="mesh",text=name};
                var bounds=meshes[0].bounds;
                foreach(var mesh in meshes.Skip(1))bounds.Encapsulate(mesh.bounds);
                var point=lens.WorldToScreenPoint(bounds.center);
                return new Control{type="mesh",text=name,enabled=true,visible=point.z>0 && point.x>0 && point.x<Screen.width && point.y>0 && point.y<Screen.height,
                    x=point.x,y=Screen.height-point.y};
            }).ToArray();
        }
        void ObserveStartedAction(string action)
        {
            lastAction=action;lastSource=runtime.CurrentNodeId;
            var entry=new StartedAction{count=++startedActions,frame=Time.frameCount,source=lastSource,action=lastAction};
            File.AppendAllText(Path.Combine(directory,"actions.jsonl"),JsonUtility.ToJson(entry)+Environment.NewLine);
        }
        void OnDestroy()
        {
            if(runtime)runtime.ActionStarted-=ObserveStartedAction;
            viewTrace?.Dispose();timing?.Dispose();timing=null;
        }
    }
}

