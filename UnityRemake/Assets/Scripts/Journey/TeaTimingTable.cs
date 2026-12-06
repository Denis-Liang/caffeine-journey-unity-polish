using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;

namespace CaffeineJourney.Remake
{
    // The historical pouring basin is wider than the tasting cup. Use two copies of
    // the small cup for the controlled comparison, including its real baked pick surfaces.
    internal sealed class TeaTimingTable
    {
        readonly Transform study, historicalBasin;
        readonly Transform[] cups=new Transform[2];
        readonly Transform[] liquid=new Transform[2],selected=new Transform[2];
        readonly TextMesh[] cards=new TextMesh[2];
        readonly Material wood,brass,pale,amber,ink;
        readonly LineRenderer ripple;
        readonly Font font;
        readonly Vector3 front;
        JourneyRuntime story;
        bool? chinese;

        public TeaTimingTable(HistoricalStage stage)
        {
            historicalBasin=stage.ObjectNamed("InfusionA");
            cups[1]=stage.ObjectNamed("InfusionB");
            cups[0]=Object.Instantiate(cups[1].gameObject,cups[1].parent).transform;
            cups[0].name="Short infusion tasting cup";
            cups[0].position=historicalBasin.position;
            study=new GameObject("Tea contact-time comparison").transform;
            study.SetParent(stage.transform,false);
            front=-stage.transform.forward;
            wood=Lit("Lacquered sample ticket",new Color(.082f,.11f,.095f),.3f);
            brass=Lit("Selected sample brass",new Color(.84f,.59f,.22f),.55f);
            pale=Lit("Short infusion",new Color(.51f,.32f,.105f),.86f);
            amber=Lit("Long infusion",new Color(.38f,.214f,.069f),.86f);
            font=Resources.Load<Font>("Typography/JourneyArchive");
            ink=new Material(Resources.Load<Shader>("WorldLetterpress"));
            Atlas(font);Font.textureRebuilt+=Atlas;
            for(int i=0;i<2;i++)BuildSample(stage.transform,i);
            ripple=new GameObject("Sample surface ring").AddComponent<LineRenderer>();
            ripple.transform.SetParent(study,false);ripple.useWorldSpace=true;ripple.loop=true;
            ripple.positionCount=48;ripple.sharedMaterial=brass;ripple.widthMultiplier=.0013f;
            ripple.shadowCastingMode=ShadowCastingMode.Off;ripple.enabled=false;
        }
        static Material Lit(string name,Color colour,float smooth)
        {
            var m=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=name,color=colour};
            m.SetFloat("_Smoothness",smooth);return m;
        }
        void Atlas(Font changed){if(changed==font && font && ink)ink.mainTexture=font.material.mainTexture;}
        static Transform Solid(Transform parent,string name,PrimitiveType kind,Material mat,Vector3 size)
        {
            var g=GameObject.CreatePrimitive(kind);g.name=name;g.transform.SetParent(parent,false);
            g.transform.localScale=size;g.GetComponent<Renderer>().sharedMaterial=mat;
            var collider=g.GetComponent<Collider>();collider.enabled=false;Object.Destroy(collider);return g.transform;
        }
        void BuildSample(Transform stage,int i)
        {
            var cup=cups[i];
            // Both objects use the same glazed-shell profile and FBX basis. The picking
            // point sits above the same liquid height in each cup, in room metres.
            var foot=cup.position;
            var top=stage.up;
            var liquidTop=foot+top*.053f;
            liquid[i]=Solid(study,"Tea surface "+i,PrimitiveType.Cylinder,i==0?pale:amber,new Vector3(.087f,.0007f,.087f));
            liquid[i].position=liquidTop;
            var ticket=new GameObject("Sample card "+(i+1)).transform;ticket.SetParent(study,false);
            // Keep each caption between its sample and the visitor. The merchant's
            // bound ledger occupies the far edge of the long-steep sample.
            ticket.position=foot+front*.103f+top*.020f;
            ticket.rotation=Quaternion.LookRotation(-front-top*.9f,top);
            Solid(ticket,"Lacquer ground",PrimitiveType.Cube,wood,new Vector3(.163f,.051f,.005f));
            var baseFoot=Solid(study,"Ticket foot",PrimitiveType.Cube,wood,new Vector3(.143f,.004f,.027f));
            var lowerEdge=ticket.TransformPoint(Vector3.down*.0255f);
            baseFoot.position=lowerEdge+top*(Vector3.Dot(foot-lowerEdge,top)+.002f);
            baseFoot.rotation=Quaternion.LookRotation(-front,top);
            selected[i]=Solid(ticket,"Observation mark",PrimitiveType.Cube,brass,new Vector3(.143f,.0032f,.0014f));
            selected[i].localPosition=new Vector3(0,-.021f,-.0035f);
            var text=new GameObject("Contact time").transform;text.SetParent(ticket,false);
            text.localPosition=Vector3.back*.0036f;
            cards[i]=text.gameObject.AddComponent<TextMesh>();cards[i].anchor=TextAnchor.MiddleCenter;
            cards[i].alignment=TextAlignment.Center;cards[i].font=font;cards[i].fontSize=52;
            cards[i].characterSize=1;cards[i].color=new Color(1,.97f,.81f);
            var renderer=text.GetComponent<MeshRenderer>();renderer.sharedMaterial=ink;renderer.shadowCastingMode=ShadowCastingMode.Off;
        }
        public Transform Vessel(string key)
        {
            if(!study.gameObject.activeSelf)return null;
            return key=="InfusionA"?cups[0]:key=="InfusionB"?cups[1]:null;
        }
        public bool TicketHit(string key,Ray ray)
        {
            if(!study.gameObject.activeSelf || (key!="InfusionA" && key!="InfusionB"))return false;
            var ticket=cards[key=="InfusionA"?0:1].transform.parent;
            if(!new Plane(-ticket.forward,ticket.position).Raycast(ray,out float distance))return false;
            var local=ticket.InverseTransformPoint(ray.GetPoint(distance));
            return Mathf.Abs(local.x)<=.0815f && Mathf.Abs(local.y)<=.0255f;
        }
        public void Show(JourneyRuntime runtime,bool visible)
        {
            story=runtime;study.gameObject.SetActive(visible);
            cups[0].gameObject.SetActive(visible);historicalBasin.gameObject.SetActive(!visible);
            if(!visible)return;
            string sample=story.Mark("teaCompareTime");
            Select(sample=="short"?0:sample=="long"?1:-1);UpdateLanguage();
        }
        void Select(int i){for(int j=0;j<2;j++)selected[j].gameObject.SetActive(j==i);}
        public void UpdateLanguage()
        {
            if(story==null || !study.gameObject.activeSelf || chinese==story.Chinese)return;
            chinese=story.Chinese;
            for(int i=0;i<2;i++)
            {
                var card=cards[i];
                card.text=i==0?story.Lang("A   Short steep","A   短时浸泡"):story.Lang("B   Long steep","B   长时浸泡");
                font.RequestCharactersInTexture(card.text,card.fontSize);
                var box=card.GetComponent<MeshRenderer>().localBounds.size;
                float scale=box.x>.001f && box.y>.001f?Mathf.Min(.142f/box.x,.026f/box.y):.004f;
                card.transform.localScale=Vector3.one*scale;
            }
            Atlas(font);
        }
        public bool View(out Vector3 eye,out Vector3 look)
        {
            eye=look=Vector3.zero;if(!study.gameObject.activeSelf)return false;
            var middle=(cups[0].position+cups[1].position)*.5f;
            look=middle+Vector3.up*.035f;
            eye=middle+front*.55f+Vector3.up*.46f;return true;
        }
        public IEnumerator Observe(int sample)
        {
            Select(sample);ripple.enabled=true;
            var point=liquid[sample].position+Vector3.up*.0012f;
            float elapsed=0;
            while(elapsed<.58f)
            {
                if(!story.Paused)elapsed+=Time.deltaTime;
                float radius=Mathf.Lerp(.005f,.041f,Mathf.Clamp01(elapsed/.58f));
                for(int j=0;j<ripple.positionCount;j++)
                {
                    float a=2*Mathf.PI*j/ripple.positionCount;
                    ripple.SetPosition(j,point+new Vector3(Mathf.Cos(a)*radius,0,Mathf.Sin(a)*radius));
                }
                yield return null;
            }
            ripple.enabled=false;
        }
        public void Dispose()
        {
            Font.textureRebuilt-=Atlas;
            foreach(var m in new[]{wood,brass,pale,amber,ink})if(m)Object.Destroy(m);
        }
    }
}
