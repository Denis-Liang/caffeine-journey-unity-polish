using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using CaffeineJourney.Remake.Validation;
using UnityEditor;
using UnityEngine;

namespace CaffeineJourney.Production
{
    public static class OverlapMeshCatalog
    {
        public static int ExportJointNames(string destination)
        {
            using var file=new StreamWriter(destination);
            int count=0;
            foreach(string guid in AssetDatabase.FindAssets("t:Model",new[]{"Assets/Art","Assets/Resources"})){
                string path=AssetDatabase.GUIDToAssetPath(guid);
                var asset=AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if(!asset)continue;
                foreach(var part in asset.GetComponentsInChildren<SkinnedMeshRenderer>(true)){
                    var mesh=part.sharedMesh;
                    if(!mesh || mesh.subMeshCount==0)continue;
                    file.WriteLine(path+"\t"+OverlapPoseEvidence.MeshKey(mesh)+"\t"+
                        string.Join("\t",part.bones.Select(b=>b?b.name:"")));
                    count++;
                }
            }
            return count;
        }

        // The player packs static Kyoto scenery into large world-space batches. Save
        // each author's mesh key at its exact scene path before Unity combines it.
        public static int ExportStaticBindings(string destination)
        {
            string PathOf(Transform t)=>t.parent?PathOf(t.parent)+"/"+t.name:t.name;
            using var file=new StreamWriter(destination);
            int count=0;
            foreach(var part in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsInactive.Include,FindObjectsSortMode.None)){
                if(!part.gameObject.scene.IsValid() || !part.sharedMesh || part.sharedMesh.subMeshCount==0)continue;
                string source=AssetDatabase.GetAssetPath(part.sharedMesh);
                if(string.IsNullOrEmpty(source))continue;
                file.WriteLine(PathOf(part.transform)+"\t"+source+"\t"+OverlapPoseEvidence.MeshKey(part.sharedMesh));
                count++;
            }
            return count;
        }
        // The inspector can read imported vertices without changing Read/Write on production meshes.
        public static int Export(string destination)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(destination));
            ExportJointNames(destination+".joints.tsv");
            ExportStaticBindings(destination+".statics.tsv");
            int count=0;
            using var outFile=new BinaryWriter(new GZipStream(File.Create(destination),System.IO.Compression.CompressionLevel.Fastest));
            void MeshRecord(string path, Mesh mesh){
                if(mesh.subMeshCount==0 || mesh.vertexCount==0)return;
                outFile.Write((byte)1);outFile.Write(path);outFile.Write(OverlapPoseEvidence.MeshKey(mesh));
                var vs=mesh.vertices;outFile.Write(vs.Length);
                void V(Vector3 v){outFile.Write(v.x);outFile.Write(v.y);outFile.Write(v.z);}
                foreach(var v in vs)V(v);
                var tri=mesh.triangles;outFile.Write(tri.Length);
                foreach(int i in tri)outFile.Write(i);
                var binds=mesh.bindposes;outFile.Write(binds.Length);
                foreach(var m in binds)for(int row=0;row<4;row++)for(int col=0;col<4;col++)outFile.Write(m[row,col]);
                if(binds.Length>0){
                    var weights=mesh.boneWeights;outFile.Write(weights.Length);
                    foreach(var w in weights){
                        outFile.Write((ushort)w.boneIndex0);outFile.Write((ushort)w.boneIndex1);
                        outFile.Write((ushort)w.boneIndex2);outFile.Write((ushort)w.boneIndex3);
                        outFile.Write(w.weight0);outFile.Write(w.weight1);outFile.Write(w.weight2);outFile.Write(w.weight3);
                    }
                }
                outFile.Write(mesh.blendShapeCount);
                for(int i=0;i<mesh.blendShapeCount;i++){
                    int frames=mesh.GetBlendShapeFrameCount(i);outFile.Write(frames);
                    for(int j=0;j<frames;j++){
                        outFile.Write(mesh.GetBlendShapeFrameWeight(i,j));
                        var delta=new Vector3[vs.Length];mesh.GetBlendShapeFrameVertices(i,j,delta,null,null);
                        foreach(var v in delta)V(v);
                    }
                }
                count++;
            }
            foreach(string guid in AssetDatabase.FindAssets("t:Model",new[]{"Assets/Art","Assets/Resources"})){
                var path=AssetDatabase.GUIDToAssetPath(guid);
                foreach(var mesh in AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>())MeshRecord(path,mesh);
            }
            foreach(PrimitiveType type in Enum.GetValues(typeof(PrimitiveType))){
                var primitive=GameObject.CreatePrimitive(type);
                try{MeshRecord("Unity builtin/"+type,primitive.GetComponent<MeshFilter>().sharedMesh);}
                finally{UnityEngine.Object.DestroyImmediate(primitive);}
            }
            return count;
        }
    }
}
