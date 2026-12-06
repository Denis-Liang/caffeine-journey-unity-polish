using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace CaffeineJourney.Production
{
    public static class StudyFurnitureSurfaces
    {
        const string Directory = "Assets/Resources/MuseumFinishes";
        const string Textures = "Assets/Art/Stations/Surfaces/";
        static readonly string[] Exhibits = { "StudyLibrary", "CollectionGallery", "SpecimenWings", "ReceptorCarrier", "MilanServiceRail" };

        public static void Bake()
        {
            if (!AssetDatabase.IsValidFolder(Directory))
                AssetDatabase.CreateFolder("Assets/Resources", "MuseumFinishes");
            var finished = new HashSet<string>();
            foreach (var exhibit in Exhibits)
            {
                var model = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Science/" + exhibit + ".fbx");
                if (!model) throw new InvalidOperationException("Missing collection furniture " + exhibit);
                foreach (var renderer in model.GetComponentsInChildren<MeshRenderer>(true))
                foreach (var original in renderer.sharedMaterials)
                {
                    if (!original || !finished.Add(original.name)) continue;
                    string key = original.name;
                    string path = Directory + "/" + key + ".mat";
                    var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                    if (!material)
                    {
                        material = new Material(Shader.Find("Universal Render Pipeline/Lit")) { name = key };
                        AssetDatabase.CreateAsset(material, path);
                    }
                    var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(Textures + key + ".png");
                    var normal = AssetDatabase.LoadAssetAtPath<Texture2D>(Textures + key + "_n.png");
                    material.color = texture ? Color.white : original.color;
                    material.mainTexture = texture;
                    material.SetFloat("_Smoothness", key == "PressedFelt" || key == "TeaTowel" ? .19f : .43f);
                    if (normal)
                    {
                        material.SetTexture("_BumpMap", normal);
                        material.SetFloat("_BumpScale", .42f);
                        material.EnableKeyword("_NORMALMAP");
                    }
                    InteriorSurfaces.Finish(material, key);
                    EditorUtility.SetDirty(material);
                }
            }
        }
    }
}

