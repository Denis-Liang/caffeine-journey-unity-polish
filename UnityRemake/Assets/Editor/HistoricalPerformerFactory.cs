using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CaffeineJourney.Remake;
using UnityEditor;
using UnityEngine;

namespace CaffeineJourney.Production
{
    internal static class HistoricalPerformerFactory
    {
        const string Source="Assets/Art/Stations/Performers/";
        public static void Assemble(GameObject set,Transform geo,string room)
        {
            if(room!="londonCoffee" && room!="milan" && room!="garden")return;
            var list=new List<HistoricalPerformer.Take>();
            void Add(string asset,string action,string prop,string lip="",string receiver="")
            {
                string path=Source+asset+".fbx";
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if(!model)throw new FileNotFoundException(path);
                var clip=AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c=>!c.name.StartsWith("__preview__",StringComparison.Ordinal)).OrderByDescending(c=>c.length).FirstOrDefault();
                if(!clip)throw new InvalidDataException("Missing native animation on "+asset);
                var role=new GameObject(asset+" stage orientation").transform;role.SetParent(set.transform,false);
                role.localPosition=geo.localPosition;role.localRotation=geo.localRotation;role.localScale=geo.localScale;
                var offset=action switch {
                    "removePinch"=>new Vector3(-.063f,0,-.251f),
                    "submitReply"=>new Vector3(0,0,-.095f),
                    "pourCoffee"=>new Vector3(0,0,.278f),
                    "lockPortafilter"=>new Vector3(0,0,-.183f),
                    _=>Vector3.zero
                };
                role.localPosition+=offset;
                var actor=(GameObject)PrefabUtility.InstantiatePrefab(model);actor.transform.SetParent(role,false);
                JourneyProduction.ApplySurfaces(actor);
                if(!actor.GetComponentsInChildren<Transform>(true).Any(t=>t.name=="ServicePropDrive"))throw new InvalidDataException("No prop drive on "+asset);
                list.Add(new HistoricalPerformer.Take{action=action,actor=actor,clip=clip,prop=prop,lip=lip,receiver=receiver,stanceOffset=offset-(action=="pourCoffee"?new Vector3(0,0,.087f):Vector3.zero)});
            }
            if(room=="milan") Add("MilanBaristaLock","lockPortafilter","Portafilter");
            else if(room=="londonCoffee"){
                foreach(var vessel in geo.GetComponentsInChildren<Transform>(true).Where(t=>t.name=="CopperPot" || t.name=="LondonCup"))
                    vessel.position+=set.transform.forward*.087f;
                Add("LondonKeeperPour","pourCoffee","CopperPot","CopperPotLip","LondonCup");Add("LondonReaderPost","submitReply","ReplySheet");}
            else
            {
                var shoot=new GameObject("PickedTwoLeaves").transform;
                shoot.SetParent(set.transform,false);
                var pinch=geo.GetComponentsInChildren<Transform>(true).First(t=>t.name=="PinchPoint");
                shoot.position=pinch.position;
                var model=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Science/TeaBud.fbx");
                if(!model)throw new FileNotFoundException("TeaBud.fbx");
                var bud=(GameObject)PrefabUtility.InstantiatePrefab(model);bud.transform.SetParent(shoot,false);
                bud.transform.localScale*=.30f;
                foreach(var piece in bud.GetComponentsInChildren<Transform>(true))
                    if(piece.name=="Turned specimen foot"||piece.name=="Pinned brass collar")piece.gameObject.SetActive(false);
                var bounds=bud.GetComponentsInChildren<Renderer>().Select(r=>r.bounds).Aggregate((a,b)=>{a.Encapsulate(b);return a;});
                bud.transform.position+=Vector3.up*(pinch.position.y-bounds.min.y);
                JourneyProduction.ApplySurfaces(bud);
                var pan=geo.GetComponentsInChildren<Transform>(true).First(t=>t.name=="RoastPan");
                var handle=pan.GetComponentsInChildren<Transform>(true).First(t=>t.name=="Wok handle");
                var radial=Vector3.ProjectOnPlane(handle.GetComponent<Renderer>().bounds.center-pan.position,Vector3.up);
                var towardsCook=set.transform.TransformDirection(new Vector3(.45f,0,-.89f));
                handle.RotateAround(pan.position,Vector3.up,Vector3.SignedAngle(radial,towardsCook,Vector3.up));
                // Clear the kiln when the sealed jar passes from maker to porter.
                var porter=new GameObject("Jiangnan delivery porter").transform;
                porter.SetParent(set.transform,false);
                // Move the worker and cooled jar along the shelf together. This frees
                // the right cuff from the stone footing without changing the wrist contact.
                var shelfOffset=new Vector3(.008f,0,.050f);
                porter.localPosition=new Vector3(1.129f,0,.399f)+shelfOffset;
                var body=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Source+"TeaMakerRoast.fbx"));
                body.name="Jiangnan porter figure";body.transform.SetParent(porter,false);
                JourneyProduction.ApplySurfaces(body);
                var blue=AssetDatabase.LoadAssetAtPath<Material>("Assets/Materials/Service/AHemp.mat");
                if(!blue)throw new FileNotFoundException("AHemp.mat");
                foreach(var rr in body.GetComponentsInChildren<Renderer>(true)){
                    var cloth=rr.sharedMaterials;
                    for(int index=0;index<cloth.Length;index++)
                        if(cloth[index] && cloth[index].name=="RoastRamie")cloth[index]=blue;
                    rr.sharedMaterials=cloth;
                }
                var bones=body.GetComponentsInChildren<Transform>(true);
                var soles=(bones.First(b=>b.name=="Foot.L").position+bones.First(b=>b.name=="Foot.R").position)*.50f;
                body.transform.position+=Vector3.ProjectOnPlane(porter.position-soles,Vector3.up);
                var jar=geo.GetComponentsInChildren<Transform>(true).First(t=>t.name=="DryLeafJar");
                jar.position+=set.transform.TransformVector(new Vector3(.12f,-.002f,.079f)+shelfOffset);
                set.AddComponent<GardenJarPorter>().Configure(porter,jar);
                Add("AHePick","watchThumb","PickedTwoLeaves");Add("TeaMakerRoast","removePinch","ScorchedPinch");
            }
            set.AddComponent<HistoricalPerformer>().Configure(list.ToArray());
        }
    }
}
