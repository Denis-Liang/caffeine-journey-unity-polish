using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace CaffeineJourney.Remake.Validation
{
    [DefaultExecutionOrder(31600)]
    public sealed class StationBodyEvidence : MonoBehaviour
    {
        sealed class Track
        {
            public string actor,side;
            public Transform head,wrist,knuckle;
            public Vector3 palmLocal,headForwardLocal;
        }
        readonly List<Track> tracks=new();
        JourneyRuntime game;
        StreamWriter writer;
        string node,action;
        StoryProgress lastSlot;
        float nextSample;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach(){
            var args=Environment.GetCommandLineArgs();
            int at=Array.IndexOf(args,"-journey-body-review");
            if(at<0 || at+1==args.Length || !Path.IsPathRooted(args[at+1]))return;
            Directory.CreateDirectory(args[at+1]);
            var probe=new GameObject("Body performance evidence").AddComponent<StationBodyEvidence>();
            probe.writer=new StreamWriter(Path.Combine(args[at+1],"body-review.tsv"));
            probe.writer.WriteLine("frame\ttime_s\tnode\taction\tactor\tside\tknuckle_x\tknuckle_y\tknuckle_z\tpalm_x\tpalm_y\tpalm_z\thead_x\thead_y\thead_z\tlook_x\tlook_y\tlook_z");
        }
        void Start(){
            game=FindFirstObjectByType<JourneyRuntime>();
            if(game)game.ActionStarted+=NoteAction;
        }
        void NoteAction(string id){action=id;}
        void Bind(){
            tracks.Clear();var reported=new HashSet<int>();
            foreach(var skin in FindObjectsByType<SkinnedMeshRenderer>(FindObjectsSortMode.None)){
                if(!skin.enabled || !skin.sharedMesh)continue;
                var bones=skin.bones;var bind=skin.sharedMesh.bindposes;
                if(bones.Length!=bind.Length)continue;
                int Index(string name)=>Array.FindIndex(bones,b=>b&&b.name==name);
                var h=Index("Head");var hip=Index("Hips");
                int left=Index("UpperArm.L"),right=Index("UpperArm.R");
                if(h<0||hip<0||left<0||right<0)continue;
                Vector3 Point(int i)=>bind[i].inverse.MultiplyPoint3x4(Vector3.zero);
                var across=(Point(right)-Point(left)).normalized;
                var up=(Point(h)-Point(hip)).normalized;
                var forward=Vector3.Cross(across,up).normalized;
                foreach(var side in new[]{"L","R"}){
                    var w=Index("Hand."+side);var k=Index("Middle1."+side);
                    int index=Index("Index1."+side),little=Index("Little1."+side);
                    if(w<0||k<0||index<0||little<0||!reported.Add(bones[w].GetInstanceID()))continue;
                    var surface=Vector3.Cross(Point(k)-Point(w),Point(index)-Point(little)).normalized;
                    var inward=side=="L"?across:-across;
                    if(Vector3.Dot(surface,inward)<0)surface=-surface;
                    var rig=bones[hip].parent;
                    tracks.Add(new Track{actor=rig.parent.name+"/"+rig.name,side=side,head=bones[h],wrist=bones[w],knuckle=bones[k],
                        palmLocal=bind[w].MultiplyVector(surface).normalized,headForwardLocal=bind[h].MultiplyVector(forward).normalized});
                }
            }
        }
        void LateUpdate(){
            if(!game||game.State==null||game.Overlay||writer==null)return;
            bool changed=game.CurrentNodeId!=node || lastSlot!=game.State;
            if(!changed&&Time.unscaledTime<nextSample)return;
            if(changed){node=game.CurrentNodeId;lastSlot=game.State;Bind();writer.Flush();}
            nextSample=Time.unscaledTime+1f/15;
            foreach(var tr in tracks){
                if(!tr.knuckle || !tr.knuckle.gameObject.activeInHierarchy)continue;
                var p=tr.knuckle.position;var h=tr.head.position;
                var n=tr.wrist.localToWorldMatrix.MultiplyVector(tr.palmLocal).normalized;
                var d=tr.head.localToWorldMatrix.MultiplyVector(tr.headForwardLocal).normalized;
                writer.WriteLine(string.Format(CultureInfo.InvariantCulture,
                    "{0}\t{1:F4}\t{2}\t{3}\t{4}\t{5}\t{6:F4}\t{7:F4}\t{8:F4}\t{9:F4}\t{10:F4}\t{11:F4}\t{12:F4}\t{13:F4}\t{14:F4}\t{15:F4}\t{16:F4}\t{17:F4}",
                    Time.frameCount,Time.unscaledTime,node,game.InSequence?action:"idle",tr.actor,tr.side,p.x,p.y,p.z,n.x,n.y,n.z,h.x,h.y,h.z,d.x,d.y,d.z));
            }
        }
        void OnDestroy(){if(game)game.ActionStarted-=NoteAction;writer?.Dispose();}
    }
}
