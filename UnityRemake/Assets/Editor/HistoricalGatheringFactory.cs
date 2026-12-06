using System;
using System.IO;
using System.Linq;
using CaffeineJourney.Remake;
using UnityEditor;
using UnityEngine;

namespace CaffeineJourney.Production
{
    internal static class HistoricalGatheringFactory
    {
        public static void Assemble(GameObject stage, Transform orientation, string room)
        {
            if(room!="seattle" && room!="londonCoffee")return;
            Transform Import(string path, string name)
            {
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if(!model)throw new FileNotFoundException(path);
                var world=new GameObject(name).transform;
                world.SetParent(stage.transform,false);
                var modelRoot=(GameObject)PrefabUtility.InstantiatePrefab(model);
                modelRoot.transform.SetParent(world,false);
                if(path.Contains("Performers/")||path.EndsWith("/Observer.fbx"))world.gameObject.AddComponent<NaturalBlink>();
                JourneyProduction.ApplySurfaces(modelRoot);
                return world;
            }
            const string art="Assets/Art/Stations/";
            const string actors=art+"Performers/";
            var gathering=stage.AddComponent<HistoricalGathering>();
            if(room=="londonCoffee")
            {
                var companion=Import(actors+"LondonCompanion.fbx","Second reader");
                gathering.Configure(companion,null,null,null);
                Material[] Ink(string lang)
                {
                    return new[]{"left","right","cover","cover"}.Select(side=>{
                        string path=art+"Print/"+lang+"-"+side;
                        var texture=AssetDatabase.LoadAssetAtPath<Texture2D>(path+".png");
                        if(!texture)throw new FileNotFoundException(path+".png");
                        var mat=AssetDatabase.LoadAssetAtPath<Material>(path+".mat");
                        if(!mat){mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(mat,path+".mat");}
                        mat.SetTexture("_BaseMap",texture);mat.SetColor("_BaseColor",Color.white);mat.SetFloat("_Smoothness",.16f);EditorUtility.SetDirty(mat);return mat;
                    }).ToArray();
                }
                stage.AddComponent<PrintedSheet>().Configure(Ink("en"),Ink("zh"));
                return;
            }
            var barista=Import(actors+"SeattleBarista.fbx","Counter barista");
            var guest=Import(actors+"SeattleGuest.fbx","Friend at the table");
            var traveller=Import("Assets/Art/Characters/Observer.fbx","Customer");
            var kit=Import(art+"SeattleTableware.fbx","Seattle service kit");
            kit.localRotation=orientation.localRotation;kit.localScale=orientation.localScale;
            foreach(var seat in kit.GetComponentsInChildren<Transform>(true)){
                if(seat.name=="FriendChair")seat.position+=stage.transform.forward*.15f;
                if(seat.name=="VisitorChair")seat.position-=stage.transform.forward*.153f;
            }
            gathering.Configure(guest,barista,traveller,kit);
        }
    }
}
