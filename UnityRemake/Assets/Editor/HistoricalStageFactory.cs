using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CaffeineJourney.Remake;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

namespace CaffeineJourney.Production
{
    public static class HistoricalStageFactory
    {
        const string Art="Assets/Art/Stations/";
        const string Mats=Art+"Materials/";
        static readonly string[] Rooms={"garden","teaRoom","salon","londonCoffee","milan","seattle"};
        [MenuItem("Caffeine Journey/Production/Bake Historical Rooms")]
        public static void Bake()
        {
            Directory.CreateDirectory(Mats);
            Directory.CreateDirectory("Assets/Resources/World");
            AssetDatabase.Refresh();
            foreach(string room in Rooms)Create(room);
            AssetDatabase.SaveAssets();
        }
        static void Create(string room)
        {
            var source=AssetDatabase.LoadAssetAtPath<GameObject>(Art+room+".fbx");
            if(!source)throw new InvalidOperationException("Historical station FBX missing: "+room);
            var set=new GameObject(room);
            try{
                var geo=(GameObject)PrefabUtility.InstantiatePrefab(source);geo.transform.SetParent(set.transform,false);
                var all=geo.GetComponentsInChildren<Transform>(true);
                Vector3 P(string n)=>all.First(t=>t.name==n).position;
                var dir=P("StationFar")-P("StationCentre");
                geo.transform.Rotate(Vector3.up,Vector3.SignedAngle(dir,Vector3.forward,Vector3.up),Space.World);
                if((P("StationWest")-P("StationCentre")).x>0)geo.transform.localScale=Vector3.Scale(geo.transform.localScale,new Vector3(-1,1,1));
                var materials=new Dictionary<string,Material>();
                foreach(var r in geo.GetComponentsInChildren<Renderer>())
                {
                    var slots=r.sharedMaterials;
                    for(int i=0;i<slots.Length;i++)
                    {
                        if(!slots[i])continue;string key=slots[i].name;
                        if(r.name.StartsWith("SpringDrawingSurface"))key="sketch-spring";
                        if(r.name.StartsWith("FriendsDrawingSurface"))key="sketch-friends";
                        if(!materials.TryGetValue(key,out var mat))
                        {
                            string path=Mats+key+".mat";
                            mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                            if(!mat){mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(mat,path);}
                            Color colour=slots[i].HasProperty("_BaseColor")?slots[i].GetColor("_BaseColor"):slots[i].HasProperty("_Color")?slots[i].color:Color.white;
                            Texture2D tex=null;
                            if(key.StartsWith("sketch-"))tex=AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/RecordArt/"+key+".png");
                            else tex=AssetDatabase.LoadAssetAtPath<Texture2D>(Art+"Surfaces/"+key+".png");
                            if(key=="Mortar")tex=ScannedSurfaceImport.Scan("LimePlaster");
                            if(key=="GardenLoam")tex=ScannedSurfaceImport.Scan("RoadEarth");
                            if(key=="LondonBrick")tex=ScannedSurfaceImport.Scan("FiredBrick");
                            bool metal=key=="Iron"||key=="Copper"||key=="Chrome"||key=="Brass";
                            if(key.StartsWith("sketch-")){
                                mat.shader=Shader.Find("CaffeineJourney/Washi brushwork");mat.SetTexture("_BaseMap",tex);mat.SetFloat("_DryInk",1);
                            } else {
                                mat.SetTexture("_BaseMap",tex);mat.SetColor("_BaseColor",tex?Color.white:colour);
                                var normal=AssetDatabase.LoadAssetAtPath<Texture2D>(Art+"Surfaces/"+key+"_n.png");
                                if(key=="Mortar")normal=ScannedSurfaceImport.Scan("LimePlaster",true);
                                if(key=="GardenLoam")normal=ScannedSurfaceImport.Scan("RoadEarth",true);
                                if(key=="LondonBrick")normal=ScannedSurfaceImport.Scan("FiredBrick",true);
                                if(normal){
                                    mat.SetTexture("_BumpMap",normal);mat.EnableKeyword("_NORMALMAP");mat.SetFloat("_BumpScale",.4f);
                                }
                                mat.SetFloat("_Metallic",metal?.58f:0);
                                mat.SetFloat("_Smoothness",metal?.61f:key=="BoneChina"||key=="Celadon"||key=="Coffee"?.64f:.26f);
                                InteriorSurfaces.Finish(mat,key);
                                if(key=="Tip"||key=="TeaLeaf"||key=="Paper"){mat.SetFloat("_Cull",0);mat.doubleSidedGI=true;}
                            }
                            materials.Add(key,mat);EditorUtility.SetDirty(mat);
                        }
                        slots[i]=mat;
                    }
                    r.sharedMaterials=slots;
                }
                Transform Mark(string name,Vector3 v){var t=new GameObject(name).transform;t.SetParent(set.transform,false);t.localPosition=v;return t;}
                Mark("ShotCamera",room=="milan"?new Vector3(.49f,1.45f,-1.45f):new Vector3(-.61f,1.54f,-1.90f));
                Mark("ShotFocus",new Vector3(0,room=="milan"?1.08f:.99f,0));
                Mark("PlayerSpawn",new Vector3(-.88f,0,-3.49f));
                Mark("TrailStart",new Vector3(room=="garden"?-2.39f:-1.14f,0,-3.05f));
                Mark("TrailWaypoint01",new Vector3(room=="garden"?-2.39f:-1.10f,.02f,-1.40f));
                Mark("TrailDock",new Vector3(room=="garden"?-.8f:-.55f,0,-.76f));
                if(room=="garden"){
                    Mark("JarTrailStart",new Vector3(-1.58f,.03f,-2.98f));
                    Mark("BridgeNear",new Vector3(-2.40f,.121f,-2.64f));
                    Mark("BridgeFar",new Vector3(-2.40f,.121f,-.39f));
                }
                // Both hands can reach the work while hips stay outside the apron.
                // Props and paper remain metre-sized on their original side of the board.
                if(room=="londonCoffee" || room=="seattle"){
                    var counter=all.First(t=>t.name==(room=="londonCoffee"?"Public reading table":"Service counter"));
                    var axes=new[]{counter.right,counter.up,counter.forward};
                    int depth=Array.IndexOf(axes,axes.OrderByDescending(a=>Mathf.Abs(Vector3.Dot(a,set.transform.forward))).First());
                    var scale=counter.localScale;scale[depth]*=room=="londonCoffee"?.75f:.62f;counter.localScale=scale;
                }
                var stage=set.AddComponent<HistoricalStage>();stage.Configure(room,geo.transform);
                if(room=="garden")
                {
                    var basket=AssetDatabase.LoadAssetAtPath<GameObject>(Art+"HarvestCarry/PickingBasket.fbx");
                    if(!basket)throw new FileNotFoundException("PickingBasket.fbx");
                    var item=(GameObject)PrefabUtility.InstantiatePrefab(basket);item.name="PickingBasket";
                    item.transform.SetParent(set.transform,false);item.transform.localPosition=new Vector3(-.48f,.782f,.07f);
                    JourneyProduction.ApplySurfaces(item);
                }
                HistoricalPerformerFactory.Assemble(set,geo.transform,room);
                HistoricalGatheringFactory.Assemble(set,geo.transform,room);
                BarServiceFactory.Assemble(set,geo.transform,room);
                WalkingSurfaces.Install(set,room);
                set.AddComponent<HistoricalTouch>();
                EastWorkshopFactory.Assemble(set,room);
                HistoricalTouch.BakePickSurfaces(set);
                // Local warm fill gives brass, vellum and glaze an independent highlight.
                var light=Mark("Window bounce",new Vector3(-1.72f,2.48f,-1.24f)).gameObject.AddComponent<Light>();
                light.type=LightType.Point;light.range=5.3f;light.intensity=1.85f;light.color=room=="milan"?new Color(.84f,.91f,1f):new Color(1f,.91f,.78f);
                InteriorSurfaces.Install(set,room);
                StageFloor.Capture(set,room);
                PrefabUtility.SaveAsPrefabAsset(set,"Assets/Resources/World/"+room+".prefab");
            }finally{Object.DestroyImmediate(set);}
        }
    }
}

