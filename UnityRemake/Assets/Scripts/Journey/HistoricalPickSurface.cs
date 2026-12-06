using UnityEngine;

namespace CaffeineJourney.Remake
{
    // Local triangles of the handful of objects the player can manipulate. Production
    // bakes them in the Editor so hidden GPU-only models never need runtime cooking.
    public sealed class HistoricalPickSurface : MonoBehaviour
    {
        [SerializeField] Vector3[] vertices;
        [SerializeField] int[] triangles;
        MeshRenderer painted;

#if UNITY_EDITOR
        public void Bake(Mesh mesh)
        {
            vertices=mesh.vertices;
            triangles=mesh.triangles;
            if(vertices.Length==0 || triangles.Length<3)
                throw new System.IO.InvalidDataException("No pointer faces on "+mesh.name);
        }
#endif
        public bool Hit(Ray worldRay, Camera lens, Vector2 pixel, bool bridgeLeafGaps)
        {
            if(!painted)painted=GetComponent<MeshRenderer>();
            if(!painted || !painted.enabled || !painted.gameObject.activeInHierarchy)return false;
            var bounds=painted.bounds;
            if(bridgeLeafGaps){
                // A bit of air separates the seven curled leaves. A finger-sized patch
                // at their visible centre belongs to the cluster, never to the whole pan.
                Vector3 centre=lens.WorldToScreenPoint(bounds.center);
                if(centre.z>lens.nearClipPlane && Vector2.Distance(pixel,centre)<=Mathf.Clamp(Screen.height*.0074f,4,10))return true;
            }
            if(!bounds.IntersectRay(worldRay))return false;
            var toLocal=transform.worldToLocalMatrix;
            var origin=toLocal.MultiplyPoint3x4(worldRay.origin);
            var direction=toLocal.MultiplyVector(worldRay.direction).normalized;
            for(int i=0;i<triangles.Length;i+=3){
                var a=vertices[triangles[i]];
                var ab=vertices[triangles[i+1]]-a;
                var ac=vertices[triangles[i+2]]-a;
                var h=Vector3.Cross(direction,ac);
                float det=Vector3.Dot(ab,h);
                if(Mathf.Abs(det)<1e-12f)continue;
                var start=origin-a;
                float u=Vector3.Dot(start,h)/det;
                if(u<0||u>1)continue;
                var q=Vector3.Cross(start,ab);
                float v=Vector3.Dot(direction,q)/det;
                if(v>=0 && u+v<=1 && Vector3.Dot(ac,q)/det>=0)return true;
            }
            return false;
        }
    }
}
