using System;
using System.IO;

namespace CaffeineJourney.Remake
{
    internal static class HistoricalMotionEvidence
    {
        internal static StreamWriter Open(string action,string columns)
        {
            var args=Environment.GetCommandLineArgs();
            if(Array.IndexOf(args,"-journey-view-trace")<0)return null;
            int index=Array.IndexOf(args,"-journey-evidence");
            if(index<0||index+1>=args.Length||!Path.IsPathRooted(args[index+1])||!Directory.Exists(args[index+1]))return null;
            try{
                string path=Path.Combine(args[index+1],"motion-"+action+".tsv");
                var output=new StreamWriter(path);output.WriteLine(columns);return output;
            }catch(IOException){return null;}
            catch(UnauthorizedAccessException){return null;}
        }
    }
}
