using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    public sealed class GardenJarPorter:MonoBehaviour
    {
        [SerializeField] Transform porter,jar;
        [SerializeField] Vector2[] clayProfile;
        Figure worker;
        bool testingJar;
        JourneyRuntime story;
        string beat;
        float elapsed;
        Vector3 gaze;
        int feelingHand;
        void LateUpdate()
        {
            if(worker==null||!porter.gameObject.activeSelf || !story||story.Busy)return;
            elapsed+=Time.deltaTime;
            var outward=(worker.Shoulder(1)-worker.Shoulder(0)).normalized;
            var guest=worker.head.position+worker.Facing*1.1f-outward*.30f;
            float answer=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.65f,1.65f,elapsed));
            var look=testingJar?Vector3.Lerp(jar.position,guest,answer*.83f):guest;
            gaze=Vector3.Lerp(gaze,look,1-Mathf.Exp(-5.0f*Time.deltaTime));
            worker.Look(gaze,.92f);
            // The testing wrist stays registered to the clay. The other hand
            // indicates the path only once, when the traveller can take the jar.
            int free=testingJar?1-feelingHand:1;
            float show=testingJar?0:Mathf.SmoothStep(0,1,Mathf.InverseLerp(.38f,.92f,elapsed))*
                (1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(2.10f,2.84f,elapsed)));
            float sign=free==0?-1:1;
            var rest=worker.Shoulder(free)+outward*(sign*.115f)+worker.Facing*.072f+Vector3.down*.52f;
            worker.Grip(free,rest+worker.Facing*(show*.16f)+Vector3.up*(show*.19f),
                Vector3.down+worker.Facing*(.16f+1.35f*show),.30f-.11f*show,
                -outward*sign-Vector3.up*show);
        }
        public bool TryView(out Vector3 eye,out Vector3 focus)
        {
            eye=focus=Vector3.zero;
            if(!testingJar||worker==null||!worker.head||!jar)return false;
            var rim=jar.position+Vector3.up*.16f;
            focus=Vector3.Lerp(rim,worker.head.position,.52f);
            eye=focus+transform.TransformDirection(new Vector3(-1.25f,.43f,1.73f));
            return true;
        }
        public void Configure(Transform person,Transform vessel)
        {
            porter=person;jar=vessel;
#if UNITY_EDITOR
            var filter=jar.GetComponentInChildren<MeshFilter>();
            var clay=filter.sharedMesh.vertices.Select(v=>filter.transform.TransformPoint(v)-jar.position).ToArray();
            var faces=filter.sharedMesh.triangles;
            // An inner-wall ring can have its own height. Intersect the exterior
            // triangles at that height as well before choosing the outside radius.
            clayProfile=clay.Select(p=>Mathf.RoundToInt(p.y*10000)).Distinct().OrderBy(h=>h)
                .Select(h=>{
                    float height=h*.0001f,radius=0f;
                    for(int i=0;i<faces.Length;i+=3)for(int edge=0;edge<3;edge++){
                        var a=clay[faces[i+edge]];var b=clay[faces[i+(edge+1)%3]];
                        if(height<Mathf.Min(a.y,b.y)-.0001f||height>Mathf.Max(a.y,b.y)+.0001f)continue;
                        var p=Vector3.Lerp(a,b,Mathf.InverseLerp(a.y,b.y,height));
                        radius=Mathf.Max(radius,Vector3.ProjectOnPlane(p,Vector3.up).magnitude);
                    }
                    return new Vector2(height,radius);
                }).ToArray();
#endif
        }
        float ClayRadius(float height)
        {
            for(int i=1;i<clayProfile.Length;i++){
                var a=clayProfile[i-1];var b=clayProfile[i];
                if(height<=b.x)return Mathf.Lerp(a.y,b.y,Mathf.InverseLerp(a.x,b.x,height));
            }
            return clayProfile[clayProfile.Length-1].y;
        }
        void FeelJar(int hand,Vector3 contact,Vector3 direction,Vector3 side)
        {
            // The dorsoradial wrist rests on the clay. Turning the palm lets
            // the thumb pad and fingertips pass beside the vessel opening.
            var palm=Quaternion.AngleAxis(70f,direction)*-side;
            worker.Grip(hand,contact,direction,.27f,palm);
            var skin=porter.GetComponentsInChildren<SkinnedMeshRenderer>()
                .FirstOrDefault(r=>r.name=="TeaMakerRoastBody"||r.name=="HostSkin");
            if(!skin||clayProfile==null||clayProfile.Length<2)return;
            var baked=new Mesh();var vertices=new List<Vector3>();
            for(int step=0;step<6;step++){
                skin.BakeMesh(baked);baked.GetVertices(vertices);
                float gap=float.PositiveInfinity;
                foreach(var p in vertices){
                    var world=skin.transform.TransformPoint(p);
                    var relative=world-jar.position;
                    if(relative.y<0f||relative.y>clayProfile[clayProfile.Length-1].x)continue;
                    gap=Mathf.Min(gap,Vector3.ProjectOnPlane(relative,Vector3.up).magnitude-ClayRadius(relative.y));
                }
                const float clearance=.0012f;
                if(float.IsInfinity(gap)||Mathf.Abs(gap-clearance)<.0005f)break;
                contact+=side*Mathf.Clamp(clearance-gap,-.035f,.035f);
                worker.Grip(hand,contact,direction,.27f,palm);
            }
            Destroy(baked);
        }
        public void Restore(string node)
        {
            if(story==null)story=FindFirstObjectByType<JourneyRuntime>();
            bool testing=testingJar=node=="jarLeaves";
            porter.gameObject.SetActive(testing||node=="jarWalk");
            if(!porter.gameObject.activeSelf)return;
            if(worker==null)worker=new Figure(porter);
            worker.Neutral();
            worker.Place(testing?worker.basePosition:new Vector3(-.06f,0,-.96f),0);
            worker.Face(transform.TransformDirection(testing?Quaternion.AngleAxis(-5f,Vector3.up)*new Vector3(-.70f,0,.72f):new Vector3(-.92f,0,-.39f)));
            worker.RelaxArm(0,0);worker.RelaxArm(1,0);
            if(beat!=node){
                elapsed=0;gaze=testing?jar.position:worker.head.position+worker.Facing;beat=node;
            }
            if(!testing)return;
            // The wrist checks the cooled jar on its own shelf, away from the fire.
            var side=Vector3.ProjectOnPlane(porter.position-jar.position,Vector3.up).normalized;
            int hand=feelingHand=worker.NearHand(jar.position);
            var wall=jar.position+side*.085f+Vector3.up*.130f;
            var direction=(Vector3.Cross(Vector3.up,side)+side*.16f-Vector3.up*.60f).normalized;
            var knuckle=wall+direction*Vector3.Distance(worker.Wrist(hand),worker.Knuckle(hand));
            worker.BendOverWork(10f);
            FeelJar(hand,knuckle,direction,side);
            worker.Look(jar.position,.58f);
        }
    }
}
