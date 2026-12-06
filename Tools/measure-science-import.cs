// Unity Pipeline script eval file (Editor, read-only). Source coordinates and imported axes.
using System.Linq;
using UnityEditor;
using UnityEngine;
var names=new[]{"Graduate","PouringJug","SpecimenFrame","CabinetPlinth"};
return names.Select(name=>{
    var source=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Science/"+name+".fbx");
    var filter=source.GetComponentInChildren<MeshFilter>(true);
    var points=filter.sharedMesh.vertices.Select(v=>filter.transform.TransformPoint(v)).ToArray();
    var rim=points.Where(p=>p.y>.335f).ToArray();
    return new {name,scale=source.transform.localScale.ToString("F3"),rotation=source.transform.localEulerAngles.ToString("F2"),
        importedSocket=source.transform.TransformPoint(new Vector3(0,.24f,0)).ToString("F4"),
        renderBounds=source.GetComponentInChildren<MeshRenderer>(true).bounds.ToString(),
        highLipX=name=="PouringJug"?rim.Average(p=>p.x):0};
}).ToArray();

