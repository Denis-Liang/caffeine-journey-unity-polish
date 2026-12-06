using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using CaffeineJourney.Remake;

namespace CaffeineJourney.Production
{
    public static class FacialPerformanceBake
    {
        const string Source="Assets/Art/Characters/Facial/";
        const string Surfaces="Assets/Materials/Service/";

        static Material Material(string name, Color color,float gloss)
        {
            string path=Surfaces+name+".mat";
            var material=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!material)
            {
                material=new Material(Shader.Find("Caffeine Journey/Portrait Surface")){name=name};
                AssetDatabase.CreateAsset(material,path);
            }
            material.shader=Shader.Find("Caffeine Journey/Portrait Surface");
            material.SetColor("_BaseColor",color);
            material.SetFloat("_Smoothness",gloss);
            material.SetFloat("_Metallic",0);
            EditorUtility.SetDirty(material);
            return material;
        }

        public static void Apply(GameObject instance)
        {
            foreach(var face in instance.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                .Where(r=>r.name=="WorkshopPortrait" && r.sharedMaterial))
                Attach(face);
        }

        static void Attach(SkinnedMeshRenderer face)
        {
            var skin=face.sharedMaterial;
            if(!skin.name.EndsWith("Face",StringComparison.Ordinal))return;
            string id=skin.name.Substring(0,skin.name.Length-4);
            var source=AssetDatabase.LoadAssetAtPath<GameObject>(Source+id+".fbx");
            if(!source)throw new InvalidOperationException("Facial sculpture missing for "+id);
            var sculpt=source.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single(r=>r.name=="PortraitPerformance");
            var rig=face.transform.parent;
            var remaining=rig.GetComponentsInChildren<Transform>(true);
            var actual=sculpt.bones.Select(b=>remaining.First(t=>t.name==b.name)).ToArray();
            var oldBones=face.bones;var oldBind=face.sharedMesh.bindposes;var newBind=sculpt.sharedMesh.bindposes;
            foreach(var b in actual)
            {
                int oldIndex=Array.IndexOf(oldBones,b),newIndex=Array.IndexOf(actual,b);
                if(oldIndex<0)continue;
                // The surface uses the original object's exact anatomical coordinate frame.
                for(int k=0;k<16;k++)if(Mathf.Abs(oldBind[oldIndex][k]-newBind[newIndex][k])>.025f)
                    throw new InvalidOperationException(id+" facial bind mismatch "+b.name+" coefficient "+k);
            }
            face.sharedMesh=sculpt.sharedMesh;face.bones=actual;
            bool mature=id=="TeaInnHost"||id=="KyoSeller"||id=="LondonKeeper"||id=="LondonCompanion"||id=="JiangnanMaker";
            var brow=Material(mature?"FaceBrowSalt":"FaceBrowWarm",mature?new Color(.34f,.267f,.213f):new Color(.28f,.204f,.159f),.21f);
            var mouth=Material("FaceInnerLip",new Color(.225f,.076f,.078f),.27f);
            var tongue=Material("FaceTongue",new Color(.378f,.174f,.169f),.36f);
            var dental=Material("FaceEnamel",new Color(.765f,.705f,.616f),.44f);
            bool hazel=id=="LondonCompanion"||id=="MilanBarista"||id=="SeattleGuest";
            var iris=Material(hazel?"FaceIrisHazel":"FaceIrisUmber",Color.white,.66f);
            iris.SetTexture("_BaseMap",AssetDatabase.LoadAssetAtPath<Texture2D>(Source+(hazel?"HazelStroma.png":"UmberStroma.png")));
            var pupil=Material("FacePupil",new Color(.061f,.049f,.043f),.72f);
            var sclera=Material("FaceSclera",new Color(.78f,.752f,.707f),.63f);
            skin.shader=Shader.Find("Caffeine Journey/Portrait Surface");
            skin.SetFloat("_BumpScale",.22f);skin.SetFloat("_Smoothness",.52f);
            EditorUtility.SetDirty(skin);EditorUtility.SetDirty(iris);
            var materials=new Dictionary<string,Material>{
                {"PerformancePortrait",skin},{"PerformanceBrow",brow},{"PerformanceInnerMouth",mouth},
                {"PerformanceTongue",tongue},{"PerformanceDental",dental},{"PerformanceIris",iris},
                {"PerformancePupil",pupil},{"PerformanceSclera",sclera}
            };
            var surface=sculpt.sharedMaterials.Select(m=>materials[m.name.Split('.')[0]]).ToArray();
            face.sharedMaterials=surface;
            face.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            var lids=new List<SkinnedMeshRenderer>();
            foreach(var part in rig.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                string n=part.name;
                if(n.StartsWith("WorkshopBrow") || n.StartsWith("Tailoring_KyoBrowHair"))part.enabled=false;
                if(n.StartsWith("UpperLid"))lids.Add(part);
                if(n.StartsWith("Iris")||n.StartsWith("Pupil")||n.StartsWith("HostEye")||n.StartsWith("LowerLash"))
                    part.enabled=false;
            }
            string identity=id;
            for(Transform p=rig;p;p=p.parent)if(p.name=="Jiangnan porter figure")identity="JiangnanPorter";
            var actor=face.GetComponent<FacialPerformance>();
            if(!actor)actor=face.gameObject.AddComponent<FacialPerformance>();
            actor.Configure(identity,face,lids.ToArray(),
                remaining.FirstOrDefault(t=>t.name=="EyeAim.L"),remaining.FirstOrDefault(t=>t.name=="EyeAim.R"));
        }
    }
}
