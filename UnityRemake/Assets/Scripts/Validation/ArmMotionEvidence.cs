using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake.Validation
{
    // Opt-in observer only. Read the final skinning transforms after all animation owners.
    [DefaultExecutionOrder(31000)]
    public sealed class ArmMotionEvidence : MonoBehaviour
    {
        sealed class Arm
        {
            public Transform shoulder, elbow, hand, knuckle, hip, chest, opposite;
            public Quaternion wristBind, foreBind;
            public Vector3 palmAxis, foreAxis;
            public string actor, side;
        }
        JourneyRuntime story;
        readonly List<Arm> arms = new();
        StreamWriter writer;
        string lastNode, action;
        StoryProgress lastSlot;
        int run;
        static readonly CultureInfo Format = CultureInfo.InvariantCulture;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            var args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-journey-joints");
            if(i<0 || i+1>=args.Length || !Path.IsPathRooted(args[i+1]))return;
            var monitor=new GameObject("Arm motion measurements").AddComponent<ArmMotionEvidence>();
            Directory.CreateDirectory(args[i+1]);
            monitor.writer=new StreamWriter(Path.Combine(args[i+1],"arm-motion.tsv"));
            monitor.writer.WriteLine("frame\ttime_s\tnode\taction\ttake\tactor\trig\tside\twrist_swing_deg\twrist_roll_deg\tforearm_roll_deg\telbow_deg\tlocal_qx\tlocal_qy\tlocal_qz\tlocal_qw\ttorso_core_gap_m");
        }
        void Start()
        {
            story=FindFirstObjectByType<JourneyRuntime>();
            if(story)story.ActionStarted+=OnAction;
        }
        void OnAction(string id){action=id;run++;}
        void Bind()
        {
            arms.Clear();
            var seen=new HashSet<int>();
            foreach(var skin in FindObjectsByType<SkinnedMeshRenderer>(FindObjectsSortMode.None))
            {
                var bones=skin.bones;
                if(!skin.enabled || !skin.sharedMesh || bones.Length==0)continue;
                var poses=skin.sharedMesh.bindposes;
                if(poses.Length!=bones.Length)continue;
                int Index(string name)=>Array.FindIndex(bones,b=>b && b.name==name);
                int torso=Index("Chest"),pelvis=Index("Hips");
                if(torso<0 || pelvis<0)continue;
                foreach(var side in new[]{"L","R"}){
                    int a=Index("UpperArm."+side), b=Index("Forearm."+side), c=Index("Hand."+side), d=Index("Middle1."+side);
                    int other=Index("UpperArm."+(side=="L"?"R":"L"));
                    if(a<0 || b<0 || c<0 || d<0 || other<0 || !seen.Add(bones[c].GetInstanceID()))continue;
                    var ident=bones[pelvis].parent;
                    string label=ident?ident.name:"rig";
                    if(ident && ident.parent)label=ident.parent.name+"/"+label;
                    arms.Add(new Arm{shoulder=bones[a],elbow=bones[b],hand=bones[c],knuckle=bones[d],opposite=bones[other],
                        hip=bones[pelvis],chest=bones[torso],actor=label,side=side,
                        wristBind=(poses[b]*poses[c].inverse).rotation,foreBind=(poses[a]*poses[b].inverse).rotation,
                        palmAxis=((Vector3)(poses[c]*poses[d].inverse).GetColumn(3)).normalized,
                        foreAxis=((Vector3)(poses[b]*poses[c].inverse).GetColumn(3)).normalized});
                }
            }
        }
        static float Roll(Quaternion q,Vector3 axis)
        {
            return Mathf.DeltaAngle(0,2*Mathf.Rad2Deg*Mathf.Atan2(q.x*axis.x+q.y*axis.y+q.z*axis.z,q.w));
        }
        static float CoreGap(Arm a)
        {
            var bottom=a.hip.position;
            var top=a.chest.position;
            var along=top-bottom;
            float t=Mathf.Clamp01(Vector3.Dot(a.knuckle.position-bottom,along)/Mathf.Max(.0001f,along.sqrMagnitude));
            // A conservative central capsule, used only to flag a hand deep inside the torso.
            float radius=Vector3.Distance(a.shoulder.position,a.opposite.position)*.26f;
            return Vector3.Distance(a.knuckle.position,bottom+along*t)-radius;
        }
        void LateUpdate()
        {
            if(writer==null || !story || story.State==null || story.Overlay)return;
            var node=story.CurrentNodeId;
            if(node!=lastNode || lastSlot!=story.State){Bind();lastNode=node;lastSlot=story.State;}
            bool carry=node=="basketWalk" || node=="jarWalk" || node=="salonCarryWalk";
            if(!story.InSequence && !carry && !story.AtPan)return;
            var name=story.InSequence?action:(carry?"walk":story.PanRaised?"panUp":"panDown");
            foreach(var a in arms){
                if(!a.hand || !a.hand.gameObject.activeInHierarchy)continue;
                var wrist=Quaternion.Inverse(a.wristBind)*Quaternion.Inverse(a.elbow.rotation)*a.hand.rotation;
                var fore=Quaternion.Inverse(a.foreBind)*Quaternion.Inverse(a.shoulder.rotation)*a.elbow.rotation;
                float flex=Vector3.Angle(a.palmAxis,wrist*a.palmAxis);
                float elbow=Vector3.Angle(a.elbow.position-a.shoulder.position,a.hand.position-a.elbow.position);
                writer.WriteLine(string.Format(Format,"{0}\t{1:F5}\t{2}\t{3}\t{4}\t{5}\t{6}\t{7}\t{8:F3}\t{9:F3}\t{10:F3}\t{11:F3}\t{12:F6}\t{13:F6}\t{14:F6}\t{15:F6}\t{16:F4}",
                    Time.frameCount,Time.timeAsDouble,node,name,run,a.actor,a.hip.GetInstanceID(),a.side,flex,Roll(wrist,a.palmAxis),
                    Roll(fore,a.foreAxis),elbow,wrist.x,wrist.y,wrist.z,wrist.w,CoreGap(a)));
            }
        }
        void OnDestroy(){if(story)story.ActionStarted-=OnAction;writer?.Dispose();}
    }
}
