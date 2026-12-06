using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;

namespace CaffeineJourney.Remake
{
    public sealed partial class MolecularBench
    {
        readonly Dictionary<Collider, string> targets = new();
        readonly Dictionary<string, Material> museumMaterials = new();
        readonly List<Renderer> signalLamps = new();
        readonly string[] cases = { "tea", "print", "city" };
        Transform instrumentCase, dilution, cabinet, glassA, glassB, fillA, fillB, comparisonSurface, jug, pitcherTip, bud, archiveRoom;
        Transform[] pedestals;
        Transform inkRoll, senchaBowl, cupSet, sleeve, printSheet;
        Material inkDrawing;
        Texture2D springInk, friendsInk;
        LineRenderer stream;
        string gesture = "", lastOrder, displayedBeat, lastCase = "", lastRequest, lastInk = "";
        float amountA, amountB, angleAtDown;
        Vector2 down;
        bool interpolating, dragging, pointerDown;
        Camera lens;
        const int PickLayer = 2; // Explicit query includes Ignore Raycast; these proxies never block walking.
        const float glassFloor = .033f;
        readonly Vector3 jugRest = new(.75f,.13f,0);
        readonly Vector3 budRest = new(-.02f,-1.93f,-.06f);
        readonly Quaternion budFacing = Quaternion.Euler(0,55,0);

        void AddTarget(Transform subject,string operation,float radius)
        {
            var proxy=Group("Interact "+operation,subject);
            proxy.gameObject.layer=PickLayer;
            var c=proxy.gameObject.AddComponent<SphereCollider>();
            c.isTrigger=true;c.radius=radius;
            targets[c]=operation;
        }
        Transform Model(string asset,Transform parent,Vector3 position)
        {
            var prefab=Resources.Load<GameObject>("Science/"+asset);
            if(prefab==null)throw new InvalidOperationException("Missing authored science asset "+asset);
            // FBX may put a basis rotation/centimetre scale on its root. Keep all sockets,
            // liquid levels and pick volumes in the stage's metre-space placement frame.
            var mount=Group(asset,parent);mount.localPosition=position;
            // Blender desktop artwork is viewed from -Y. The verified Unity import places
            // the jug's +X lip at -X and the engraved front towards +Z; face the player.
            var visibleBasis=Group("Blender display orientation",mount);
            visibleBasis.localRotation=Quaternion.Euler(0,180,0);
            var instance=Instantiate(prefab,visibleBasis,false);
            instance.name="Authored surfaces";
            foreach(var renderer in instance.GetComponentsInChildren<MeshRenderer>()){
                var materials=renderer.sharedMaterials;
                for(int i=0;i<materials.Length;i++)if(materials[i]!=null)
                    materials[i]=ArtworkMaterial(materials[i].name.Split(' ')[0]);
                renderer.sharedMaterials=materials;
            }
            return mount;
        }
        Material ArtworkMaterial(string name)
        {
            if (museumMaterials.TryGetValue(name, out var finish)) return finish;
            if(name=="StudyCloth"||name=="StudyWood"||name=="Terrazzo"||name=="BarGlaze"){
                if(palette.TryGetValue(name,out var existing))return existing;
                var dressed=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=name};
                dressed.mainTexture=Resources.Load<Texture2D>("StudySurfaces/"+name);
                dressed.SetFloat("_Smoothness",name=="BarGlaze"?.61f:name=="StudyCloth"?.16f:.42f);
                palette.Add(name,dressed);return dressed;
            }
            string hex=name switch{
                "EbonizedOak"=>"38271E","CutWalnut"=>"6F4931","WarmBronze"=>"AA8150","BurnishedEdge"=>"D8BA7C",
                "EnamelSlate"=>"28413D","IncisedLine"=>"426059","BiscuitPorcelain"=>"E1D4B5","CeladonGlaze"=>"6E9183",
                "UnglazedFoot"=>"A77C55","CoffeeSteel"=>"B4C4C1","Glass"=>"C5E0D8","LinenPaper"=>"D6C8A6",
                "InkUmber"=>"584836","Vermilion"=>"943E2D","CardFibre"=>"AE855A","WetGrounds"=>"43281D","InkPrint"=>"FFFFFF",
                "MatureLeaf"=>"789763","LeafReverse"=>"859F73","BudLight"=>"9BB87C","LeafVein"=>"98A973",
                "TeaPetiole"=>"8B9960","BudDown"=>"BFC6A1","StudyGrout"=>"343D36","StudyBrass"=>"977F4F",_=>"8C877B"
            };
            bool metal=name=="WarmBronze"||name=="BurnishedEdge"||name=="CoffeeSteel"||name=="StudyBrass";
            var mat=Surface(hex,metal?.68f:0);
            if(name=="Glass" && mat.renderQueue!=(int)RenderQueue.Transparent){
                mat.SetFloat("_Surface",1);mat.SetFloat("_Blend",0);mat.SetFloat("_ZWrite",0);
                mat.SetFloat("_SrcBlend",(float)BlendMode.SrcAlpha);
                mat.SetFloat("_DstBlend",(float)BlendMode.OneMinusSrcAlpha);
                mat.SetFloat("_Smoothness",.91f);
                mat.SetOverrideTag("RenderType","Transparent");mat.renderQueue=(int)RenderQueue.Transparent;
                mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                // The drinking glass has both an inner and outer wall. Keep the four
                // transmissive surfaces faint enough for the underlying dark coffee to read.
                Color colour=mat.color;colour.a=.065f;mat.color=colour;
                mat.SetShaderPassEnabled("ShadowCaster",false);
            }
            return mat;
        }
        void BuildCabinetAndBench()
        {
            lens=Camera.main;
            foreach (var finish in Resources.LoadAll<Material>("MuseumFinishes"))
                museumMaterials[finish.name] = finish;
            archiveRoom=Model("ArchiveStudy",transform,Vector3.down*.46f);
            Model("StudyLibrary",archiveRoom,Vector3.zero);
            instrumentCase=Model("SpecimenFrame",transform,new Vector3(0,0,.265f));
            Model("SpecimenWings",instrumentCase,Vector3.zero);
            Model("ReceptorCarrier",signals,Vector3.zero);
            instrumentCase.localScale=new Vector3(1.16f,1.16f,1.16f);
            bud=Model("TeaBud",transform,budRest);bud.localRotation=budFacing;bud.localScale=Vector3.one*10.8f;
            var detent=Item("Alignment detent",PrimitiveType.Sphere,guide,new Vector3(1.19f,.33f,-.13f),new Vector3(.18f,.18f,.07f),"CBA66E");
            Label(detent,"=",Vector3.back*.65f,.12f);AddTarget(detent,"compare",.71f);
            // A measured reference for the two ligands at the same physical seating position.
            AddTarget(adenosine,"testAdenosine",.65f); AddTarget(caffeine,"testCaffeine",.65f);
            AddTarget(signals,"site",.30f);
            for(int i=0;i<5;i++){
                var lamp=Item("Signal "+(i+1),PrimitiveType.Sphere,signals,new Vector3((i-2)*.125f,-.51f,0),new Vector3(.062f,.062f,.042f),"415653");
                signalLamps.Add(lamp.GetComponent<Renderer>());
            }
            dilution=Group("Equal aliquots",transform);
            dilution.localPosition=new Vector3(0,-.34f,-.09f);
            dilution.localRotation=Quaternion.Euler(-14,0,0);
            Model("MilanCounter",dilution,Vector3.zero);
            Model("MilanServiceRail",dilution,Vector3.zero);
            Model("ComparisonTray",dilution,Vector3.zero);
            glassA=Model("Graduate",dilution,new Vector3(-.63f,.133f,0));
            glassB=Model("Graduate",dilution,new Vector3(.10f,.133f,0));
            foreach(var glass in new[]{glassA,glassB}){
                var target=Group("Graduated barrel",glass);target.localPosition=Vector3.up*.24f;
                AddTarget(target,glass==glassA?"glassA":"glassB",.18f);
            }
            fillA=Item("Control liquid",PrimitiveType.Cylinder,glassA,Vector3.zero,Vector3.one,"28160F");
            fillB=Item("Comparison liquid",PrimitiveType.Cylinder,glassB,Vector3.zero,Vector3.one,"28160F");
            CoffeeSurface(fillA);comparisonSurface=CoffeeSurface(fillB);
            jug=Model("PouringJug",dilution,jugRest);
            var jugGrip=Group("Pitcher grip",jug);jugGrip.localPosition=new Vector3(-.065f,.18f,0);
            AddTarget(jugGrip,"jug",.19f);
            pitcherTip=Group("Lip",jug);pitcherTip.localPosition=new Vector3(.240f,.35f,0);
            Label(dilution,"A",new Vector3(-.63f,.144f,-.34f),.028f);
            Label(dilution,"B",new Vector3(.10f,.144f,-.34f),.028f);
            stream=Group("Visible pour",dilution).gameObject.AddComponent<LineRenderer>();
            stream.useWorldSpace=true;stream.positionCount=9;stream.widthMultiplier=.014f;
            stream.numCapVertices=4;stream.sharedMaterial=Surface("91674C");stream.enabled=false;

            cabinet=Group("The visitor's collection",transform);
            cabinet.localPosition=new Vector3(0,-.27f,-.08f);
            cabinet.localRotation=Quaternion.Euler(-16,0,0);
            Model("CabinetPlinth",cabinet,Vector3.zero);
            var table=Model("CollectionGallery",cabinet,Vector3.zero);
            table.rotation=transform.rotation;
            table.position=transform.TransformPoint(new Vector3(0,-.406f,-.08f));
            pedestals=cases.Select(k=>Group(k,cabinet)).ToArray();
            for(int i=0;i<3;i++){
                var cursor=Group("Case object",pedestals[i]);
                cursor.localPosition=Vector3.up*.18f;AddTarget(cursor,"case."+cases[i],.33f);
            }
            senchaBowl=Model("SenchaBowl",pedestals[0],Vector3.zero);
            inkRoll=Model("SketchRoll",pedestals[0],Vector3.zero);
            inkRoll.localRotation=Quaternion.Euler(-31,0,0);
            inkDrawing=ArtworkMaterial("InkPrint");
            springInk=Resources.Load<Texture2D>("RecordArt/sketch-spring");
            friendsInk=Resources.Load<Texture2D>("RecordArt/sketch-friends");
            printSheet=Model("LondonPapers",pedestals[1],Vector3.zero);
            printSheet.localRotation=Quaternion.Euler(-25,-6,0);
            cupSet=Model("SeattleCup",pedestals[2],Vector3.zero);
            sleeve=Model("SeattleSleeve",pedestals[2],Vector3.zero);
        }
        void SetApparatus(string shot,string id)
        {
            displayedBeat=id;pointerDown=false;dragging=false;gesture="";interpolating=false;
            archiveRoom.gameObject.SetActive(shot!="dilution");
            archiveRoom.localRotation=Quaternion.identity;
            archiveRoom.localPosition=Vector3.down*.66f;
            bool engravings=shot=="molecule"||shot=="chem"||shot=="signalBench";
            structure.localScale=Vector3.one;structure.localPosition=Vector3.zero;
            instrumentCase.localScale=Vector3.one*1.16f;
            bud.gameObject.SetActive(shot=="teaBud");bud.localPosition=budRest;bud.localScale=Vector3.one*10.8f;
            instrumentCase.gameObject.SetActive(engravings);backdrop.gameObject.SetActive(false);
            dilution.gameObject.SetActive(shot=="dilution");cabinet.gameObject.SetActive(shot=="cabinet");
            if(shot=="dilution"){
                amountA=id=="milanBar"?0:1;
                amountB=id=="milanBar"?0:id=="milanSamples"?1:2;
                jug.localPosition=jugRest;jug.localRotation=Quaternion.identity;stream.enabled=false;
                Levels(amountA,amountB);
            }
            if(shot=="cabinet"){lastInk="";lastCase="";lastOrder=null;lastRequest=null;}
        }
        void LightSignal(bool activated)
        {
            foreach(var lamp in signalLamps)lamp.sharedMaterial=Surface(activated?"DFD795":"415653");
        }
        Transform CoffeeSurface(Transform body)
        {
            var top=Item("Free surface",PrimitiveType.Cylinder,body,Vector3.up*.998f,new Vector3(.984f,.004f,.984f),"54301E");
            Surface("54301E").SetFloat("_Smoothness",.85f);Surface("76503B").SetFloat("_Smoothness",.85f);
            var rim=Group("Meniscus highlight",body).gameObject.AddComponent<LineRenderer>();
            rim.useWorldSpace=false;rim.loop=true;rim.positionCount=76;rim.widthMultiplier=.004f;
            rim.sharedMaterial=Surface("946749");
            for(int i=0;i<rim.positionCount;i++){
                float angle=i*Mathf.PI*2/rim.positionCount;
                rim.SetPosition(i,new Vector3(Mathf.Cos(angle)*.489f,1.005f,Mathf.Sin(angle)*.489f));
            }
            return top;
        }
        static void Level(Transform liquid,float volume)
        {
            liquid.gameObject.SetActive(volume>.002f);
            if(volume<=.002f)return;
            float depth=.171f*volume;
            liquid.localPosition=new Vector3(0,glassFloor+depth*.5f,0);
            liquid.localScale=new Vector3(.275f+volume*.005f,depth*.5f,.275f+volume*.005f);
        }
        void Levels(float a,float b)
        {
            Level(fillA,a);Level(fillB,b);
            // The explanatory game quantity is kept constant while only water volume changes.
            fillB.GetComponent<Renderer>().sharedMaterial=Surface(b>1.05f?"4C2E1F":"28160F");
            comparisonSurface.GetComponent<Renderer>().sharedMaterial=Surface(b>1.05f?"76503B":"54301E");
        }
        static bool HasSketch(JourneyRuntime s)=>s.Mark("salonKept")=="true" && (s.Mark("salonSketch")=="friends"||s.Mark("salonSketch")=="spring");
        static bool HasBowl(JourneyRuntime s)=>s.Mark("kyotoComplete")=="true" && (s.Mark("invited")=="poet"||s.Mark("invited")=="porter");
        static bool Owns(JourneyRuntime s,string id)
        {
            if(id=="tea")return HasSketch(s)||HasBowl(s);
            if(id=="print")return s.Mark("londonSubmission")=="pending"&&s.Mark("europeObject")=="issueAndSlip";
            var use=s.Mark("cityUse");
            return (use=="meet"||use=="work"||use=="commute")&&s.Mark("coffeeObject")==(use=="commute"?"citySleeve":"cityCup");
        }
        void SyncCabinet(JourneyRuntime s)
        {
            string order=s.Mark("objectOrder"),selection=s.Mark("selectedObject");
            if(order!=lastOrder||selection!=lastRequest){
                lastRequest=selection;
                var sorted=order.Split(',').Concat(cases).Where(k=>Array.IndexOf(cases,k)>=0).Distinct().ToArray();
                if(!Owns(s,selection)||Array.IndexOf(cases,selection)<0)
                    selection=sorted.FirstOrDefault(k=>Owns(s,k))??"";
                for(int i=0;i<sorted.Length;i++){
                    var p=pedestals[Array.IndexOf(cases,sorted[i])];
                    p.localPosition=new Vector3((i-1)*.85f,.178f,0);
                    p.gameObject.SetActive(Owns(s,sorted[i]));
                }
                senchaBowl.gameObject.SetActive(HasBowl(s));inkRoll.gameObject.SetActive(HasSketch(s));
                senchaBowl.localPosition=HasSketch(s)?new Vector3(.095f,0,-.145f):Vector3.zero;
                if(HasSketch(s)){
                    inkRoll.localPosition=HasBowl(s)?new Vector3(-.04f,.102f,.14f):new Vector3(0,.12f,0);
                    string sketch=s.Mark("salonSketch");
                    if(sketch!=lastInk){inkDrawing.mainTexture=sketch=="spring"?springInk:friendsInk;lastInk=sketch;}
                }
                cupSet.gameObject.SetActive(s.Mark("cityUse")!="commute");
                sleeve.gameObject.SetActive(s.Mark("cityUse")=="commute");
                lastOrder=order;lastCase=selection;
            }
            for(int i=0;i<cases.Length;i++)
                pedestals[i].localRotation=Quaternion.Euler(0,cases[i]==lastCase?s.State.Number("objectRotation"):0,0);
        }
        void PointerInput(JourneyRuntime s)
        {
            if(s==null||s.State==null||s.Busy||s.TextFocus||!s.CanUsePointer||Mouse.current==null||!gameObject.activeInHierarchy){
                if(pointerDown){lastLigand=null;if(currentShot=="dilution")jug.localPosition=jugRest;}
                pointerDown=false;return;
            }
            if(lens==null)lens=Camera.main;
            if(lens==null)return;
            var mouse=Mouse.current;
            var pixel=mouse.position.ReadValue();
            if(mouse.leftButton.wasPressedThisFrame){
                if(JourneyPointer.OverUI(s,pixel)){pointerDown=false;return;}
                gesture=Pick(pixel);down=pixel;pointerDown=true;dragging=false;
                angleAtDown=s.State.Number(currentShot=="chem"?"alignment":currentShot=="teaBud"?"leafAngle":"moleculeAngle",currentShot=="chem"?90:0);
            }
            if(!pointerDown)return;
            Vector2 delta=pixel-down;
            if(delta.sqrMagnitude>49)dragging=true;
            if(mouse.leftButton.isPressed&&dragging){
                if(currentShot=="molecule"||currentShot=="chem")structure.localRotation=Quaternion.Euler(0,0,angleAtDown+delta.x*.47f);
                else if(currentShot=="teaBud")bud.localRotation=Quaternion.Euler(0,angleAtDown+delta.x*.47f,0)*budFacing;
                else if(currentShot=="dilution" && gesture=="jug"){
                    // The handle stays under the pointer even when the camera is at the side.
                    var origin=dilution.TransformPoint(jugRest);
                    var plane=new Plane(lens.transform.forward,origin);
                    var begin=lens.ScreenPointToRay(down);
                    var now=lens.ScreenPointToRay(pixel);
                    if(plane.Raycast(begin,out var d0) && plane.Raycast(now,out var d1))
                        jug.position=origin+now.GetPoint(d1)-begin.GetPoint(d0);
                }
                else if(currentShot=="signalBench"&&(gesture=="testAdenosine"||gesture=="testCaffeine")){
                    var plane=new Plane(-transform.forward,transform.position);
                    var ray=lens.ScreenPointToRay(pixel);
                    if(plane.Raycast(ray,out var depth)){
                        var token=gesture=="testAdenosine"?adenosine:caffeine;
                        Vector3 local=signals.InverseTransformPoint(ray.GetPoint(depth));
                        token.localPosition=new Vector3(local.x,local.y,-.055f);
                    }
                }
                return;
            }
            if(!mouse.leftButton.wasReleasedThisFrame)return;
            pointerDown=false;
            if(JourneyPointer.OverUI(s,pixel)){
                lastLigand=null;
                if(currentShot=="dilution")jug.localPosition=jugRest;
                dragging=false;gesture="";return;
            }
            // Exclude the lifted jug so the vessel underneath receives the drop.
            string drop=Pick(pixel,currentShot=="dilution" && dragging && gesture=="jug"?"jug":null);
            if(currentShot=="chem"||currentShot=="molecule"){
                if(dragging){
                    int step=currentShot=="chem"?45:30;
                    var a=((Mathf.RoundToInt((angleAtDown+delta.x*.47f)/step)*step)%360+360)%360;
                    s.UpdateMark(currentShot=="chem"?"alignment":"moleculeAngle",a.ToString());
                }else if(currentShot=="molecule"&&(gesture=="touchO"||gesture=="touchN")){
                    if(!s.Choose(gesture))s.ShowInteractionHint("You have examined this atom. Choose the other atom or uncover the bud.", "你已观察过这个原子。可选另一种原子，或观察芽尖。");
                }else if(currentShot=="chem" && gesture=="compare"){
                    if(displayedBeat=="chemOffset")s.Choose("rotateAgain");
                    else if(!s.Choose("compare"))s.ShowInteractionHint("The two structures coincide. Choose the receptor comparison to continue.", "两种结构已重合，可继续观察受体。");
                }
            }else if(currentShot=="teaBud"&&dragging){
                int angle=((Mathf.RoundToInt((angleAtDown+delta.x*.47f)/30)*30)%360+360)%360;
                s.UpdateMark("leafAngle",angle.ToString());
            }else if(currentShot=="signalBench"&&(gesture=="testAdenosine"||gesture=="testCaffeine"||gesture=="site")){
                if(gesture=="site" && string.IsNullOrEmpty(s.Mark("signalLigand")))
                    s.ShowInteractionHint("Click either token to place it in this site.","可点击任一筹码，将它放入这个位点。");
                else if(gesture=="site" || !dragging || drop=="site" || JourneyPointer.NearSegment(lens,pixel,signals.position,signals.position,.15f)){
                    if(gesture=="site" || !s.Choose(gesture)){
                        if(s.Mark("observedAdenosine")=="true" && s.Mark("observedCaffeine")=="true")
                            s.ShowInteractionHint("You have observed both tokens. Open the cabinet, or select the other token again.","两种筹码都已观察。可进入展柜，也可再次切换筹码。");
                        else s.ShowInteractionHint("This token already occupies the site. Select the other token to compare.","这枚筹码已占据位点。点另一枚筹码即可比较。");
                    }
                }else s.ShowInteractionHint("Release the token on the central site, or click the token to place it.", "把筹码拖到中央位点再松开，也可以直接点击筹码放入。");
                lastLigand=null;
            }else if(currentShot=="dilution"){
                bool splitting=displayedBeat=="milanBar";
                string glass=splitting?"glassA":"glassB";
                bool pouring=false;
                bool vessel=gesture=="jug"||gesture=="glassA"||gesture=="glassB";
                if((splitting||displayedBeat=="milanSamples") && vessel){
                    if((gesture=="jug"||gesture==glass) && (!dragging||drop==glass))pouring=s.Choose(splitting?"splitShot":"addWater");
                    else if(splitting)s.ShowInteractionHint("Release over cup A, or click the jug to share the shot.", "拖到 A 杯再松开，也可以直接点击壶分杯。");
                    else s.ShowInteractionHint("Release over cup B, or click the jug to add water.", "拖到 B 杯再松开，也可以直接点击壶加水。");
                }else if(vessel && displayedBeat=="milanDiluted")
                    s.ShowInteractionHint("Both cups are ready. Compare their contents and choose your answer below.","两杯都已备好。比较杯中样品，再选择下方的判断。");
                if(!pouring)jug.localPosition=jugRest;
            }else if(currentShot=="cabinet" && gesture.StartsWith("case.",StringComparison.Ordinal)){
                string id=gesture.Substring(5);
                if(Owns(s,id)){
                    if(dragging&&s.Mark("selectedObject")==id)s.UpdateMark("objectRotation",(((s.State.Number("objectRotation")+(delta.x>0?45:315))%360)).ToString());
                    else {s.State.Set("selectedObject",id);s.UpdateMark("objectRotation","0");}
                }
            }
            dragging=false;gesture="";
        }
        string Pick(Vector2 screen,string ignored=null)
        {
            var ray=lens.ScreenPointToRay(screen);
            var hits=Physics.RaycastAll(ray,20f,1<<PickLayer,QueryTriggerInteraction.Collide);
            foreach(var h in hits.OrderBy(h=>h.distance))if(targets.TryGetValue(h.collider,out var op)&&op!=ignored)return op;
            return "";
        }
        public IEnumerator Perform(string operation, JourneyRuntime story)
        {
            if(currentShot=="molecule" && operation=="revealBud"){
                interpolating=true;bud.gameObject.SetActive(true);
                bud.localRotation=budFacing;
                // At 85% of the folded bud's midrib in measured, reoriented FBX metres.
                var tip=new Vector3(-.00542f,.25580f,.03291f);
                var end=budRest+budFacing*(tip*10.8f);
                for(float progress=0;progress<1;){
                    if(!story.Paused)progress=Mathf.Min(1,progress+Time.deltaTime/1.7f);
                    float f=Mathf.SmoothStep(0,1,progress);
                    float scale=Mathf.Lerp(.06f,10.8f,Mathf.SmoothStep(0,1,Mathf.InverseLerp(.14f,1,progress)));
                    // The last trace vanishes into the folded tip while the plant acquires its scale.
                    Vector3 centre=Vector3.Lerp(Vector3.zero,end,f);
                    bud.localPosition=centre-budFacing*(tip*scale);bud.localScale=Vector3.one*scale;
                    structure.localPosition=centre+Vector3.back*.02f;
                    structure.localScale=Vector3.one*Mathf.Lerp(1,.012f,f);
                    instrumentCase.localScale=Vector3.one*1.16f*(1-Mathf.SmoothStep(0,1,Mathf.Min(progress/.55f,1)));
                    yield return null;
                }
                interpolating=false;
            }else if(currentShot=="dilution"&&(operation=="splitShot"||operation=="addWater")){
                interpolating=true;
                bool split=operation=="splitShot";
                float duration=split?2.65f:1.6f;
                float elapsed=0;
                // At a 62° pour the measured lip moves 0.422 m sideways about the jug pivot.
                // Park that lip directly over each graduated cylinder before releasing a stream.
                Vector3 startingPosition=jug.localPosition;
                Vector3 atA=glassA.localPosition+new Vector3(-.422f,.54f,0);
                Vector3 atB=glassB.localPosition+new Vector3(-.422f,.54f,0);
                float ease(float a,float b,float t)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,t));
                while(elapsed<duration){
                    if(!story.Paused)elapsed+=Time.deltaTime;
                    float t=Mathf.Clamp01(elapsed/duration);
                    bool onA=split&&t<.49f;
                    float pourA=split?ease(.22f,.415f,t):1;
                    float pourB=split?ease(.64f,.80f,t):ease(.30f,.69f,t);
                    float tilt=split?(ease(.16f,.22f,t)-ease(.415f,.475f,t)+ease(.58f,.64f,t)-ease(.80f,.86f,t))
                        :(ease(.22f,.30f,t)-ease(.69f,.80f,t));
                    Vector3 over=split?Vector3.Lerp(atA,atB,ease(.46f,.58f,t)):atB;
                    jug.localPosition=Vector3.Lerp(Vector3.Lerp(startingPosition,over,ease(0,.17f,t)),jugRest,ease(.86f,1,t));
                    jug.localRotation=Quaternion.Euler(0,0,-62*tilt);
                    Levels(pourA,split?pourB:1+pourB);
                    bool flow=split?(t>.22f&&t<.415f||t>.64f&&t<.80f):t>.30f&&t<.69f;
                    stream.enabled=flow;
                    if(flow){
                        stream.sharedMaterial=Surface(split?"805536":"BBCFC9");
                        var end=(onA?glassA:glassB).TransformPoint(new Vector3(0,glassFloor+.17f*(onA?pourA:split?pourB:1+pourB),0));
                        var start=pitcherTip.position;
                        for(int i=0;i<stream.positionCount;i++){float u=i/(float)(stream.positionCount-1);
                            var p=Vector3.Lerp(start,end,u);p.y=Mathf.Lerp(start.y,end.y,u*u);stream.SetPosition(i,p);}
                    }
                    yield return null;
                }
                stream.enabled=false;jug.localPosition=jugRest;jug.localRotation=Quaternion.identity;interpolating=false;
            }else if(currentShot=="signalBench"&&(operation=="testAdenosine"||operation=="testCaffeine")){
                interpolating=true;
                bool ad=operation=="testAdenosine";Transform active=ad?adenosine:caffeine, previous=ad?caffeine:adenosine;
                Vector3 from=active.localPosition,prior=previous.localPosition,rest=ad?new Vector3(.78f,.27f,0):new Vector3(-.78f,.27f,0);
                LightSignal(false);
                for(float t=0;t<1;){
                    if(!story.Paused)t=Mathf.Min(1,t+Time.deltaTime/.96f);
                    previous.localPosition=Vector3.Lerp(prior,rest,Mathf.SmoothStep(0,1,t/.49f));
                    float p=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.47f,.96f,t));
                    active.localPosition=Vector3.Lerp(from,Vector3.zero,p)+Vector3.back*(Mathf.Sin(p*Mathf.PI)*.11f);
                    yield return null;
                }
                LightSignal(ad);interpolating=false;
            }
        }
    }
}

