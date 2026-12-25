using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.World;

namespace VoiceHorror.UI
{
    /// <summary>Non-blocking subtitles: the father's tape, voices in the dark, Jar Allah's cardboard. Speaker comes from the key prefix.</summary>
    public sealed class RadioView : MonoBehaviour
    {
        static RadioView _instance;
        readonly Queue<string> _queue = new Queue<string>();
        string _current;
        float _timer;
        bool _threatLineSaid;
        string _chatter;

        static RadioView Get()
        {
            if (_instance != null) return _instance;
            _instance = FindFirstObjectByType<RadioView>();
            if (_instance == null) _instance = new GameObject("RadioView").AddComponent<RadioView>();
            return _instance;
        }

        void Awake() { if (_instance == null) _instance = this; }
        void OnDestroy() { if (_instance == this) _instance = null; }

        /// <summary>The key on screen, or null.</summary>
        public static string Current => _instance != null ? _instance._current : null;

        /// <summary>On screen, or still waiting for its turn.</summary>
        public static bool Holds(string key) => _instance != null && (_instance._current == key || _instance._queue.Contains(key));

        /// <summary>True while a line is on screen.</summary>
        public static bool IsSpeaking => _instance != null && _instance._current != null;

        static string Speaker(string key)
        {
            int dot = key.IndexOf('.');
            string k = "speaker." + (dot > 0 ? key.Substring(0, dot) : key);
            string t = Loc.T(k);
            return t == k ? Loc.T("speaker.radio") : t;
        }

        public static void Say(string key)
        {
            var v = Get();
            if (v._current == key || v._queue.Contains(key)) return;
            v._queue.Enqueue(key);
            if (v._current != null && v._current == v._chatter) v._timer = Mathf.Min(v._timer, 0.4f); // a radio gives way to anyone
        }

        /// <summary>Something nobody has to hear, such as a radio: the next real line cuts it short.</summary>
        public static void Chatter(string key)
        {
            Say(key);
            Get()._chatter = key;
        }

        /// <summary>Takes a line off the screen if it is the one being said.</summary>
        public static void Hush(string key)
        {
            if (_instance != null && _instance._current == key) _instance._timer = 0f;
        }

        void Update()
        {
            if (_current != null)
            {
                _timer -= Time.unscaledDeltaTime;
                if (_timer <= 0f) _current = null;
            }
            if (_current == null && _queue.Count > 0)
            {
                _current = _queue.Dequeue();
                _timer = Mathf.Clamp(Loc.T(_current).Length * 0.07f, 4f, 10f);
            }
            var th = ThreatMeter.Instance;
            // Not while the last samri is on: there, silence is what kills.
            if (th != null && !_threatLineSaid && th.threat > 70f && WallSong.Here == null)
            {
                _threatLineSaid = true;
                Say("radio.threat");
            }
            if (th != null && th.threat < 20f) _threatLineSaid = false;
        }

        void OnGUI()
        {
            if (_current == null) return;
            GUI.depth = 10;
            Ui.Begin();
            float w = Mathf.Min(1200f * Mathf.Max(1f, Ui.TextScale), Ui.W - 100f);
            string text = Loc.T(_current);
            float h = Ui.TextHeight(text, w - 60f, Ui.Sub(26)) + 70f;
            var r = new Rect((Ui.W - w) / 2f, Ui.H - h - 195f, w, h);
            Ui.Panel(r, new Color(0.02f, 0.03f, 0.04f, 0.78f), false);
            Ui.Fill(Ui.Rtl ? new Rect(r.xMax - 4, r.y, 4, r.height) : new Rect(r.x, r.y, 4, r.height), Ui.Voice);
            Ui.Text(new Rect(r.x + 30, r.y + 12, r.width - 60, 30), Speaker(_current), 20, TextAnchor.UpperLeft, Ui.Voice, true, false);
            Ui.Text(new Rect(r.x + 30, r.y + 48, r.width - 60, h - 56), text, Ui.Sub(26));
        }
    }
}
