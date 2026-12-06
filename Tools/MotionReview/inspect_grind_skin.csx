// Read-only pose study of the rendered skin against the actual turned-wood and
// copper body profiles. Use the Windows recording to assess moving frames.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Collections;
using UnityEditor;
using UnityEngine;
using CaffeineJourney.Remake;
var root=PrefabUtility.LoadPrefabContents("Assets/Resources/World/londonCoffee.prefab");
var flags=BindingFlags.NonPublic|BindingFlags.Instance;
var stage=root.GetComponent<HistoricalStage>();var kitchen=root.GetComponent<BarService>();var anch=root.GetComponent<HistoricalPerformer>();
var mats=Resources.FindObjectsOfTypeAll<Material>().Select(x=>x.GetInstanceID()).ToHashSet();
var bake=new Mesh();
try{
foreach(var tr in root.GetComponentsInChildren<Transform>(true).Where(x=>PrefabUtility.IsOutermostPrefabInstanceRoot(x.gameObject)).ToArray())
    PrefabUtility.UnpackPrefabInstance(tr.gameObject,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
typeof(HistoricalStage).GetMethod("Awake",flags).Invoke(stage,null);
var go=new GameObject("isolated mortar pose");UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go,root.scene);
var story=go.AddComponent<JourneyRuntime>();
var graph=JsonUtility.FromJson<JourneyGraph>(Resources.Load<TextAsset>("JourneyGraph").text);graph.Initialize();
typeof(JourneyRuntime).GetProperty("Graph").SetValue(story,graph);
var seed=Path.GetFullPath("../Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves/057-londonCoffeePrep.json");
typeof(JourneyRuntime).GetProperty("State").SetValue(story,JsonUtility.FromJson<StoryProgress>(File.ReadAllText(seed)));
stage.Restore(story);
var grind=(IEnumerator)typeof(BarService).GetMethod("Grind",flags).Invoke(kitchen,null);
grind.MoveNext();
var executor=grind.Current;
var update=(Action<float>)executor.GetType().GetField("update",BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic).GetValue(executor);
var person=anch.Actor("pourCoffee");
var pestle=stage.InteractionObject("Pestle");var anchor=stage.InteractionObject("PestleGrip");var copper=stage.ObjectNamed("CopperPot");
var skins=person.GetComponentsInChildren<SkinnedMeshRenderer>(true);
var report=new StringBuilder();
var cloud=new StringBuilder("u\tv\th\tbinding\n");
report.AppendLine("skinned renderers: "+string.Join(" | ",skins.Select(r=>r.name+"="+string.Join(",",r.sharedMaterials.Select(m=>m?m.name:"(missing)")))));
var selected=skins.Where(r=>r.sharedMaterials.Any(m=>m && m.name=="WorkshopWorkingHands")).ToArray();
if(selected.Length==0)throw new InvalidOperationException("No London keeper hand skin renderer");
var woodProfile=new[]{new Vector2(0,.023f),new Vector2(.003f,.023f),new Vector2(.017f,.029f),new Vector2(.030f,.027f),
    new Vector2(.045f,.016f),new Vector2(.068f,.012f),new Vector2(.117f,.013f),new Vector2(.145f,.018f),new Vector2(.180f,.019f),new Vector2(.187f,.015f),new Vector2(.188f,.002f)};
var potProfile=new[]{new Vector2(0,.073f),new Vector2(.008f,.078f),new Vector2(.024f,.083f),new Vector2(.082f,.091f),
    new Vector2(.169f,.082f),new Vector2(.208f,.065f),new Vector2(.214f,.061f)};
float Gap(Vector3 point,Vector3 origin,Vector3 axis,Vector2[] profile){
    var v=point-origin;float h=Vector3.Dot(v,axis);
    float radius=Vector3.ProjectOnPlane(v,axis).magnitude;
    if(h<0)return Mathf.Max(-h,radius-profile[0].y);
    if(h>profile[profile.Length-1].x)return Mathf.Max(h-profile[profile.Length-1].x,radius-profile[profile.Length-1].y);
    for(int i=1;i<profile.Length;i++)if(h<=profile[i].x){
        float r=Mathf.Lerp(profile[i-1].y,profile[i].y,Mathf.InverseLerp(profile[i-1].x,profile[i].x,h));
        return Mathf.Max(radius-r,-h,h-profile[profile.Length-1].x);
    }
    return 1;
}
report.AppendLine("phase\tsampleSkinVertices\tpestleMinimumM\twoodInsideVertices\tcopperMinimumM\tcopperInsideVertices");
foreach(float t in new[]{0,.035f,.10f,.20f,.33f,.50f,.65f,.78f,.90f,.965f,1}){
    update(t);
    var axis=(anchor.position-pestle.position).normalized;
    var shoulder=person.GetComponentsInChildren<Transform>(true);
    var right=(Array.Find(shoulder,b=>b.name=="UpperArm.R").position-Array.Find(shoulder,b=>b.name=="UpperArm.L").position).normalized;
    var facing=Vector3.ProjectOnPlane(Vector3.Cross(right,Vector3.up),Vector3.up).normalized;
    var near=Vector3.ProjectOnPlane(-facing+Vector3.Cross(Vector3.up,facing)*.32f,axis).normalized;
    var lateral=Vector3.Cross(axis,near);
    float wood=1,pot=1;int n=0,woodIn=0,potIn=0;
    var culprit=new System.Collections.Generic.Dictionary<string,int>();float worstH=0;
    foreach(var skin in selected){
        skin.BakeMesh(bake);var weights=skin.sharedMesh.boneWeights;var vs=bake.vertices;var bones=skin.bones;
        for(int vertex=0;vertex<vs.Length;vertex++){
            var world=skin.transform.TransformPoint(vs[vertex]);
            if((world-pestle.position).sqrMagnitude>.36f && (world-copper.position).sqrMagnitude>.36f)continue;
            n++;var d=Gap(world,pestle.position,axis,woodProfile);var c=Gap(world,copper.position,Vector3.up,potProfile);
            var offset=world-pestle.position;
            if(t==.5f && Vector3.ProjectOnPlane(offset,axis).magnitude<.1f && Vector3.Dot(offset,axis)>.055f){
                string name=bones[weights[vertex].boneIndex0].name;
                cloud.AppendLine(FormattableString.Invariant($"{Vector3.Dot(offset,near):F6}\t{Vector3.Dot(offset,lateral):F6}\t{Vector3.Dot(offset,axis):F6}\t{name}"));
            }
            if(d<wood){wood=d;worstH=Vector3.Dot(world-pestle.position,axis);}
            pot=Mathf.Min(pot,c);
            if(d<-.002f){string name=bones[weights[vertex].boneIndex0].name;culprit[name]=culprit.TryGetValue(name,out int count)?count+1:1;}
            if(d<0)woodIn++;if(c<0)potIn++;
        }
    }
    var names=string.Join(" ",culprit.OrderByDescending(x=>x.Value).Select(x=>x.Key+"="+x.Value));
    report.AppendLine(FormattableString.Invariant($"{t:F3}\t{n}\t{wood:F6}\t{woodIn}\t{pot:F6}\t{potIn}\t{worstH:F4}\t{names}"));
}
(grind as IDisposable)?.Dispose();
File.WriteAllText(Path.Combine(Path.GetTempPath(),"caffeine-london-grip-skin.tsv"),cloud.ToString());
return report.ToString();
}finally{
typeof(HistoricalPerformer).GetMethod("OnDestroy",flags).Invoke(anch,null);
UnityEngine.Object.DestroyImmediate(bake);
PrefabUtility.UnloadPrefabContents(root);
foreach(var m in Resources.FindObjectsOfTypeAll<Material>())if(!mats.Contains(m.GetInstanceID())&&!AssetDatabase.Contains(m))UnityEngine.Object.DestroyImmediate(m);
}
