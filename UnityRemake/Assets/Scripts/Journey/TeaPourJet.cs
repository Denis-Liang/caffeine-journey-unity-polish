using UnityEngine;
using UnityEngine.Rendering;

namespace CaffeineJourney.Remake
{
    // A free-falling jet narrows as its vertical speed increases. A closed cross-section
    // keeps a silhouette and a reflected edge when the player looks along the counter.
    internal sealed class TeaPourJet
    {
        const int Rings=13,Sides=12;
        readonly Mesh mesh;
        readonly MeshRenderer renderer;
        readonly Transform origin;
        readonly Vector3[] vertices=new Vector3[Rings*Sides],normals=new Vector3[Rings*Sides];
        public TeaPourJet(Transform parent,Material tea)
        {
            var body=new GameObject("Decanted tea • free surface");
            origin=body.transform;origin.SetParent(parent,false);
            renderer=body.AddComponent<MeshRenderer>();renderer.sharedMaterial=tea;
            renderer.shadowCastingMode=ShadowCastingMode.Off;renderer.enabled=false;
            mesh=new Mesh{name="Moving column of tea"};mesh.MarkDynamic();
            body.AddComponent<MeshFilter>().sharedMesh=mesh;
            var triangles=new int[(Rings-1)*Sides*6];int n=0;
            for(int r=0;r<Rings-1;r++)for(int k=0;k<Sides;k++){
                int a=r*Sides+k,b=r*Sides+(k+1)%Sides;
                triangles[n++]=a;triangles[n++]=b;triangles[n++]=a+Sides;
                triangles[n++]=b;triangles[n++]=b+Sides;triangles[n++]=a+Sides;
            }
            mesh.vertices=vertices;mesh.triangles=triangles;
        }
        public void Draw(Vector3 lip,Vector3 water,bool on,float power)
        {
            renderer.enabled=on && power>.015f;
            if(!renderer.enabled)return;
            origin.position=lip;
            var delta=water-lip;
            var lateral=Vector3.ProjectOnPlane(delta,Vector3.up);
            for(int j=0;j<Rings;j++){
                float u=j/(Rings-1f),drop=(.35f*u+.65f*u*u)*delta.y;
                var path=lip+lateral*u+Vector3.up*drop;
                var tangent=(lateral+Vector3.up*(.35f+1.30f*u)*delta.y).normalized;
                var side=Vector3.Cross(tangent,Vector3.forward);
                if(side.sqrMagnitude<.001f)side=Vector3.Cross(tangent,Vector3.right);
                side.Normalize();
                var across=Vector3.Cross(tangent,side).normalized;
                float radius=Mathf.Lerp(.0014f,.0037f,power)/Mathf.Sqrt(1f+.65f*u);
                for(int k=0;k<Sides;k++){
                    float a=k*(2*Mathf.PI/Sides);
                    var normal=side*Mathf.Cos(a)+across*Mathf.Sin(a);
                    vertices[j*Sides+k]=origin.InverseTransformPoint(path+normal*radius);
                    normals[j*Sides+k]=origin.InverseTransformDirection(normal);
                }
            }
            mesh.vertices=vertices;mesh.normals=normals;mesh.RecalculateBounds();
        }
        public void Hide(){renderer.enabled=false;}
        public void Release(){if(mesh)Object.Destroy(mesh);}
    }
}
