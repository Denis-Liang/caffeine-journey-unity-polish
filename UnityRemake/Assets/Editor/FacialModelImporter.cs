using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace CaffeineJourney.Production
{
    // Blender's exported normal layer and Unity's imported morph normals produced ink-dark
    // eyelids and folded-looking lip corners under a directional light. Rebuild the basis AND
    // every expression on the imported triangle order, once in the asset pipeline.
    internal sealed class FacialModelImporter:AssetPostprocessor
    {
        const string Folder="Assets/Art/Characters/Facial/";
        bool Applies=>assetPath.StartsWith(Folder,StringComparison.Ordinal)&&assetPath.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase);

        void OnPreprocessModel()
        {
            if(!Applies)return;
            var importer=(ModelImporter)assetImporter;
            importer.importNormals=ModelImporterNormals.Calculate;
            importer.importBlendShapeNormals=ModelImporterNormals.None;
        }

        void OnPostprocessModel(GameObject root)
        {
            if(!Applies)return;
            foreach(var skin in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if(skin.name=="PortraitPerformance")Rebuild(skin.sharedMesh);
        }
        readonly struct Frame
        {
            public readonly string channel;
            public readonly float weight;
            public readonly Vector3[] displacement;
            public Frame(string channel,float weight,Vector3[] displacement)
            {this.channel=channel;this.weight=weight;this.displacement=displacement;}
        }
        static void Rebuild(Mesh mesh)
        {
            var basis=mesh.vertices;
            int n=basis.Length;
            var frames=new List<Frame>();
            for(int c=0;c<mesh.blendShapeCount;c++)
                for(int f=0;f<mesh.GetBlendShapeFrameCount(c);f++)
                {
                    var delta=new Vector3[n];
                    mesh.GetBlendShapeFrameVertices(c,f,delta,null,null);
                    frames.Add(new Frame(mesh.GetBlendShapeName(c),mesh.GetBlendShapeFrameWeight(c,f),delta));
                }
            if(frames.Count!=6)throw new InvalidOperationException("Expected six facial poses on "+mesh.name);
            mesh.ClearBlendShapes();mesh.RecalculateNormals();mesh.RecalculateTangents();
            var neutralNormal=mesh.normals;var neutralTangent=mesh.tangents;
            var posed=UnityEngine.Object.Instantiate(mesh);
            try
            {
                var positions=new Vector3[n];var normalChange=new Vector3[n];var tangentChange=new Vector3[n];
                foreach(var frame in frames)
                {
                    for(int i=0;i<n;i++)positions[i]=basis[i]+frame.displacement[i];
                    posed.vertices=positions;posed.RecalculateNormals();posed.RecalculateTangents();
                    var normals=posed.normals;var tangents=posed.tangents;
                    for(int i=0;i<n;i++)
                    {
                        normalChange[i]=normals[i]-neutralNormal[i];
                        tangentChange[i]=(Vector3)(tangents[i]-neutralTangent[i]);
                    }
                    mesh.AddBlendShapeFrame(frame.channel,frame.weight,frame.displacement,normalChange,tangentChange);
                }
            }
            finally{UnityEngine.Object.DestroyImmediate(posed);}
        }
    }
}
