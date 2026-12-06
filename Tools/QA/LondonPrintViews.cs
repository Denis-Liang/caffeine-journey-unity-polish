using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using CaffeineJourney.Remake;
public static class LondonPrintViews
{
    const int Width=960,Height=540;
    static Color32[] Render(Camera camera,string path=null)
    {
        var buffer=RenderTexture.GetTemporary(Width,Height,24,RenderTextureFormat.ARGB32);
        var previous=RenderTexture.active;Texture2D image=null;
        try{
            var request=new UniversalRenderPipeline.SingleCameraRequest{destination=buffer};
            RenderPipeline.SubmitRenderRequest(camera,request);RenderTexture.active=buffer;
            image=new Texture2D(Width,Height,TextureFormat.RGB24,false);
            image.ReadPixels(new Rect(0,0,Width,Height),0,0);image.Apply();
            if(path!=null)File.WriteAllBytes(path,image.EncodeToJPG(95));
            return image.GetPixels32();
        }finally{RenderTexture.active=previous;RenderTexture.ReleaseTemporary(buffer);if(image)UnityEngine.Object.Destroy(image);}
    }
    static (int left,int right,int width) PagePixels(Camera camera,Renderer sheet,Material black,Material red,Material green)
    {
        sheet.sharedMaterials=new[]{black,black,black,black};var background=Render(camera);
        sheet.sharedMaterials=new[]{red,green,red,green};var colored=Render(camera);
        int left=0,right=0,small=Width,large=-1;
        for(int i=0;i<colored.Length;i++){
            int r=colored[i].r-background[i].r,g=colored[i].g-background[i].g;
            if(r-g>24)left++;else if(g-r>24)right++;else continue;
            small=Math.Min(small,i%Width);large=Math.Max(large,i%Width);
        }
        return (left,right,large-small+1);
    }
    public static async Task<string> Measure()
    {
        var save=Environment.GetEnvironmentVariable("CAFFEINE_JOURNEY_QA_PROFILE");
        if(!Application.isPlaying||string.IsNullOrEmpty(save))throw new Exception("Use Play Mode with an isolated profile");
        var repo=Path.GetFullPath(Path.Combine(Application.dataPath,"../.."));
        var output=Path.Combine(repo,"Evidence/Performers/London-C");Directory.CreateDirectory(output);Directory.CreateDirectory(save);
        var game=UnityEngine.Object.FindFirstObjectByType<JourneyRuntime>();var camera=Camera.main;
        var sheetShader=Shader.Find("Universal Render Pipeline/Unlit");
        var black=new Material(sheetShader);black.SetColor("_BaseColor",Color.black);
        var red=new Material(sheetShader);red.SetColor("_BaseColor",Color.red);
        var green=new Material(sheetShader);green.SetColor("_BaseColor",Color.green);
        var rows=new List<string>{"mode,node,leftVisible,rightVisible,leftUnblocked,rightUnblocked,unblockedWidthPixels,viewWidth"};
        try{
            foreach(var mode in new[]{"personal","classroom"}){
                game.Cover();File.Copy(Path.Combine(repo,"Evidence/Performers/London-B",mode+".json"),Path.Combine(save,mode+".json"),true);
                game.StartSlot(mode);await Task.Delay(1850);
                var sheet=UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Single(r=>r.name=="Folded reading sheet");
                Render(camera,Path.Combine(output,"Editor-"+game.CurrentNodeId+".jpg"));
                var original=sheet.sharedMaterials;
                var scene=UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Where(r=>r!=sheet&&!r.forceRenderingOff).ToArray();
                try{
                    var visible=PagePixels(camera,sheet,black,red,green);
                    foreach(var item in scene)item.forceRenderingOff=true;
                    var all=PagePixels(camera,sheet,black,red,green);
                    rows.Add(string.Join(",",mode,game.CurrentNodeId,visible.left,visible.right,all.left,all.right,all.width,Width));
                }finally{
                    sheet.sharedMaterials=original;foreach(var item in scene)if(item)item.forceRenderingOff=false;
                }
            }
        }finally{UnityEngine.Object.Destroy(black);UnityEngine.Object.Destroy(red);UnityEngine.Object.Destroy(green);}
        File.WriteAllLines(Path.Combine(output,"page-visibility.csv"),rows);return string.Join("\n",rows);
    }
}
