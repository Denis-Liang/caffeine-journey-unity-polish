// With the native jarLeaves save loaded in Play Mode. Save deformed meshes
// and the two specified camera views. This does not change a source prefab.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using CaffeineJourney.Remake;
var game=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();
if(game.CurrentNodeId!="jarLeaves")throw new Exception(game.CurrentNodeId);
var part=UnityEngine.Object.FindFirstObjectByType<GardenJarPorter>();
var flags=BindingFlags.Instance|BindingFlags.NonPublic;
var jar=(Transform)part.GetType().GetField("jar",flags).GetValue(part);
var porter=(Transform)part.GetType().GetField("porter",flags).GetValue(part);
part.Configure(porter,jar);part.Restore("jarLeaves");
var skin=porter.GetComponentsInChildren<SkinnedMeshRenderer>().First(r=>r.name=="TeaMakerRoastBody"||r.name=="HostSkin");
var folder=Path.GetFullPath("../Delivery/OverlapWork/K-JarEditor");Directory.CreateDirectory(folder);
var baked=new Mesh();skin.BakeMesh(baked);
using(var writer=new BinaryWriter(File.Open(Path.Combine(folder,"jar-skin-and-fixtures.bin"),FileMode.Create))){
 void Vector(Vector3 p){writer.Write(p.x);writer.Write(p.y);writer.Write(p.z);}
 void Geometry(Mesh m,Transform tr){writer.Write(m.vertexCount);foreach(var v in m.vertices)Vector(tr.TransformPoint(v));var tri=m.triangles;writer.Write(tri.Length);foreach(int t in tri)writer.Write(t);}
 Geometry(baked,skin.transform);var bones=skin.bones;writer.Write(bones.Length);foreach(var b in bones){writer.Write(b.name);Vector(b.position);}
 foreach(var weight in skin.sharedMesh.boneWeights)writer.Write(weight.boneIndex0);
 var f=jar.GetComponentInChildren<MeshFilter>();Geometry(f.sharedMesh,f.transform);
}
UnityEngine.Object.Destroy(baked);
var main=Camera.main;var go=new GameObject("Jar proof camera");var cam=go.AddComponent<Camera>();cam.CopyFrom(main);cam.enabled=false;
void Image(string name,Vector3 eye,Vector3 centre,float fov){
 cam.transform.position=eye;cam.transform.rotation=Quaternion.LookRotation(centre-eye,Vector3.up);cam.fieldOfView=fov;
 var previous=RenderTexture.active;var rt=new RenderTexture(1280,720,24);var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
 cam.targetTexture=rt;cam.Render();RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1280,720),0,0);tex.Apply();
 File.WriteAllBytes(Path.Combine(folder,name+".jpg"),tex.EncodeToJPG(94));cam.targetTexture=null;RenderTexture.active=previous;rt.Release();UnityEngine.Object.Destroy(rt);UnityEngine.Object.Destroy(tex);
}
part.TryView(out var regular,out var focus);
Image("01-workspace",regular,focus,main.fieldOfView);
var point=jar.position+Vector3.up*.125f;
var side=Vector3.ProjectOnPlane(porter.position-jar.position,Vector3.up).normalized;
var tangent=Vector3.Cross(Vector3.up,side);
Image("02-workside",point+tangent*.43f+side*.10f+Vector3.up*.24f,point,43f);
Image("03-reverse",point-tangent*.45f+side*.13f+Vector3.up*.27f,point,43f);
UnityEngine.Object.Destroy(go);return folder;

