using System;
using System.Linq;
using UnityEngine;
namespace CaffeineJourney.Production
{
    internal static class WalkingSurfaces
    {
        public static void Install(GameObject set,string room)
        {
            Transform root=new GameObject("Walking surfaces").transform;root.SetParent(set.transform,false);
            void Hull(string label,Vector3 centre,Vector3 size){
                var body=new GameObject(label).transform;body.SetParent(root,false);body.localPosition=centre;
                var collision=body.gameObject.AddComponent<BoxCollider>();collision.size=size;
            }
            void Table(string name,float x,float z,float w,float d,float h){
                Hull(name,new Vector3(x,h*.50f,z),new Vector3(w,h,d));
            }
            if(room=="kyoto"){
                Table("Cedar shop",-4.95f,5.7f,5.9f,3.9f,3);
                Table("Storehouse",5.65f,10.4f,4.75f,3.2f,3);
                Table("Farmhouse",-7.9f,14.1f,5.8f,3.5f,2.6f);
            }else{
                switch(room){
                    case "garden":Table("Roasting worktop",0,.12f,1.74f,.8f,.78f);break;
                    case "teaRoom":Table("Inn table",0,0,1.65f,.75f,.85f);break;
                    case "salon":Table("Scholars desk",0,0,1.64f,.77f,.85f);break;
                    case "londonCoffee":Table("Public reading table",0,0,1.93f,.6525f,.85f);Table("Shelves",.65f,3.04f,2.8f,.65f,.98f);break;
                    case "milan":Table("Terrazzo counter",0,0,2.35f,.86f,.85f);break;
                    case "seattle":Table("Coffee counter",0,0,1.95f,.527f,.85f);Table("Reading desk",-2.2f,1.55f,1.13f,.61f,.74f);Table("Meeting table",2,2,.85f,.85f,.72f);break;
                }
            }
            // Concave scenery keeps the aisles and doorways open. The camera queries all
            // layers; the ordinary pointer ignores these shells while the walker hits them.
            string[] architecture = { "East open drying house", "East tea inn timber bays",
                "East tea inn courtyard wall", "East Huishan spring pavilion", "East secondary well shelter",
                "Cedar shop • dyed noren", "Distant farmhouse", "Foothill lane – timber wicket and stone returns",
                "East crossing and tea terraces", "East kiln and jar stand", "East sorting and drying",
                "East tea merchant crockery dresser", "East low guest seating", "East inn open side gallery and wall return",
                "East studio painting shelf", "East scholar courtyard return and brush washing shelf" };
            foreach (var part in set.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!part.sharedMesh) continue;
                bool solid = Array.IndexOf(architecture, part.name) >= 0;
                if (room=="garden" && part.name=="RoomArchitecture")solid=true; // Deck planks over the brook.
                if (room=="milan" || room=="seattle" || room=="londonCoffee"){
                    solid |= part.name=="RoomArchitecture" || part.name.StartsWith("Steam-bent ash seat",StringComparison.Ordinal)
                        || part.name.StartsWith("Leg and back standard",StringComparison.Ordinal)
                        || part.name.StartsWith("Cast stool pedestal",StringComparison.Ordinal)
                        || part.name.StartsWith("Stitched seat",StringComparison.Ordinal)
                        || part.name.StartsWith("Rack shelf",StringComparison.Ordinal) || part.name.StartsWith("Rack side",StringComparison.Ordinal);
                }
                if (!solid) continue;
                var shell = new GameObject("Walking and camera clearance");
                shell.layer = LayerMask.NameToLayer("Ignore Raycast");
                shell.transform.SetParent(part.transform, false);
                var collider = shell.AddComponent<MeshCollider>();
                collider.sharedMesh = part.sharedMesh;
            }
            float west=room=="kyoto"?-8f:room=="garden"?-5.7f:-4.5f;
            float east=room=="kyoto"?8f:room=="garden"?5.7f:4.28f;
            float front=room=="kyoto"?-6.2f:-4.78f;
            float far=room=="kyoto"?13.1f:room=="garden"?6.0f:4.66f;
            float length=far-front,width=east-west;
            Hull("Western wall",new Vector3(west,1.25f,(front+far)/2f),new Vector3(.16f,2.5f,length+.3f));
            Hull("Eastern wall",new Vector3(east,1.25f,(front+far)/2f),new Vector3(.16f,2.5f,length+.3f));
            Hull("Far boundary",new Vector3((west+east)/2f,1.25f,far),new Vector3(width,.16f+2.5f,.16f));
            Hull("Path entrance",new Vector3((west+east)/2f,1.25f,front),new Vector3(width,2.5f,.16f));
        }
    }
}
