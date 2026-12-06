using System.IO;
using UnityEditor;
using UnityEngine;
using CaffeineJourney.Remake;

namespace CaffeineJourney.Production
{
    internal static class BarServiceFactory
    {
        public static void Assemble(GameObject set,Transform geometry,string room)
        {
            if(room!="milan" && room!="londonCoffee")return;
            string kit=room=="milan"?"MilanBrewTools":"LondonBrewTools";
            string path="Assets/Art/Stations/"+kit+".fbx";
            var source=AssetDatabase.LoadAssetAtPath<GameObject>(path);if(!source)throw new FileNotFoundException(path);
            var outer=new GameObject(kit+" orientation").transform;outer.SetParent(set.transform,false);
            outer.localRotation=geometry.localRotation;outer.localScale=geometry.localScale;
            var items=(GameObject)PrefabUtility.InstantiatePrefab(source);items.transform.SetParent(outer,false);
            JourneyProduction.ApplySurfaces(items);
            set.AddComponent<BarService>().Configure(room,items.transform);
        }
    }
}
