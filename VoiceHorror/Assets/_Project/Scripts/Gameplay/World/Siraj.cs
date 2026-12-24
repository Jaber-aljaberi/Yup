using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Feel;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// A lamp someone used to light every evening. A match, and then a held breath: a voice or a step puts the flame out.
    /// Lit, it stays lit: fear falls faster beside it and nobody leaves the row. Never needed to finish the night;
    /// with all of them lit the neighbours stand in the row too.
    /// </summary>
    public sealed class Siraj : MonoBehaviour, IInteractable
    {
        [Tooltip("Story flag, StoryProgress.LampPrefix + a number.")]
        public string flag = "";
        public Light flame;
        public Renderer flameModel;
        [Tooltip("Seconds of silence before the wick takes.")]
        public float hold = 2.2f;
        [Tooltip("Metres of light in which the player is calmer.")]
        public float warmRadius = 5f;
        [Tooltip("Threat taken away each second beside it.")]
        public float warmth = 3f;
        public float brightness = 2f;

        static readonly List<Siraj> All = new List<Siraj>();
        /// <summary>The one a match is being held to, or null.</summary>
        public static Siraj Catching { get; private set; }
        /// <summary>The player stands in the light of one of them.</summary>
        public static bool Warm { get; private set; }

        public float Progress01 { get; private set; }
        public bool Lit => StoryProgress.Has(flag);
        public string Prompt => Loc.T("prompt.lamp");
        public bool CanInteract => !Lit && Catching == null;

        Vector3 Wick => transform.position + Vector3.down * 0.3f;
        Vector3 _stood;
        float _t;

        void OnEnable() => All.Add(this);

        void OnDisable()
        {
            All.Remove(this);
            if (Catching == this) Catching = null;
            if (All.Count == 0) Warm = false;
        }

        void Start() => Show(Lit ? 1f : 0f);

        public void Interact(GameObject player)
        {
            if (!CanInteract) return;
            Catching = this;
            _t = 0f;
            _stood = player.transform.position;
            Juice.Sound(FeelAudio.Match, transform.position, 0.5f, 1f, 12f);
            Juice.Shake(0.08f);
            Bursts.At(Bursts.Kind.Ember, Wick, 6, 0.08f);
        }

        void Update()
        {
            var pc = PlayerController.Instance;
            if (pc == null) return;
            if (All[0] == this) FeelTheLight(pc.transform.position);
            if (Lit)
            {
                Show(1f);
                return;
            }
            if (Catching == this) Hold(pc);
            else
            {
                Progress01 = Mathf.MoveTowards(Progress01, 0f, Time.deltaTime * 3f);
                Show(Progress01 * 0.5f);
                if (!StoryProgress.Has(StoryProgress.SawLamp) && Vector3.Distance(pc.transform.position, transform.position) < 3.5f && (ThreatMeter.Instance == null || ThreatMeter.Instance.threat < 30f))
                {
                    StoryProgress.Set(StoryProgress.SawLamp);
                    RadioView.Say("self.lamp");
                }
            }
        }

        void Hold(PlayerController pc)
        {
            _t += Time.deltaTime;
            Progress01 = Mathf.Clamp01(_t / hold);
            Show(0.15f + 0.45f * Progress01);
            var m = VoiceLevelMeter.Instance;
            // The scratch of the match itself is not held against anyone.
            bool breath = _t > 0.45f && m != null && m.Level >= VoiceLevel.Whisper && m.RawDb >= m.VoiceStartDb;
            if (breath || Vector3.Distance(pc.transform.position, _stood) > 0.6f || pc.IsHidden) { Out(); return; }
            if (_t < hold) return;
            Catching = null;
            StoryProgress.Set(flag);
            int n = StoryProgress.Lamps;
            Juice.Step(Wick, n - 1);
            Juice.Punch(-2f);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(-10f);
            Checkpoint.Store(pc.transform.position, pc.transform.rotation);
        }

        void Out()
        {
            Catching = null;
            Juice.Slip(Wick);
            Moments.Toast("toast.lamp_out");
        }

        void Show(float k)
        {
            if (flameModel != null && flameModel.enabled != k > 0.01f) flameModel.enabled = k > 0.01f;
            if (flame == null) return;
            if (flame.enabled != k > 0.01f) flame.enabled = k > 0.01f;
            float n = Mathf.PerlinNoise(Time.time * 6f, transform.position.x);
            flame.intensity = brightness * k * Mathf.Lerp(0.8f, 1.1f, n);
        }

        void FeelTheLight(Vector3 player)
        {
            Warm = false;
            foreach (var s in All)
                if (s.Lit && Vector3.Distance(s.transform.position, player) < s.warmRadius) { Warm = true; break; }
            if (Warm && ThreatMeter.Instance != null) ThreatMeter.Instance.Add(-warmth * Time.deltaTime);
        }
    }
}
