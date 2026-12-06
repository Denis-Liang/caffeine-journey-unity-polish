// Pass this file as the script to unity command script eval, targeting UnityRemake.
// All objects are confined to the preview and local copies of native state.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using CaffeineJourney.Remake;
var prefab=PrefabUtility.LoadPrefabContents("Assets/Resources/World/garden.prefab");
var stateFile=Path.GetFullPath("../Evidence/ClickReview/Final/Utensils/InitialStates/shootInHand.json");
var materialList=Resources.FindObjectsOfTypeAll<Material>().Select(o=>o.GetInstanceID()).ToHashSet();
var stage=prefab.GetComponent<HistoricalStage>();
var performer=prefab.GetComponent<HistoricalPerformer>();
void Call(object instance,string name){instance.GetType().GetMethod(name,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(instance,null);}
try{
var actor=new GameObject("Detached read-only journey control");
UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(actor,prefab.scene);
var story=actor.AddComponent<JourneyRuntime>();
var graph=JsonUtility.FromJson<JourneyGraph>(Resources.Load<TextAsset>("JourneyGraph").text);
graph.Initialize();
typeof(JourneyRuntime).GetProperty("Graph").SetValue(story,graph);
var sample=JsonUtility.FromJson<StoryProgress>(File.ReadAllText(stateFile));
typeof(JourneyRuntime).GetProperty("State").SetValue(story,sample);
foreach(var tr in prefab.GetComponentsInChildren<Transform>(true).Where(v=>PrefabUtility.IsOutermostPrefabInstanceRoot(v.gameObject)).ToArray())
    PrefabUtility.UnpackPrefabInstance(tr.gameObject,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
Call(stage,"Awake");
var notes=new System.Text.StringBuilder();
notes.AppendLine("node\tactiveRenderers\tfromAngle\ttoAngle\tmeshDegrees\tmaxLeafVertexTravelMm\tstableRepeatDegrees\trestoredDegrees\treverseDegrees");
foreach(var id in new[]{"leafGesture","leafCompare","leafInspect","gatherExtra"}){
 sample.node=id;sample.Set("leafAngle","0");
 stage.Restore(story);
 var stem=stage.ObjectNamed("PickedTwoLeaves");var neutral=stem.rotation;var origin=stem.position;
 var faces=stem.GetComponentsInChildren<MeshFilter>().Where(s=>s.GetComponent<Renderer>().enabled).ToArray();
 var surfacePoints=faces.SelectMany(m=>m.sharedMesh.vertices.Select(v=>stem.InverseTransformPoint(m.transform.TransformPoint(v)))).ToArray();
 var before=surfacePoints.Select(v=>stem.TransformPoint(v)).ToArray();
 story.Adjust(1);performer.UpdateLeafStudy(story);
 float movement=surfacePoints.Select((v,i)=>Vector3.Distance(stem.TransformPoint(v),before[i])).Max()*1000;
 var moved=stem.rotation;
 performer.UpdateLeafStudy(story);float stationary=Quaternion.Angle(moved,stem.rotation);
 stage.Restore(story);var restored=Quaternion.Angle(moved,stem.rotation);
 var right=sample.Number("leafAngle");
 story.Adjust(-1);performer.UpdateLeafStudy(story);
 notes.AppendLine(FormattableString.Invariant($"{id}\t{faces.Length}\t0\t{right}\t{Quaternion.Angle(neutral,moved):F4}\t{movement:F3}\t{stationary:F4}\t{restored:F4}\t{Quaternion.Angle(neutral,stem.rotation):F4}"));
}
var leafReport=notes.ToString();
sample.node="roastScorch";sample.Set("panTurns","0");sample.Set("panLifted","false");stage.Restore(story);
var roast=typeof(HistoricalStage).GetField("roast",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(stage);
var tick=roast.GetType().GetMethod("Tick");
var grip=stage.ObjectNamed("Wok handle").GetComponent<Renderer>();
var leaves=stage.ObjectNamed("WokTea").GetComponentInChildren<Renderer>();
var iron=stage.ObjectNamed("Iron wok").GetComponent<Renderer>();
var rest=grip.bounds.center;var teaRest=leaves.bounds.center;var ironRot=iron.transform.rotation;
notes.Clear();
notes.AppendLine("phase\tstrokeFrame\tlift\thandleRiseMm\tleafCentroidRiseMm\tironAngleDeg\tknuckleGripGapMm");
void Record(string phase,int i){notes.AppendLine(FormattableString.Invariant($"{phase}\t{i}\t{stage.PanLift:F4}\t{(grip.bounds.center.y-rest.y)*1000:F3}\t{(leaves.bounds.center.y-teaRest.y)*1000:F3}\t{Quaternion.Angle(ironRot,iron.transform.rotation):F3}\t{stage.PanHandGap*1000:F3}"));}
Record("hearth",0);
foreach(bool up in new[]{true,false}){story.Pan(up);for(int i=1;i<=21;i++){tick.Invoke(roast,new object[]{1f/60});if(i==1||i==7||i==12||i==17||i==21)Record(up?"lift":"lower",i);}}
return leafReport+"\n"+notes.ToString();

}finally{
Call(performer,"OnDestroy");
PrefabUtility.UnloadPrefabContents(prefab);
foreach(var m in Resources.FindObjectsOfTypeAll<Material>().Where(m=>!materialList.Contains(m.GetInstanceID())&&!AssetDatabase.Contains(m)&&m.name.Contains("Universal Render Pipeline")))UnityEngine.Object.DestroyImmediate(m);
}
