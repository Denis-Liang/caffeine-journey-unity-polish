using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using CaffeineJourney.Remake;
public static class RouteCastProof
{
    public static Task<string> Measure()=>Run(false);
    public static Task<string> Brew()=>Run(true);
    static async Task<string> Run(bool brewing)
    {
        string isolated=Environment.GetEnvironmentVariable("CAFFEINE_JOURNEY_QA_PROFILE");
        if(!Application.isPlaying||string.IsNullOrWhiteSpace(isolated))throw new Exception("Isolated editor slot required");
        string dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Evidence/Performers"));
        Directory.CreateDirectory(dir);
        var game=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();
        var saves=new JourneySaves(game.Graph,isolated);
        var lines=new List<string>{"scene,action,frame,propX,propY,propZ,rootX,rootY,rootZ,referenceX,referenceY,referenceZ"};
        var results=new List<string>{"scene,action,observedFrames,propTravelMetres,rootPlantMaxDriftMetres,flowFrames,ending"};
        string N(float n)=>n.ToString("R",CultureInfo.InvariantCulture);
        string V(Vector3 v)=>N(v.x)+","+N(v.y)+","+N(v.z);
        void Plate(string key){
            var rt=RenderTexture.GetTemporary(960,540,24,RenderTextureFormat.ARGB32);
            var prev=RenderTexture.active;Texture2D tex=null;
            try{
                var request=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};
                RenderPipeline.SubmitRenderRequest(Camera.main,request);RenderTexture.active=rt;
                tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();
                File.WriteAllBytes(Path.Combine(dir,"Camera-"+key+".jpg"),tex.EncodeToJPG(89));
            }finally{RenderTexture.active=prev;RenderTexture.ReleaseTemporary(rt);if(tex)UnityEngine.Object.Destroy(tex);}
        }
        async Task Check(string node,string act,string propName,string route,string drink,float at, string expected)
        {
            game.Cover();
            var s=StoryProgress.Fresh("classroom",true);s.node=node;s.seen.Add(node);s.Set("panTurns","2");s.Set("cityUse",route);s.Set("cityDrink",drink);
            if(node=="seattlePickup")s.Set("cityPrepared","true");saves.Store(s);game.StartSlot("classroom");
            await Task.Delay(340);
            var set=UnityEngine.Object.FindObjectsByType<HistoricalStage>(FindObjectsSortMode.None).First(x=>x.isActiveAndEnabled);
            var prop=set.ObjectNamed(propName);
            if(!prop)prop=set.GetComponentsInChildren<Transform>(true).First(p=>p.name==propName);
            var root=set.ObjectNamed("HarvestShoot");var origin=root?root.position:Vector3.zero;
            var drive=set.GetComponentsInChildren<Transform>(true).FirstOrDefault(q=>q.gameObject.activeInHierarchy && (q.name=="ServicePropDrive"||q.name=="Customer"||q.name=="Second reader"));
            var streams=set.GetComponentsInChildren<LineRenderer>(true);
            var start=prop.position;
            if(game.Current.widget!=null && game.Current.widget.type=="handoff"){game.PickUp();await Task.Delay(700);}
            if(!game.Choose(act))throw new Exception("Action rejected "+act);
            float t0=Time.time,max=0,rootShift=0;int frames=0,flows=0,prior=-1;bool capture=false;
            while(game.InSequence)
            {
                if(Time.time-t0>18)throw new TimeoutException(act);
                if(Time.frameCount!=prior)
                {
                    var p=prop.position;var anchor=root?root.position:Vector3.zero;var d=drive?drive.position:Vector3.zero;
                    max=Mathf.Max(max,Vector3.Distance(start,p));rootShift=Mathf.Max(rootShift,Vector3.Distance(origin,anchor));
                    if(streams.Any(k=>k.enabled&&k.gameObject.activeInHierarchy))flows++;frames++;prior=Time.frameCount;
                    lines.Add(node+","+act+","+prior+","+V(p)+","+V(anchor)+","+V(d));
                    if(!capture&&Time.time-t0>at){Plate(act+"-"+route);capture=true;}
                }
                await Task.Delay(11);
            }
            if(game.CurrentNodeId!=expected)throw new Exception(act+" reached "+game.CurrentNodeId);
            await Task.Delay(430);Plate(expected+"-"+route);
            results.Add(string.Join(",",node,act,frames,N(max),N(rootShift),flows,game.CurrentNodeId));
            string tag=brewing?"BrewService":"RouteCast";
            File.WriteAllLines(Path.Combine(dir,tag+"-motion.csv"),lines); File.WriteAllLines(Path.Combine(dir,tag+"-summary.csv"),results);
        }
        if(brewing)
        {
            await Check("londonCoffeePrep","grindBeans","Pestle","","",.71f,"londonGround");
            await Check("londonGround","tipGrounds","GroundsMeasure","","",.81f,"londonGroundsInPot");
            await Check("londonGroundsInPot","addHotWater","WaterJug","","",.9f,"londonInfusing");
            await Check("londonInfusing","liftFromHeat","PotLid","","",.41f,"londonBrewed");
            await Check("londonPoured","layCup","LondonCup","","",.41f,"londonPublicSheet");
            await Check("milanDose","doseGrounds","GroundsMeasure","","",.85f,"milanDosed");
            await Check("milanCup","startPump","FinishedShot","","",.38f,"milanRunning");
            await Check("milanRunning","stopPump","FinishedShot","","",.16f,"milanStopped");
            return string.Join("\n",results);
        }
        await Check("gardenArrival","watchThumb","PickedTwoLeaves","","",2.3f,"leafGesture");
        await Check("roastScorch","removePinch","ScorchedPinch","","",2.7f,"roastLift");
        await Check("londonPublicSheet","readAlone","PublicSheet","","",.49f,"londonReadAlone");
        await Check("londonPublicSheet","shareSheet","PublicSheet","","",1.13f,"londonReadShared");
        await Check("seattleReady","makeOrder","DineIn","meet","latte",1.96f,"seattlePickup");
        await Check("seattlePickup","carryToSeat","DineIn","meet","latte",1.86f,"seattleStay");
        await Check("seattlePickup","carryToDesk","DineIn","work","espresso",1.85f,"seattleWork");
        await Check("seattlePickup","carryToDoor","TakeAway","commute","espresso",1.51f,"seattleGo");
        return string.Join("\n",results);
    }
}
