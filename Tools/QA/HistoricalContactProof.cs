using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using CaffeineJourney.Remake;
using UnityEngine;

public static class HistoricalContactProof
{
    public static async Task<string> Measure()
    {
        string isolated=Environment.GetEnvironmentVariable("CAFFEINE_JOURNEY_QA_PROFILE");
        if(!Application.isPlaying || string.IsNullOrWhiteSpace(isolated))
            throw new InvalidOperationException("Use a private editor save profile in Play Mode.");
        var story=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();
        string N(float v)=>v.ToString("R",CultureInfo.InvariantCulture);
        string V(Vector3 v)=>string.Join(",",N(v.x),N(v.y),N(v.z));
        var csv=new List<string>{"action,time,frame,propX,propY,propZ,driveX,driveY,driveZ,counterpartX,counterpartY,counterpartZ,propYaw,liquidOn,lipX,lipY,lipZ"};
        var summary=new List<string>{"action,nativeFrames,maxPropTravelM,endLockRimErrorM,streamSamples,horizontalStreamGapM,lockTurnDeg,leadingEdgePlaneCrossed"};
        async Task Operation(string node,string action,string propName,string targetName)
        {
            story.Cover();
            var s=StoryProgress.Fresh("classroom",true);s.node=node;s.seen.Add(node);s.Set("londonReplyKind","margin");
            var saves=new JourneySaves(story.Graph,isolated);saves.Store(s);story.StartSlot("classroom");
            await Task.Delay(180);
            var station=UnityEngine.Object.FindObjectsByType<HistoricalStage>(FindObjectsSortMode.None).First(h=>h.gameObject.activeInHierarchy);
            var performer=station.GetComponent<HistoricalPerformer>();
            if(performer==null||!performer.Supports(action))throw new Exception("Take was not baked for "+node);
            var prop=station.ObjectNamed(propName);var target=station.ObjectNamed(targetName);
            var lip=station.ObjectNamed("CopperPotLip");
            var drinkLine=station.GetComponentsInChildren<LineRenderer>(true).First(x=>x.name=="Coffee or tea stream");
            var actor=performer.GetComponentsInChildren<Transform>().First(t=>t.name=="ServicePropDrive");
            if(story.Current.widget?.type=="handoff")story.PickUp();
            var origin=prop.position;var start=Time.time;float max=0,finalRim=0,gap=0,minPaper=float.PositiveInfinity,maxPaper=float.NegativeInfinity;
            float firstYaw=0,lastYaw=0;int prev=-1,frames=0,jetFrames=0;
            if(!story.Choose(action))throw new Exception("Native action refused "+action);
            while(story.InSequence)
            {
                if(Time.time-start>15)throw new TimeoutException(action);
                if(prev!=Time.frameCount)
                {
                    float time=Time.time-start;int frame=1+Mathf.RoundToInt(time*24);
                    var q=prop.position;var d=actor.position;var goal=target.position;
                    max=Mathf.Max(max,Vector3.Distance(origin,q));frames++;
                    bool flow=drinkLine.enabled;
                    if(flow&&lip){jetFrames++;var difference=lip.position-goal;difference.y=0;gap=Mathf.Max(gap,difference.magnitude);}
                    if(action=="lockPortafilter" && frame>=86 && frame<=118)
                    {
                        finalRim=Vector3.Distance(q+Vector3.up*.043f,goal);
                        if(firstYaw==0)firstYaw=prop.eulerAngles.y;lastYaw=prop.eulerAngles.y;
                    }
                    if(action=="submitReply" && frame>=62 && frame<95)
                    {
                        // Crossing on both sides of the mailbox face demonstrates insertion.
                        var box=prop.GetComponentsInChildren<Renderer>(true).First();
                        float front=box.bounds.max.z-goal.z;
                        minPaper=Mathf.Min(minPaper,front);maxPaper=Mathf.Max(maxPaper,front);
                    }
                    csv.Add(string.Join(",",action,N(time),frame,V(q),V(d),V(goal),N(prop.eulerAngles.y),flow?1:0,V(lip?lip.position:Vector3.zero)));
                    prev=Time.frameCount;
                }
                await Task.Delay(12);
            }
            summary.Add(string.Join(",",action,frames,N(max),N(finalRim),jetFrames,N(gap),
                N(Mathf.Abs(Mathf.DeltaAngle(firstYaw,lastYaw))),minPaper<0 && maxPaper>0));
        }
        await Operation("londonBrewed","pourCoffee","CopperPot","LondonCup");
        await Operation("londonDraft","submitReply","ReplySheet","PostingSlot");
        await Operation("milanDosed","lockPortafilter","Portafilter","BrewGroup");
        string dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Evidence/Performers"));
        Directory.CreateDirectory(dir);
        File.WriteAllLines(Path.Combine(dir,"Editor-motion.csv"),csv);
        File.WriteAllLines(Path.Combine(dir,"Editor-contact-summary.csv"),summary);
        return string.Join("\n",summary);
    }
}
