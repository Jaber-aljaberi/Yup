using UnityEngine;
using VoiceHorror.Persistence;

namespace VoiceHorror.Core
{
    /// <summary>
    /// How heavy the picture is and how it sits on the monitor. One place turns the player's choices into engine settings;
    /// "auto" looks at the graphics card once and can always be overruled.
    /// </summary>
    public static class Picture
    {
        public const int Auto = -1, Light = 0, Balanced = 1, Full = 2;

        /// <summary>The level in force, never Auto.</summary>
        public static int Level
        {
            get
            {
                int q = PlayerSettingsData.Current.quality;
                return q == Auto ? Guess() : Mathf.Clamp(q, Light, Full);
            }
        }

        /// <summary>Shared memory says little about an integrated chip, so its name decides first.</summary>
        public static int Guess()
        {
            string name = (SystemInfo.graphicsDeviceName ?? "").ToLowerInvariant();
            bool shared = name.Contains("intel") && !name.Contains("arc") || name.Contains("radeon(tm) graphics") || name.Contains("vega") || name.Contains("llvmpipe") || name.Contains("basic render");
            int mb = SystemInfo.graphicsMemorySize;
            if (shared || mb < 2500) return Light;
            return mb < 5500 ? Balanced : Full;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Begin()
        {
            Apply();
            if (!Application.isEditor) ApplyWindow();
        }

        /// <summary>Lights, shadows, textures. Safe to call at any time.</summary>
        public static void Apply()
        {
            int level = Level;
            // Every lantern that touches a wall is drawn as one more pass over it: this number costs the most.
            QualitySettings.pixelLightCount = level == Light ? 6 : level == Balanced ? 8 : 12;
            QualitySettings.shadows = level == Light ? ShadowQuality.HardOnly : ShadowQuality.All;
            QualitySettings.shadowResolution = level == Light ? ShadowResolution.Medium : level == Balanced ? ShadowResolution.High : ShadowResolution.VeryHigh;
            QualitySettings.shadowDistance = level == Light ? 24f : level == Balanced ? 40f : 60f;
            QualitySettings.shadowCascades = level == Light ? 1 : level == Balanced ? 2 : 4;
            QualitySettings.antiAliasing = level == Light ? 0 : level == Balanced ? 2 : 4;
            QualitySettings.globalTextureMipmapLimit = level == Light ? 1 : 0;
            QualitySettings.anisotropicFiltering = level == Light ? AnisotropicFiltering.Enable : AnisotropicFiltering.ForceEnable;
            QualitySettings.lodBias = level == Light ? 1f : 2f;

            var s = PlayerSettingsData.Current;
            QualitySettings.vSyncCount = s.vsync ? 1 : 0;
            Application.targetFrameRate = s.vsync || s.fpsCap <= 0 ? -1 : s.fpsCap;
        }

        public static void ApplyWindow()
        {
            var s = PlayerSettingsData.Current;
            int w = s.screenWidth, h = s.screenHeight;
            if (w <= 0 || h <= 0)
            {
                var desk = Screen.currentResolution;
                w = desk.width;
                h = desk.height;
                if (!s.fullscreen) { w = w * 3 / 4; h = h * 3 / 4; }
            }
            if (Application.isBatchMode || HasSizeArgument()) return;
            Screen.SetResolution(w, h, s.fullscreen ? FullScreenMode.FullScreenWindow : FullScreenMode.Windowed);
        }

        /// <summary>A size given when the game was launched is somebody's deliberate choice.</summary>
        static bool HasSizeArgument()
        {
            foreach (var a in System.Environment.GetCommandLineArgs()) if (a == "-screen-width") return true;
            return false;
        }

        /// <summary>The sizes this monitor offers, smallest first, each once whatever its refresh rates.</summary>
        public static System.Collections.Generic.List<Vector2Int> Sizes()
        {
            var l = new System.Collections.Generic.List<Vector2Int>();
            foreach (var r in Screen.resolutions)
            {
                var v = new Vector2Int(r.width, r.height);
                if (v.y >= 600 && !l.Contains(v)) l.Add(v);
            }
            var now = new Vector2Int(Screen.width, Screen.height);
            if (l.Count == 0) l.Add(now);
            l.Sort((a, b) => a.x * a.y - b.x * b.y);
            return l;
        }
    }

    /// <summary>
    /// How forgiving the night is. It changes how far they hear and how hard they strike, never what the voice has to do.
    /// </summary>
    public static class Nerve
    {
        public const int Listener = 0, Night = 1, NoMercy = 2;
        public static int Level => Mathf.Clamp(PlayerSettingsData.Current.difficulty, Listener, NoMercy);

        /// <summary>Applied to their ears and their blows.</summary>
        public static float Edge => Level == Listener ? 0.7f : Level == NoMercy ? 1.25f : 1f;
        /// <summary>Whether they soften after the player has fallen in one place several times.</summary>
        public static bool Mercy => Level != NoMercy;
    }

    /// <summary>The free part of the night: it ends when the three houses are at rest. Set by the DAHL_DEMO define at build time.</summary>
    public static class Edition
    {
#if DAHL_DEMO
        public const bool Demo = true;
#else
        public const bool Demo = false;
#endif
    }
}
