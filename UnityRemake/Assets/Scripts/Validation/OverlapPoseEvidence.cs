using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake.Validation
{
    // Captures the transforms used to render each actor and nearby piece of scenery.
    // Imported triangle meshes travel separately. No survey object exists in normal play.
    [DefaultExecutionOrder(31500)]
    public sealed class OverlapPoseEvidence : MonoBehaviour
    {
        sealed class Entry
        {
            public Renderer renderer;
            public Mesh mesh;
            public Transform[] bones;
            public Transform rig;
            public int id;
            public bool procedural;
        }

        JourneyRuntime story;
        BinaryWriter output;
        StreamWriter frames;
        Entry[] parts=Array.Empty<Entry>();
        readonly Dictionary<Renderer,Entry> known=new();
        readonly HashSet<Transform> transforms=new();
        readonly List<Entry> present=new();
        readonly Dictionary<Transform,Bounds> actors=new();
        int sample, nextId;
        string lastNode,activeAction="",previousPhase;
        float nextSample;
        bool everyFrame;
        static string PathOf(Transform t)=>t.parent ? PathOf(t.parent)+"/"+t.name : t.name;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            var args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-journey-overlap-survey");
            if(i<0 || i+1>=args.Length || !Path.IsPathRooted(args[i+1]))return;
            var folder=Directory.CreateDirectory(args[i+1]).FullName;
            var probe=new GameObject("Render mesh overlap survey").AddComponent<OverlapPoseEvidence>();
            probe.everyFrame=Array.IndexOf(args,"-journey-overlap-every-frame")>=0;
            probe.output=new BinaryWriter(new GZipStream(File.Create(Path.Combine(folder,"poses.bin.gz")),System.IO.Compression.CompressionLevel.Fastest));
            probe.frames=new StreamWriter(Path.Combine(folder,"coverage.tsv")){AutoFlush=true};
            probe.frames.WriteLine("sample\tframe\tnode\taction\tactors\trenderers");
        }

        public static string MeshKey(Mesh mesh)
        {
            // Bounds distinguish same-named meshes across the various character FBXs.
            var b=mesh.bounds;
            return FormattableString.Invariant($"{mesh.name}|{mesh.vertexCount}|{mesh.subMeshCount}|{mesh.GetIndexCount(0)}|{b.center.x:F4},{b.center.y:F4},{b.center.z:F4}|{b.size.x:F4},{b.size.y:F4},{b.size.z:F4}");
        }

        void Start()
        {
            story=FindFirstObjectByType<JourneyRuntime>();
            if(story)story.ActionStarted+=Action;
        }
        void Action(string id){activeAction=id;nextSample=0;}
        void Refresh()
        {
            var sceneParts=new List<Entry>();
            foreach(var renderer in FindObjectsByType<Renderer>(FindObjectsInactive.Include,FindObjectsSortMode.None)){
                if(!renderer || !renderer.gameObject.scene.IsValid())continue;
                var skin=renderer as SkinnedMeshRenderer;
                var mesh=skin?skin.sharedMesh:(renderer as MeshRenderer)?.GetComponent<MeshFilter>()?.sharedMesh;
                if(!mesh || mesh.subMeshCount==0)continue;
                if(!known.TryGetValue(renderer,out var e) || e.mesh!=mesh){
                    var bones=skin?skin.bones:Array.Empty<Transform>();
                    var hips=Array.Find(bones,b=>b && (b.name=="Hips" || b.name=="hips"));
                    var rig=hips?hips.parent:null;
                    bool procedural=mesh.isReadable && (mesh.name=="Creased periodical" || mesh.name=="Moving column of tea" || mesh.name.EndsWith(" meniscus",StringComparison.Ordinal));
                    e=new Entry{renderer=renderer,mesh=mesh,bones=bones,rig=rig,id=++nextId,procedural=procedural};
                    known[renderer]=e;
                    output.Write((byte)1); output.Write(e.id); output.Write(PathOf(renderer.transform));
                    output.Write(rig?PathOf(rig):""); output.Write(MeshKey(mesh)); output.Write(bones.Length);
                    foreach(var bone in bones)output.Write(bone?bone.GetInstanceID():0);
                    output.Write(renderer.transform.GetInstanceID());
                    output.Write(string.Join("|",renderer.sharedMaterials.Select(m=>m?m.name:"")));
                    if(bones.Length>0){
                        output.Write((byte)4);output.Write(e.id);output.Write(bones.Length);
                        foreach(var bone in bones)output.Write(bone?bone.name:"");
                    }
                }
                sceneParts.Add(e);
            }
            parts=sceneParts.ToArray();
        }
        static bool Live(Entry e)=>e.renderer && e.renderer.enabled && !e.renderer.forceRenderingOff && e.renderer.gameObject.activeInHierarchy;
        void LateUpdate()
        {
            if(output==null || !story || story.State==null || story.Overlay)return;
            var node=story.CurrentNodeId;
            var phase=story.InSequence?activeAction:(story.AtPan?(story.PanRaised?"pan raised":"pan resting"):"idle");
            bool changed=node!=lastNode || phase!=previousPhase;
            if(!everyFrame && !changed && Time.unscaledTime<nextSample)return;
            if(changed)Refresh();
            nextSample=Time.unscaledTime+(story.InSequence || story.Delivering ? .40f:1.0f);
            lastNode=node;previousPhase=phase;
            actors.Clear();present.Clear();transforms.Clear();
            foreach(var e in parts){
                if(!e.rig || !Live(e))continue;
                if(!actors.TryGetValue(e.rig,out var bounds))bounds=e.renderer.bounds;
                else bounds.Encapsulate(e.renderer.bounds);
                actors[e.rig]=bounds;
            }
            foreach(var e in parts){
                if(!Live(e))continue;
                if(!e.rig){
                    bool nearby=false;
                    foreach(var actor in actors.Values){
                        var search=actor;search.Expand(.14f);
                        if(search.Intersects(e.renderer.bounds)){nearby=true;break;}
                    }
                    if(!nearby)continue;
                }
                present.Add(e);transforms.Add(e.renderer.transform);
                foreach(var bone in e.bones)if(bone)transforms.Add(bone);
            }
            foreach(var e in present){
                if(!e.procedural)continue;
                output.Write((byte)3);output.Write(e.id);
                var vertices=e.mesh.vertices;
                output.Write(vertices.Length);
                foreach(var v in vertices){output.Write(v.x);output.Write(v.y);output.Write(v.z);}
                var indices=e.mesh.triangles;
                output.Write(indices.Length);
                foreach(int index in indices)output.Write(index);
            }
            output.Write((byte)2);output.Write(++sample);output.Write(Time.frameCount);output.Write(node);output.Write(phase);
            output.Write(transforms.Count);
            foreach(var t in transforms){
                output.Write(t.GetInstanceID());
                var m=t.localToWorldMatrix;
                for(int row=0;row<3;row++)for(int col=0;col<4;col++)output.Write(m[row,col]);
            }
            output.Write(present.Count);
            foreach(var e in present){
                output.Write(e.id);
                var shape=e.renderer as SkinnedMeshRenderer;
                int count=shape?e.mesh.blendShapeCount:0;
                output.Write(count);
                for(int j=0;j<count;j++)output.Write(shape.GetBlendShapeWeight(j));
            }
            frames.WriteLine($"{sample}\t{Time.frameCount}\t{node}\t{phase}\t{actors.Count}\t{present.Count}");
        }
        void OnDestroy(){if(story)story.ActionStarted-=Action;frames?.Dispose();output?.Dispose();}
        void OnApplicationQuit(){frames?.Dispose();output?.Dispose();frames=null;output=null;}
    }
}
