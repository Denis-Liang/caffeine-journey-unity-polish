using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace CaffeineJourney.Production
{
    public sealed class InteriorSurfaces : AssetPostprocessor
    {
        const string Art="Assets/Art/Stations/";
        void OnPreprocessTexture()
        {
            var importer=(TextureImporter)assetImporter;
            if(assetPath.StartsWith(Art+"Surfaces/",StringComparison.Ordinal) && assetPath.EndsWith("_spec.png",StringComparison.Ordinal))
                importer.sRGBTexture=false;
            if(!assetPath.StartsWith(Art+"Reflections/",StringComparison.Ordinal) || !assetPath.EndsWith(".exr",StringComparison.Ordinal))return;
            importer.textureShape=TextureImporterShape.TextureCube;
            importer.generateCubemap=TextureImporterGenerateCubemap.Cylindrical;
            var settings=new TextureImporterSettings();
            importer.ReadTextureSettings(settings);
            settings.cubemapConvolution=TextureImporterCubemapConvolution.Specular;
            importer.SetTextureSettings(settings);
            importer.sRGBTexture=false;importer.mipmapEnabled=true;importer.maxTextureSize=512;
        }
        public static void Finish(Material mat,string key)
        {
            var packed=AssetDatabase.LoadAssetAtPath<Texture2D>(Art+"Surfaces/"+key+"_spec.png");
            if(packed){
                mat.SetTexture("_MetallicGlossMap",packed);mat.SetFloat("_Smoothness",1);
                mat.EnableKeyword("_METALLICSPECGLOSSMAP");
            }
            switch(key){
                case "NickelPlate":mat.SetFloat("_Metallic",.90f);mat.SetFloat("_Smoothness",.77f);break;
                case "OldBrass":mat.SetFloat("_Metallic",.79f);mat.SetFloat("_Smoothness",.59f);break;
                case "EnamelRed":mat.SetFloat("_Metallic",.22f);mat.SetFloat("_Smoothness",.71f);break;
                case "WindowBottle":mat.SetFloat("_Metallic",.27f);mat.SetFloat("_Smoothness",.76f);break;
                case "GlazedIvory":mat.SetFloat("_Smoothness",.74f);break;
                case "Ember":case "OpalLight":
                    mat.EnableKeyword("_EMISSION");
                    mat.SetColor("_EmissionColor",key=="Ember"?new Color(.48f,.085f,.012f):new Color(.46f,.34f,.18f));
                    break;
            }
        }
        public static void Install(GameObject set,string room)
        {
            if (room == "teaRoom" || room == "salon")
            {
                var reflected = new GameObject("Daylight reflected off the stone threshold").AddComponent<Light>();
                reflected.transform.SetParent(set.transform, false);
                reflected.transform.localPosition = new Vector3(-.72f, 1.76f, -1.57f);
                reflected.type = LightType.Point;
                reflected.range = 3.65f;
                reflected.intensity = room == "teaRoom" ? 1.58f : .95f;
                reflected.color = new Color(.92f, .95f, .90f);
                return;
            }
            if(room!="londonCoffee" && room!="milan" && room!="seattle")return;
            var glow=new GameObject(room=="londonCoffee"?"Hearth glow":"Counter light").AddComponent<Light>();
            glow.transform.SetParent(set.transform,false);
            bool hearth=room=="londonCoffee";
            glow.transform.localPosition=hearth?new Vector3(-2.9f,.52f,3.60f):new Vector3(.55f,2.28f,1.28f);
            glow.type=LightType.Point;glow.range=hearth?3.1f:4.3f;
            glow.intensity=hearth?2.8f:1.6f;glow.color=hearth?new Color(1f,.42f,.14f):new Color(1,.87f,.69f);
            if (room == "seattle")
            {
                var wallLight = new GameObject("Window light on the reading wall").AddComponent<Light>();
                wallLight.transform.SetParent(set.transform, false);
                wallLight.transform.localPosition = new Vector3(2.54f, 2.15f, .88f);
                wallLight.type = LightType.Point;
                wallLight.range = 5.4f;
                wallLight.intensity = 3.1f;
                wallLight.color = new Color(.88f, .92f, 1f);
            }
            var cube=AssetDatabase.LoadAssetAtPath<Cubemap>(Art+"Reflections/"+room+".exr");
            if(!cube)return;
            var probe=new GameObject("Reflected room at counter height").AddComponent<ReflectionProbe>();
            probe.transform.SetParent(set.transform,false);probe.transform.localPosition=new Vector3(0,1.4f,-.56f);
            probe.mode=ReflectionProbeMode.Custom;probe.customBakedTexture=cube;probe.boxProjection=true;
            probe.size=new Vector3(9.4f,4.65f,10.4f);probe.center=new Vector3(0,.45f,.45f);
            probe.blendDistance=.32f;probe.importance=4;probe.intensity=.83f;
        }
    }
}
