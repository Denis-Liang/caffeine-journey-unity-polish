using System;
using System.Collections.Generic;
using System.IO;
using System.Globalization;
using System.Linq;
using System.Threading.Tasks;
using CaffeineJourney.Remake;
using UnityEngine;

// Run in a disposable Play Mode profile. Every transition uses the actual game's action authority.
public static class KyotoContactProof
{
    [Serializable] public class Sample
    {
        public int frame; public float seconds; public bool stream;
        public Vector3 spout,end,centerA,centerB;
        public float rightAtGrip,leftAtGrip;
    }
    [Serializable] public class Receipt
    {
        public string version,device,branch; public bool complete;
        public float moveDuringPour,changeoverOff,edgeErrorA,edgeErrorB;
        public int sampledFrames,firstStreamSamples,secondStreamSamples;
        public List<Sample> samples=new List<Sample>(); public List<string> steps=new List<string>();
    }
    static async Task Wait(Func<bool> done,string context,float limit=22)
    {
        float start=Time.realtimeSinceStartup;
        while(!done()){if(Time.realtimeSinceStartup-start>limit)throw new Exception("Timed out: "+context);await Task.Delay(12);}
    }
    public static async Task<string> Measure()
    {
        var game=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();
        if(game==null || !Application.isPlaying)throw new InvalidOperationException("Enter Play Mode.");
        if(string.IsNullOrEmpty(Environment.GetEnvironmentVariable("CAFFEINE_JOURNEY_QA_PROFILE")))
            throw new InvalidOperationException("Select an isolated editor save profile before entering play.");
        var result=new Receipt{version=Application.unityVersion,device=SystemInfo.graphicsDeviceName,branch="kyoto/eaves/poet/verse"};
        game.StartSlot("kyoto",true);
        async Task Step(string action,string node)
        {
            if(!game.Choose(action))throw new Exception(game.CurrentNodeId+" refused "+action);
            await Wait(()=>!game.InSequence,action);
            if(game.CurrentNodeId!=node)throw new Exception(action+" → "+game.CurrentNodeId);
            result.steps.Add(action+" → "+node);
        }
        await Step("underEaves","kyotoPrepare");await Step("addSenchaLeaf","kyotoSteep");await Step("steepSencha","kyotoReady");
        var spout=UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None).First(t=>t.name=="SpoutTip");
        var station=spout;while(station.parent!=null && !station.GetComponentsInChildren<Transform>().Any(t=>t.name=="CupA_Surface"))station=station.parent;
        Transform Find(string n)=>station.GetComponentsInChildren<Transform>().First(t=>t.name==n);
        var a=Find("CupA_Surface");var b=Find("CupB_Surface");var right=Find("Middle1.R");var left=Find("Middle1.L");
        var gripR=Find("HandleGrip");var lid=Find("LidGrip");
        var line=UnityEngine.Object.FindObjectsByType<LineRenderer>(FindObjectsSortMode.None).First(t=>t.name=="Tea stream");
        Vector3 rest=spout.position;
        if(!game.Choose("divideSencha"))throw new Exception("Pour unavailable");
        var start=Time.time;int previous=-1;
        while(game.InSequence)
        {
            if(Time.time-start>20)throw new Exception("No pour end");
            if(previous!=Time.frameCount)
            {
                var origin=spout.position;
                var sample=new Sample{frame=Time.frameCount,seconds=Time.time-start,stream=line.enabled,spout=origin,
                    centerA=a.position,centerB=b.position,rightAtGrip=Vector3.Distance(right.position,gripR.position),
                    leftAtGrip=Vector3.Distance(left.position,lid.position)};
                if(line.enabled)sample.end=line.GetPosition(line.positionCount-1);
                result.moveDuringPour=Math.Max(result.moveDuringPour,Vector3.Distance(rest,origin));
                result.samples.Add(sample);previous=Time.frameCount;
            }
            await Task.Delay(13);
        }
        if(game.CurrentNodeId!="kyotoPoured")throw new Exception("Pour did not commit");
        result.steps.Add("divideSencha → kyotoPoured");
        var first=result.samples.Where(s=>s.stream && Vector3.Distance(s.end,s.centerA)<Vector3.Distance(s.end,s.centerB)).ToArray();
        var second=result.samples.Where(s=>s.stream && Vector3.Distance(s.end,s.centerB)<Vector3.Distance(s.end,s.centerA)).ToArray();
        if(first.Length>0)result.edgeErrorA=first.Max(s=>Vector3.Distance(s.end,s.centerA));
        if(second.Length>0)result.edgeErrorB=second.Max(s=>Vector3.Distance(s.end,s.centerB));
        if(first.Length>0 && second.Length>0)result.changeoverOff=second[0].seconds-first.Last().seconds;
        await Step("bringSenchaTray","kyotoGuests");await Step("poetBowl","kyotoFirst");await Step("passNext","kyotoSecond");
        await Step("readTeaBook","kyotoBook");await Step("drawGathering","kyotoVerse");await Step("readVerse","kyotoPack");
        await Step("keepBowl","kyotoRevisitEnd");
        if(game.ActiveRecord!="kyoto")throw new Exception("Kyoto archive did not open");
        result.complete=first.Length>3 && second.Length>3 && result.changeoverOff>.35f && result.moveDuringPour>.13f;
        result.sampledFrames=result.samples.Count;result.firstStreamSamples=first.Length;result.secondStreamSamples=second.Length;
        string path=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Evidence/Kyoto/Editor-Contact.json"));
        File.WriteAllText(path,JsonUtility.ToJson(result,true));
        string N(float v)=>v.ToString("R",CultureInfo.InvariantCulture);
        string V(Vector3 p)=>string.Join(",",N(p.x),N(p.y),N(p.z));
        var csv=new List<string>{"frame,seconds,stream,spoutX,spoutY,spoutZ,endX,endY,endZ,cupAX,cupAY,cupAZ,cupBX,cupBY,cupBZ,rightKnuckleToHandleM,leftKnuckleToLidM"};
        csv.AddRange(result.samples.Select(s=>string.Join(",",s.frame,N(s.seconds),s.stream?1:0,V(s.spout),V(s.end),V(s.centerA),V(s.centerB),N(s.rightAtGrip),N(s.leftAtGrip))));
        File.WriteAllLines(Path.ChangeExtension(path,"csv"),csv);
        if(!result.complete)throw new Exception("Pour motion or separated streams failed, see "+path);
        return result.steps.Count+" physical actions; travel="+result.moveDuringPour+"m; break="+result.changeoverOff+"s";
    }
}
