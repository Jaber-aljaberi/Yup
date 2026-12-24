using System.Collections.Generic;
using UnityEngine;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>What the screen says for a moment: small lines at the side, and now and then one big one. The HUD draws them.</summary>
    public static class Moments
    {
        public sealed class Line
        {
            public string key, hint = "";
            public object[] args;
            public float at = -1f;
        }

        public const float ToastSec = 4f, BannerSec = 4.2f;
        static readonly List<Line> Lines = new List<Line>();
        static readonly Queue<Line> Waiting = new Queue<Line>();

        /// <summary>Lines on screen, oldest first. Their clock is game time: a card that stops the night does not eat them.</summary>
        public static IReadOnlyList<Line> Toasts
        {
            get
            {
                Lines.RemoveAll(l => l.at >= 0f && Time.time - l.at > ToastSec);
                foreach (var l in Lines) if (l.at < 0f && Time.timeScale > 0f) l.at = Time.time;
                return Lines;
            }
        }

        static Line _banner;
        public static Line Banner
        {
            get
            {
                if (_banner != null && Time.time - _banner.at > BannerSec) _banner = null;
                if (_banner == null && Waiting.Count > 0 && Time.timeScale > 0f) { _banner = Waiting.Dequeue(); _banner.at = Time.time; }
                return _banner;
            }
        }

        public static void Toast(string key, params object[] args)
        {
            if (Lines.Count >= 4) Lines.RemoveAt(0);
            Lines.Add(new Line { key = key, args = args });
        }

        /// <summary>Key: the small line; key + "_name": the big one.</summary>
        public static void Big(string key, params object[] args) => Waiting.Enqueue(new Line { key = key, args = args });

        public static void BigWithHint(string key, string hint, params object[] args) => Waiting.Enqueue(new Line { key = key, hint = hint, args = args });

        /// <summary>When something last closed or opened the eyes (hiding, coming out).</summary>
        public static float BlinkAt { get; private set; } = -100f;
        public static void Blink() => BlinkAt = Time.time;

        /// <summary>When a song last reached one of them, and whether that was the end of him.</summary>
        public static float HitAt { get; private set; } = -100f;
        public static bool HitEnded { get; private set; }
        public static void Hit(bool ended) { HitAt = Time.unscaledTime; HitEnded = ended; }

        public static float SavedAt { get; set; } = -100f;

        public static void Reset()
        {
            Lines.Clear();
            Waiting.Clear();
            _banner = null;
            BlinkAt = SavedAt = HitAt = -100f;
        }
    }
}
