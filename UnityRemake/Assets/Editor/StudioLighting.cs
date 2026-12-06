using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace CaffeineJourney.Production
{
    public sealed class ScannedSurfaceImport:AssetPostprocessor
    {
        const string Scans="Assets/Art/Environment/Scans/";
        public const string HDR=Scans+"MorningSky.hdr";
        void OnPreprocessTexture()
        {
            if(!assetPath.StartsWith(Scans,StringComparison.Ordinal))return;
            var t=(TextureImporter)assetImporter;
            if(assetPath==HDR){
                t.textureShape=TextureImporterShape.TextureCube;
                t.generateCubemap=TextureImporterGenerateCubemap.Cylindrical;
                var settings=new TextureImporterSettings();
                t.ReadTextureSettings(settings);
                settings.cubemapConvolution=TextureImporterCubemapConvolution.Specular;
                t.SetTextureSettings(settings);
                t.sRGBTexture=false;t.mipmapEnabled=true;t.maxTextureSize=1024;
            }
            else{
                t.wrapMode=TextureWrapMode.Repeat;t.anisoLevel=8;
                if(assetPath.EndsWith("_n.jpg",StringComparison.Ordinal))t.textureType=TextureImporterType.NormalMap;
            }
        }
        public static Texture2D Scan(string name,bool normal=false)=>AssetDatabase.LoadAssetAtPath<Texture2D>(Scans+name+(normal?"_n.jpg":".jpg"));
    }

    public static class StudioLighting
    {
        const string Dir="Assets/Settings/StageLighting/";
        public static Material Daylight()
        {
            var cube=AssetDatabase.LoadAssetAtPath<Cubemap>(ScannedSurfaceImport.HDR);
            if(!cube){
                // Existing projects may have imported the HDR before its dedicated processor compiled.
                AssetDatabase.ImportAsset(ScannedSurfaceImport.HDR,ImportAssetOptions.ForceUpdate);
                cube=AssetDatabase.LoadAssetAtPath<Cubemap>(ScannedSurfaceImport.HDR);
            }
            if(!cube)throw new InvalidDataException("The two-kilopixel sky must import as a specular cubemap.");
            Directory.CreateDirectory(Dir);AssetDatabase.Refresh();
            string path=Dir+"FieldDaylight.mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!mat){mat=new Material(Shader.Find("Skybox/Cubemap"));AssetDatabase.CreateAsset(mat,path);}
            mat.SetTexture("_Tex",cube);mat.SetFloat("_Exposure",.94f);mat.SetFloat("_Rotation",124);
            mat.SetColor("_Tint",new Color(.50f,.50f,.49f));EditorUtility.SetDirty(mat);
            return mat;
        }
        public static void Apply(Camera camera)
        {
            var sky=Daylight();
            RenderSettings.skybox=sky;
            RenderSettings.defaultReflectionMode=DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture=sky.GetTexture("_Tex");
            RenderSettings.reflectionIntensity=.65f;
            RenderSettings.ambientMode=AmbientMode.Trilight;
            RenderSettings.ambientSkyColor=new Color(.72f,.75f,.77f);
            RenderSettings.ambientEquatorColor=new Color(.58f,.54f,.48f);
            RenderSettings.ambientGroundColor=new Color(.30f,.29f,.26f);
            camera.clearFlags=CameraClearFlags.Skybox;
            var data=camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing=true;
            data.antialiasing=AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            data.antialiasingQuality=AntialiasingQuality.High;
            var go=new GameObject("Film response");var vol=go.AddComponent<Volume>();vol.isGlobal=true;vol.priority=1;
            string path=Dir+"NarrativeFilm.asset";
            var shared=AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if(!shared){shared=ScriptableObject.CreateInstance<VolumeProfile>();AssetDatabase.CreateAsset(shared,path);}
            T Ensure<T>() where T:VolumeComponent{
                if(shared.TryGet<T>(out var item))return item;
                var component=shared.Add<T>(false);AssetDatabase.AddObjectToAsset(component,shared);return component;
            }
            var tone=Ensure<Tonemapping>();tone.mode.Override(TonemappingMode.ACES);
            var color=Ensure<ColorAdjustments>();color.postExposure.Override(.14f);color.saturation.Override(-4f);
            var bloom=Ensure<Bloom>();bloom.intensity.Override(.042f);bloom.threshold.Override(1.18f);bloom.scatter.Override(.46f);
            vol.sharedProfile=shared;
            EditorUtility.SetDirty(shared);EditorUtility.SetDirty(tone);EditorUtility.SetDirty(color);EditorUtility.SetDirty(bloom);
            AssetDatabase.SaveAssets();
        }
    }
}

