using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace CaffeineJourney.Remake
{
    // Activated only by the explicit inspection switch with a separate QA profile.
    // Opens the real slot and leaves all actor poses, narrative state and camera targets alone.
    internal sealed class FacialPerformanceProof:MonoBehaviour
    {
        string output;
        bool photos;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            var args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-journey-facial-take");
            if(i<0||i+1>=args.Length||Array.IndexOf(args,"-journey-qa-profile")<0)return;
            var proof=new GameObject("Facial performance inspection").AddComponent<FacialPerformanceProof>();
            proof.output=args[i+1];proof.photos=args.Contains("-journey-facial-photos");
        }
        IEnumerator Start()
        {
            yield return null;yield return null;
            var story=FindFirstObjectByType<JourneyRuntime>();if(!story||story.Graph==null){Application.Quit(2);yield break;}
            story.StartSlot("personal");
            if(story.Reading)story.Back();
            if(Environment.GetCommandLineArgs().Contains("-journey-facial-other-language"))story.ToggleLanguage();
            Directory.CreateDirectory(output);
            float start=Time.time;
            foreach(float at in new[]{.36f,.81f,1.72f,2.94f,5.15f,7.15f})
            {
                while(Time.time-start<at)yield return null;
                if(photos)Picture(story.CurrentNodeId,at);
            }
            File.WriteAllText(Path.Combine(output,"completed.txt"),story.CurrentNodeId+"\t"+(story.Chinese?"zh":"en"));
            Application.Quit(0);
        }
        void Picture(string node,float at)
        {
            var cam=Camera.main;
            if(!cam)return;
            const int w=1280,h=720;
            var rt=RenderTexture.GetTemporary(w,h,24,RenderTextureFormat.ARGB32);
            var old=RenderTexture.active;
            var image=new Texture2D(w,h,TextureFormat.RGB24,false);
            string stem=node+"-"+at.ToString("0.00",CultureInfo.InvariantCulture);
            try
            {
                var request=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};
                if(!RenderPipeline.SupportsRenderRequest(cam,request))throw new InvalidOperationException("Camera render request unavailable");
                RenderPipeline.SubmitRenderRequest(cam,request);
                RenderTexture.active=rt;
                image.ReadPixels(new Rect(0,0,w,h),0,0);image.Apply();
                File.WriteAllBytes(Path.Combine(output,stem+".jpg"),image.EncodeToJPG(94));
                using var positions=new StreamWriter(Path.Combine(output,stem+".tsv"));
                positions.WriteLine("actor\teyeX\teyeY\tpixelEyeDistance\tdepthMeters\tjaw");
                foreach(var actor in FindObjectsByType<FacialPerformance>(FindObjectsSortMode.None))
                {
                    if(!actor.EyeL||!actor.EyeR)continue;
                    var a=cam.WorldToViewportPoint(actor.EyeL.position);var b=cam.WorldToViewportPoint(actor.EyeR.position);
                    Vector2 m=(a+b)*.5f;
                    float eyeDistance=Vector2.Scale((Vector2)(a-b),new Vector2(w,h)).magnitude;
                    positions.WriteLine(FormattableString.Invariant($"{actor.Identity}\t{m.x*w:F1}\t{(1-m.y)*h:F1}\t{eyeDistance:F2}\t{a.z:F3}\t{actor.JawWeight:F3}"));
                }
            }
            finally{RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);Destroy(image);}
        }
    }
}
