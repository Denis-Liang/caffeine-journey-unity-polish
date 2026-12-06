using System;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake.Validation
{
    // Physical measurements are emitted only in a requested acceptance run.
    public sealed class GuestContactEvidence:MonoBehaviour
    {
        JourneyRuntime story;
        KyotoGuestSequence audience;
        Transform cupA,cupB,poet,porter,load,low;
        Renderer[] hampers,slats;
        StreamWriter csv;
        public void SetDirectory(string path)
        {
            csv=new StreamWriter(Path.Combine(path,"guests.csv"));
            csv.WriteLine("frame,node,action_in_progress,recipient,load_bottom_y,stool_surface_y,near_basket_planar_gap,hand_left_to_bowl_m,hand_right_to_bowl_m");
            story=FindFirstObjectByType<JourneyRuntime>();
        }
        static Transform FindPart(Transform root,string name)=>root?root.GetComponentsInChildren<Transform>(true).FirstOrDefault(o=>o.name==name):null;
        void LateUpdate()
        {
            if(csv==null||Time.frameCount%6!=0)return;
            if(!story)story=FindFirstObjectByType<JourneyRuntime>();
            if(!story)return;
            var id=story.CurrentNodeId;
            if(id!="kyotoGuests"&&id!="kyotoFirst"&&id!="kyotoSecond"&&id!="kyotoBook"&&id!="kyotoVerse")return;
            if(!audience||!cupA||!cupB)
            {
                audience=FindFirstObjectByType<KyotoGuestSequence>();
                if(!audience)return;
                poet=audience.Poet;porter=audience.Porter;low=audience.SupportStool;load=audience.CarrierLoad;
                cupA=audience.CupRim(0);cupB=audience.CupRim(1);
                if(load)hampers=load.GetComponentsInChildren<Renderer>(true).Where(o=>o.name.StartsWith("Basket underweave",StringComparison.OrdinalIgnoreCase)).ToArray();
                if(low)slats=low.GetComponentsInChildren<Renderer>(true).Where(o=>o.name.StartsWith("Top slat",StringComparison.OrdinalIgnoreCase)).ToArray();
            }
            if(!poet||!porter||!cupA||!cupB||hampers==null||hampers.Length==0||slats==null||slats.Length==0)return;
            bool second=story.Mark("nextInvited")=="true";
            bool receives=story.Mark("invited")=="poet";
            var guest=(second?!receives:receives)?poet:porter;
            var cup=second?cupB:cupA;
            var basin=hampers.OrderBy(r=>Vector3.ProjectOnPlane(r.bounds.center-low.position,Vector3.up).sqrMagnitude).First().bounds;
            float top=slats.Max(r=>r.bounds.max.y);
            float dx=Mathf.Max(Mathf.Abs(basin.center.x-low.position.x)-.23f,0);
            float dz=Mathf.Max(Mathf.Abs(basin.center.z-low.position.z)-.166f,0);
            float Gap(string fingers){
                var p=FindPart(guest,fingers);
                if(!p)return -1;
                // The FBX ceramic has a Z-up bind transform. The upright physical bowl
                // profile is in world metres, with its local origin at the foot.
                var d=p.position-cup.parent.position;
                float radial=new Vector2(d.x,d.z).magnitude;
                Vector2 sample=new Vector2(radial,d.y);
                Vector2[] shell={new(.028f,.001f),new(.030f,.012f),new(.037f,.017f),new(.044f,.024f),new(.050f,.034f),new(.053f,.045f),new(.056f,.058f),new(.0557f,.060f)};
                float gap=float.MaxValue;
                for(int j=1;j<shell.Length;j++){
                    var segment=shell[j]-shell[j-1];
                    float u=Mathf.Clamp01(Vector2.Dot(sample-shell[j-1],segment)/segment.sqrMagnitude);
                    gap=Mathf.Min(gap,Vector2.Distance(sample,shell[j-1]+segment*u));
                }
                return gap;
            }
            csv.WriteLine(string.Format(CultureInfo.InvariantCulture,"{0},{1},{2},{3},{4:F4},{5:F4},{6:F4},{7:F4},{8:F4}",
                Time.frameCount,id,story.InSequence,guest==poet?"poet":"porter",basin.min.y,top,Mathf.Sqrt(dx*dx+dz*dz),Gap("Middle1.L"),Gap("Middle1.R")));
            if(Time.frameCount%60==0)csv.Flush();
        }
        void OnDestroy(){csv?.Dispose();}
    }
}

