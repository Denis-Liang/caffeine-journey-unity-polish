using System;
using UnityEditor;
using UnityEngine;

namespace CaffeineJourney.Production
{
    public sealed class PerformerSurfaceImport : AssetPostprocessor
    {
        static readonly string[] Folders = {
            "Assets/Art/Stations/Performers/Textures/", "Assets/Art/Characters/Textures/",
            "Assets/Art/Kyoto/TeaService/Textures/", "Assets/Art/Kyoto/Guests/Textures/"
        };

        void OnPreprocessTexture()
        {
            if (!Array.Exists(Folders, f => assetPath.StartsWith(f, StringComparison.Ordinal))) return;
            var importer = (TextureImporter)assetImporter;
            if (assetPath.EndsWith("_n.png", StringComparison.Ordinal))
                importer.textureType = TextureImporterType.NormalMap;
            else if (assetPath.EndsWith("_spec.png", StringComparison.Ordinal))
                importer.sRGBTexture = false;
            else return;
            importer.anisoLevel = 4;
            importer.mipmapEnabled = true;
        }

        public static Texture2D Find(string name)
        {
            foreach (var folder in Folders)
            {
                var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(folder + name + ".png");
                if (texture) return texture;
            }
            return null;
        }

        public static void AssignFinish(Material material, string key)
        {
            var normal = Find(key + "_n");
            if (normal)
            {
                material.SetTexture("_BumpMap", normal);
                material.SetFloat("_BumpScale", .65f);
                material.EnableKeyword("_NORMALMAP");
            }
            var smoothness = Find(key + "_spec");
            if (smoothness)
            {
                material.SetTexture("_MetallicGlossMap", smoothness);
                material.SetFloat("_Smoothness", 1f);
                material.EnableKeyword("_METALLICSPECGLOSSMAP");
            }
        }
    }
}
