// Run in Play Mode only with the real jarLeaves save restored. Searches actual
// anatomically constrained IK poses and the complete skinned left hand.
using System;
using System.Linq;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using CaffeineJourney.Remake;
var game=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();
if(game.CurrentNodeId!="jarLeaves")throw new Exception(game.CurrentNodeId);
var part=UnityEngine.Object.FindFirstObjectByType<GardenJarPorter>();
part.Restore("jarLeaves");
var flags=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
object Field(object obj,string key)=>obj.GetType().GetField(key,flags).GetValue(obj);
var fig=Field(part,"worker");var jar=(Transform)Field(part,"jar");var porter=(Transform)Field(part,"porter");
var side=Vector3.ProjectOnPlane(porter.position-jar.position,Vector3.up).normalized;
var tan=Vector3.Cross(Vector3.up,side);var up=Vector3.up;
var skin=porter.GetComponentsInChildren<SkinnedMeshRenderer>().First(r=>r.name=="TeaMakerRoastBody"||r.name=="HostSkin");
var bones=skin.bones;var wrist=bones.First(b=>b.name=="Hand.L");var knuckle=bones.First(b=>b.name=="Middle1.L");var length=Vector3.Distance(wrist.position,knuckle.position);
int hand=(int)fig.GetType().GetMethod("NearHand").Invoke(fig,new object[]{jar.position});
var solver=((Array)Field(fig,"arms")).GetValue(hand);var frame=solver.GetType().GetField("frame",flags);
var grip=fig.GetType().GetMethods().Single(m=>m.Name=="Grip"&&m.GetParameters().Length==5);
var mesh=new Mesh();var verts=new List<Vector3>();var bw=skin.sharedMesh.boneWeights;
var selected=Enumerable.Range(0,bw.Length).Where(i=>{var b=bones[bw[i].boneIndex0];return b.name=="Forearm.L"||b==wrist||b.IsChildOf(wrist);}).ToArray();
var minY=jar.position.y; var filter=jar.GetComponentInChildren<MeshFilter>();
var clay=filter.sharedMesh.vertices.Select(v=>filter.transform.TransformPoint(v)-jar.position).ToArray();
var tri=filter.sharedMesh.triangles;
var heights=clay.Select(p=>Mathf.Round(p.y*10000)/10000).Distinct().OrderBy(h=>h).ToArray();
var outside=new float[heights.Length];
for(int n=0;n<heights.Length;n++)for(int j=0;j<tri.Length;j+=3)for(int e=0;e<3;e++){var a=clay[tri[j+e]];var b=clay[tri[j+(e+1)%3]];var y=heights[n];if(y<Mathf.Min(a.y,b.y)-.0001f||y>Mathf.Max(a.y,b.y)+.0001f)continue;var p=Vector3.Lerp(a,b,Mathf.InverseLerp(a.y,b.y,y));outside[n]=Mathf.Max(outside[n],Vector3.ProjectOnPlane(p,up).magnitude);}
float Gap(Vector3 p){p-=jar.position;if(p.y<.002f||p.y>heights.Last())return .5f;int n=1;while(n<heights.Length-1&&p.y>heights[n])n++;return Vector3.ProjectOnPlane(p,up).magnitude-Mathf.Lerp(outside[n-1],outside[n],Mathf.InverseLerp(heights[n-1],heights[n],p.y));}
var report=new List<string>();var dest=Path.GetFullPath("../Delivery/OverlapWork/K-JarEditor/search.tsv");
foreach(float outAim in new[]{-.35f,.16f,.6f,1.2f})foreach(float highAim in new[]{-.6f,.15f,.8f,1.6f})foreach(float turn in new[]{-70f,0f,70f,140f})foreach(float h in new[]{.105f,.13f}){
var aim=(tan+side*outAim+up*highAim).normalized;var normal=Quaternion.AngleAxis(turn,aim)*-side;
var wall=jar.position+up*h+side*.085f;var contact=wall+aim*length;float gap=0,near=0;Vector3 offset=Vector3.zero;
for(int step=0;step<5;step++){
 frame.SetValue(solver,-5);grip.Invoke(fig,new object[]{hand,contact,aim,.27f,normal});skin.BakeMesh(mesh);mesh.GetVertices(verts);gap=near=1;
 foreach(int i in selected){var v=skin.transform.TransformPoint(verts[i]);float d=Gap(v);gap=Mathf.Min(gap,d);if((wrist.position-v).sqrMagnitude<.0025f)near=Mathf.Min(near,d);}
 if(Mathf.Abs(gap-.0012f)<.0005f)break;
 var d0=Mathf.Clamp(.0012f-gap,-.065f,.065f);offset+=side*d0;contact+=side*d0;
}
report.Add(FormattableString.Invariant($"{outAim}\t{highAim}\t{turn}\t{h}\t{gap*1000:F2}\t{near*1000:F2}\t{Vector3.Dot(offset,side)*1000:F2}"));
}
File.WriteAllLines(dest,new[]{"out\thigh\troll\theight\tfullGapMm\twristGapMm\toffsetMm"}.Concat(report));UnityEngine.Object.Destroy(mesh);part.Restore("jarLeaves");return dest;

