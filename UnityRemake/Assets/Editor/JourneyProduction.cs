using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CaffeineJourney.Remake;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Object=UnityEngine.Object;

namespace CaffeineJourney.Production
{
    public static class JourneyProduction
    {
        const string Scenes="Assets/Scenes/Journey.unity";
        const string ServiceFolder="Assets/Art/Kyoto/TeaService/";
        const string Products="Assets/Prefabs/";
        const string Materials="Assets/Materials/Service/";
        public static void Bake()
        {
            var graph=Resources.Load<TextAsset>("JourneyGraph");
            if(graph==null)throw new FileNotFoundException("Assets/Resources/JourneyGraph.json");
            var data=JsonUtility.FromJson<JourneyGraph>(graph.text);data.Initialize();
            if(data.nodes.Length!=101 || data.records.Length!=7)throw new InvalidDataException("Unexpected baseline counts");
            Directory.CreateDirectory(Products); Directory.CreateDirectory(Materials);
            Directory.CreateDirectory("Assets/UI");Directory.CreateDirectory("Assets/Scenes");
            AssetDatabase.Refresh();
            KyotoSettingFactory.Bake();
            // Optional asset factories are independently owned. Rebuild their persistent prefabs on a fresh checkout.
            KyotoGuestsFactory.Bake();
            HistoricalStageFactory.Bake();
            StudyFurnitureSurfaces.Bake();
            var service=CreateService();
            var kit=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Kyoto/Preparation/KyotoPreparation.fbx");
            if(kit==null)throw new FileNotFoundException("KyotoPreparation.fbx");
            var prep=(GameObject)PrefabUtility.InstantiatePrefab(kit);
            try{ApplySurfaces(prep);PrefabUtility.SaveAsPrefabAsset(prep,"Assets/Resources/World/KyotoPreparation.prefab");}
            finally{Object.DestroyImmediate(prep);}
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var root=new GameObject("Journey");
            var game=root.AddComponent<JourneyRuntime>();
            var camera=new GameObject("Field camera").AddComponent<Camera>();
            camera.tag="MainCamera";camera.gameObject.AddComponent<AudioListener>();
            camera.nearClipPlane=.035f;camera.farClipPlane=118;camera.fieldOfView=44;
            camera.allowHDR=true;camera.allowMSAA=true;StudioLighting.Apply(camera);
            camera.transform.position=new Vector3(-1.7f,1.58f,-3.8f);camera.transform.LookAt(new Vector3(.05f,1.05f,.1f));
            var env=PrefabUtility.InstantiatePrefab(Resources.Load<GameObject>("World/KyotoSetting")) as GameObject;
            WalkingSurfaces.Install(env,"kyoto");
            var serviceInstance=(GameObject)PrefabUtility.InstantiatePrefab(service);
            var serviceOrientation=new GameObject("Service facing the road");
            serviceOrientation.transform.position=new Vector3(-.59f,0,0);
            serviceOrientation.transform.rotation=Quaternion.Euler(0,180,0);
            serviceInstance.transform.SetParent(serviceOrientation.transform,false);
            env.GetComponent<CaffeineJourney.World.KyotoFieldEquipment>()?.BindService(serviceInstance.transform);
            var serviceTable=new GameObject("Tea service worktop").AddComponent<BoxCollider>();
            serviceTable.transform.SetParent(serviceInstance.transform,true);
            var boards=serviceInstance.GetComponentsInChildren<MeshRenderer>().Where(r=>r.name.StartsWith("CedarPlank",StringComparison.Ordinal)).ToArray();
            var top=boards[0].bounds;
            foreach(var board in boards)top.Encapsulate(board.bounds);
            var height=top.max.y-serviceInstance.transform.position.y;
            serviceTable.transform.position=new Vector3(top.center.x,top.max.y-height*.5f,top.center.z);
            serviceTable.size=new Vector3(top.size.x,height,top.size.z);
            var actorAsset=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Characters/Observer.fbx");
            GameObject actor=null;
            if(actorAsset!=null)
            {
                actor=(GameObject)PrefabUtility.InstantiatePrefab(actorAsset);
                actor.name="Travelling observer";
                ApplySurfaces(actor);
                actor.transform.position=new Vector3(-.62f,0,-1.82f);
                actor.SetActive(false);
            }
            var world=new GameObject("Three-dimensional stages").AddComponent<JourneyWorld>();
            var bench=new GameObject("Observation bench").AddComponent<MolecularBench>();
            var clip=LoadClip(); world.Configure(camera,env,serviceInstance,clip,bench,actor);
            var doc=root.AddComponent<UIDocument>();var panel=AssetDatabase.LoadAssetAtPath<PanelSettings>("Assets/UI/Panel.asset");
            if(panel==null){panel=ScriptableObject.CreateInstance<PanelSettings>();AssetDatabase.CreateAsset(panel,"Assets/UI/Panel.asset");}
            panel.scaleMode=PanelScaleMode.ScaleWithScreenSize;
            panel.referenceResolution=new Vector2Int(1600,900);
            panel.screenMatchMode=PanelScreenMatchMode.MatchWidthOrHeight;panel.match=.55f;
            panel.themeStyleSheet=AssetDatabase.FindAssets("t:ThemeStyleSheet").Select(AssetDatabase.GUIDToAssetPath)
                .Select(AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>).FirstOrDefault(x=>x!=null);
            EditorUtility.SetDirty(panel);doc.panelSettings=panel;
            root.AddComponent<JourneyInterface>().Attach(game);
            EditorSceneManager.SaveScene(scene,Scenes);
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Scenes,true)};
            PlayerSettings.companyName="Humanistic Studio";PlayerSettings.productName="Caffeine Journey — Humanistic Remake";
            PlayerSettings.bundleVersion="0.3.9";
            PlayerSettings.colorSpace=ColorSpace.Linear;
            PlayerSettings.runInBackground=true;PlayerSettings.defaultScreenWidth=1920;PlayerSettings.defaultScreenHeight=1080;
            PlayerSettings.enableFrameTimingStats=true;
            PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone,ScriptingImplementation.Mono2x);
            AssetDatabase.SaveAssets();
            Debug.Log($"Journey bake: {data.nodes.Length} beats, {data.records.Length} archives; take {clip.name} ({clip.length:F3} s), scene {Scenes}.");
        }
        static AnimationClip LoadClip()
        {
            var clips=AssetDatabase.LoadAllAssetsAtPath(ServiceFolder+"KyotoPour.fbx").OfType<AnimationClip>()
                .Where(c=>!c.name.StartsWith("__preview__",StringComparison.Ordinal)).OrderByDescending(c=>c.length).ToArray();
            if(clips.Length==0)throw new InvalidDataException("Blender service contains no animation take");
            return clips[0];
        }
        static GameObject CreateService()
        {
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(ServiceFolder+"KyotoPour.fbx");
            if(!asset)throw new FileNotFoundException("KyotoPour.fbx");
            var instance=(GameObject)PrefabUtility.InstantiatePrefab(asset);
            try
            {
                foreach(string name in new[]{"SpoutTip","LidGrip","HandleGrip","CupA_Surface","CupB_Surface"})
                    if(!instance.GetComponentsInChildren<Transform>(true).Any(t=>t.name==name))throw new InvalidDataException("Missing marker "+name);
                var anim=instance.GetComponent<Animator>();if(anim!=null)anim.applyRootMotion=false;
                ApplySurfaces(instance);
                var boards=instance.GetComponentsInChildren<MeshRenderer>().Where(r=>r.name.StartsWith("CedarPlank",StringComparison.Ordinal)).ToArray();
                var back=boards.First(r=>r.name=="CedarPlank2");
                var previous=boards.First(r=>r.name=="CedarPlank1");
                var direction=(back.bounds.center-previous.bounds.center).normalized;
                var front=boards.First(r=>r.name=="CedarPlank0");
                var tableRoot=back.transform.parent;
                var frontEdge=front.bounds.center-direction*Mathf.Abs(Vector3.Dot(direction,front.bounds.extents));
                var axis=tableRoot.InverseTransformDirection(direction);
                int depth=Mathf.Abs(axis.x)>Mathf.Abs(axis.z)?0:2;
                if(Mathf.Abs(axis.y)>Mathf.Abs(axis[depth]))depth=1;
                var scale=tableRoot.localScale;scale[depth]*=.89f;tableRoot.localScale=scale;
                // Keep the guest-side edge fixed; the rear edge and its legs retreat together.
                tableRoot.position+=frontEdge-(front.bounds.center-direction*Mathf.Abs(Vector3.Dot(direction,front.bounds.extents)));
                var hostSkin=instance.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(s=>s.name=="HostSkin");
                instance.AddComponent<BowlHandSurface>().Capture(hostSkin);
                return PrefabUtility.SaveAsPrefabAsset(instance,Products+"KyotoTeaService.prefab");
            }
            finally{Object.DestroyImmediate(instance);}
        }
        public static void ApplySurfaces(GameObject instance)
        {
            foreach(var renderer in instance.GetComponentsInChildren<Renderer>(true))
            {
                var slots=renderer.sharedMaterials;
                for(int i=0;i<slots.Length;i++)
                {
                    var source=slots[i];if(!source)continue;
                    string key=source.name.Replace("(Instance)","").Trim();
                    string safe=string.Concat(key.Select(c=>char.IsLetterOrDigit(c)||c=='_'?c:'_'));
                    string path=Materials+safe+".mat";
                    var m=AssetDatabase.LoadAssetAtPath<Material>(path);
                    if(m==null){m=new Material(Shader.Find("Universal Render Pipeline/Lit"));m.name=key;AssetDatabase.CreateAsset(m,path);}
                    var map=PerformerSurfaceImport.Find(key);
                    Color tint=source.HasProperty("_BaseColor")?source.GetColor("_BaseColor"):source.HasProperty("_Color")?source.GetColor("_Color"):Color.white;
                    m.SetColor("_BaseColor",map?Color.white:tint);
                    bool metal=key=="DarkBronze"||key=="HammeredIron"||key=="MeasureSteel"||key=="BrushedMilkJug";
                    bool glaze=key.Contains("Glaze")||key=="Porcelain"||key=="Tea"||key=="CafeIvory"||key=="CafeDoubleStripe"||key=="BrewSurface"||key=="EspressoSurface";
                    m.SetTexture("_BaseMap",map);m.SetFloat("_Smoothness",metal?.60f:glaze?.74f:key=="Lip"?.42f:.24f);
                    m.SetFloat("_Metallic",metal?.73f:0);
                    PerformerSurfaceImport.AssignFinish(m,key);
                    EditorUtility.SetDirty(m);slots[i]=m;
                }
                renderer.sharedMaterials=slots;
                if(renderer is SkinnedMeshRenderer sk)sk.updateWhenOffscreen=true;
            }
            FacialPerformanceBake.Apply(instance);
        }
        [MenuItem("Caffeine Journey/Production/Bake native scenes")]
        public static void BakeMenu()=>Bake();
        [MenuItem("Caffeine Journey/Production/Build Windows")]
        public static void BuildWindows()
        {
            Bake();
            string project=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
            var filename=Path.Combine(project,"Builds","Windows","Caffeine Journey.exe");
            Directory.CreateDirectory(Path.GetDirectoryName(filename));
            var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {scenes=new[]{Scenes},locationPathName=filename,target=BuildTarget.StandaloneWindows64,options=BuildOptions.StrictMode});
            if(result.summary.result!=BuildResult.Succeeded)throw new InvalidOperationException("Player build: "+result.summary.result);
            Debug.Log($"Built {filename} ({result.summary.totalSize} bytes, {result.summary.totalErrors} errors)");
        }
    }
}
