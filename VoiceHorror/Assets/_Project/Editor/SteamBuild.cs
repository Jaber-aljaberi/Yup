using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace VoiceHorror.EditorTools
{
    /// <summary>
    /// Tools/VoiceHorror/Build for Steam: the full game and the demo as Windows folders ready for steamcmd (docs/STEAM.md).
    /// They go to Builds/steam/ (or $DAHL_OUT), and each has its own product name, so a demo save never touches the full game's.
    /// </summary>
    public static class SteamBuild
    {
        const string Version = "1.0.0", Company = "Al-Dahl";
        static readonly string[] Shipped = { "Title", "M4_AdDahl", "M2_WeaponRange", "CharacterGallery" };

        static string Out => System.Environment.GetEnvironmentVariable("DAHL_OUT") ?? "Builds/steam";

        [MenuItem("Tools/VoiceHorror/Build for Steam/Full game (Windows)", priority = 100)]
        public static void Full() => Go(BuildTarget.StandaloneWindows64, "full", "Al-Dahl", "Al-Dahl.exe");

        [MenuItem("Tools/VoiceHorror/Build for Steam/Demo (Windows)", priority = 101)]
        public static void Demo() => Go(BuildTarget.StandaloneWindows64, "demo", "Al-Dahl Demo", "Al-Dahl Demo.exe", "DAHL_DEMO");

        /// <summary>Not for the store: the same game where the build machine can start it.</summary>
        public static void FullLinux() => Go(BuildTarget.StandaloneLinux64, "linux", "Al-Dahl", "Al-Dahl.x86_64");
        public static void DemoLinux() => Go(BuildTarget.StandaloneLinux64, "linux_demo", "Al-Dahl Demo", "Al-Dahl Demo.x86_64", "DAHL_DEMO");

        static void Go(BuildTarget target, string folder, string product, string exe, params string[] defines)
        {
            string wasCompany = PlayerSettings.companyName, wasProduct = PlayerSettings.productName;
            try
            {
                PlayerSettings.companyName = Company;
                PlayerSettings.productName = product;
                PlayerSettings.bundleVersion = Version;
                PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
                PlayerSettings.resizableWindow = true;
                PlayerSettings.runInBackground = false;
                PlayerSettings.SplashScreen.show = false;
                var icon = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/Art/icon.png");
                if (icon != null) PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new[] { icon }, IconKind.Any);

                var scenes = Shipped.Select(n => SceneKit.SceneDir + "/" + n + ".unity").ToArray();
                foreach (var s in scenes)
                    if (!File.Exists(s)) throw new BuildFailedException(s + " is missing: run Tools > VoiceHorror > Build All Scenes first.");
                string dir = Path.Combine(Out, folder);
                Directory.CreateDirectory(dir);
                var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
                {
                    scenes = scenes, target = target, targetGroup = BuildTargetGroup.Standalone,
                    locationPathName = Path.Combine(dir, exe), extraScriptingDefines = defines, options = BuildOptions.CompressWithLz4HC,
                });
                Debug.Log($"[SteamBuild] {folder}: {report.summary.result}, {report.summary.totalErrors} errors, {report.summary.totalSize / 1048576} MB");
                if (report.summary.result != BuildResult.Succeeded) throw new BuildFailedException(folder + " did not build");
            }
            finally
            {
                PlayerSettings.companyName = wasCompany;
                PlayerSettings.productName = wasProduct;
            }
        }
    }
}
