using UnityEngine;
using UnityEngine.Rendering;
namespace CaffeineJourney.Remake
{
    // One level meniscus per real vessel. Its edge follows the angled inner wall; the surface stays level.
    internal sealed class TeaLiquidSurface
    {
        readonly Transform foot,rim,axisX,axisZ;
        readonly Mesh mesh;
        readonly GameObject model;
        const int Sides=36;
        readonly Vector3[] vertices=new Vector3[Sides+1];
        public TeaLiquidSurface(HistoricalStage stage,string vessel,Material surface)
        {
            foot=stage.ObjectNamed(vessel+"FluidFoot");rim=stage.ObjectNamed(vessel+"FluidTop");
            axisX=stage.ObjectNamed(vessel+"FluidR");axisZ=stage.ObjectNamed(vessel+"FluidF");
            model=new GameObject(vessel+" liquor surface");model.transform.SetParent(stage.transform,false);
            var filter=model.AddComponent<MeshFilter>();var renderer=model.AddComponent<MeshRenderer>();
            renderer.sharedMaterial=surface;renderer.shadowCastingMode=ShadowCastingMode.Off;
            mesh=new Mesh{name=vessel+" meniscus"};mesh.MarkDynamic();filter.sharedMesh=mesh;
            int[] triangles=new int[Sides*3];for(int i=0;i<Sides;i++){triangles[i*3]=0;triangles[i*3+1]=1+(i+1)%Sides;triangles[i*3+2]=1+i;}
            mesh.vertices=vertices;mesh.triangles=triangles;
        }
        public float Height{get;private set;}
        public void Set(float amount)
        {
            bool visible=amount>.008f && foot && rim && axisX && axisZ;
            model.SetActive(visible);if(!visible){if(foot)Height=foot.position.y;return;}
            var x=axisX.position-rim.position;var z=axisZ.position-rim.position;
            float lowRim=rim.position.y-Mathf.Sqrt(x.y*x.y+z.y*z.y)-.002f;
            float plane=Mathf.Min(Mathf.Lerp(foot.position.y,rim.position.y-.005f,amount),lowRim);
            Height=plane;
            Vector3 centre=Vector3.zero;
            for(int i=0;i<Sides;i++){
                float a=2*Mathf.PI*i/Sides;Vector3 ring=x*Mathf.Cos(a)+z*Mathf.Sin(a);
                Vector3 bottom=foot.position+ring*.38f,top=rim.position+ring;
                float t=Mathf.InverseLerp(bottom.y,top.y,plane);
                var p=Vector3.Lerp(bottom,top,t);p.y=plane;
                vertices[1+i]=model.transform.InverseTransformPoint(p);centre+=vertices[1+i];
            }
            vertices[0]=centre/Sides;mesh.vertices=vertices;mesh.RecalculateNormals();mesh.RecalculateBounds();
        }
        public void Release(){if(mesh)Object.Destroy(mesh);}
    }
}

