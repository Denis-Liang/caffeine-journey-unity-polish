using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace CaffeineJourney.Production
{
    public static class HumanisticQA
    {
        public static string Build() => BuildTo("Regression");
        public static string BuildNext() => BuildTo("RegressionNext");
        static string BuildTo(string directory)
        {
            var root=Directory.GetParent(Application.dataPath).FullName;
            string output=Path.Combine(root,"Builds",directory,"Caffeine Journey QA.exe");
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{
                scenes=new[]{"Assets/Scenes/Journey.unity"},locationPathName=output,
                target=BuildTarget.StandaloneWindows64,options=BuildOptions.Development|BuildOptions.StrictMode});
            if(report.summary.result!=BuildResult.Succeeded)
                throw new System.InvalidOperationException("Native replay build: "+report.summary.result+", errors "+report.summary.totalErrors);
            return output;
        }
    }
}

