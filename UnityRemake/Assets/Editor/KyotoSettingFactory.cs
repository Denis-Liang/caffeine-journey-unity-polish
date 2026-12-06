using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CaffeineJourney.World;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace CaffeineJourney.Production
{
    // Only the Kyoto environment builder owns these authored assets and material maps.
    public sealed class KyotoSurfaceImport : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(KyotoSettingFactory.SourceDir, StringComparison.Ordinal) &&
                !assetPath.StartsWith("Assets/Art/Stations/Surfaces/",StringComparison.Ordinal)) return;
            if (!assetPath.EndsWith(".png", StringComparison.OrdinalIgnoreCase)) return;
            var importer = (TextureImporter)assetImporter;
            importer.wrapMode = TextureWrapMode.Repeat;
            importer.anisoLevel = 6;
            if (assetPath.EndsWith("/LeafSprays.png", StringComparison.Ordinal))
            {
                importer.alphaIsTransparency = true;
                importer.mipMapsPreserveCoverage = true;
                importer.alphaTestReferenceValue = .35f;
            }
            if (assetPath.EndsWith("_n.png", StringComparison.Ordinal))
                importer.textureType = TextureImporterType.NormalMap;
        }
    }

    public static class KyotoSettingFactory
    {
        public const string SourceDir = "Assets/Art/Kyoto/Setting/";
        const string MaterialDir = SourceDir + "Materials/";
        const string Prefab = "Assets/Resources/World/KyotoSetting.prefab";

        [MenuItem("Caffeine Journey/Production/Bake Kyoto Setting")]
        public static void Bake()
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(SourceDir+"KyotoRoadside.fbx");
            if (!model) throw new InvalidOperationException("KyotoRoadside.fbx must be imported before building the setting.");
            Directory.CreateDirectory(MaterialDir);
            Directory.CreateDirectory(Path.GetDirectoryName(Prefab));
            AssetDatabase.Refresh();
            var root = new GameObject("Kyoto roadside");
            try
            {
                var street = (GameObject)PrefabUtility.InstantiatePrefab(model);
                street.transform.SetParent(root.transform, false);
                var marks=street.GetComponentsInChildren<Transform>(true);
                Vector3 Datum(string n) => marks.First(m=>m.name==n).position;
                var forward=Datum("DatumFar")-Datum("DatumCentre");
                if (Mathf.Abs(forward.magnitude-1)>0.01f)
                    throw new InvalidOperationException("Kyoto model metre reference failed: "+forward.magnitude);
                float yaw = Vector3.SignedAngle(Vector3.ProjectOnPlane(forward,Vector3.up),Vector3.forward,Vector3.up);
                street.transform.Rotate(Vector3.up,yaw,Space.World);
                if ((Datum("DatumWest")-Datum("DatumCentre")).x>0)
                    street.transform.localScale=Vector3.Scale(street.transform.localScale,new Vector3(-1,1,1));
                var eaves=street.GetComponentsInChildren<MeshRenderer>().First(m=>m.name.Contains("dyed noren"));
                if(eaves.bounds.max.y<2.5f || eaves.bounds.center.z<=0)
                    throw new InvalidOperationException("The eaves must stand upright beyond the serving table.");
                var built = new Dictionary<string,Material>();
                var equipment = marks.Single(m=>m.name=="PortableStallRoot");
                var clearance = new GameObject("Portable equipment on the working side");
                clearance.transform.SetParent(root.transform,false);
                void Footprint(string name,Vector3 centre,Vector3 size)
                {
                    var part = new GameObject(name);
                    part.transform.SetParent(clearance.transform,false);
                    part.transform.localPosition = centre;
                    part.AddComponent<BoxCollider>().size = size;
                }
                Footprint("Furnace and kettle",new Vector3(.85f,.446f,1.24f),new Vector3(.49f,.89f,.46f));
                Footprint("Carry chest",new Vector3(1.58f,.46f,1.47f),new Vector3(.60f,.92f,.45f));
                Footprint("Water bucket",new Vector3(-.87f,.22f,.91f),new Vector3(.42f,.44f,.42f));
                Footprint("Store cask",new Vector3(1.54f,.17f,.91f),new Vector3(.275f,.34f,.275f));
                root.AddComponent<KyotoFieldEquipment>().Configure(equipment,clearance.transform);
                foreach(var renderer in street.GetComponentsInChildren<MeshRenderer>())
                {
                    var slots=renderer.sharedMaterials;
                    for(int i=0;i<slots.Length;i++)
                    {
                        var original=slots[i];
                        if(!original) throw new InvalidOperationException("Unassigned surface on "+renderer.name);
                        string key=original.name;
                        if (!built.TryGetValue(key,out var value))
                        {
                            value=Surface(key,original);
                            built.Add(key,value);
                        }
                        slots[i]=value;
                    }
                    renderer.sharedMaterials=slots;
                    renderer.gameObject.isStatic=!renderer.transform.IsChildOf(equipment);
                }
                var sun = new GameObject("Morning through the maple");
                sun.transform.SetParent(root.transform,false);
                sun.transform.rotation=Quaternion.LookRotation(new Vector3(.67f,-.70f,.33f));
                var light=sun.AddComponent<Light>();
                light.type=LightType.Directional;
                light.color=new Color(1f,.94f,.84f);
                light.intensity=1.75f;
                light.shadows=LightShadows.Soft;
                light.shadowStrength=.76f;
                var bounce=new GameObject("Light reflected by the pale roadside plaster").AddComponent<Light>();
                bounce.transform.SetParent(root.transform,false);
                bounce.transform.localPosition=new Vector3(1.34f,2.22f,-1.42f);
                bounce.type=LightType.Point;bounce.range=4.65f;bounce.intensity=1.35f;
                bounce.color=new Color(.82f,.89f,1f);
                var audio=root.AddComponent<AudioSource>();
                audio.clip=AssetDatabase.LoadAssetAtPath<AudioClip>("Assets/Audio/Kyoto/MapleVerge.wav");
                audio.loop=true;
                audio.playOnAwake=true;
                audio.spatialBlend=0;
                audio.volume=.64f;
                var atmosphere=root.AddComponent<KyotoAtmosphere>();
                atmosphere.sky=StudioLighting.Daylight();
                CaffeineJourney.Remake.StageFloor.Capture(root,"kyoto");
                var prefab=PrefabUtility.SaveAsPrefabAsset(root,Prefab);
                if (!prefab) throw new IOException("KyotoSetting prefab not saved");
                AssetDatabase.SaveAssets();
                Debug.Log("Kyoto setting baked with "+built.Count+" URP surface materials.");
            }
            finally { Object.DestroyImmediate(root); }
        }

        static Material Surface(string key, Material source)
        {
            string path=MaterialDir+key+".mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat) {mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(mat,path);}
            Texture2D Map(string suffix) => AssetDatabase.LoadAssetAtPath<Texture2D>(SourceDir+key+suffix+".png");
            bool branches=key=="LeafSprays" || key=="HillsideLeaf";
            var colour=key=="HillsideLeaf" ? AssetDatabase.LoadAssetAtPath<Texture2D>(SourceDir+"LeafSprays.png") : Map("");
            string scan=key=="PackedEarth"?"RoadEarth":key=="Limewash"?"LimePlaster":null;
            if(scan!=null)colour=ScannedSurfaceImport.Scan(scan);
            mat.SetTexture("_BaseMap",colour);
            Color tint=Color.white;
            if (!colour)
            {
                if(source.HasProperty("_BaseColor")) tint=source.GetColor("_BaseColor");
                else if(source.HasProperty("_Color")) tint=source.GetColor("_Color");
            }
            mat.SetColor("_BaseColor",tint);
            if(key=="HillsideLeaf")mat.SetColor("_BaseColor",new Color(.77f,.83f,.77f,1));
            if(branches)
            {
                mat.SetFloat("_AlphaClip",1);
                mat.SetFloat("_Cutoff",.35f);
                mat.EnableKeyword("_ALPHATEST_ON");
                mat.SetOverrideTag("RenderType","TransparentCutout");
                mat.renderQueue=(int)RenderQueue.AlphaTest;
            }
            if(scan=="RoadEarth"){
                mat.SetColor("_BaseColor",new Color(.81f,.81f,.79f));
                mat.SetTextureScale("_BaseMap",new Vector2(.51f,.51f));
            }
            mat.SetFloat("_Smoothness",key=="Kawara" ? .34f : .16f);
            if(key=="SootIron" || key=="RimIron")
            {
                mat.SetFloat("_Metallic",key=="RimIron" ? .69f : .43f);
                mat.SetFloat("_Smoothness",key=="RimIron" ? .51f : .26f);
            }
            if(key=="WaterMirror"){mat.SetFloat("_Smoothness",.86f);mat.SetFloat("_Metallic",.12f);}
            var normal=scan!=null?ScannedSurfaceImport.Scan(scan,true):Map("_n");
            if(normal)
            {
                mat.SetTexture("_BumpMap",normal);
                mat.EnableKeyword("_NORMALMAP");
                mat.SetFloat("_BumpScale",.44f);
            }
            if(branches || key.Contains("Leaf") || key=="GreenBlade" || key=="ReedOchre" || key=="MapleShade" || key=="Cypress" || key=="Ilex" || key=="Laurel" || key=="Aizome" || key.StartsWith("Hill"))
            {
                mat.SetFloat("_Cull",(float)CullMode.Off);
                mat.doubleSidedGI=true;
            }
            EditorUtility.SetDirty(mat);
            return mat;
        }
    }
}

