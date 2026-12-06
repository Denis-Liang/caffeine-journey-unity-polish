using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // Speech follows the written line. Body actors retain their authored neck and primary eye targets.
    [DefaultExecutionOrder(31500)]
    public sealed class FacialPerformance : MonoBehaviour
    {
        [SerializeField] string identity;
        [SerializeField] SkinnedMeshRenderer face;
        [SerializeField] SkinnedMeshRenderer[] lids;
        [SerializeField] Transform[] eyes;
        int[] expression,blinkShape;
        static readonly string[] Names={"Jaw","Round","Spread","Warm","Consider","Concentrate"};
        static Dictionary<uint,string> phrases;
        JourneyRuntime story;
        string node="",cue="",stateName="rest";
        bool language,isSpeaker,hasSpeaker;
        float elapsed,untilCue,blinkTime,nextBlink,saccadeTime,nextSaccade;
        float speakerPace,afterPause;
        int cueIndex=-1;
        char phoneme;
        Vector2 oldAim,newAim;
        Quaternion[] lastEye,baseEye;
        readonly float[] values=new float[6];
        float lidWeight;
        internal string Identity=>identity;
        internal Transform EyeL=>eyes[0];
        internal Transform EyeR=>eyes[1];
        internal float JawWeight=>expression[0]>=0?face.GetBlendShapeWeight(expression[0]):0;
        System.Random timing;
        Style style;

        readonly struct Style
        {
            public readonly float pace,voice,warm,thought,focus,eyeOpen;
            public Style(float pace,float voice,float warm,float thought,float focus,float eyeOpen)
            {this.pace=pace;this.voice=voice;this.warm=warm;this.thought=thought;this.focus=focus;this.eyeOpen=eyeOpen;}
        }
        static Style Cast(string id)=>id switch
        {
            "TeaInnHost"=>new Style(.95f,.74f,.46f,.39f,.39f,29),
            "KyoSeller"=>new Style(.84f,.73f,.31f,.43f,.48f,21),
            "KyoPoet"=>new Style(.90f,.80f,.31f,.65f,.41f,29),
            "KyoPorter"=>new Style(1.06f,1.02f,.23f,.28f,.63f,22),
            "JiangnanPorter"=>new Style(1.08f,.96f,.32f,.27f,.48f,25),
            "AHe"=>new Style(1.08f,.87f,.53f,.45f,.59f,34),
            "JiangnanMaker"=>new Style(.84f,.83f,.22f,.34f,.70f,18),
            "HuishanPainter"=>new Style(.87f,.76f,.32f,.62f,.58f,25),
            "LondonKeeper"=>new Style(1.01f,1.01f,.32f,.39f,.59f,27),
            "LondonReader"=>new Style(.91f,.89f,.23f,.69f,.62f,27),
            "LondonCompanion"=>new Style(.91f,.74f,.33f,.68f,.58f,22),
            "MilanBarista"=>new Style(1.03f,.89f,.30f,.40f,.77f,30),
            "SeattleBarista"=>new Style(1.13f,.88f,.66f,.42f,.50f,38),
            "SeattleGuest"=>new Style(.95f,.79f,.55f,.67f,.42f,31),
            _=>new Style(.95f,.79f,.18f,.40f,.54f,25)
        };
        public void Configure(string id,SkinnedMeshRenderer skin,SkinnedMeshRenderer[] eyelids,Transform left,Transform right)
        {
            identity=id;face=skin;lids=eyelids;eyes=new[]{left,right};
        }
        static int Lookup(Mesh m,string name)
        {
            if(m)for(int i=0;i<m.blendShapeCount;i++)
            {
                string key=m.GetBlendShapeName(i);
                if(key==name||key.EndsWith("."+name,StringComparison.Ordinal))return i;
            }
            return -1;
        }
        static uint Hash(string text)
        {
            unchecked{uint h=2166136261;foreach(char c in text)h=(h^c)*16777619;return h;}
        }
        static void LoadPhrases()
        {
            if(phrases!=null)return;
            phrases=new Dictionary<uint,string>();
            var text=Resources.Load<TextAsset>("FacialPhrasing");
            if(!text)return;
            foreach(var row in text.text.Split('\n'))
            {
                int tab=row.IndexOf('\t');
                if(tab>0)phrases[Convert.ToUInt32(row.Substring(0,tab),16)]=row.Substring(tab+1).TrimEnd('\r');
            }
        }
        void Awake()
        {
            if(!face||!face.sharedMesh){enabled=false;return;}
            LoadPhrases();
            style=Cast(identity);
            timing=new System.Random((int)(Hash(identity)&0x7fffffff));
            expression=Names.Select(n=>Lookup(face.sharedMesh,n)).ToArray();
            blinkShape=lids.Select(l=>Lookup(l.sharedMesh,"Blink")).ToArray();
            baseEye=new Quaternion[eyes.Length];lastEye=new Quaternion[eyes.Length];
            nextBlink=1.1f+RandomValue()*2.9f;blinkTime=20;
            nextSaccade=.22f+RandomValue()*.77f;
        }
        void OnEnable(){node="";elapsed=0;cueIndex=-1;}
        float RandomValue()=>(float)timing.NextDouble();
        static string Speaker(Beat beat,StoryProgress progress)
        {
            string s=beat.speaker?.FirstOrDefault(v=>JourneyGraph.Matches(v.when,progress))?.en??"";
            if(s.StartsWith("Roadside tea seller"))return "KyoSeller";
            if(s.StartsWith("A-He"))return "AHe";
            if(s.StartsWith("Tea maker"))return "JiangnanMaker";
            if(s=="Tea merchant")return "TeaInnHost";
            if(s=="Porter"||s=="Guest by the door")return "JiangnanPorter";
            if(s=="Carrier")return "KyoPorter";
            if(s=="Poet")return "KyoPoet";
            if(s.StartsWith("Host of the gathering")||s.StartsWith("Companion at the inkstone"))return "HuishanPainter";
            if(s.StartsWith("Coffee keeper"))return "LondonKeeper";
            if(s.StartsWith("Reader at Button")||beat.id=="londonReadShared")return "LondonReader";
            if(s.StartsWith("Milan")&&beat.id!="milanArrival"&&beat.id!="milanDose")return "MilanBarista";
            if(s.StartsWith("Seattle")&&s.Contains("barista"))return "SeattleBarista";
            if(beat.id=="seattleStay")return "SeattleGuest";
            return "";
        }
        void StartBeat()
        {
            node=story.CurrentNodeId;language=story.Chinese;elapsed=0;cueIndex=-1;phoneme=' ';
            string speaker=Speaker(story.Current,story.State);
            hasSpeaker=speaker.Length>0;isSpeaker=identity==speaker;
            speakerPace=Cast(speaker).pace;afterPause=8;
            string line=story.Read(story.Current.line).Trim();
            cue=phrases.TryGetValue(Hash(line),out var score)?score:"";
            untilCue=.12f+(isSpeaker?.25f:.45f)*RandomValue();
            nextSaccade=Mathf.Min(nextSaccade,.32f);
        }
        static float Duration(char c)=>c switch
        {
            'Q'=>.46f,'P'=>.36f,'p'=>.25f,' '=>.055f,
            'b'=>.070f,'s'=>.076f,'f'=>.082f,'w'=>.082f,'n'=>.085f,_=>.144f
        };
        static Vector3 Mouth(char c)=>c switch
        {
            'a'=>new Vector3(.86f,.07f,.10f),'e'=>new Vector3(.50f,.04f,.45f),
            'i'=>new Vector3(.27f,0,.82f),'o'=>new Vector3(.62f,.71f,0),
            'u'=>new Vector3(.30f,.92f,0),'w'=>new Vector3(.14f,.68f,0),
            's'=>new Vector3(.11f,0,.49f),'f'=>new Vector3(.09f,.08f,.23f),
            'n'=>new Vector3(.24f,.02f,.16f),_=>Vector3.zero
        };
        void LateUpdate()
        {
            if(!story)story=FindFirstObjectByType<JourneyRuntime>();
            if(!story||story.Current==null||story.State==null)return;
            if(node!=story.CurrentNodeId||language!=story.Chinese)StartBeat();
            if(story.Overlay)return;
            float dt=Time.deltaTime;
            elapsed+=dt;afterPause+=dt;
            bool working=story.InSequence||story.PanRaised;
            if(working){cueIndex=cue.Length;phoneme=' ';}
            bool speaking=isSpeaker&&!working&&cueIndex<cue.Length;
            if(hasSpeaker&&!working&&cueIndex<cue.Length)
            {
                untilCue-=dt;
                while(untilCue<=0 && cueIndex<cue.Length)
                {
                    cueIndex++;
                    phoneme=cueIndex<cue.Length?cue[cueIndex]:' ';
                    untilCue+=Duration(phoneme)*(1+.12f*RandomValue())/speakerPace;
                    if(phoneme=='p'||phoneme=='P'||phoneme=='Q')
                    {
                        afterPause=0;
                        nextSaccade=Mathf.Min(nextSaccade,.14f+RandomValue()*.35f);
                    }
                }
            }
            bool listening=!working&&!isSpeaker&&hasSpeaker;
            stateName=working?"concentrate":speaking?"speak":listening?"listen":hasSpeaker?"await":"observe";
            var mouth=speaking?Mouth(phoneme):Vector3.zero;
            float approach=1-Mathf.Exp(-dt*23);
            float inflection=.78f+.22f*Mathf.Sin(.71f*cueIndex+.18f*elapsed);
            Set(0,mouth.x*style.voice*inflection,approach);
            Set(1,mouth.y*style.voice,approach);Set(2,mouth.z*style.voice,approach);
            bool inviting=node=="afterSip"||node=="seattleArrival"||node=="salonArrival"||node=="gardenArrival"||node=="seattleStay";
            float emphasis=speaking?Mathf.Exp(-Mathf.Repeat(elapsed*style.pace+.32f,2.55f)*1.4f):0;
            // The listener takes up the end of a clause with the brow, then releases.
            // The mouth remains sealed while the other person talks.
            float acknowledgement=listening?afterPause*5.1f*Mathf.Exp(-afterPause*2.8f):0;
            float settle=1-Mathf.Exp(-dt*4);
            Set(3,style.warm*(working?.07f:inviting?.75f:listening?.50f:.24f)+.10f*emphasis+.13f*acknowledgement,settle);
            Set(4,style.thought*(working?.05f:listening?.34f:.14f)+emphasis*.32f+.31f*acknowledgement,settle);
            Set(5,style.focus*(working?.92f:!hasSpeaker?.50f:.10f),settle);
            UpdateEyes(dt,working,listening);
            Trace();
        }
        void Set(int i,float value,float blend)
        {
            values[i]=Mathf.Lerp(values[i],value,blend);
            if(expression[i]>=0)face.SetBlendShapeWeight(expression[i],values[i]*100);
        }
        void UpdateEyes(float dt,bool working,bool listening)
        {
            nextBlink-=dt;blinkTime+=dt;
            if(nextBlink<=0)
            {
                blinkTime=0;nextBlink=(working?3.1f:2.24f)+(working?3.65f:2.9f)*RandomValue();
            }
            float blink=blinkTime<.072f?Mathf.SmoothStep(0,1,blinkTime/.072f):
                1-Mathf.SmoothStep(0,1,(blinkTime-.072f)/.131f);
            lidWeight=Mathf.Lerp(-style.eyeOpen+(working?23:listening?3:7),100,blink);
            for(int i=0;i<lids.Length;i++)if(blinkShape[i]>=0)lids[i].SetBlendShapeWeight(blinkShape[i],lidWeight);
            nextSaccade-=dt;saccadeTime+=dt;
            if(nextSaccade<=0)
            {
                oldAim=Vector2.Lerp(oldAim,newAim,Mathf.Clamp01(saccadeTime/.094f));saccadeTime=0;
                float range=working?1.8f:listening?4.4f:3.0f;
                newAim=new Vector2((RandomValue()-.50f)*2*range,(RandomValue()-.52f)*range);
                nextSaccade=(working?1.16f:.67f)+RandomValue()*(working?1.9f:1.5f);
            }
            var gaze=Vector2.Lerp(oldAim,newAim,Mathf.SmoothStep(0,1,saccadeTime/.094f));
            if(eyes.Length<2||!eyes[0]||!eyes[1])return;
            Vector3 across=(eyes[0].position-eyes[1].position).normalized;
            Quaternion offset=Quaternion.AngleAxis(gaze.x,Vector3.up)*Quaternion.AngleAxis(gaze.y,across);
            for(int i=0;i<eyes.Length;i++)
            {
                var eye=eyes[i];var before=eye.localRotation;
                // If the pose graph writes the bone this frame, layer on that fresh result.
                // Otherwise undo exactly the offset installed on the last frame before continuing.
                if(Mathf.Abs(Quaternion.Dot(before,lastEye[i]))>.9999999f)before=baseEye[i];
                baseEye[i]=before;eye.localRotation=before;
                eye.rotation=offset*eye.rotation;lastEye[i]=eye.localRotation;
            }
        }
        void OnDisable()
        {
            if(lastEye!=null)for(int i=0;i<eyes.Length;i++)
                if(eyes[i]&&Mathf.Abs(Quaternion.Dot(eyes[i].localRotation,lastEye[i]))>.9999999f)eyes[i].localRotation=baseEye[i];
            CloseTrace();
        }
        System.IO.StreamWriter writer;
        float nextTrace;
        static string traceRoot;
        static bool checkedTrace;
        void Trace()
        {
            if(!checkedTrace)
            {
                var args=Environment.GetCommandLineArgs();int at=Array.IndexOf(args,"-journey-facial-report");
                if(at>=0&&at+1<args.Length)traceRoot=args[at+1];
                checkedTrace=true;
            }
            if(string.IsNullOrEmpty(traceRoot)||Time.unscaledTime<nextTrace)return;
            nextTrace=Time.unscaledTime+.065f;
            if(writer==null)
            {
                System.IO.Directory.CreateDirectory(traceRoot);
                string path=System.IO.Path.Combine(traceRoot,identity+"-"+GetInstanceID()+".tsv");
                bool existing=System.IO.File.Exists(path);
                writer=new System.IO.StreamWriter(path,true){AutoFlush=true};
                if(!existing)writer.WriteLine("frame\tnode\trole\tacting\tseconds\tcue\tjaw\tround\tspread\twarm\tconsider\tfocus\tlid");
            }
            writer.WriteLine(FormattableString.Invariant($"{Time.frameCount}\t{node}\t{identity}\t{stateName}\t{elapsed:F3}\t{phoneme}\t{values[0]:F3}\t{values[1]:F3}\t{values[2]:F3}\t{values[3]:F3}\t{values[4]:F3}\t{values[5]:F3}\t{lidWeight:F1}"));
        }
        void CloseTrace(){writer?.Dispose();writer=null;}
        void OnDestroy()=>CloseTrace();
    }
}
