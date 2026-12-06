using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // This is a copy of the upward-facing pavement triangles in the playable area.
    // It adds no physics collider to the camera, walking routes, seats or tableware.
    public sealed class StageFloor : MonoBehaviour
    {
        [SerializeField] Vector3[] triangles;
        readonly Dictionary<Vector2Int,List<int>> cells=new Dictionary<Vector2Int,List<int>>();
        internal static StageFloor Current {get;private set;}
        static Vector2Int Cell(Vector3 p)=>new Vector2Int(Mathf.FloorToInt(p.x*2),Mathf.FloorToInt(p.z*2));
        void OnEnable(){Current=this;}
        void OnDisable(){if(Current==this)Current=null;}
        void Index()
        {
            if(cells.Count!=0 || triangles==null)return;
            for(int i=0;i<triangles.Length;i+=3){
                var a=triangles[i];var b=triangles[i+1];var c=triangles[i+2];
                var lo=Cell(Vector3.Min(a,Vector3.Min(b,c)));var hi=Cell(Vector3.Max(a,Vector3.Max(b,c)));
                lo=Vector2Int.Max(lo,new Vector2Int(-20,-20));hi=Vector2Int.Min(hi,new Vector2Int(20,20));
                for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++){
                    var key=new Vector2Int(x,z);if(!cells.TryGetValue(key,out var indices))cells[key]=indices=new List<int>();
                    indices.Add(i);
                }
            }
        }
        public bool Support(Vector3 world,out float height)
        {
            Index();
            var p=transform.InverseTransformPoint(world);height=float.NegativeInfinity;
            if(!cells.TryGetValue(Cell(p),out var candidates))return false;
            foreach(int i in candidates){
                var a=triangles[i];var u=triangles[i+1]-a;var v=triangles[i+2]-a;
                float det=u.x*v.z-u.z*v.x;var t=p-a;
                float b=(t.x*v.z-t.z*v.x)/det,c=(u.x*t.z-u.z*t.x)/det;
                if(b<-.00001f||c<-.00001f||b+c>1.00001f)continue;
                float y=a.y+b*u.y+c*v.y;
                if(y<=p.y+.205f && y>height)height=y;
            }
            if(float.IsNegativeInfinity(height))return false;
            height=transform.TransformPoint(new Vector3(p.x,height,p.z)).y;
            return true;
        }
#if UNITY_EDITOR
        public static void Capture(GameObject root,string room)
        {
            var result=new List<Vector3>();
            foreach(var part in root.GetComponentsInChildren<MeshFilter>(true)){
                string n=part.name;
                bool ground=n=="RoomArchitecture"||n=="East crossing and tea terraces"||n=="East worn tea inn paving"||
                    n=="East reading verandah paving"||n=="East spring cobble paths"||
                    n=="Road – packed wheel shoulder"||n=="Road – loose granite and shaded runnel"||
                    n=="Road – scarred earth and moss transitions"||n=="Kitayama – continuous valley terrain"||n.StartsWith("Bridge plank");
                if(!ground||!part.sharedMesh)continue;
                var mesh=part.sharedMesh;var vs=mesh.vertices;var transform=root.transform.worldToLocalMatrix*part.transform.localToWorldMatrix;
                for(int j=0;j<vs.Length;j++)vs[j]=transform.MultiplyPoint3x4(vs[j]);
                var ix=mesh.triangles;
                for(int j=0;j<ix.Length;j+=3){
                    var a=vs[ix[j]];var b=vs[ix[j+1]];var c=vs[ix[j+2]];
                    var normal=Vector3.Cross(b-a,c-a);
                    if(Mathf.Abs(normal.y)<=.69f*normal.magnitude||Mathf.Abs(normal.y)<.0000005f)continue;
                    var lo=Vector3.Min(a,Vector3.Min(b,c));var hi=Vector3.Max(a,Vector3.Max(b,c));
                    float ceiling=n=="RoomArchitecture"&&room!="garden"?.085f:.42f;
                    if(lo.y>ceiling||hi.y<-.65f||lo.x>10||hi.x< -10||lo.z>10||hi.z< -10)continue;
                    result.Add(a);result.Add(b);result.Add(c);
                }
            }
            var map=root.AddComponent<StageFloor>();map.triangles=result.ToArray();
            if(result.Count==0)throw new System.InvalidOperationException("No visible ground to support footwear in "+room);
        }
#endif
    }
}
