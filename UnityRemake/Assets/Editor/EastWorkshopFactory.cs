using System;
using System.Linq;
using CaffeineJourney.Remake;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace CaffeineJourney.Production
{
    public static class EastWorkshopFactory
    {
        public static void Assemble(GameObject set,string room)
        {
            if(room=="garden"||room=="salon"||room=="teaRoom"){
                var materials=set.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct();
                foreach(var mat in materials){
                    bool foliage=mat.name=="EastTeaSprigs" || mat.name=="EastPineSprays";
                    if(foliage){
                        mat.SetFloat("_AlphaClip",1);mat.SetFloat("_Cutoff",.33f);mat.SetFloat("_Cull",0);
                        mat.EnableKeyword("_ALPHATEST_ON");mat.SetOverrideTag("RenderType","TransparentCutout");
                        mat.renderQueue=(int)RenderQueue.AlphaTest;mat.doubleSidedGI=true;
                        mat.SetFloat("_Smoothness",.16f);EditorUtility.SetDirty(mat);
                    }
                    if(mat.name=="StreamWater"){
                        mat.SetColor("_BaseColor",new Color(.235f,.39f,.37f));mat.SetFloat("_Smoothness",.82f);
                        EditorUtility.SetDirty(mat);
                    }
                }
            }
            if(room!="salon"&&room!="teaRoom")return;
            bool painting=room=="salon";
            string name=painting?"HuishanCompanion":"TeaInnMerchant";
            var source=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Stations/WorkshopCast/"+name+".fbx");
            if(!source)throw new InvalidOperationException("Missing worker "+name);
            var rig=new GameObject(name+" placement").transform;
            rig.SetParent(set.transform,false);
            rig.localScale=painting?new Vector3(.96f,1.02f,.97f):Vector3.one;
            rig.localPosition=painting?new Vector3(.03f,0,.625f):new Vector3(.08f,.019f,.605f);
            if(!painting){
                // The guest still sees the same pot, formed basin and tasting cup.
                // Stage all three at the merchant's edge, clear of the caddy row.
                var props=set.GetComponentsInChildren<Transform>(true);
                var shift=set.transform.TransformVector(new Vector3(.29f,0,.213f));
                foreach(var vessel in props.Where(t=>t.name=="TeaKettle"||t.name=="InfusionA"||t.name=="InfusionB"))
                    vessel.position+=shift+(vessel.name=="TeaKettle"?set.transform.TransformVector(new Vector3(-.073f,0,-.154f)):Vector3.zero);
                var rest=props.First(t=>t.name=="TeaKettleLidRest");
                var landing=set.transform.InverseTransformPoint(rest.position);
                rest.position=set.transform.TransformPoint(new Vector3(.572f,landing.y+.030f,.236f));
            }
            if(painting){
                // The writer stands outside the rear desk edge. Bring the loose
                // sheet and its two painted alternatives within the same reach.
                var brushRack=set.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name=="East brush rest and paper seal");
                if(brushRack)brushRack.position-=set.transform.forward*.402f;
                var pages=set.GetComponentsInChildren<Transform>(true).Where(t=>
                    t.name=="Sheet" || t.name=="FriendsDrawing" || t.name=="SpringDrawing");
                foreach(var page in pages)page.position+=set.transform.forward*.143f;
            }
            var figure=(GameObject)PrefabUtility.InstantiatePrefab(source);
            figure.transform.SetParent(rig,false);
            JourneyProduction.ApplySurfaces(figure);
            var skin=figure.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(s=>s.name.Contains("Skin"));
            rig.gameObject.AddComponent<BowlHandSurface>().Capture(skin);
            rig.gameObject.AddComponent<QuietBlink>();
            set.AddComponent<EastWorkshop>().Configure(painting?rig:null,painting?null:rig);
        }
    }
}

