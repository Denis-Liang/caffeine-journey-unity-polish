using System;
using System.IO;
using System.Text;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // Safe points only. Animation ownership and unfinished pan motion are reconstructed from the node.
    public sealed class JourneySaves
    {
        readonly string directory;
        readonly JourneyGraph graph;
        public string Notice {get; private set;} = "";
        public JourneySaves(JourneyGraph g, string root) { graph=g; directory=root; }
        static bool Slot(string name) => name=="personal" || name=="classroom" || name=="kyoto";
        public StoryProgress Load(string slot, bool chinese)
        {
            if (!Slot(slot)) throw new ArgumentException(nameof(slot));
            string path=Path.Combine(directory,slot+".json");
            foreach (var candidate in new [] {path,path+".bak"})
            {
                if (!File.Exists(candidate)) continue;
                try
                {
                    var s=JsonUtility.FromJson<StoryProgress>(File.ReadAllText(candidate,Encoding.UTF8));
                    if (s!=null && s.IsValid(graph,slot))
                    {
                        if (candidate!=path) Notice = "backup";
                        return s;
                    }
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is ArgumentException) { }
                Notice = "damaged";
            }
            return StoryProgress.Fresh(slot,chinese);
        }
        public void Store(StoryProgress s)
        {
            if (s==null || !Slot(s.mode)) return;
            string path=Path.Combine(directory,s.mode+".json");
            string temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
            try
            {
                Directory.CreateDirectory(directory);
                var bytes=new UTF8Encoding(false).GetBytes(JsonUtility.ToJson(s,true));
                using (var output=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                { output.Write(bytes,0,bytes.Length); output.Flush(true); }
                if (File.Exists(path))
                {
                    // Preserve the last good backup when recovering a corrupted primary.
                    string backup = path+".bak";
                    try {
                        var previous=JsonUtility.FromJson<StoryProgress>(File.ReadAllText(path,Encoding.UTF8));
                        if(previous==null || !previous.IsValid(graph,s.mode)) backup=path+".damaged";
                    } catch (ArgumentException) { backup=path+".damaged"; }
                    File.Replace(temp,path,backup);
                }
                else File.Move(temp,path);
                Notice="";
            }
            catch(Exception e) when(e is IOException || e is UnauthorizedAccessException)
            { Notice="write"; Debug.LogWarning("Journey save: "+e.Message); }
            finally { try { if(File.Exists(temp)) File.Delete(temp); } catch(IOException) { } catch(UnauthorizedAccessException) { } }
        }
    }
}
