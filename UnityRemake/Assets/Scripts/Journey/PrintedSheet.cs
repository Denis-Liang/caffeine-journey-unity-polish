using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed class PrintedSheet : MonoBehaviour
    {
        [SerializeField] Material[] english,chinese;
        Transform page,visual;
        Quaternion baseRotation;
        Mesh mesh;
        MeshRenderer ink;
        const int Steps=12;
        readonly Vector3[] verts=new Vector3[(Steps+1)*(Steps+1)*4];
        float fold=-1,requested=.96f;
        float requestedTension,tension=-1;
        JourneyRuntime game;
        bool wasChinese;
        public void Configure(Material[] en,Material[] zh){english=en;chinese=zh;}
        public void Bind(Transform props,JourneyRuntime runtime)
        {
            page=props;game=runtime;baseRotation=page.rotation;
            foreach(var r in page.GetComponentsInChildren<Renderer>(true))r.enabled=false;
            visual=new GameObject("Folded reading sheet").transform;visual.SetParent(transform,false);
            ink=visual.gameObject.AddComponent<MeshRenderer>();mesh=new Mesh{name="Creased periodical"};mesh.MarkDynamic();
            visual.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
            mesh.vertices=verts;
            var uv=new Vector2[verts.Length];mesh.subMeshCount=4;
            for(int face=0;face<4;face++)
            {
                var triangles=new int[Steps*Steps*6];int triangle=0;
                int offset=face*(Steps+1)*(Steps+1);
                for(int z=0;z<=Steps;z++)for(int x=0;x<=Steps;x++)
                {
                    int i=offset+z*(Steps+1)+x;
                    uv[i]=new Vector2((face==0||face==3)?1-x/(float)Steps:x/(float)Steps,z/(float)Steps);
                    if(z==Steps||x==Steps)continue;
                    int a=i,b=i+1,c=i+Steps+1,d=c+1;
                    if(face==1||face==2){triangles[triangle++]=a;triangles[triangle++]=c;triangles[triangle++]=b;triangles[triangle++]=b;triangles[triangle++]=c;triangles[triangle++]=d;}
                    else{triangles[triangle++]=a;triangles[triangle++]=b;triangles[triangle++]=c;triangles[triangle++]=b;triangles[triangle++]=d;triangles[triangle++]=c;}
                }
                mesh.SetTriangles(triangles,face);
            }
            mesh.uv=uv;SetPrint(runtime.Chinese);SetFold(.96f);UpdatePose();
        }
        public float Fold=>requested;
        public void SetFold(float value,float pull=0){requested=Mathf.Clamp01(value);requestedTension=Mathf.Clamp01(pull);}
        Vector3 LeafPoint(bool right,float u,float v,bool back=false)
        {
            float curl=.0045f*u*u+.0021f*Mathf.Sin(v*Mathf.PI)*u+.0017f*Mathf.Sin(v*5+u)*u;
            if(right && u>.73f && v>.70f)curl+=.009f*Mathf.InverseLerp(.73f,1,u)*Mathf.InverseLerp(.70f,1,v);
            float opening=Mathf.Sin(Mathf.PI*requested);
            curl+=opening*.015f*u*u*Mathf.Sin(Mathf.PI*v);
            curl-=requestedTension*.005f*Mathf.Sin(Mathf.PI*v)*Mathf.Sin(Mathf.PI*u);
            float angle=right?requested*171f+opening*(v-.5f)*9f:opening*(-3.2f+2f*v);
            return Quaternion.AngleAxis(angle,Vector3.forward)*new Vector3((right?1:-1)*u*.159f,curl+.0024f+(back?-.00043f:0),(v-.5f)*.211f);
        }
        public Vector3 Surface(bool right,float acrossLeaf,float downPage)
        {
            return page.position+page.rotation*Quaternion.Inverse(baseRotation)*transform.rotation*LeafPoint(right,acrossLeaf,downPage);
        }
        void SetPrint(bool zh){ink.sharedMaterials=zh?chinese:english;wasChinese=zh;}
        void LateUpdate(){if(visual)UpdatePose();}
        void UpdatePose()
        {
            visual.SetPositionAndRotation(page.position,page.rotation*Quaternion.Inverse(baseRotation)*transform.rotation);
            if(game.Chinese!=wasChinese)SetPrint(game.Chinese);
            if(Mathf.Abs(fold-requested)<.001f && Mathf.Abs(tension-requestedTension)<.015f)return;
            fold=requested;tension=requestedTension;
            for(int face=0;face<4;face++)
            {
                bool right=(face%2)==1,back=face>=2;int offset=face*(Steps+1)*(Steps+1);
                for(int z=0;z<=Steps;z++)for(int x=0;x<=Steps;x++)
                {
                    float u=x/(float)Steps,v=z/(float)Steps;
                    verts[offset+z*(Steps+1)+x]=LeafPoint(right,u,v,back);
                }
            }
            mesh.vertices=verts;mesh.RecalculateNormals();mesh.RecalculateBounds();
        }
        void OnDestroy(){if(mesh)Destroy(mesh);}
    }
}
