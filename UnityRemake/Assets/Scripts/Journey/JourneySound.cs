using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace CaffeineJourney.Remake
{
    public sealed class JourneySound: MonoBehaviour
    {
        JourneyRuntime story;
        AudioSource bed,foley,pump;
        readonly Dictionary<string,AudioClip> clips=new Dictionary<string,AudioClip>();
        float stepDistance;
        Vector3 lastStep;
        int stepIndex;
        bool modelReady,qaProfile;
        public bool Muted {get;private set;}
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install(){var runtime=FindFirstObjectByType<JourneyRuntime>();if(runtime && !runtime.GetComponent<JourneySound>())runtime.gameObject.AddComponent<JourneySound>();}
        void Awake()
        {
            story=GetComponent<JourneyRuntime>();live=this;
            qaProfile=System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-journey-qa-profile")>=0;
            SetMute(!qaProfile && PlayerPrefs.GetInt("humanistic-remake.mute",0)==1);
            bed=AddSource(.42f,true);foley=AddSource(.77f,false);pump=AddSource(.58f,true);
            story.NodeChanged+=Stage;story.ActionStarted+=Touch;story.PanPoseChanged+=Pan;
            Stage(story.CurrentNodeId);
        }
        AudioSource AddSource(float level,bool loop)
        {
            var src=gameObject.AddComponent<AudioSource>();src.playOnAwake=false;src.spatialBlend=0;src.volume=level;src.loop=loop;return src;
        }
        AudioClip Clip(string name)
        {
            if(!clips.TryGetValue(name,out var c)){c=Resources.Load<AudioClip>("Sound/"+name);clips[name]=c;}return c;
        }
        void Cue(string key,float level=1){var c=Clip(key);if(c)foley.PlayOneShot(c,level);}
        static JourneySound live;
        // Contact sounds that belong to a frame inside a take rather than to its start.
        public static void Play(string key,float level=1){if(live)live.Cue(key,level);}
        public void SetMute(bool value){
            Muted=value;AudioListener.volume=value?0:1;
            if(!qaProfile){PlayerPrefs.SetInt("humanistic-remake.mute",value?1:0);PlayerPrefs.Save();}
        }
        public void Toggle()=>SetMute(!Muted);
        void Stage(string n)
        {
            string room=story.Current?.room;
            string ambience=room=="garden"?"GardenWater":room=="teaRoom"||room=="salon"||room=="londonCoffee"?"ReadingRoom":room=="milan"||room=="seattle"?"CoffeeRoom":null;
            var clip=ambience!=null?Clip(ambience):null;
            if(bed.clip!=clip){bed.Stop();bed.clip=clip;if(clip)bed.Play();}
            if(n=="milanRunning" && !pump.isPlaying){pump.clip=Clip("PumpMotor");if(pump.clip)pump.Play();}
            if(n!="milanRunning" && pump.isPlaying)pump.Stop();
            modelReady=false;stepDistance=0;
        }
        void Pan(bool raised)=>Cue(raised?"DryLeaves":"WoodContact",raised?.34f:.29f);
        void Touch(string id)
        {
            switch(id){
                case "divideSencha":Cue("TwoBowls");break;
                case "steepSencha":case "decant":case "pourCoffee":case "addHotWater":case "addWater":case "returnLiquor":Cue("PourWater",.83f);break;
                case "addSenchaLeaf":case "pinchTip":case "coverLeaves":case "chargePan":case "removePinch":case "doseGrounds":Cue("DryLeaves");break;
                case "lowStool":case "clearStool":case "braceLoad":Cue("MoveStool");break;
                case "readVerse":case "readTeaBook":case "sketchSeats":case "drawGathering":case "shareSheet":case "readAlone":case "submitReply":case "salonLayPaper":case "readMenu":Cue("TurnPaper");break;
                case "grindBeans":Cue("HandMill");break;
                case "startPump":case "stopPump":Cue("GroupLock",.85f);break;
                case "salonSetCup":case "bringSenchaTray":case "passNext":case "poetBowl":case "layCup":case "takeOpenCup":case "carryToSeat":case "carryToDesk":Cue("KilnBowl",.7f);break;
                case "offerCup":case "sealJar":case "keepBowl":case "deliverJar":case "deliverBasket":Cue("WoodContact",.6f);break;
            }
        }
        void Update()
        {
            if(Keyboard.current?.mKey.wasPressedThisFrame==true && !story.TextFocus)Toggle();
            if(story.State==null||story.Busy||story.Current?.shot!="wide"||!Camera.main)return;
            var pos=Camera.main.transform.position;
            if(modelReady && Keyboard.current!=null){
                var keys=Keyboard.current;
                if(keys.wKey.isPressed||keys.aKey.isPressed||keys.sKey.isPressed||keys.dKey.isPressed)
                    stepDistance+=Mathf.Min(Vector3.Distance(pos,lastStep),.12f);
                if(stepDistance>.67f){Cue("Footstep"+(1+stepIndex++%4),.57f);stepDistance=0;}
            }
            lastStep=pos;modelReady=true;
        }
        void OnDestroy(){if(story){story.NodeChanged-=Stage;story.ActionStarted-=Touch;story.PanPoseChanged-=Pan;}}
    }
}

