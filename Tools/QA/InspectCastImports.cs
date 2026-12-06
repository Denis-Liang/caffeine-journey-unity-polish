using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEditor;
public static class InspectCastImports
{
    public static string Measure()
    {
        string dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Evidence/Performers"));
        var rows=new List<string>{"source\tsha256\tmeshes\tskinned\tbonesInBody\tskinnedHeightMetres\tblinkShapes\tmissingRefs\tclipDuration"};
        var roles=new[]{"KyotoPour","Observer","LondonKeeperPour","LondonReaderPost","MilanBaristaLock","LondonCompanion","SeattleBarista","SeattleGuest","AHePick","TeaMakerRoast","Poet","Porter","HuishanCompanion","TeaInnMerchant"};
        string N(float n)=>n.ToString("R",CultureInfo.InvariantCulture);int broken=0;
        foreach(string role in roles)
        {
            string path=AssetDatabase.FindAssets(role+" t:Model",new[]{"Assets/Art"}).Select(AssetDatabase.GUIDToAssetPath).First(s=>Path.GetFileNameWithoutExtension(s)==role);
            var source=AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var clone=(GameObject)PrefabUtility.InstantiatePrefab(source); var temp=new Mesh();
            try{
                var rs=clone.GetComponentsInChildren<Renderer>(true);var skins=rs.OfType<SkinnedMeshRenderer>().ToArray();
                var body=skins.OrderByDescending(r=>r.sharedMesh?r.sharedMesh.vertexCount:0).First();
                var hash=SHA256.Create().ComputeHash(File.ReadAllBytes(path));
                int missing=rs.Sum(r=>r.sharedMaterials.Count(m=>!m))+skins.Count(r=>!r.sharedMesh)+skins.Sum(r=>r.bones.Count(b=>!b));
                var lids=skins.Where(r=>r.name=="UpperLid0"||r.name=="UpperLid1").ToArray();
                int blinks=lids.Count(r=>Enumerable.Range(0,r.sharedMesh.blendShapeCount).Any(i=>r.sharedMesh.GetBlendShapeName(i).EndsWith("Blink")));
                float lower=float.PositiveInfinity,upper=float.NegativeInfinity;
                foreach(var mesh in skins)
                {
                    temp.Clear();mesh.BakeMesh(temp);
                    foreach(var v in temp.vertices){float y=mesh.transform.TransformPoint(v).y;lower=Math.Min(lower,y);upper=Math.Max(upper,y);}
                }
                float height=upper-lower;
                float clip=AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(a=>!a.name.StartsWith("__preview__")).Select(a=>a.length).DefaultIfEmpty(0).Max();
                rows.Add(string.Join("\t",role,BitConverter.ToString(hash).Replace("-","").ToLowerInvariant(),rs.Length,skins.Length,body.bones.Length,N(height),blinks,missing,N(clip)));
                broken+=missing;
            }finally{UnityEngine.Object.DestroyImmediate(temp);UnityEngine.Object.DestroyImmediate(clone);}
        }
        File.WriteAllLines(Path.Combine(dir,"Unity-import-audit.tsv"),rows);
        var detail=new List<string>{"prefab\tallRenderers\tskinnedRenderers\tmissingMaterials\tincorrectShader\tmissingMesh"};
        foreach(var id in new[]{"KyotoGuests","garden","salon","teaRoom","londonCoffee","milan","seattle"})
        {
            var prefab=Resources.Load<GameObject>("World/"+id);var rs=prefab.GetComponentsInChildren<Renderer>(true);
            var mats=rs.SelectMany(r=>r.sharedMaterials).ToArray();
            var skins=rs.OfType<SkinnedMeshRenderer>().ToArray();
            int missing=mats.Count(m=>!m),badMesh=skins.Count(s=>!s.sharedMesh);
            int badShader=mats.Count(m=>m&&!m.shader.name.Contains("Universal Render Pipeline")&&!m.shader.name.StartsWith("CaffeineJourney/"));
            detail.Add(string.Join("\t",id,rs.Length,skins.Length,missing,badShader,badMesh));broken+=missing+badMesh;
        }
        File.WriteAllLines(Path.Combine(dir,"Unity-prefab-surfaces.tsv"),detail);
        return broken+" missing references in "+roles.Length+" models.\n"+string.Join("\n",rows)+"\n"+string.Join("\n",detail);
    }
}
