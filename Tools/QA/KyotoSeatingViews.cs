using System;
using System.IO;
using System.Globalization;
using System.Linq;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.UIElements;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using CaffeineJourney.Remake;

public static class KyotoSeatingViews
{
    public static async Task<string> Measure()
    {
        string privateProfile=Environment.GetEnvironmentVariable("CAFFEINE_JOURNEY_QA_PROFILE");
        if(!Application.isPlaying||string.IsNullOrWhiteSpace(privateProfile))throw new Exception("Use an isolated Play Mode profile");
        var game=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();var saves=new JourneySaves(game.Graph,privateProfile);
        var lens=Camera.main;
        var panel=game.GetComponent<UIDocument>().rootVisualElement.panel;
        var dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Evidence/Kyoto/Candidate-B"));
        Directory.CreateDirectory(dir);var csv=new List<string>{"state,firstGuest,actor,point,x01,y01,insideFrame,behindNarrativeCard,distanceToRimM"};
        var loads=new List<string>{"state,branch,weightSupportedBy,measuredGapMetres"};
        var fmt=CultureInfo.InvariantCulture;
        foreach(string leg in new[]{"poet","porter","porterHands"})foreach(string beat in new[]{"kyotoFirst","kyotoSecond"})
        {
            string first=leg=="poet"?"poet":"porter";
            game.Cover();var s=StoryProgress.Fresh("kyoto",true);s.node=beat;s.seen.Add(beat);
            s.Set("senchaServings","2");s.Set("senchaLeaves","true");s.Set("senchaSteeped","true");s.Set("senchaOnStands","true");
            s.Set("invited",first);s.Set("spoutTo",first);s.Set("nextInvited",beat=="kyotoSecond"?"true":"false");
            s.Set("support",leg=="poet"?"stone":leg=="porterHands"?"hands":"stool");saves.Store(s);
            game.StartSlot("kyoto");await Task.Delay(1350);
            var seq=UnityEngine.Object.FindFirstObjectByType<KyotoGuestSequence>();
            string active=(beat=="kyotoFirst")== (first=="poet")?"Poet":"Porter";
            var pose=seq.GetComponentsInChildren<Transform>(true).First(t=>t.name==active+" placement");
            var world=UnityEngine.Object.FindFirstObjectByType<JourneyWorld>();
            var anchors=UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Exclude,FindObjectsSortMode.None);
            var rim=anchors.First(t=>t.name==(beat=="kyotoFirst"?"CupA_Surface":"CupB_Surface"));
            var pole=seq.GetComponentsInChildren<Transform>(true).First(t=>t.name=="CarrierLoad placement");
            string bearer=leg=="porter"?"stool":leg=="poet"?(beat=="kyotoFirst"?"Porter":"Poet"):(beat=="kyotoFirst"?"Host":"Porter");
            float gap;
            if(bearer=="stool"){
                var stool=seq.GetComponentsInChildren<Transform>(true).First(t=>t.name=="LowStool placement");
                gap=pole.GetComponentsInChildren<Renderer>().Min(r=>r.bounds.min.y)-stool.GetComponentsInChildren<Renderer>().Max(r=>r.bounds.max.y);
            }else{
                var human=bearer=="Host"?anchors.First(t=>t.name=="HostRig"):seq.GetComponentsInChildren<Transform>(true).First(t=>t.name==bearer+" placement");
                var bones=human.GetComponentsInChildren<Transform>(true);
                var right=bones.First(t=>t.name=="UpperArm.R");var left=bones.First(t=>t.name=="UpperArm.L");
                var forward=Vector3.ProjectOnPlane(Vector3.Cross(right.position-left.position,Vector3.up),Vector3.up).normalized;
                gap=Vector3.Distance(pole.position,right.position+Vector3.up*.045f-forward*.04f);
            }
            loads.Add(string.Join(",",beat,leg,bearer,gap.ToString("R",fmt)));
            foreach(string point in new[]{"Head","Middle1.L","Middle1.R","Foot.L","Foot.R","Rim"})
            {
                var obj=point=="Rim"?rim:pose.GetComponentsInChildren<Transform>(true).First(t=>t.name==point);
                var v=lens.WorldToViewportPoint(obj.position);var scr=lens.WorldToScreenPoint(obj.position);
                var pick=panel.Pick(RuntimePanelUtils.ScreenToPanel(panel,new Vector2(scr.x,Screen.height-scr.y)));
                bool covered=false;
                for(var e=pick;e!=null;e=e.parent)if(e.ClassListContains("paper")||e.ClassListContains("choices")||e.ClassListContains("cover"))covered=true;
                csv.Add(string.Join(",",beat,leg,active,point,v.x.ToString("R",fmt),v.y.ToString("R",fmt),v.z>0&&v.x>=0&&v.x<=1&&v.y>=0&&v.y<=1,covered,Vector3.Distance(obj.position,rim.position).ToString("R",fmt)));
            }
            var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32);var prev=RenderTexture.active;Texture2D tex=null;
            try{
                var request=new UniversalRenderPipeline.SingleCameraRequest{destination=rt}; RenderPipeline.SubmitRenderRequest(lens,request);RenderTexture.active=rt;
                tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();
                File.WriteAllBytes(Path.Combine(dir,beat+"-"+leg+".jpg"),tex.EncodeToJPG(92));
            }finally{RenderTexture.active=prev;RenderTexture.ReleaseTemporary(rt);if(tex)UnityEngine.Object.Destroy(tex);}
        }
        File.WriteAllLines(Path.Combine(dir,"seating-viewports.csv"),csv);
        File.WriteAllLines(Path.Combine(dir,"load-support.csv"),loads);
        return string.Join("\n",csv.Where(v=>v.Contains("Middle")||v.Contains(",Rim,")));
    }
}
