// Run via Unity Pipeline script eval. Only the fresh temporary directory below is written.
using System.IO;
using System;
using System.Linq;
using CaffeineJourney.Remake;
using UnityEngine;
var graph=JsonUtility.FromJson<JourneyGraph>(Resources.Load<TextAsset>("JourneyGraph").text);
graph.Initialize();
string scratch=Path.Combine(Path.GetTempPath(),"cj-remake-player-tests","saves-"+Guid.NewGuid().ToString("N"));
var files=new JourneySaves(graph,scratch);
foreach(var name in new[]{"personal","classroom","kyoto"}){
    var fresh=StoryProgress.Fresh(name,name=="classroom");
    files.Store(fresh);
}
var first=files.Load("personal",false);
first.node="carbonylStudy";first.Set("touchedAtom","O");StoryProgress.AddOnce(first.seen,first.node);files.Store(first);
first.node="nitrogenStudy";first.Set("touchedAtom","N");StoryProgress.AddOnce(first.seen,first.node);files.Store(first);
string primary=Path.Combine(scratch,"personal.json"),backup=primary+".bak";
if(!File.Exists(backup))throw new Exception("Second checkpoint did not create a backup");
File.WriteAllText(primary,"{\"unclosed\":");
var afterCorruption=new JourneySaves(graph,scratch);
var recovered=afterCorruption.Load("personal",true);
if(recovered.node!="carbonylStudy"||recovered.Get("touchedAtom")!="O"||afterCorruption.Notice!="backup")
    throw new Exception("Corrupted primary did not restore the exact last complete checkpoint");
bool classroomUntouched=afterCorruption.Load("classroom",false).chinese;
bool kyotoUntouched=afterCorruption.Load("kyoto",false).node=="kyotoArrival";
if(!classroomUntouched||!kyotoUntouched)throw new Exception("Recovery crossed a mode boundary");
File.WriteAllText(backup,"{\"unclosed\":");
var bothCorrupt=new JourneySaves(graph,scratch);
var reset=bothCorrupt.Load("personal",false);
if(reset.node!="molecule"||reset.evidence.Count!=0||bothCorrupt.Notice!="damaged")throw new Exception("Fresh fallback failed");
return new{engine=Application.unityVersion,passed=true,corruptPrimaryRestoredNode=recovered.node,
    recoveredAtom=recovered.Get("touchedAtom"),bothCorruptFallback=reset.node,classroomUntouched,kyotoUntouched,
    scope="Actual Unity serialization and three isolated on-disk slot files under a unique temporary test directory."};

