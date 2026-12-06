using System;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace CaffeineJourney.Remake
{
    [RequireComponent(typeof(UIDocument))]
    public sealed class JourneyInterface : MonoBehaviour
    {
        JourneyRuntime game;
        VisualElement root;
        string cabinetEditor;
        (StoryProgress state,string node,string record,int tab,bool paused,bool shelf) drawnPage;
        bool focusCaption;
        bool pointerStartedOnUI;
        int? key;
        bool restartConfirm;
        public void Attach(JourneyRuntime story) => game=story;
        void Start()
        {
            if(game==null)game=GetComponent<JourneyRuntime>();
            root=GetComponent<UIDocument>().rootVisualElement;
            if(root==null)return;
            root.name="page";
            root.styleSheets.Add(Resources.Load<StyleSheet>("JourneyUI"));
            var typeface=Resources.Load<Font>("Typography/JourneyArchive");
            if(typeface!=null)root.style.unityFontDefinition=FontDefinition.FromFont(typeface);
            root.pickingMode=PickingMode.Ignore;
            root.RegisterCallback<PointerDownEvent>(GuardPointer,TrickleDown.TrickleDown);
            root.RegisterCallback<PointerUpEvent>(GuardPointer,TrickleDown.TrickleDown);
            root.RegisterCallback<ClickEvent>(GuardPointer,TrickleDown.TrickleDown);
            root.RegisterCallback<NavigationMoveEvent>(GuardNavigation,TrickleDown.TrickleDown);
            root.RegisterCallback<NavigationSubmitEvent>(GuardNavigation,TrickleDown.TrickleDown);
            game.NodeChanged += OnDestination;
            Draw();
        }
        void OnDestination(string node)
        {
            key=null;restartConfirm=false;
            if(node!="cabinetArrival"){cabinetEditor="";focusCaption=false;}
        }
        void OnDestroy(){ if(game!=null) game.NodeChanged-=OnDestination; }
        void GuardPointer(EventBase evt)
        {
            if (game!=null && !game.CanUsePointer) evt.StopImmediatePropagation();
        }
        void GuardNavigation(EventBase evt)
        {
            if (game.State == null || game.Overlay || game.TextFocus) return;
            if (game.CabinetNavigation && UnityEngine.InputSystem.Keyboard.current?.shiftKey.isPressed != true) return;
            evt.StopImmediatePropagation();
        }
        string Label(string en,string zh)=>game.Lang(en,zh);
        static VisualElement Box(VisualElement parent,string cls)
        {var box=new VisualElement();box.AddToClassList(cls);parent.Add(box);return box;}
        static UnityEngine.UIElements.Label Text(VisualElement parent,string value,string cls)
        {
            var label=new UnityEngine.UIElements.Label(value){ enableRichText=false };
            label.AddToClassList(cls);parent.Add(label);return label;
        }
        Button Btn(VisualElement parent,string caption,Action act,bool selected=false,bool enabled=true)
        {
            var b=new Button(()=>{act();key=null;}){text=caption,enableRichText=false};
            b.AddToClassList("btn");if(selected)b.AddToClassList("chosen");
            b.SetEnabled(enabled);parent.Add(b);return b;
        }
        void ScrollText(VisualElement p, string body)
        {
            var scroll=new ScrollView(ScrollViewMode.Vertical){name="story-text"};
            scroll.AddToClassList("readscroll");p.Add(scroll);Text(scroll,body,"copy");
        }
        (StoryProgress,string,string,int,bool,bool) Page()=>
            (game.State,game.CurrentNodeId,game.ActiveRecord,game.Reading?game.Tab:0,game.Paused,game.ShelfOpen);
        void RestoreScroll(ScrollView scroll,Vector2 offset,TextField editor)
        {
            if(scroll==null || offset==Vector2.zero && editor==null)return;
            void AfterLayout(GeometryChangedEvent evt)
            {
                scroll.contentContainer.UnregisterCallback<GeometryChangedEvent>(AfterLayout);
                scroll.schedule.Execute(()=>{
                    scroll.scrollOffset=offset;
                    if(editor!=null && editor.panel!=null){editor.Focus();scroll.ScrollTo(editor);}
                });
            }
            scroll.contentContainer.RegisterCallback<GeometryChangedEvent>(AfterLayout);
        }
        void Update()
        {
            if(root==null || game==null)return;
            var page=Page();
            bool samePage=drawnPage==page;
            var mouse=UnityEngine.InputSystem.Mouse.current;
            if(mouse!=null && mouse.leftButton.wasPressedThisFrame)
                pointerStartedOnUI=JourneyPointer.OverUI(game,mouse.position.ReadValue());
            if(samePage && game.TextFocus && root.panel!=null && mouse!=null && mouse.leftButton.wasPressedThisFrame)
            {
                var point=mouse.position.ReadValue();
                var target=root.panel.Pick(RuntimePanelUtils.ScreenToPanel(root.panel,new Vector2(point.x,Screen.height-point.y)));
                if(target is not TextField && target?.GetFirstAncestorOfType<TextField>()==null &&
                    target is not Button && target?.GetFirstAncestorOfType<Button>()==null)
                    (root.focusController?.focusedElement as VisualElement)?.Blur();
            }
            // Keep both ends of a mouse click on the same mounted control, even as walk distance changes.
            if(samePage && (game.TextFocus || (pointerStartedOnUI && mouse!=null &&
                (mouse.leftButton.isPressed || mouse.leftButton.wasReleasedThisFrame))))return;
            var keyboard=UnityEngine.InputSystem.Keyboard.current;
            if(!game.Busy && game.Current?.widget?.type=="cabinet" && keyboard!=null)
            {
                if(keyboard.leftBracketKey.wasPressedThisFrame) CycleExhibit(-1);
                if(keyboard.rightBracketKey.wasPressedThisFrame) CycleExhibit(1);
            }
            var sound=game.GetComponent<JourneySound>();
            int shell=HashCode.Combine(game.Chinese,game.InSequence,game.Paused,game.ShelfOpen,game.ActiveRecord,game.Tab,game.FocusIndex,game.PanRaised);
            int messages=HashCode.Combine(game.CurrentNodeId,game.CurrentMode,game.Notice,game.SavesNotice,cabinetEditor,game.ReadyToPlace,game.WalkingToStand);
            int signature=HashCode.Combine(shell,messages,game.Revision,sound!=null && sound.Muted,restartConfirm,game.DistanceToDock,game.WatchingAction);
            if(key==signature && samePage)return;
            key=signature;
            var focus=samePage?(root.focusController?.focusedElement as Button)?.text:null;
            var positions=samePage?root.Query<ScrollView>(className:"readscroll").ToList().ToDictionary(s=>s.name,s=>s.scrollOffset):null;
            Draw();
            if(focus!=null)root.Query<Button>().ToList().FirstOrDefault(b=>b.text==focus && b.enabledInHierarchy)?.Focus();
            if(positions!=null)foreach(var pair in positions)
            {
                var scroll=root.Q<ScrollView>(pair.Key);
                var editor=focusCaption && pair.Key=="choices"?scroll?.Q<TextField>():null;
                RestoreScroll(scroll,pair.Value,editor);
            }
            focusCaption=false;
        }
        void Draw()
        {
            if(root==null)return;
            root.Clear();game.TextFocus=false;drawnPage=Page();
            if(game.SetupError!=null) {Text(root,game.SetupError,"warning");return;}
            var bar=Box(root,"bar");bar.pickingMode=PickingMode.Ignore;var brand=Box(bar,"brand");
            Text(brand,Label("Chemistry × Humanistic Dimension","化学 × 人文维度"),"eyebrow");
            var title=game.State==null?Label("The Journey of Caffeine","咖啡因之旅"):StopTitle();
            Text(brand,title,"headline");var tools=Box(bar,"tools");tools.pickingMode=PickingMode.Ignore;var nav=Box(tools,"nav");
            Btn(nav,game.Chinese?"English  [L]":"简体中文  [L]",game.ToggleLanguage);
            if(game.State!=null)
            {
                if(!game.ShelfOpen || game.Reading)
                    Btn(nav,Label("Archive [J]","档案  [J]"),game.ShowShelf,false,!game.InSequence);
                string back=game.Reading||game.ShelfOpen?Label("Back [Esc]","返回  [Esc]"):game.Paused?Label("Resume [Esc]","继续  [Esc]"):Label("Pause [Esc]","暂停  [Esc]");
                Btn(nav,back,game.Back);
                if(!game.Overlay)
                {
                    var hint=game.InSequence?Label("Action in progress · Esc to pause","动作进行中 · Esc 暂停"):
                        Label("Right-drag to look · Left-click or drag to interact · Home to reset view","右键拖动观察 · 左键点选或拖动物件 · Home 回正");
                    Text(tools,hint,"viewhint").pickingMode=PickingMode.Ignore;
                }
            }
            if(game.State==null) {Cover();return;}
            if(game.Reading) {Archive();return;}
            if(game.ShelfOpen){Shelf();return;}
            if(game.Paused){Pause();return;}
            Story();
        }
        int StopIndex()
        {
            if(game.Current==null)return 0;
            string r=game.Current.room;
            if(game.CurrentNodeId=="molecule"||game.CurrentNodeId=="carbonylStudy"||game.CurrentNodeId=="nitrogenStudy")return 0;
            switch(r){case "salon":return 2;case "kyoto":return 3;case "londonCoffee":return 4;
                case "milan":case "seattle":return 5;case "chemistry":return 6;case "cabinet":return 7;default:return 1;}
        }
        string StopTitle()=>game.Read(game.Graph.stops[StopIndex()].title);
        void Cover()
        {
            var card=Box(root,"cover");
            Text(card,"CAFFEINE JOURNEY","eyebrow");
            Text(card,Label("The Journey of Caffeine","咖啡因之旅"),"title");
            Text(card,game.Graph.thesis.Read(game.Chinese),"copy");
            Btn(card,Label("1   My journey","1   我的旅程"),()=>game.StartSlot("personal"));
            Btn(card,Label("2   Classroom route","2   课堂路线"),()=>game.StartSlot("classroom"));
            Btn(card,Label("3   Kyoto · the sencha stall","3   京都重访 · 路边煎茶摊"),()=>game.StartSlot("kyoto"));
        }
        void Pause()
        {
            var sheet=Box(root,"cover");sheet.AddToClassList("pause-card");
            Text(sheet,Label("Pause","暂停"),"heading");
            var card=new ScrollView(ScrollViewMode.Vertical){name="pause-controls"};card.AddToClassList("readscroll");sheet.Add(card);
            Text(card,Label("Hold the right mouse button and drag to look around. Release it to stop. Left-click to select, or drag an object with the left button.",
                "按住鼠标右键拖动观察，松开即停。用左键点选或拖动物件。"),"muted");
            Text(card,Label("WASD to walk while looking · Shift + arrow keys to look · Home to reset the view · Tab to cycle choices · Enter to confirm",
                "WASD 可边走边看 · Shift + 方向键观察 · Home 回正 · Tab 轮选 · Enter 确认"),"muted");
            var sound=game.GetComponent<JourneySound>();
            if(sound)Btn(card,sound.Muted?Label("Sound off · M","静音 · M"):Label("Sound on · M","声音开启 · M"),sound.Toggle);
            Btn(card,Label("Return to the gathering","回到现场"),game.Back);
            if(game.InSequence)
            {
                Text(card,Label("Resume the action to finish it. You can then open the archive or leave the scene.","继续并完成当前动作后，就可翻阅档案或离开现场。"),"muted");
                return;
            }
            Btn(card,Label("Read the archive","翻阅档案"),game.ShowShelf);
            if(game.CurrentMode=="kyoto" && !string.IsNullOrEmpty(game.State.preparedJson))
                Btn(card,Label("Return to the prepared tea","回到已备茶检查点"),game.Revisit);
            Btn(card,Label("Save and return to cover","保存并返回封面"),game.Cover);
            if(!restartConfirm)Btn(card,Label("Restart this route","从头重走本路线"),()=>restartConfirm=true);
            else
            {
                Text(card,Label("Restart this route from its first scene?","从本路线的第一幕重新开始吗？"),"muted");
                var row=Box(card,"row");Btn(row,Label("Restart","重新开始"),()=>{restartConfirm=false;game.StartSlot(game.CurrentMode,true);});
                Btn(row,Label("Keep this visit","继续本次旅程"),()=>restartConfirm=false);
            }
        }
        void Story()
        {
            var n=game.Current;if(n==null)return;
            var paper=Box(root,"paper");
            Text(paper,game.Read(n.speaker),"eyebrow");
            ScrollText(paper,game.Read(n.line));
            if(game.WatchingAction){paper.AddToClassList("watching");return;}
            Text(paper,game.Read(n.prop),"muted");
            if(game.CurrentMode=="classroom")Text(paper,game.Read(game.Graph.stops[StopIndex()].question),"muted");
            if(game.InSequence)return;
            var panel=Box(root,"actions");var scroll=new ScrollView(ScrollViewMode.Vertical){name="choices"};scroll.AddToClassList("readscroll");panel.Add(scroll);
            if(!string.IsNullOrEmpty(game.Notice))Text(scroll,game.Notice,"warning");
            if(game.Delivering)
            {
                var destination=n.id=="basketWalk"?Label("Rack beside the pan","炒锅旁的矮架"):
                    n.id=="jarWalk"?Label("Roadside loading bench","路边装茶长凳"):Label("Writing table","书案");
                string guide=game.ReadyToPlace?Label("Arrived. Select the action below to set it down.","已到达，点下方选项放下物件。"):
                    game.WalkingToStand?Label("Walking there · WASD to take over","正在前往 · WASD 可自行走动"):Label("Select the action below to walk there, or use WASD.","点下方选项走到目标，也可用 WASD 行走。");
                Text(scroll,destination+(game.ReadyToPlace?"":" · "+game.DistanceToDock+" m"),"eyebrow");
                Text(scroll,guide,"muted");
            }
            if(n.widget!=null) Widget(scroll,n.widget);
            if(game.AtPan)
            {
                int turns=game.State.Number("panTurns");
                string next=game.PanRaised?Label("Handle raised · Next: lower","锅柄已提起 · 下一步放下"):Label("Handle down · Next: lift","锅柄已放下 · 下一步提起");
                Text(scroll,Label("Completed turns","已翻锅")+"  "+turns+" / 2"+(turns<2?"   ·   "+next:""),"eyebrow");
                Text(scroll,turns<2?Label("Select the first choice for the next stroke, or use ↑ and ↓.","点第一个选项可逐步提放，也可用 ↑ 和 ↓。"):
                    Label("Both turns are complete. Select the first choice to continue.","两次翻锅已完成，点第一个选项继续。"),"muted");
                var row=Box(scroll,"row");
                Btn(row,Label("↑  Lift the pan","↑  提起锅柄"),()=>game.Pan(true),false,turns<2 && !game.PanRaised);
                Btn(row,Label("↓  Lower the pan","↓  放下锅柄"),()=>game.Pan(false),false,turns<2 && game.PanRaised);
            }
            int i=0;
            foreach(var a in game.Choices())
            {
                int index=i; string word=game.Read(a.label);
                Btn(scroll,(++i)+"   "+word,()=>game.Choose(a.id, pickUpIfNeeded:true),index==game.FocusIndex);
            }
            if(n.id=="kyotoRevisitEnd"&&!string.IsNullOrEmpty(game.State.preparedJson))
                Btn(scroll,Label("Return to the prepared tea","回到已备茶检查点"),game.Revisit);
            if(game.SavesNotice=="write")Text(scroll,Label("Save failed. This session can continue.","本地存档写入失败，本次游戏可继续。"),"warning");
        }
        void Edit(VisualElement where,string initial,string placeholder,int limit,Action<string> onEdit)
        {
            var input=new TextField {multiline=true,maxLength=limit};
            input.value=initial;input.AddToClassList("input");where.Add(input);
            input.RegisterCallback<FocusInEvent>(_=>game.TextFocus=true);
            input.RegisterCallback<FocusOutEvent>(evt=>{
                if(evt.relatedTarget is not VisualElement target || !input.Contains(target))game.TextFocus=false;
            });
            input.RegisterValueChangedCallback(e=>onEdit(e.newValue));
            if(!string.IsNullOrEmpty(placeholder))input.tooltip=placeholder;
        }
        void Widget(VisualElement p,Widget w)
        {
            switch(w.type)
            {
                case "rotate":case "heat":
                    bool heat=w.type=="heat";
                    int value=game.State.Number(w.key,w.initial);
                    string target=heat?Label("Heat","火候"):w.key=="alignment"?Label("Rotate the coffee tracing","转动咖啡样描图"):
                        w.key=="leafAngle"?Label("Turn the leaf sample","转动叶样"):Label("Rotate the molecule","转动分子");
                    Text(p,target,"eyebrow");
                    var row=Box(p,"row");
                    Btn(row,"←",()=>game.Adjust(-1),false,!heat || value>0);
                    Text(row,value+(heat?"%":"°"),"muted");
                    Btn(row,"→",()=>game.Adjust(1),false,!heat || value<100);break;
                case "handoff":
                    if(game.State.holding!=w.key)
                    {
                        Btn(p,game.Read(w.label)+"   [E]",game.PickUp);
                        Text(p,Label("You can also click a choice below to pick it up, then click again to carry it out.","也可直接点下方选项拿起物件，再点一次执行所选动作。"),"muted");
                    }
                    else Text(p,Label("In hand · choose what to do next.","已拿在手中 · 请选择下一步。"),"eyebrow");
                    break;
                case "text":
                    Text(p,game.Read(w.label),"muted");
                    Edit(p,game.Mark(w.key),game.Read(w.label),w.max>0?w.max:180,game.WriteDraft);
                    break;
                case "brewCompare":
                    Text(p,Label("Same batch, leaf mass, water volume and temperature.","同批茶样、茶量、水量与水温均固定。"),"muted");
                    Text(p,Label("Early steep, before equilibrium. Rates differ by compound. Colour alone cannot measure caffeine.","这里只比较达到平衡前的一段浸泡，不同物质的速率各异。单凭颜色无法测得咖啡因。"),"muted");
                    if(game.CurrentNodeId=="cupLens")
                    {
                        Text(p,Label("Click either cup or its card to observe the sample.","点击杯子或杯旁的物签，观察这份样品。"),"muted");
                        Observations(p,Label("A · Short steep","A · 短时浸泡"),"teaSeenShort",Label("B · Long steep","B · 长时浸泡"),"teaSeenLong");
                    }
                    break;
                case "signalLegend":
                    Text(p,Label("A · adenosine     C · caffeine","A · 腺苷       C · 咖啡因"),"eyebrow");
                    Text(p,Label("Shapes stand for occupancy. Modern diagram, not a docking simulation.","形状代表位点是否被占据。现代机制示意，并非分子对接模拟。"),"muted");
                    Observations(p,Label("Adenosine","腺苷"),"observedAdenosine",Label("Caffeine","咖啡因"),"observedCaffeine");break;
                case "cityMenu":
                    var source=game.Graph.sources.FirstOrDefault(s=>s.id=="seattleMenu");
                    if(source!=null)Btn(p,Label("View the library’s 1986 menu scan","查看图书馆所藏1986年菜单扫描")+"  ↗",()=>Application.OpenURL(source.url));
                    break;
                case "cabinet":Cabinet(p);break;
            }
        }
        void Observations(VisualElement p,string first,string firstMark,string second,string secondMark)
        {
            string Status(string mark)=>game.Mark(mark)=="true"?Label("observed","已观察"):Label("to observe","待观察");
            Text(p,first+" · "+Status(firstMark)+"     "+second+" · "+Status(secondMark),"eyebrow");
        }
        void Shelf()
        {
            var page=Box(root,"reader"); Text(page,Label("Historical archives","历史档案"),"heading");
            var scroll=new ScrollView(ScrollViewMode.Vertical){name="shelf"};scroll.AddToClassList("readscroll");page.Add(scroll);
            foreach(var rec in game.Graph.records)
            {
                string note=game.State.records.Contains(rec.id)?Label(" · Visited"," · 已走过"):
                    game.State.readRecords!=null && game.State.readRecords.Contains(rec.id)?Label(" · Read"," · 已读"):"";
                Btn(scroll,rec.title.Read(game.Chinese)+note,()=>game.OpenRecord(rec.id));
            }
            Btn(page,Label("Return to the scene","返回现场"),game.Back);
        }
        void Archive()
        {
            var r=game.Graph.FindRecord(game.ActiveRecord);
            var page=Box(root,"reader"); Text(page,r.kicker.Read(game.Chinese),"eyebrow");
            Text(page,r.title.Read(game.Chinese),"heading");
            var tabs=Box(page,"row");for(int i=0;i<r.tabs.Length;i++){int n=i;Btn(tabs,r.tabs[i].title.Read(game.Chinese),()=>game.SetTab(n),i==game.Tab);}
            var scroll=new ScrollView(ScrollViewMode.Vertical){name="record"};scroll.AddToClassList("readscroll");page.Add(scroll);
            void Illustration(string path)
            {
                if(string.IsNullOrEmpty(path))return;
                var texture=Resources.Load<Texture2D>("RecordArt/"+System.IO.Path.GetFileNameWithoutExtension(path));
                if(texture==null)return;
                var plate=new Image{image=texture,scaleMode=ScaleMode.ScaleToFit};
                plate.style.height=210;scroll.Add(plate);
            }
            if(game.Tab==0)Illustration(r.art);
            foreach(var row in r.tabs[game.Tab].rows)
            {
                if(row.art!=r.art)Illustration(row.art);
                string s=row.Read(game.Chinese);if(string.IsNullOrEmpty(s))continue;
                if(Uri.TryCreate(row.url,UriKind.Absolute,out var url)&&(url.Scheme=="https"||url.Scheme=="http"))
                    Btn(scroll,s+"  ↗",()=>Application.OpenURL(url.AbsoluteUri));
                else Text(scroll,s,row.kind.StartsWith("h")?"heading":"copy");
            }
            Btn(page,Label("Back","返回"),game.Back);
        }
        bool Acquired(string id)
        {
            if(id=="tea")return (game.Mark("salonKept")=="true" && (game.Mark("salonSketch")=="spring"||game.Mark("salonSketch")=="friends"))
                ||(game.Mark("kyotoComplete")=="true"&&(game.Mark("invited")=="poet"||game.Mark("invited")=="porter"));
            if(id=="print")return game.Mark("londonSubmission")=="pending"&&game.Mark("europeObject")=="issueAndSlip";
            string use=game.Mark("cityUse");return (use=="meet"||use=="work"||use=="commute") && game.Mark("coffeeObject")==(use=="commute"?"citySleeve":"cityCup");
        }
        CabinetCase[] OrderedExhibits() => game.Mark("objectOrder").Split(',').Concat(new[]{"tea","print","city"}).Distinct()
            .Select(id=>game.Graph.cabinetCases.FirstOrDefault(c=>c.id==id)).Where(c=>c!=null).ToArray();
        void SelectExhibit(string id)
        {
            cabinetEditor="";
            game.State.Set("selectedObject",id);
            game.UpdateMark("objectRotation","0");
        }
        void CycleExhibit(int direction)
        {
            var available=OrderedExhibits().Where(c=>Acquired(c.id)).ToArray();
            if(available.Length==0) return;
            int current=Math.Max(0,Array.FindIndex(available,c=>c.id==game.Mark("selectedObject")));
            SelectExhibit(available[(current+direction+available.Length)%available.Length].id);
        }
        void Cabinet(VisualElement p)
        {
            var cases=game.Graph.cabinetCases;
            if(cases==null)return;
            var ordered=OrderedExhibits();
            var selected=ordered.FirstOrDefault(c=>c.id==game.Mark("selectedObject")&&Acquired(c.id))??ordered.FirstOrDefault(c=>Acquired(c.id));
            Text(p,Label("[   ]   Previous / next exhibit","[   ]   上一件 / 下一件展品"),"muted");
            var tabs=Box(p,"row");
            foreach(var c in ordered)
                Btn(tabs,game.Read(c.name),()=>SelectExhibit(c.id),selected==c,Acquired(c.id));
            if(selected==null){Text(p,Label("The three places are empty. A visit to a gathering can leave an object here.","三处展位都空着。走完一次相聚，才会带回相应的物件。"),"muted");return;}
            string id=selected.id;
            Text(p,Label("Chemistry observed","我观察到的化学过程"),"eyebrow");
            Text(p,game.Read(selected.chemistry),"copy");
            Text(p,Label("Cultural practice","我的文化实践"),"eyebrow");
            Text(p,game.Read(selected.account),"copy");
            if(id=="print" && !string.IsNullOrEmpty(game.Mark("londonReplyKind"))){
                string kind=game.Mark("londonReplyKind");
                string response=kind=="own"?game.Mark("londonReplyText"):kind=="margin"?
                    Label("Let the next reader add a mark.","也让下一位读者添上记号。"):
                    Label("Pass the sheet on unmarked.","把没有记号的读物传给下一位。");
                if(!string.IsNullOrEmpty(response))Text(p,response,"copy");
            }
            Text(p,selected.limit.Read(game.Chinese),"muted");
            Text(p,Label("Evidence of adaptation","在地改造的证据"),"eyebrow");
            foreach(var h in selected.history ?? Array.Empty<ObjectHistory>())
                if(h.gates==null || h.gates.Length==0 || h.gates.Any(g=>JourneyGraph.Matches(g.when,game.State))){
                    Btn(p,h.date.Read(game.Chinese)+" · "+h.note.Read(game.Chinese),()=>game.OpenRecord(h.record));
                    var source=game.Graph.sources.FirstOrDefault(refItem=>refItem.id==h.source);
                    if(source!=null)Btn(p,source.label.Read(game.Chinese)+"  ↗",()=>Application.OpenURL(source.url));
                }
            if(cases.All(c=>Acquired(c.id))){
                bool expanded=game.Mark("galleryCompared")=="true";
                Btn(p,Label("Compare the three cultural outcomes","并排比较三种文化影响"),()=>game.UpdateMark("galleryCompared",expanded?"false":"true"),expanded);
                if(expanded){
                    foreach(var c in cases)Text(p,c.group.Read(game.Chinese)+" · "+c.impact.Read(game.Chinese),"copy");
                    Text(p,game.Graph.thesis.Read(game.Chinese),"copy");
                }
            }
            var row=Box(p,"row");
            Btn(row,Label("Rotate","旋转")+" "+game.State.Number("objectRotation")+"°",()=>game.UpdateMark("objectRotation",((game.State.Number("objectRotation")+45)%360).ToString()));
            bool first=game.Mark("openingObject")==id && ordered[0].id==id;
            Btn(row,first?Label("First in the cabinet","已放在首位"):Label("Put this object first","把这件放到首位"),()=>{
                game.State.Set("objectOrder",string.Join(",",new[]{id}.Concat(ordered.Select(c=>c.id).Where(s=>s!=id))));
                game.State.Set("openingObject",id);game.State.Set("cabinetFirst",id);game.State.Set("objectRotation","0");
                string history=game.Mark("openingHistory");
                if(history.Split(',').Last()!=id)game.State.Set("openingHistory",string.IsNullOrEmpty(history)?id:history+","+id);
                game.UpdateMark("personalCaption",game.Mark("caption."+id));
            },first,!first);
            string caption=game.Mark("caption."+id);
            if(!string.IsNullOrEmpty(caption))Text(p,caption,"copy");
            Btn(p,Label("Write my interpretation","题一句自己的解读"),()=>{
                cabinetEditor=cabinetEditor==id?"":id;focusCaption=cabinetEditor==id;
            },cabinetEditor==id);
            if(cabinetEditor==id)
            {
                string draftKey="draft."+id;
                string Draft()=>game.State.marks.Find(m=>m.key==draftKey)?.value??caption;
                Edit(p,Draft(),Label("My interpretation of this object","我对这件物品的解读"),180,v=>game.UpdateMark(draftKey,v,false));
                Btn(p,Label("Attach caption","保存题记"),()=>{
                    string saved=Draft().Trim();
                    if(game.Mark("openingObject")==id)game.State.Set("personalCaption",saved);
                    game.UpdateMark("caption."+id,saved);
                    cabinetEditor="";
                });
            }
            Btn(p,Label("Finish my visit","完成本次参观"),()=>game.FinishRecord("cabinet"));
        }
    }
}
