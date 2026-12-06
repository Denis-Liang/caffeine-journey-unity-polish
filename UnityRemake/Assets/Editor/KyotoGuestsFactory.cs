using System;
using System.Collections.Generic;
using System.IO;
using CaffeineJourney.Remake;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

namespace CaffeineJourney.Production
{
    public static class KyotoGuestsFactory
    {
        const string Dir="Assets/Art/Kyoto/Guests/";
        const string TextureDir="Assets/Art/Kyoto/TeaService/Textures/";
        [MenuItem("Caffeine Journey/Production/Bake Kyoto Guests")]
        public static void Bake()
        {
            Directory.CreateDirectory("Assets/Resources/World");
            Directory.CreateDirectory(Dir+"Materials");
            AssetDatabase.Refresh();
            var root=new GameObject("Guests of the Kyoto stall");
            try {
                var existing=new Dictionary<string,Material>();
                Transform Import(string n,Vector3 pos,Vector3 scale)
                {
                    var src=AssetDatabase.LoadAssetAtPath<GameObject>(Dir+n+".fbx");
                    if(!src)throw new InvalidOperationException("Guest source missing: "+n);
                    var placement=new GameObject(n+" placement").transform;
                    placement.SetParent(root.transform,false);placement.localPosition=pos;placement.localScale=scale;
                    var go=(GameObject)PrefabUtility.InstantiatePrefab(src);
                    go.transform.SetParent(placement,false);
                    // Preserve anatomical bone paths from the FBX rig.
                    foreach(var renderer in go.GetComponentsInChildren<Renderer>())
                    {
                        var slots=renderer.sharedMaterials;
                        for(int i=0;i<slots.Length;i++){
                            var old=slots[i];if(!old)continue;
                            if(!existing.TryGetValue(old.name,out var mat))
                            {
                                string p=Dir+"Materials/"+old.name+".mat";
                                mat=AssetDatabase.LoadAssetAtPath<Material>(p);
                                if(!mat){mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(mat,p);}
                                var colour=old.HasProperty("_BaseColor")?old.GetColor("_BaseColor"):old.HasProperty("_Color")?old.color:Color.white;
                                var texture=PerformerSurfaceImport.Find(old.name);
                                mat.SetColor("_BaseColor",texture?Color.white:colour);
                                mat.SetTexture("_BaseMap",texture);
                                mat.SetFloat("_Smoothness",old.name.Contains("Eye")?.49f:.23f);
                                PerformerSurfaceImport.AssignFinish(mat,old.name);
                                EditorUtility.SetDirty(mat);existing.Add(old.name,mat);
                            }
                            slots[i]=mat;
                        }
                        renderer.sharedMaterials=slots;
                        if(renderer is SkinnedMeshRenderer skin)skin.updateWhenOffscreen=true;
                    }
                    return placement;
                }
                var p=Import("Poet",new Vector3(-.78f,0,.16f),new Vector3(.95f,1.014f,.96f));
                var c=Import("Porter",new Vector3(.83f,0,.10f),new Vector3(1.09f,.98f,1.05f));
                foreach(var actor in new[]{p,c}){
                    var skin=Array.Find(actor.GetComponentsInChildren<SkinnedMeshRenderer>(true),s=>s.name=="HostSkin");
                    if(!skin)throw new InvalidOperationException("Missing Kyoto hand skin on "+actor.name);
                    actor.gameObject.AddComponent<BowlHandSurface>().Capture(skin);
                    FacialPerformanceBake.Apply(actor.gameObject);
                }
                p.gameObject.AddComponent<QuietBlink>();c.gameObject.AddComponent<QuietBlink>();
                var load=Import("CarrierLoad",Vector3.zero,Vector3.one);
                var stool=Import("LowStool",Vector3.zero,Vector3.one);
                var album=Import("PoetAlbum",Vector3.zero,Vector3.one);
                var stone=Import("Paperweight",Vector3.zero,Vector3.one);
                Transform Mark(string n,Vector3 v){var tr=new GameObject(n).transform;tr.SetParent(root.transform,false);tr.localPosition=v;return tr;}
                var seat=Import("LowStool",new Vector3(.85f,0,-.03f),new Vector3(1.00f,1,.86f));
                seat.name="Guest seat";
                var action=root.AddComponent<KyotoGuestSequence>();action.Configure(p,c,load,stool,album,stone,seat);
                action.ShotCamera=Mark("ShotCamera",new Vector3(.70f,1.58f,-2.65f));
                action.ShotFocus=Mark("ShotFocus",new Vector3(-.08f,1.01f,-.02f));
                PrefabUtility.SaveAsPrefabAsset(root,"Assets/Resources/World/KyotoGuests.prefab");AssetDatabase.SaveAssets();
            }finally{Object.DestroyImmediate(root);}
        }
    }
}

