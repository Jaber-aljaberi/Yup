using System.Collections;
using UnityEngine;

namespace VoiceHorror.UI
{
    /// <summary>Full-screen black, drawn over the world and under message cards.</summary>
    public sealed class ScreenFade : MonoBehaviour
    {
        static ScreenFade _instance;
        float _alpha, _target, _speed = 1f;

        static ScreenFade Get()
        {
            if (_instance == null) _instance = FindFirstObjectByType<ScreenFade>();
            if (_instance == null) _instance = new GameObject("ScreenFade").AddComponent<ScreenFade>();
            return _instance;
        }

        void Awake() => _instance = this;
        void OnDestroy() { if (_instance == this) _instance = null; }

        /// <summary>Waits until the screen has reached the given darkness (0 clear, 1 black).</summary>
        public static IEnumerator To(float alpha, float seconds)
        {
            var f = Get();
            f._target = alpha;
            f._speed = 1f / Mathf.Max(0.01f, seconds);
            while (f != null && !Mathf.Approximately(f._alpha, alpha)) yield return null;
        }

        void Update() => _alpha = Mathf.MoveTowards(_alpha, _target, Time.unscaledDeltaTime * _speed);

        void OnGUI()
        {
            if (_alpha <= 0f) return;
            GUI.depth = 15; // over the HUD (20), under subtitles (10) and cards
            Ui.Begin();
            Ui.Fill(new Rect(0, 0, Ui.W, Ui.H), new Color(0f, 0f, 0f, _alpha));
        }
    }
}
