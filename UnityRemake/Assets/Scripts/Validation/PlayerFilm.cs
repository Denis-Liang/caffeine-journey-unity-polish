using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace CaffeineJourney.Remake.Validation
{
    // Optional local capture, isolated from all three normal saves. Writes only the game's render.
    // Timestamps preserve the pacing of the actual running game when encoded offline.
    public sealed class PlayerFilm:MonoBehaviour
    {
        JourneyRuntime journey;
        string directory,chapter;
        RenderTexture screen,frame;
        Texture2D cpu;
        StreamWriter index;
        double startTime;
        int lastIndex=-1,count;
        bool recording;
        bool benchmarkOnly;
        FilmAudio sound;
        Keyboard keys;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Activate()
        {
            if(Application.isEditor)return;
            string[] args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-journey-film"),p=Array.IndexOf(args,"-journey-qa-profile");
            bool benchmark=i<0;
            if(benchmark)i=Array.IndexOf(args,"-journey-benchmark-route");
            if(i<0 || i+1>=args.Length || p<0 || p+1>=args.Length || !Path.IsPathRooted(args[i+1]) || !Path.IsPathRooted(args[p+1]))return;
            string path=Path.GetFullPath(args[i+1]);Directory.CreateDirectory(path);
            if(File.Exists(Path.Combine(path,"frames.tsv")))return;
            var x=new GameObject("Local gameplay capture").AddComponent<PlayerFilm>();
            x.directory=path;
            x.benchmarkOnly=benchmark;
            int stage=Array.IndexOf(args,"-journey-film-route");
            x.chapter=stage>=0 && stage+1<args.Length?args[stage+1]:"kyoto";
        }
        IEnumerator Start()
        {
            yield return null;yield return null;
            journey=FindFirstObjectByType<JourneyRuntime>();
            if(!journey||journey.Graph==null)yield break;
            if(!benchmarkOnly){
            screen=new RenderTexture(Screen.width,Screen.height,0,RenderTextureFormat.ARGB32);
            int w=chapter=="milan"?1920:1280,h=chapter=="milan"?1080:720;
            frame=new RenderTexture(w,h,0,RenderTextureFormat.ARGB32);
            cpu=new Texture2D(w,h,TextureFormat.RGB24,false);
            screen.Create();frame.Create();
            index=new StreamWriter(Path.Combine(directory,"frames.tsv"));index.WriteLine("file\telapsed\tnode");
            }
            bool followReplay=chapter=="highlights"||chapter=="milan";
            if(!followReplay)keys=InputSystem.AddDevice<Keyboard>("LocalFilmKeyboard");
            startTime=Time.realtimeSinceStartupAsDouble;
            var listener=FindFirstObjectByType<AudioListener>();
            if(listener&&!benchmarkOnly){sound=listener.gameObject.AddComponent<FilmAudio>();sound.Begin();}
            if(!benchmarkOnly){recording=true;StartCoroutine(Observe());}
            if(chapter=="milan")
            {
                // The route replay drives the bar; stop once the shot is carried to the counter.
                double deadline=startTime+120;
                while(!(journey.CurrentNodeId=="milanBar" && !journey.InSequence) && Time.realtimeSinceStartupAsDouble<deadline)yield return null;
                yield return new WaitForSecondsRealtime(2.4f);
            }
            else if(followReplay)
            {
                double deadline=startTime+900;
                while(journey.CurrentNodeId!="cabinetArrival" && Time.realtimeSinceStartupAsDouble<deadline)yield return null;
                double cabinetStart=Time.realtimeSinceStartupAsDouble;
                while(journey.CurrentNodeId=="cabinetArrival" && Time.realtimeSinceStartupAsDouble-cabinetStart<10)yield return null;
            }
            else if(chapter=="kyoto")yield return WalkKyoto();
            else yield return new WaitForSecondsRealtime(35);
            yield return new WaitForSecondsRealtime(1.05f);recording=false;
            yield return null;index?.Flush();
            if(sound)sound.Finish(Path.Combine(directory,"player-mix.wav"));
            File.WriteAllText(Path.Combine(directory,"result.txt"),"node="+(journey.CurrentNodeId??"cover")+"\nframes="+count+"\nseconds="+(Time.realtimeSinceStartupAsDouble-startTime).ToString("F3",CultureInfo.InvariantCulture));
            if(chapter=="highlights")Destroy(gameObject);
            else Application.Quit();
        }
        IEnumerator Observe()
        {
            var endOfFrame=new WaitForEndOfFrame();
            while(recording)
            {
                yield return endOfFrame;
                double elapsed=Time.realtimeSinceStartupAsDouble-startTime;
                int nominal=(int)(elapsed*(chapter=="milan"?30:24));
                if(nominal<=lastIndex)continue;
                lastIndex=nominal;
                var old=RenderTexture.active;
                try
                {
                    ScreenCapture.CaptureScreenshotIntoRenderTexture(screen);
                    Graphics.Blit(screen,frame);
                    RenderTexture.active=frame;
                    cpu.ReadPixels(new Rect(0,0,frame.width,frame.height),0,0,false);
                    cpu.Apply(false);
                }
                finally { RenderTexture.active=old; }
                string name=(++count).ToString("D5")+".jpg";
                File.WriteAllBytes(Path.Combine(directory,name),ImageConversion.EncodeToJPG(cpu,88));
                index.WriteLine(name+"\t"+elapsed.ToString("F5",CultureInfo.InvariantCulture)+"\t"+(journey.CurrentNodeId??"cover"));
                if(count%48==0)index.Flush();
            }
        }
        IEnumerator Press(Key key)
        {
            InputSystem.QueueStateEvent(keys,new KeyboardState(key));
            yield return null;yield return new WaitForSecondsRealtime(.083f);
            InputSystem.QueueStateEvent(keys,new KeyboardState());
            yield return null;yield return new WaitForSecondsRealtime(.10f);
        }
        IEnumerator WalkKyoto()
        {
            yield return new WaitForSecondsRealtime(1.3f);
            yield return Press(Key.Digit3);
            string[] sequence={"underEaves","addSenchaLeaf","steepSencha","divideSencha","bringSenchaTray","lowStool","passNext","readTeaBook","drawGathering","inspectFoot","keepBowl"};
            foreach(string action in sequence)
            {
                double deadline=Time.realtimeSinceStartupAsDouble+18;
                while(journey.InSequence&&Time.realtimeSinceStartupAsDouble<deadline)yield return null;
                if(journey.Reading){yield return new WaitForSecondsRealtime(1.35f);yield return Press(Key.Escape);}
                yield return new WaitForSecondsRealtime(.70f);
                var list=journey.Choices();int i=Array.FindIndex(list,a=>a.id==action);
                if(i<0||i>2){File.WriteAllText(Path.Combine(directory,"interruption.txt"),(journey.CurrentNodeId??"cover")+" missing "+action);yield break;}
                yield return Press(i==0?Key.Digit1:i==1?Key.Digit2:Key.Digit3);
                // Preserve a complete normal-speed shot, including the physical settle after release.
                yield return new WaitForSecondsRealtime(.58f);
            }
            while(journey.InSequence)yield return null;
            if(journey.Reading)yield return new WaitForSecondsRealtime(1.55f);
        }
        void OnDestroy()
        {
            index?.Dispose();if(keys!=null&&keys.added)InputSystem.RemoveDevice(keys);
            if(RenderTexture.active && (RenderTexture.active==screen || RenderTexture.active==frame))RenderTexture.active=null;
            if(screen){screen.Release();Destroy(screen);}if(frame){frame.Release();Destroy(frame);}if(cpu)Destroy(cpu);
        }
    }
}

