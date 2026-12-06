using System;
using System.Collections;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using MouseButton=UnityEngine.InputSystem.LowLevel.MouseButton;

namespace CaffeineJourney.Remake.Validation
{
    // Runs only inside the explicitly invoked isolated route replay. It observes the
    // current rendered props, then uses the same virtual mouse as the normal QA replay.
    internal static class HistoricalPointerProof
    {
        static readonly (string action,string source,string dest)[] Gestures={
            ("placeBud","PickedTwoLeaves","PickingBasket"),("carryBasket","PickingBasket","PickingBasket"),
            ("crossBridge","PickingBasket","PickingBasket"),("chargePan","RoastPan","RoastPan"),
            ("transferLeaves","RoastPan","RoastPan"),("coolLeaves","TrayTea","TrayTea"),
            ("coverLeaves","TeaKettleLid","TeaKettleLid"),("sipTea","InfusionA","InfusionA"),
            ("liftLid","TeaKettleLid","TeaKettleLid"),("takeOpenCup","InfusionA","InfusionA"),
            ("compareShort","InfusionA","InfusionA"),("compareLong","InfusionB","InfusionB"),
            ("grindBeans","Pestle","Mortar"),("tipGrounds","GroundsMeasure","CopperPot"),
            ("addHotWater","WaterJug","CopperPot"),("decant","TeaKettle","InfusionA"),
            ("returnLiquor","InfusionA","TeaKettle"),("doseGrounds","GroundsMeasure","Portafilter"),
            ("lockPortafilter","Portafilter","BrewGroup"),("placeCup","ShotCup","CoffeeJet"),
            ("startPump","PumpSwitch","PumpSwitch"),("stopPump","PumpSwitch","PumpSwitch"),
            ("carryToDesk","DineIn","DineIn"),("carryToSeat","DineIn","DineIn"),("carryToDoor","TakeAway","TakeAway")
        };
        internal static bool Requested(string action)=>Array.IndexOf(Environment.GetCommandLineArgs(),"-journey-historical-pointer")>=0 &&
            Gestures.Any(g=>g.action==action);

        static Vector2 VisiblePoint(HistoricalStage room,JourneyRuntime game,string name)
        {
            var target=room.InteractionObject(name);
            if(!target || !target.gameObject.activeInHierarchy)throw new InvalidDataException("Hidden or missing original prop "+name);
            var lens=Camera.main;
            bool Visible(Vector3 p)=>p.z>lens.nearClipPlane && lens.pixelRect.Contains(p) && !JourneyPointer.OverUI(game,p);
            var shapes=target.GetComponentsInChildren<HistoricalPickSurface>();
            if(shapes.Length==0){
                var point=lens.WorldToScreenPoint(target.position);
                if(Visible(point))return point;
                throw new InvalidDataException("Socket outside usable painting "+name+" at "+point);
            }
            foreach(var shape in shapes.OrderByDescending(s=>s.GetComponent<Renderer>().bounds.size.sqrMagnitude)){
                var b=shape.GetComponent<Renderer>().bounds;
                var c=lens.WorldToScreenPoint(b.center);
                if(c.z<=lens.nearClipPlane)continue;
                for(int i=0;i<121;i++){
                    // Spiral from the authentic mesh's centre outward to its rim.
                    float angle=i*2.399963f;
                    float radius=Mathf.Sqrt(i/120f)*lens.pixelHeight*b.extents.magnitude/
                        (c.z*2*Mathf.Tan(lens.fieldOfView*Mathf.Deg2Rad*.5f));
                    Vector3 point=c+new Vector3(Mathf.Cos(angle),Mathf.Sin(angle))*radius;
                    if(Visible(point) && shape.Hit(lens.ScreenPointToRay(point),lens,point,false))return point;
                }
            }
            throw new InvalidDataException("No uncovered selectable mesh at "+game.CurrentNodeId+" / "+name+
                " bounds="+string.Join("|",shapes.Select(s=>s.name+"@"+lens.WorldToScreenPoint(s.GetComponent<Renderer>().bounds.center))));
        }

        internal static IEnumerator Play(JourneyRuntime game,Mouse pointer,string action,string directory)
        {
            for(int i=0;i<40;i++)yield return null;
            var room=UnityEngine.Object.FindFirstObjectByType<HistoricalStage>();
            var step=Gestures.First(g=>g.action==action);
            var start=VisiblePoint(room,game,step.source);
            var end=VisiblePoint(room,game,step.dest);
            string node=game.CurrentNodeId;
            void Set(Vector2 p,bool down){
                var s=new MouseState{position=p};
                InputSystem.QueueStateEvent(pointer,down?s.WithButton(MouseButton.Left):s);
            }
            Set(start,false);yield return null;yield return null;
            Set(start,true);yield return null;yield return null;
            if(action=="grindBeans"){
                Vector2 centre=Camera.main.WorldToScreenPoint(room.InteractionObject("Mortar").position+Vector3.up*.075f);
                Vector2 bearing=start-centre;
                if(bearing.magnitude<9)bearing=new Vector2(11,0);
                for(int i=1;i<=30;i++){
                    float a=i*Mathf.PI*2/30;
                    Set(centre+new Vector2(bearing.x*Mathf.Cos(a)-bearing.y*Mathf.Sin(a),
                          bearing.y*Mathf.Cos(a)+bearing.x*Mathf.Sin(a)),true);yield return null;
                }
                end=start;
            }else if(start!=end){
                for(int i=1;i<=12;i++){Set(Vector2.Lerp(start,end,i/12f),true);yield return null;}
            }
            Set(end,false);yield return null;yield return null;
            if(step.source==step.dest && game.Current?.widget?.type=="handoff" && !game.InSequence && game.CurrentNodeId==node){
                // In an empty-handed slot the first contact picks up the cup.
                start=VisiblePoint(room,game,step.source);
                Set(start,true);yield return null;yield return null;Set(start,false);yield return null;yield return null;
            }
            File.AppendAllText(Path.Combine(directory,"historical-pointer.tsv"),
                $"{node}\t{action}\t{step.source}\t{start.x:F1},{start.y:F1}\t{step.dest}\t{end.x:F1},{end.y:F1}\t{game.InSequence}\t{game.CurrentNodeId}\t{game.Notice}\n");
        }
    }
}
