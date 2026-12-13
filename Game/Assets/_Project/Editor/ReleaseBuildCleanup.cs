using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;

namespace Civ3D.Editor
{
    // The dependency's benchmark hook writes machine-specific Resources for every build.
    // Our standalone acceptance records explicit metrics instead of shipping that test metadata.
    public sealed class ReleaseBuildCleanup:IPreprocessBuildWithReport
    {
        public int callbackOrder=>1000;
        public void OnPreprocessBuild(BuildReport report)
        {
            if((report.summary.options&BuildOptions.IncludeTestAssemblies)!=0)return;
            foreach(string name in new[]{"PerformanceTestRunInfo","PerformanceTestRunSettings"})
                AssetDatabase.DeleteAsset("Assets/Resources/"+name+".json");
        }
    }
}
