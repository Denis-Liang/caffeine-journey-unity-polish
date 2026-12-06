using System;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;


namespace CaffeineJourney.Remake
{
    // Optional direct manipulation of the authored meshes. The original keyboard choices use
    // the same guarded action, so handoff, redo and evidence rules have one owner.
    public sealed class HistoricalTouch : MonoBehaviour
    {
        HistoricalStage stage;
        JourneyRuntime story;
        string activeProp,activeAction;
        Vector2 start,previous;
        float arc;
        bool pickedOnPress,panStroke;

        struct Verb{
            public string node,prop,action,drop;
            public Verb(string n,string p,string a,string d=null){node=n;prop=p;action=a;drop=d;}
        }
        static readonly Verb[] Verbs={
            new Verb("gardenArrival","HarvestShoot","watchThumb"),
            new Verb("leafGesture","PickedTwoLeaves","takeShoot"),new Verb("leafCompare","PickedTwoLeaves","compareTip"),new Verb("leafInspect","PickedTwoLeaves","pinchTip"),
            new Verb("shootInHand","PickedTwoLeaves","placeBud","PickingBasket"),new Verb("shootInHand","PickingBasket","placeBud"),
            new Verb("harvest","PickingBasket","carryBasket"),new Verb("gatherExtra","PickingBasket","crossBridge"),
            new Verb("workshop","RoastPan","chargePan"),new Verb("roastLift","RoastPan","transferLeaves"),
            new Verb("dryLeaves","TrayTea","coolLeaves"),new Verb("dryLeaves","DryLeafSample","coolLeaves"),
            new Verb("jarLeaves","DryLeafJar","sealJar"),new Verb("teaDoor","TeaKettle","steadyKettle"),
            new Verb("merchantWater","TeaKettle","waterFirst"),new Verb("decantTea","TeaKettle","decant","InfusionA"),
            new Verb("returnTea","InfusionA","returnLiquor","TeaKettle"),
            new Verb("addLeaves","TeaKettleLid","coverLeaves"),new Verb("addLeaves","TeaKettle","coverLeaves"),
            new Verb("offerCup","InfusionA","sipTea"),new Verb("offerCup","TeaKettleLid","liftLid"),
            new Verb("openLeaves","InfusionA","takeOpenCup"),new Verb("cupLens","InfusionA","compareShort"),
            new Verb("cupLens","InfusionB","compareLong"),
            new Verb("salonCup","SalonCup","salonLift"),new Verb("salonDesk","SalonCup","salonSetCup"),
            new Verb("salonPaper","Sheet","salonTakePaper"),new Verb("salonSheetHeld","Sheet","salonLayPaper"),
            new Verb("londonCoffeePrep","Pestle","grindBeans"),new Verb("londonCoffeePrep","Mortar","grindBeans"),new Verb("londonGround","GroundsMeasure","tipGrounds","CopperPot"),new Verb("londonGround","Mortar","tipGrounds","CopperPot"),
            new Verb("londonGroundsInPot","WaterJug","addHotWater","CopperPot"),new Verb("londonInfusing","CopperPot","liftFromHeat"),
            new Verb("londonBrewed","CopperPot","pourCoffee","LondonCup"),new Verb("londonPoured","LondonCup","layCup"),
            new Verb("londonDraft","ReplySheet","submitReply","PostingSlot"),
            new Verb("milanDose","GroundsMeasure","doseGrounds","Portafilter"),new Verb("milanDose","Portafilter","doseGrounds"),new Verb("milanDosed","Portafilter","lockPortafilter","BrewGroup"),
            new Verb("milanLocked","ShotCup","placeCup","CoffeeJet"),new Verb("milanCup","PumpSwitch","startPump"),
            new Verb("milanRunning","PumpSwitch","stopPump"),new Verb("milanStopped","ShotCup","liftShot"),
            new Verb("seattlePickup","DineIn","carryToSeat"),new Verb("seattlePickup","DineIn","carryToDesk"),
            new Verb("seattlePickup","TakeAway","carryToDoor")};
#if UNITY_EDITOR
        public static void BakePickSurfaces(GameObject room)
        {
            var names=new HashSet<string>{"RoastPan","ScorchedPinch"};
            foreach(var verb in Verbs){names.Add(verb.prop);if(verb.drop!=null)names.Add(verb.drop);}
            int surfaces=0;
            foreach(var root in room.GetComponentsInChildren<Transform>(true)){
                if(!names.Contains(root.name))continue;
                foreach(var mesh in root.GetComponentsInChildren<MeshFilter>(true)){
                    if(!mesh.sharedMesh || !mesh.GetComponent<MeshRenderer>() || mesh.GetComponent<HistoricalPickSurface>())continue;
                    mesh.gameObject.AddComponent<HistoricalPickSurface>().Bake(mesh.sharedMesh);
                    surfaces++;
                }
            }
            if(surfaces==0)throw new System.IO.InvalidDataException("No selectable geometry baked in "+room.name);
            Debug.Log($"Pointer surfaces in {room.name}: {surfaces} rendered meshes");
        }
#endif
        void Awake(){stage=GetComponent<HistoricalStage>();story=FindFirstObjectByType<JourneyRuntime>();}
        void OnDisable(){activeProp=null;}
        bool Hit(string name,Vector2 point)
        {
            var target=stage.InteractionObject(name);
            var cam=Camera.main;
            if(!target||!target.gameObject.activeInHierarchy||!cam)return false;
            var ray=cam.ScreenPointToRay(point);
            if(stage.TimingTicketHit(name,ray))return true;
            var surfaces=target.GetComponentsInChildren<HistoricalPickSurface>();
            if(surfaces.Length==0){
                // Named sockets are drop targets in the appliance, with no render mesh.
                if(name!="BrewGroup" && name!="CoffeeJet" && name!="PostingSlot")return false;
                var pixel=cam.WorldToScreenPoint(target.position);
                return pixel.z>0 && Vector2.Distance(pixel,point)<Mathf.Clamp(80/pixel.z,15,45);
            }
            foreach(var surface in surfaces)
                if(surface.Hit(ray,cam,point,name=="ScorchedPinch"))return true;
            return false;
        }
        void GestureHint(string action)
        {
            switch(action){
                case "placeBud":story.ShowInteractionHint("Drag the shoot to the picking basket and release, or click the basket.","把手里的茶芽拖进采茶篮再松开，也可以直接点击茶篮。");break;
                case "grindBeans":story.ShowInteractionHint("Hold the pestle and circle inside the mortar, then release.","按住杵，绕着臼转一圈，再松开。");break;
                case "tipGrounds":story.ShowInteractionHint("Drag the measure or mortar to the copper pot and release.","把盛咖啡粉的量匙或臼拖到铜壶上，再松开。");break;
                case "addHotWater":story.ShowInteractionHint("Drag the water jug to the copper pot and release.","把水罐拖到铜壶上，再松开。");break;
                case "decant":story.ShowInteractionHint("Drag the teapot to the serving bowl and release.","把茶壶拖到盛汤的碗上，再松开。");break;
                case "returnLiquor":story.ShowInteractionHint("Drag the full serving bowl back to the teapot and release.","把盛满茶汤的碗拖回茶壶上，再松开。");break;
                case "pourCoffee":story.ShowInteractionHint("Drag the copper pot to the coffee cup and release.","把铜壶拖到咖啡杯上，再松开。");break;
                case "submitReply":story.ShowInteractionHint("Draw the paper to the posting slot in the lion box.","把回信拖到狮子箱的投信口，再松开。");break;
                case "doseGrounds":story.ShowInteractionHint("Drag the measure to the filter basket, or click the basket.","把量匙拖到粉碗，或直接点击粉碗。");break;
                case "lockPortafilter":story.ShowInteractionHint("Drag the portafilter up to the machine’s group head and release.","把手柄拖到机器的冲煮头下方，再松开。");break;
                case "placeCup":story.ShowInteractionHint("Drag the cup to the outlet under the group head.","把小杯拖到冲煮头下方的出液口。");break;
                case "carryToDesk":case "carryToSeat":case "carryToDoor":
                    story.ShowInteractionHint("Click the prepared drink again to take it to your destination.","再次点击已拿起的饮品，送到选定的地点。");break;
                default:story.ShowInteractionHint("Release over the object you are holding.","在所选器物上松开。");break;
            }
        }
        void StartPan(Vector2 point)
        {
            if(story.CurrentNodeId=="roastScorch" && Hit("ScorchedPinch",point)){
                activeProp="ScorchedPinch";activeAction="inspectScorchedPinch";return;
            }
            if(Hit("RoastPan",point)){
                activeProp="RoastPan";activeAction="pan";panStroke=false;start=point;
            }
        }
        void Update()
        {
            var mouse=Mouse.current;
            if(mouse==null||story==null||story.Busy||story.State==null||!story.CanUsePointer){activeProp=null;return;}
            Vector2 p=mouse.position.ReadValue();
            if(mouse.leftButton.wasPressedThisFrame){
                activeProp=null;pickedOnPress=false;
                if(JourneyPointer.OverUI(story,p))return;
                if(story.AtPan)StartPan(p);
                var available=story.Choices();
                foreach(var v in Verbs){
                    if(v.node!=story.CurrentNodeId||!available.Any(a=>a.id==v.action)||!Hit(v.prop,p))continue;
                    activeProp=v.prop;activeAction=v.action;start=previous=p;arc=0;
                    if(story.Current?.widget?.type=="handoff"&&string.IsNullOrEmpty(story.State.holding)){
                        pickedOnPress=true;story.PickUp();
                    }
                    if(v.drop!=null||v.action=="grindBeans"||pickedOnPress)GestureHint(v.action);
                    break;
                }
            }
            if(activeProp==null)return;
            if(mouse.leftButton.isPressed && activeAction=="grindBeans"){
                var centre=(Vector2)Camera.main.WorldToScreenPoint(stage.InteractionObject("Mortar").position+Vector3.up*.075f);
                if(Vector2.Distance(centre,p)>5f&&Vector2.Distance(centre,previous)>5f)arc+=Mathf.Abs(Vector2.SignedAngle(previous-centre,p-centre));
            }
            if(mouse.leftButton.isPressed && activeAction=="pan" && !JourneyPointer.OverUI(story,p)){
                float delta=p.y-start.y;
                float threshold=Mathf.Max(9,Screen.height*.018f);
                if(!story.PanRaised && delta>threshold){story.Pan(true);panStroke=true;start=p;}
                else if(story.PanRaised && delta<-threshold){story.Pan(false);panStroke=true;start=p;}
            }
            previous=p;
            if(!mouse.leftButton.wasReleasedThisFrame)return;
            var prop=activeProp;var action=activeAction;activeProp=null;
            if(JourneyPointer.OverUI(story,p))return;
            if(action=="inspectScorchedPinch"){
                if(Hit(prop,p))story.PickScorchedPinch();
                return;
            }
            if(action=="pan"){
                if(!panStroke && Hit(prop,p))story.Pan(!story.PanRaised);
                return;
            }
            var verb=Array.Find(Verbs,v=>v.node==story.CurrentNodeId && v.action==action && v.prop==prop);
            if(verb.node==null)return;
            // A simple click first picks up a handoff item. Dragging it directly into
            // an explicit receiver still works in a single press/release gesture.
            if(pickedOnPress && verb.drop==null)return;
            bool match=verb.drop!=null?Hit(verb.drop,p):Hit(prop,p);
            if(action=="grindBeans")match=Hit("Mortar",p)||Hit("Pestle",p);
            if(match && (action!="grindBeans"||arc>=125))story.Choose(action);
            else GestureHint(action);
        }
    }
}

