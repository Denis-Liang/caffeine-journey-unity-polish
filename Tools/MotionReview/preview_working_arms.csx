// Unity CLI script eval. Load the same baked station prefab and call the same
// PlayableGraph sampler plus contact correction that the running game uses.
using System;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Playables;
using CaffeineJourney.Remake;

var rows=new StringBuilder("room\taction\tframe24\tleftForearmPalmBendDeg\trightForearmPalmBendDeg\trightKnuckleToDriverM\tMilanLeftDigitDriftM\tMilanLeftOrientationDriftDeg\n");
var flags=BindingFlags.NonPublic|BindingFlags.Instance;
var drive=typeof(HistoricalPerformer).GetMethod("Drive",BindingFlags.NonPublic|BindingFlags.Static);
var takes=typeof(HistoricalPerformer).GetField("takes",flags);
var materialIds=Resources.FindObjectsOfTypeAll<Material>().Select(x=>x.GetInstanceID()).ToHashSet();
foreach(var room in new[]{"garden","londonCoffee","milan"}){
    var prefab=PrefabUtility.LoadPrefabContents("Assets/Resources/World/"+room+".prefab");
    var stage=prefab.GetComponent<HistoricalStage>();
    var performer=prefab.GetComponent<HistoricalPerformer>();
    try{
        foreach(var tr in prefab.GetComponentsInChildren<Transform>(true).Where(x=>PrefabUtility.IsOutermostPrefabInstanceRoot(x.gameObject)).ToArray())
            PrefabUtility.UnpackPrefabInstance(tr.gameObject,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
        typeof(HistoricalStage).GetMethod("Awake",flags).Invoke(stage,null);
        foreach(var take in (HistoricalPerformer.Take[])takes.GetValue(performer)){
            var body=take.actor.GetComponentsInChildren<Transform>(true);
            Transform Joint(string key)=>Array.Find(body,x=>x.name==key);
            float Bend(string s)=>Vector3.Angle(Joint("Hand."+s).position-Joint("Forearm."+s).position,Joint("Middle1."+s).position-Joint("Hand."+s).position);
            foreach(int frame in new[]{1,16,25,38,54,65,76,84,99,110,119,135}){
                if(frame-1>take.clip.length*24+.01f)continue;
                drive.Invoke(null,new object[]{take,stage.ObjectNamed(take.prop),(frame-1)/24f});
                var marker=Joint("ServiceGripR");
                var d=marker?Vector3.Distance(marker.position,Joint("Middle1.R").position):-1f;
                float left=Bend("L"),right=Bend("R"),drift=-1,rotation=-1;
                if(take.action=="lockPortafilter"){
                    var fingers=new[]{"Hand","Thumb2","Index3","Middle3","Ring3","Little3"}.Select(s=>Joint(s+".L")).ToArray();
                    var placed=fingers.Select(t=>t.position).ToArray();var facing=fingers[0].rotation;
                    take.player.SetTime((frame-1)/24f);take.graph.Evaluate(0);
                    drift=fingers.Select((t,i)=>Vector3.Distance(t.position,placed[i])).Max();
                    rotation=Quaternion.Angle(facing,fingers[0].rotation);
                }
                rows.AppendLine(FormattableString.Invariant($"{room}\t{take.action}\t{frame}\t{left:F3}\t{right:F3}\t{d:F6}\t{drift:F8}\t{rotation:F4}"));
            }
        }
    }finally{
        typeof(HistoricalPerformer).GetMethod("OnDestroy",flags).Invoke(performer,null);
        PrefabUtility.UnloadPrefabContents(prefab);
    }
}
foreach(var m in Resources.FindObjectsOfTypeAll<Material>())
    if(!materialIds.Contains(m.GetInstanceID()) && !AssetDatabase.Contains(m))UnityEngine.Object.DestroyImmediate(m);
return rows.ToString();
