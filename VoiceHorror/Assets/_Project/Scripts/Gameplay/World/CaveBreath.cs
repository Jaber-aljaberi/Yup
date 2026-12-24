using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The lowest storey breathes. While it breathes out the wind covers you: speak, walk, look around.
    /// When it draws in, stand still and be silent: it is listening, and it takes whatever it hears.
    /// </summary>
    public sealed class CaveBreath : MonoBehaviour
    {
        public Bounds area;
        public float outSeconds = 11f, warnSeconds = 1.8f, inSeconds = 5.5f;
        [Tooltip("How much of your voice gets through the wind while it breathes out.")]
        public float windCover = 0.3f;
        public float graceSeconds = 0.7f;
        public Transform mouth;
        public CreatureBrain[] listeners;

        public enum Phase { Out, Warn, In }
        public static CaveBreath Here { get; private set; }
        public Phase Now { get; private set; } = Phase.Out;
        public float Left01 { get; private set; } = 1f;

        AudioSource _gust;
        float _t, _slip;
        bool _caught, _told;

        void Start() => _gust = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Gust, true, 0f, 0f);

        void OnDisable()
        {
            if (Here == this) { Here = null; PlayerNoiseEmitter.RadiusScale = 1f; }
        }

        void Update()
        {
            var pc = PlayerController.Instance;
            if (pc == null || GameState.Paused) return;
            bool inside = area.Contains(pc.transform.position);
            if (!inside)
            {
                if (Here == this) { Here = null; PlayerNoiseEmitter.RadiusScale = 1f; _gust.Stop(); }
                return;
            }
            if (Here != this)
            {
                Here = this;
                Enter(Phase.Out);
                _gust.Play();
                if (!_told) { _told = true; RadioView.Say("radio.breath"); }
            }
            _t += Time.deltaTime;
            float len = Now == Phase.Out ? outSeconds : Now == Phase.Warn ? warnSeconds : inSeconds;
            Left01 = Mathf.Clamp01(1f - _t / len);
            _gust.volume = Mathf.MoveTowards(_gust.volume, Now == Phase.Out ? 0.8f : Now == Phase.Warn ? 0.05f : 0.35f, Time.deltaTime * 1.2f);
            _gust.pitch = Mathf.MoveTowards(_gust.pitch, Now == Phase.In ? 0.45f : 0.9f, Time.deltaTime);
            PlayerNoiseEmitter.RadiusScale = Now == Phase.Out ? windCover : Now == Phase.In ? 2f : 1f;
            if (Now == Phase.In) { Listen(pc); if (CameraFx.Instance != null) CameraFx.Instance.Rumble = 0.24f; }
            if (_t >= len) Enter(Now == Phase.Out ? Phase.Warn : Now == Phase.Warn ? Phase.In : Phase.Out);
        }

        void Enter(Phase p)
        {
            Now = p;
            _t = 0f;
            _slip = 0f;
            _caught = false;
            if (p == Phase.Warn) { Feel.Juice.Own(FeelAudio.Drum, 0.4f, 0.75f); Feel.Juice.Shake(0.2f); }
        }

        void Listen(PlayerController pc)
        {
            if (_caught) return;
            var m = VoiceLevelMeter.Instance;
            bool voice = m != null && m.Level >= VoiceLevel.Whisper && m.RawDb >= m.VoiceStartDb;
            bool moving = pc.Velocity.magnitude > 0.3f;
            _slip += voice || moving ? Time.deltaTime : -Time.deltaTime * 0.5f;
            _slip = Mathf.Max(0f, _slip);
            if (_slip < graceSeconds) return;
            _caught = true;
            RadioView.Say("cave.heard");
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(30f);
            VoiceEcho.SayAt(mouth != null ? mouth.position + Vector3.up * 1.5f : pc.transform.position - pc.transform.forward * 4f + Vector3.up, 0, 1f, 0.7f, 60f, true);
            var h = pc.GetComponent<PlayerHealth>();
            if (h != null) h.TakeDamage(18f, pc.transform.position, 0, 0f);
            CreatureBrain best = null;
            float d = float.MaxValue;
            foreach (var c in listeners)
            {
                if (c == null || !c.IsAlive) continue;
                float k = Vector3.Distance(c.transform.position, pc.transform.position);
                if (k < d) { d = k; best = c; }
            }
            if (best != null) best.SendTo(pc.transform.position, false);
        }
    }
}
