using System;
using System.Collections;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using MouseButton=UnityEngine.InputSystem.LowLevel.MouseButton;

namespace CaffeineJourney.Remake.Validation
{
    public sealed partial class NativeRouteReplay
    {
        VisualElement Root=>hud.rootVisualElement;
        StreamWriter controlTrace;
        void Note(string detail)
        {
            controlTrace.WriteLine(Time.frameCount+"\t"+(runtime.CurrentNodeId??"cover")+"\t"+detail);
        }
        Vector2 InputPoint(Vector2 panelPoint)
        {
            var origin=RuntimePanelUtils.ScreenToPanel(Root.panel,Vector2.zero);
            var size=RuntimePanelUtils.ScreenToPanel(Root.panel,new Vector2(Screen.width,Screen.height))-origin;
            return new Vector2((panelPoint.x-origin.x)*Screen.width/size.x,Screen.height-(panelPoint.y-origin.y)*Screen.height/size.y);
        }
        bool VisiblePoint(VisualElement item,out Vector2 screen)
        {
            var b=item.worldBound;
            foreach(var fraction in new[]{.5f,.25f,.75f})
            {
                var point=new Vector2(b.center.x,b.yMin+b.height*fraction);
                screen=InputPoint(point);
                if(screen.x<0 || screen.y<0 || screen.x>=Screen.width || screen.y>=Screen.height)continue;
                var hit=Root.panel.Pick(point);
                if(hit==item || hit!=null && item.Contains(hit))return true;
            }
            screen=default;return false;
        }
        IEnumerator MovePointer(Vector2 pos,float wheel=0,bool down=false)
        {
            var state=new MouseState{position=pos,scroll=new Vector2(0,wheel)};
            if(down)state=state.WithButton(MouseButton.Left);
            InputSystem.QueueStateEvent(pointer,state);yield return null;yield return null;
        }
        IEnumerator ClickControl(Func<VisualElement> locate,string description)
        {
            yield return Until(()=>locate()?.panel!=null,"Missing "+description,8);
            var item=locate();Check(item.enabledInHierarchy,"Disabled "+description);
            var scroll=item.GetFirstAncestorOfType<ScrollView>();
            for(int j=0;j<45 && scroll!=null && !VisiblePoint(item,out _);j++)
            {
                var bounds=scroll.contentViewport.worldBound;
                float direction=item.worldBound.center.y>bounds.center.y?-1:1;
                yield return MovePointer(InputPoint(bounds.center),120*direction);
                yield return MovePointer(InputPoint(bounds.center));
                item=locate();
            }
            Check(VisiblePoint(item,out var point),"Obstructed "+description+" panel bounds="+item.worldBound);
            Note("mouse "+description+" @ "+point+" scroll="+(scroll?.scrollOffset.y??0));
            yield return MovePointer(point);yield return MovePointer(point,0,true);yield return MovePointer(point);
            result.pointerActions++;
        }
        Button ActionButton(int index)=>Root.Query<Button>().ToList().FirstOrDefault(b=>b.text.StartsWith(index+"   ",StringComparison.Ordinal));
        IEnumerator TextInput(TextField field)
        {
            string initial=field.value;
            InputSystem.QueueStateEvent(keys,new KeyboardState(Key.Q));
            InputSystem.QueueTextEvent(keys,'q');
            yield return null;yield return null;
            InputSystem.QueueStateEvent(keys,new KeyboardState());yield return null;yield return null;
            Check(runtime.TextFocus && field.value.Length>initial.Length && field.value.Contains("q"),"Text input never reached the focused field");
            Note("keyboard text in focused TextField; length "+field.value.Length);
        }
        IEnumerator InspectControls()
        {
            result.input="Input System MouseState / KeyboardState and TextEvent to the running Windows Player. UI Toolkit panel hit testing. No direct click, submit or state transition calls.";
            result.scope="Isolated saved checkpoint and native UIDocument geometry at the actual backbuffer resolution.";
            using(var log=new StreamWriter(Path.Combine(directory,"controls-layout.tsv")){AutoFlush=true})
            {
                controlTrace=log;log.WriteLine("frame\tnode\tmeasurement");
                yield return Press(Key.Digit1);
                if(runtime.Reading)
                    yield return ClickControl(()=>Control(runtime.Lang("Back","返回")),"close saved archive");
                yield return Until(()=>runtime.Current!=null && Root.Q<Label>(className:"viewhint")!=null,"Could not enter the saved scene");
                string node=runtime.CurrentNodeId;result.activeVisit=node;
                void Layout()
                {
                    var nav=Root.Q<VisualElement>(className:"nav");var hint=Root.Q<Label>(className:"viewhint");
                    Check(hint!=null && nav.worldBound.height>0 && hint.worldBound.height>0,"Missing navigation geometry");
                    Check(nav.worldBound.yMax<=hint.worldBound.yMin+.5f,"Help overlaps the navigation bar");
                    Check(VisiblePoint(nav.Query<Button>().ToList().Last(),out _),"Pause button hidden");
                    Note(Screen.width+"x"+Screen.height+" "+(runtime.Chinese?"zh":"en")+" nav "+nav.worldBound+" help "+hint.worldBound);
                }
                yield return null;yield return null;Layout();yield return Press(Key.L);Layout();
                yield return ClickControl(()=>Control(runtime.Lang("Pause [Esc]","暂停  [Esc]")),"pause");
                yield return Until(()=>runtime.Paused,"HUD pause did not activate");
                Check(Root.Q<Label>(className:"viewhint")==null,"Scene hint remained over pause");
                yield return ClickControl(()=>Control(runtime.Lang("Return to the gathering","回到现场")),"resume");
                yield return Until(()=>!runtime.Paused,"Resume did not activate");
                if(node=="roastTurn" || node=="roastScorch")
                {
                    Check(!runtime.PanRaised && runtime.State.Number("panTurns")==0,"Expected an untouched pan checkpoint");
                    yield return ClickControl(()=>ActionButton(1),"first lift");
                    Check(runtime.PanRaised && runtime.State.Number("panTurns")==0,"Lift did not take");
                    yield return ClickControl(()=>Control(runtime.Lang("Pause [Esc]","暂停  [Esc]")),"pause before saving");
                    yield return ClickControl(()=>Control(runtime.Lang("Save and return to cover","保存并返回封面")),"save to cover");
                    yield return Until(()=>runtime.State==null,"Did not leave the slot");
                    var saved=JsonUtility.FromJson<StoryProgress>(File.ReadAllText(Path.Combine(profile,"personal.json")));
                    Check(saved.Get("panLifted")=="true" && saved.Number("panTurns")==0,"Lift missing on disk");
                    yield return ClickControl(()=>Control(runtime.Lang("1   My journey","1   我的旅程")),"reload route");
                    yield return Until(()=>runtime.CurrentNodeId==node && runtime.PanRaised,"Lift not restored from disk");
                    yield return ClickControl(()=>ActionButton(1),"first lower after reload");
                    Check(!runtime.PanRaised && runtime.State.Number("panTurns")==1,"First click after reload did not complete turn 1");
                    yield return Press(Key.UpArrow);yield return Press(Key.DownArrow);
                    yield return Until(()=>runtime.CurrentNodeId=="roastLift","Second turn failed to finish",28);
                    Note("lift → save / reload → 1 of 2 → keyboard finish");
                }
                else if(node=="londonDiscussion" || node=="londonBlankReply")
                {
                    yield return ClickControl(()=>Root.Q<TextField>(),"enter London reply field");
                    yield return Until(()=>runtime.TextFocus,"First click missed text focus");
                    yield return TextInput(Root.Q<TextField>());
                    string edited=runtime.Mark("londonReplyText");
                    yield return ClickControl(()=>ActionButton(3),"use my written reply");
                    yield return Until(()=>runtime.CurrentNodeId=="londonDraft","First click after editing missed");
                    Check(runtime.Mark("londonReplyKind")=="own" && runtime.Mark("londonReplyText")==edited,"Typed response lost");
                    Note("first click committed the typed response");
                }
                else if(node=="cabinetArrival")
                {
                    string L(string en,string zh)=>runtime.Lang(en,zh);
                    var opening=Control(L("Write my interpretation","题一句自己的解读"));
                    Check(opening!=null,"Cabinet seed has no acquired object");
                    yield return ClickControl(()=>Control(L("Write my interpretation","题一句自己的解读")),"open caption");
                    yield return Until(()=>runtime.TextFocus && Root.Q<TextField>()!=null,"Caption editor did not acquire focus");
                    yield return TextInput(Root.Q<TextField>());
                    string edited=Root.Q<TextField>().value.Trim();
                    yield return ClickControl(()=>Control(L("Attach caption","保存题记")),"attach caption");
                    yield return Until(()=>Root.Q<TextField>()==null,"First click did not attach");
                    Check(runtime.State.marks.Any(m=>m.key.StartsWith("caption.") && m.value==edited),"Saved caption missing");
                    var scroll=Root.Q<ScrollView>("choices");
                    Check(scroll.scrollOffset.y>10,"Cabinet jumped to top after editing");
                    Note("caption persisted; scroll Y="+scroll.scrollOffset.y);
                }
                else throw new InvalidDataException("Unexpected control inspection save "+node);
                completed.Add(node+" controls");result.completeVisits=1;
            }
        }
    }
}
