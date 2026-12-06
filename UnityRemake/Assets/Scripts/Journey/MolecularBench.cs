using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // The x/y coordinates and bond orders preserve the structural drawing at the locked baseline.
    public sealed partial class MolecularBench : MonoBehaviour
    {
        static readonly Vector2[] Points = {
            new(130.8f,78.2f),new(177.8f,104.3f),new(177.8f,156.6f),new(130.8f,182.6f),
            new(86.4f,156.6f),new(86.4f,104.3f),new(227.4f,88.6f),new(257.5f,130.5f),
            new(227.4f,172),new(130.8f,25.2f),new(42,182.7f),new(42,78.8f),new(130.8f,234.4f),new(243.1f,39)};
        static readonly int[,] Bonds={{0,1,1},{1,2,2},{2,3,1},{3,4,1},{4,5,1},{5,0,1},{1,6,1},{6,7,1},{7,8,2},{8,2,1},{0,9,2},{4,10,2},{5,11,1},{3,12,1},{6,13,1}};
        readonly Dictionary<string,Material> palette=new();
        Font labels;
        Material lettering;
        void RefreshLetterpress(Font changed)
        {
            if(changed==labels && lettering)lettering.mainTexture=labels.material.mainTexture;
        }
        Transform structure, guide, signals, adenosine, caffeine, backdrop;
        string currentShot, lastLigand;
        Material Surface(string hex, float metallic=0)
        {
            if(palette.TryGetValue(hex,out var found))return found;
            ColorUtility.TryParseHtmlString("#"+hex,out var colour);
            var mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));
            mat.name=hex;mat.color=colour;mat.SetFloat("_Smoothness",.49f);mat.SetFloat("_Metallic",metallic);
            palette.Add(hex,mat);return mat;
        }
        Transform Item(string name,PrimitiveType kind,Transform parent,Vector3 position,Vector3 size,string hex)
        {
            var o=GameObject.CreatePrimitive(kind);o.name=name;o.transform.SetParent(parent,false);
            o.transform.localPosition=position;o.transform.localScale=size;
            o.GetComponent<Renderer>().sharedMaterial=Surface(hex);
            Destroy(o.GetComponent<Collider>());return o.transform;
        }
        Transform Group(string n,Transform parent)
        {var t=new GameObject(n).transform;t.SetParent(parent,false);return t;}
        void Leg(Transform parent,Vector3 a,Vector3 b,float radius,string colour)
        {
            var t=Item("Bond",PrimitiveType.Cylinder,parent,(a+b)*.5f,new Vector3(radius,(b-a).magnitude*.5f,radius),colour);
            t.localRotation=Quaternion.FromToRotation(Vector3.up,b-a);
        }
        void Label(Transform parent,string text,Vector3 pos,float size)
        {
            var t=Group(text,parent);t.localPosition=pos;
            var label=t.gameObject.AddComponent<TextMesh>();label.text=text;label.anchor=TextAnchor.MiddleCenter;
            label.characterSize=size;label.fontSize=54;label.color=new Color(.99f,.96f,.85f);
            if(labels!=null){label.font=labels;t.GetComponent<Renderer>().sharedMaterial=lettering;}
        }
        Transform Structure(string n,bool tracing)
        {
            var root=Group(n,transform);
            Vector3 P(int i)=>new((Points[i].x-148)/127,(130-Points[i].y)/127,0);
            for(int i=0;i<Bonds.GetLength(0);i++)
            {
                int a=Bonds[i,0],b=Bonds[i,1];bool doubled=Bonds[i,2]==2;
                Vector3 axis=(P(b)-P(a)).normalized, offset=new(-axis.y*.026f,axis.x*.026f,0);
                Leg(root,P(a)+(doubled?offset:Vector3.zero),P(b)+(doubled?offset:Vector3.zero),tracing?.022f:.032f,tracing?"57A28E":"AB9F89");
                if(doubled)Leg(root,P(a)-offset,P(b)-offset,tracing?.022f:.032f,tracing?"57A28E":"AB9F89");
            }
            const string elements="CCCNCNNCNOOCCC";
            for(int i=0;i<Points.Length;i++)
            {
                char e=elements[i];
                string color=tracing?"539D89":e=='N'?"528DAC":e=='O'?"B95D47":"665F50";
                var atom=Item(e.ToString()+i,PrimitiveType.Sphere,root,P(i),Vector3.one*(tracing?.068f:.113f),color);
                if(!tracing && (e=='O' || e=='N')) AddTarget(atom,e=='O'?"touchO":"touchN",.7f);
                if(!tracing && e!='C')Label(root,e.ToString(),P(i)+Vector3.back*.068f,.018f);
            }
            return root;
        }
        public void Build()
        {
            labels=Resources.Load<Font>("Typography/JourneyArchive");
            if(labels==null)labels=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            lettering=new Material(Resources.Load<Shader>("WorldLetterpress"));
            RefreshLetterpress(labels);Font.textureRebuilt+=RefreshLetterpress;
            structure=Structure("Caffeine",false);guide=Structure("Reference tracing",true);
            guide.localPosition=Vector3.forward*.082f;
            backdrop=Item("Observation plate",PrimitiveType.Cube,transform,new Vector3(0,0,.26f),new Vector3(3.9f,2.6f,.12f),"354B48");
            signals=Group("Receptor teaching diagram",transform);
            for(int i=0;i<26;i++)
            {
                float t=(i/25f)*Mathf.PI*1.65f + .22f*Mathf.PI;
                float t2=((i+1)/25f)*Mathf.PI*1.65f+.22f*Mathf.PI;
                Leg(signals,new Vector3(Mathf.Cos(t),Mathf.Sin(t),0)*.29f,new Vector3(Mathf.Cos(t2),Mathf.Sin(t2),0)*.29f,.036f,"B99B70");
            }
            adenosine=Item("Adenosine",PrimitiveType.Sphere,signals,new Vector3(-.78f,.27f,0),new Vector3(.27f,.27f,.13f),"38867A");
            caffeine=Item("Caffeine",PrimitiveType.Sphere,signals,new Vector3(.78f,.27f,0),new Vector3(.27f,.27f,.13f),"AD6844");
            Label(adenosine,"A",Vector3.back*.63f,.17f);Label(caffeine,"C",Vector3.back*.63f,.17f);
            transform.localPosition=new Vector3(0,1.41f,0);
            BuildCabinetAndBench();
        }
        public void Show(string shot,string id,JourneyRuntime story)
        {
            currentShot=shot;lastLigand=null;
            gameObject.SetActive(!string.IsNullOrEmpty(shot));
            if(!gameObject.activeSelf)return;
            bool signal=shot=="signalBench";
            bool structureShot=shot=="chem"||shot=="molecule";
            structure.gameObject.SetActive(structureShot);guide.gameObject.SetActive(shot=="chem");
            SetApparatus(shot,id);
            signals.gameObject.SetActive(signal);Sync(story);
        }
        public void Sync(JourneyRuntime story)
        {
            if(!gameObject.activeSelf || story?.State==null)return;
            if(interpolating)return;
            PointerInput(story);
            if(interpolating||pointerDown&&dragging)return;
            if(currentShot=="cabinet"){SyncCabinet(story);return;}
            if(currentShot=="dilution")return;
            if(currentShot=="teaBud"){bud.localRotation=Quaternion.Euler(0,story.State.Number("leafAngle"),0)*budFacing;return;}
            if(currentShot=="signalBench")
            {
                string ligand=story.Mark("signalLigand");if(ligand==lastLigand)return;
                lastLigand=ligand;
                adenosine.localPosition=ligand=="adenosine"?Vector3.zero:new Vector3(-.78f,.27f,0);
                caffeine.localPosition=ligand=="caffeine"?Vector3.zero:new Vector3(.78f,.27f,0);
                LightSignal(ligand=="adenosine");
            }
            else
            {
                int a=currentShot=="chem"?story.State.Number("alignment",90):story.State.Number("moleculeAngle");
                structure.localRotation=Quaternion.Euler(0,0,a);
            }
        }
        void OnDestroy(){Font.textureRebuilt-=RefreshLetterpress;if(lettering)Destroy(lettering);foreach(var mat in palette.Values)if(mat!=null)Destroy(mat);}
    }
}
