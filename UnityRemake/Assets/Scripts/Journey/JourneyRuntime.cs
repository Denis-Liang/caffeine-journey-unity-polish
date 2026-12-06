using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

namespace CaffeineJourney.Remake
{
    public sealed class JourneyRuntime : MonoBehaviour
    {
        [SerializeField] TextAsset story;
        [SerializeField] JourneyWorld world;
        public JourneyGraph Graph { get; private set; }
        public StoryProgress State { get; private set; }
        public string CurrentNodeId => State?.node;
        public string CurrentMode => State?.mode;
        public Beat Current => Graph?.Find(CurrentNodeId);
        public bool Chinese => State?.chinese ?? chinesePreference;
        public bool InSequence { get; private set; }
        public bool Paused {get; private set;}
        public bool ShelfOpen {get; private set;}
        public bool Reading => !string.IsNullOrEmpty(ActiveRecord);
        public bool Overlay => Paused || ShelfOpen || Reading;
        public bool Busy => InSequence || Overlay;
        public string ActiveRecord {get; private set;}
        public int Tab {get; private set;}
        public int FocusIndex {get; set;}
        string hintEnglish="", hintChinese="";
        public string Notice => Lang(hintEnglish,hintChinese);
        public void ShowInteractionHint(string en,string zh) {hintEnglish=en;hintChinese=zh;}
        public bool PanRaised {get; private set;}
        public event Action<bool> PanPoseChanged;
        public bool AtPan => CurrentNodeId=="roastTurn" || CurrentNodeId=="roastScorch";
        bool textFocus;
        int textBlurredFrame=-1;
        public bool TextFocus
        {
            get=>textFocus;
            set {if(textFocus && !value)textBlurredFrame=Time.frameCount;textFocus=value;}
        }
        public bool CanUsePointer => world == null || world.PointerAvailable;
        public bool CabinetNavigation => Current?.widget?.type == "cabinet";
        public bool WatchingAction => InSequence && world != null && world.OffCentre;
        public bool Delivering=>world!=null && world.Delivery;
        public int DistanceToDock=>world!=null ? world.DistanceToDock : 0;
        public bool ReadyToPlace=>Delivering && world.WithinReach(CurrentNodeId,null);
        public bool WalkingToStand=>Delivering && world.ApproachingDock;
        public string SavesNotice => saves?.Notice;
        public string SetupError {get; private set;}
        public int Revision {get; private set;}
        public event Action<string> NodeChanged;
        public event Action<string> ActionStarted;
        JourneySaves saves;
        bool chinesePreference;
        string qaPreferences;
        void Awake()
        {
            if (story==null) story=Resources.Load<TextAsset>("JourneyGraph");
            try
            {
                if(story==null) throw new FileNotFoundException("JourneyGraph.json");
                Graph=JsonUtility.FromJson<JourneyGraph>(story.text);
                Graph.Initialize();
                string saveRoot=Path.Combine(Application.persistentDataPath,"HumanisticSaves");
                string[] args=Environment.GetCommandLineArgs();
                QualitySettings.vSyncCount=0;
                Application.targetFrameRate=Array.IndexOf(args,"-journey-uncapped")>=0 ? -1 : 60;
                int profile=Array.IndexOf(args,"-journey-qa-profile");
                string isolated=profile>=0 && profile+1<args.Length ? args[profile+1] : null;
#if UNITY_EDITOR
                isolated=isolated ?? Environment.GetEnvironmentVariable("CAFFEINE_JOURNEY_QA_PROFILE");
#endif
                if(!string.IsNullOrEmpty(isolated) && Path.IsPathRooted(isolated))
                {
                    saveRoot=Path.GetFullPath(isolated);qaPreferences=Path.Combine(saveRoot,"interface.lang");
                    chinesePreference=!File.Exists(qaPreferences)||File.ReadAllText(qaPreferences)!="en";
                }
                else chinesePreference=PlayerPrefs.GetInt("humanistic-remake.zh",1)!=0;
                saves=new JourneySaves(Graph,saveRoot);
                if(world==null) world=FindFirstObjectByType<JourneyWorld>();
                if(world!=null) world.Bind(this);
            }
            catch(Exception ex) {SetupError=ex.Message; Debug.LogException(ex);}
        }
        public string Lang(string en,string zh) => Chinese ? zh : en;
        public string Read(Variant[] values) => Graph.Read(values,State);
        public StoryAction[] Choices() => Current?.actions?.Where(a=>Resolve(a)!=null).ToArray() ?? Array.Empty<StoryAction>();
        Transition Resolve(StoryAction a) => a.routes?.FirstOrDefault(r=>JourneyGraph.Matches(r.when,State));
        public string Mark(string key) => State?.Get(key) ?? "";
        public void StartSlot(string mode, bool restart=false)
        {
            if(Graph==null || saves==null || InSequence || (mode!="personal" && mode!="classroom" && mode!="kyoto")) return;
            Store();
            State=restart ? StoryProgress.Fresh(mode,chinesePreference) : saves.Load(mode,chinesePreference);
            ResetView();
            if(AtPan && State.Number("panTurns")<2 && Mark("panLifted")=="true")SetPanPose(true);
            if(!string.IsNullOrEmpty(State.pendingRecord) && Graph.FindRecord(State.pendingRecord)!=null) OpenRecord(State.pendingRecord);
            NodeChanged?.Invoke(CurrentNodeId);
        }
        public void Cover()
        {
            if(InSequence) return;
            Store(); ResetView(); State=null; NodeChanged?.Invoke(null);
        }
        void ResetView()
        {
            Paused=false; ShelfOpen=false; ActiveRecord=null; FocusIndex=0; TextFocus=false; SetPanPose(false); ShowInteractionHint("","");
        }
        public void ToggleLanguage()
        {
            chinesePreference=!Chinese;
            if(State!=null) State.chinese=chinesePreference;
            if(qaPreferences!=null){Directory.CreateDirectory(Path.GetDirectoryName(qaPreferences));File.WriteAllText(qaPreferences,chinesePreference?"zh":"en");}
            else{PlayerPrefs.SetInt("humanistic-remake.zh",chinesePreference?1:0);PlayerPrefs.Save();}
            Store();
        }
        public void ShowShelf()
        {
            if(State==null || InSequence)return;
            if(Reading && State.pendingRecord==ActiveRecord){State.pendingRecord="";Store();}
            Paused=false; ShelfOpen=true; ActiveRecord=null; TextFocus=false;
        }
        public void OpenRecord(string id)
        {
            var record=Graph.FindRecord(id);
            if(record==null)return;
            ActiveRecord=id; Tab=Math.Max(0,Array.FindIndex(record.tabs,t=>t.id==record.defaultTab));
            if(State!=null)
            {
                State.readRecords??=new List<string>();
                if(!State.readRecords.Contains(id)){State.readRecords.Add(id);Store();}
            }
        }
        public void SetTab(int index)
        {
            if(Reading) Tab=Mathf.Clamp(index,0,Graph.FindRecord(ActiveRecord).tabs.Length-1);
        }
        public void Back()
        {
            if(Reading)
            {
                if(State.pendingRecord==ActiveRecord) State.pendingRecord="";
                ActiveRecord=null; Store(); return;
            }
            if(ShelfOpen) {ShelfOpen=false;return;}
            if(State!=null) {Paused=!Paused;TextFocus=false;}
        }
        public void FinishRecord(string id)
        {
            StoryProgress.AddOnce(State.records,id);
            State.pendingRecord=id; Store(); OpenRecord(id);
        }
        public void Revisit()
        {
            if(CurrentMode!="kyoto" || string.IsNullOrEmpty(State.preparedJson) || InSequence) return;
            string snapshot=State.preparedJson;
            var prepared=JsonUtility.FromJson<StoryProgress>(snapshot);
            if(prepared==null || !prepared.IsValid(Graph,"kyoto") || prepared.node!="kyotoReady") return;
            prepared.preparedJson=snapshot; prepared.chinese=Chinese; State=prepared;
            ResetView(); NodeChanged?.Invoke(CurrentNodeId); Store();
        }
        public void Adjust(int sign)
        {
            if(Busy || Current==null) return;
            var w=Current.widget;
            if(w==null || (w.type!="heat" && w.type!="rotate"))return;
            int value=State.Number(w.key,w.initial)+sign*(w.step==0?30:w.step);
            UpdateMark(w.key,(w.type=="heat"? Mathf.Clamp(value,0,100) : ((value%360)+360)%360).ToString());
        }
        public void UpdateMark(string k,string v,bool refresh=true) { if(State!=null) {State.Set(k,v); Store(refresh);} }
        public void WriteDraft(string v)
        {
            if(Current?.widget?.type!="text" || Busy)return;
            State.Set(Current.widget.key,v);
            State.Set(Current.widget.key+"Lang", Chinese?"zh":"en"); Store(false);
        }
        public void PickUp()
        {
            var w=Current?.widget;
            if(w?.type!="handoff" || Busy || State.holding==w.key)return;
            State.holding=w.key; ShowInteractionHint("",""); Store(); world?.Pickup(w.key);
        }
        void SetPanPose(bool up)
        {
            if(PanRaised==up)return;
            PanRaised=up; PanPoseChanged?.Invoke(up);
        }
        public bool PickScorchedPinch()
        {
            if(Busy || CurrentNodeId!="roastScorch")return false;
            if(Mark("panPinchTaken")=="true")
            {ShowInteractionHint("The browned leaves are set aside. Turn the remaining leaves.","焦叶已放到一旁，继续翻动锅里的余叶。");return false;}
            if(PanRaised)
            {ShowInteractionHint("Lower the handle so the tea maker can reach the browned leaves.","先放下锅柄，让师傅挑出焦叶。");return false;}
            ShowInteractionHint("","");InSequence=true;
            StartCoroutine(SetAsidePinch());return true;
        }
        IEnumerator SetAsidePinch()
        {
            if(world!=null)yield return world.Perform("inspectScorchedPinch");
            UpdateMark("panPinchTaken","true");InSequence=false;
        }
        public void Pan(bool up)
        {
            if(Busy || !AtPan)return;
            if(State.Number("panTurns")>=2){Choose(CurrentNodeId=="roastTurn"?"turnPan":"removePinch");return;}
            if(up==PanRaised)
            {
                if(up)ShowInteractionHint("The handle is up. Lower it to turn the leaves.","锅柄已提起，放下才算翻完一次。");
                else ShowInteractionHint("The handle is down. Lift it to start a turn.","锅柄已放下，先提起再翻叶。");
                return;
            }
            ShowInteractionHint("","");SetPanPose(up);State.Set("panLifted",up?"true":"false");
            if(up){Store();return;}
            UpdateMark("panTurns",Math.Min(2,State.Number("panTurns")+1).ToString());
            if(State.Number("panTurns")==2) Choose(CurrentNodeId=="roastTurn"?"turnPan":"removePinch");
        }
        public bool Choose(string id, bool pickUpIfNeeded=false)
        {
            if(State==null || Busy)return false;
            var a=Choices().FirstOrDefault(x=>x.id==id);
            if(a==null)return false;
            if(Current.widget?.type=="handoff" && State.holding!=Current.widget.key)
            {
                if(!pickUpIfNeeded){ShowInteractionHint("Take the object first.","先拿起物件。");return false;}
                PickUp();
                ShowInteractionHint("You are holding it. Click your choice to continue.","物件已拿在手中，再点想做的动作即可继续。");
                return true;
            }
            if((id=="turnPan" || id=="removePinch") && State.Number("panTurns")<2)
            {Pan(!PanRaised);return true;}
            if(world!=null && !world.WithinReach(CurrentNodeId,id))
            {ShowInteractionHint("","");world.Approach();return false;}
            SetPanPose(false);InSequence=true; ShowInteractionHint("",""); TextFocus=false;
            StartCoroutine(Perform(a,Resolve(a))); return true;
        }
        IEnumerator Perform(StoryAction a,Transition route)
        {
            ActionStarted?.Invoke(a.id);
            if(world!=null) yield return world.Perform(a.id);
            string before=CurrentNodeId;
            var next=CurrentMode=="kyoto" && a.id=="keepBowl" ? "kyotoRevisitEnd" : route.to;
            foreach(var mark in route.set ?? Array.Empty<Mark>()) State.Set(mark.key,mark.value);
            if(before=="roastTurn" || before=="roastScorch")State.Set("panLifted","false");
            if(a.id=="lingerPan")State.Set("panPinchTaken","false");
            StoryProgress.AddOnce(State.evidence,route.add);
            State.node=next; State.holding=""; StoryProgress.AddOnce(State.seen,next);
            InSequence=false; ResetView();
            var trigger=Graph.triggers?.FirstOrDefault(t=>t.from==before && t.to==next);
            if(trigger!=null) FinishRecord(trigger.record);
            NodeChanged?.Invoke(next);
            if(CurrentMode=="kyoto" && next=="kyotoReady")
            {
                world?.CaptureWalk(State);
                State.preparedJson="";
                State.preparedJson=JsonUtility.ToJson(State);
            }
            Store();
        }
        void Store(bool refresh=true) {if(refresh)Revision++;if(State!=null){world?.CaptureWalk(State);saves?.Store(State);}}
        void OnApplicationQuit() => Store();
        void OnApplicationFocus(bool focus) { world?.WindowFocus(focus); if(!focus) Store(); }
        void Update()
        {
            var k=Keyboard.current;
            world?.ReadViewInput(k);
            if(k==null || Graph==null)return;
            if(k.escapeKey.wasPressedThisFrame) { Back(); return;}
            if(TextFocus || Time.frameCount==textBlurredFrame)return;
            if(k.lKey.wasPressedThisFrame) ToggleLanguage();
            if(State==null)
            {
                if(k.digit1Key.wasPressedThisFrame)StartSlot("personal");
                if(k.digit2Key.wasPressedThisFrame)StartSlot("classroom");
                if(k.digit3Key.wasPressedThisFrame)StartSlot("kyoto");
                return;
            }
            if(Reading)
            {
                if(k.leftArrowKey.wasPressedThisFrame) SetTab(Tab-1);
                if(k.rightArrowKey.wasPressedThisFrame) SetTab(Tab+1);
            }
            if(!InSequence && !k.shiftKey.isPressed && k.jKey.wasPressedThisFrame)
            {
                if(ShelfOpen && !Reading)Back();else ShowShelf();
                return;
            }
            if(Overlay || InSequence || k.shiftKey.isPressed)return;
            if(CabinetNavigation && (k.tabKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame))return;
            if(k.leftArrowKey.wasPressedThisFrame) Adjust(-1);
            if(k.rightArrowKey.wasPressedThisFrame) Adjust(1);
            if(AtPan)
            {
                if(k.upArrowKey.wasPressedThisFrame)Pan(true);
                if(k.downArrowKey.wasPressedThisFrame)Pan(false);
            }
            bool interact=k.eKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame;
            if(!interact && !k.tabKey.wasPressedThisFrame && !k.digit1Key.wasPressedThisFrame && !k.digit2Key.wasPressedThisFrame && !k.digit3Key.wasPressedThisFrame)return;
            var actions=Choices(); if(actions.Length==0)return;
            if(k.tabKey.wasPressedThisFrame) FocusIndex=(FocusIndex+1)%actions.Length;
            if(!interact && !k.digit1Key.wasPressedThisFrame && !k.digit2Key.wasPressedThisFrame && !k.digit3Key.wasPressedThisFrame) return;
            if(interact && Current.widget?.type=="handoff" && State.holding!=Current.widget.key) {PickUp();return;}
            int i=interact? FocusIndex:k.digit1Key.wasPressedThisFrame?0:k.digit2Key.wasPressedThisFrame?1:2;
            if(i<actions.Length)Choose(actions[i].id);
        }
    }
}
