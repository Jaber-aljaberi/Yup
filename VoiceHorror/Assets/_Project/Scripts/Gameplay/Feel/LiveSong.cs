using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>
    /// What the singer sees while singing: the recorded melody, and the voice against it. On the melody, embers leave the
    /// hand; off it, nothing does. For a phrase there is no melody, only its beats and how loud each was.
    /// </summary>
    public sealed class LiveSong : MonoBehaviour
    {
        public readonly SongGuide Guide = new SongGuide();
        /// <summary>Seconds since the voice began.</summary>
        public float Elapsed { get; private set; }
        /// <summary>Length of the recording.</summary>
        public float Length { get; private set; }
        public bool Singing { get; private set; }
        public float Warmth { get; private set; }
        /// <summary>Phrase: when each beat of the recording falls.</summary>
        public readonly List<float> Beats = new List<float>();
        /// <summary>Phrase: loudness heard so far (x seconds, y 0..1).</summary>
        public readonly List<Vector2> Loudness = new List<Vector2>();

        WeaponController _weapons;
        LivePitchTracker _pitch;
        float _embers;

        void Start()
        {
            _weapons = GetComponent<WeaponController>();
            _pitch = FindFirstObjectByType<LivePitchTracker>();
            if (_pitch != null) _pitch.Heard += OnHeard;
        }

        void OnDestroy()
        {
            if (_pitch != null) _pitch.Heard -= OnHeard;
        }

        void Begin()
        {
            Singing = true;
            Elapsed = Length = Warmth = _embers = 0f;
            Beats.Clear();
            Loudness.Clear();
            Guide.Begin(null, 0.01f);
            var stored = _weapons.Selected != null ? ReferenceStore.Get(_weapons.Selected.def.id) : null;
            if (stored == null || stored.Takes.Count == 0) return;
            var take = stored.Takes[0];
            float hop = stored.Hop / (float)Mathf.Max(1, stored.SampleRate);
            Length = take.FrameCount * hop;
            if (stored.Type == ReferenceType.Melody) { Guide.Begin(take, hop); return; }
            var o = take.Onset;
            float last = -1f;
            for (int i = 1; i < o.Length - 1; i++)
            {
                if (o[i] < 0.3f || o[i] < o[i - 1] || o[i] < o[i + 1] || i * hop - last < 0.12f) continue;
                last = i * hop;
                Beats.Add(last);
            }
        }

        void Update()
        {
            if (_weapons == null) return;
            bool on = _weapons.Current == WeaponController.Phase.Performing;
            if (on && !Singing) Begin();
            if (!on) Singing = false;
            if (!Singing || !_weapons.VoiceStarted) return;

            var meter = VoiceLevelMeter.Instance;
            float loud = meter != null ? meter.Loudness01 : 0f;
            float good = Guide.HasMelody ? Guide.Match01 : 0.7f;
            Warmth = Mathf.MoveTowards(Warmth, good, Time.deltaTime * 3f);
            _embers += Time.deltaTime * (4f + 30f * loud) * Mathf.InverseLerp(0.35f, 0.9f, Warmth);
            var cam = Camera.main;
            if (_embers < 1f || cam == null) return;
            int n = Mathf.FloorToInt(_embers);
            _embers -= n;
            var t = cam.transform;
            Bursts.At(Bursts.Kind.Ember, t.position + t.forward * 0.75f + t.right * 0.26f - t.up * 0.18f, n, 0.18f, _weapons.Selected != null ? Color.Lerp(_weapons.Selected.def.color, new Color(1f, 0.74f, 0.32f), 0.5f) : (Color?)null);
        }

        void OnHeard(bool voiced, float hz, float seconds)
        {
            if (!Singing || _weapons == null || !_weapons.VoiceStarted) return;
            Guide.Feed(Elapsed, voiced, hz);
            var meter = VoiceLevelMeter.Instance;
            if (!Guide.HasMelody && meter != null) Loudness.Add(new Vector2(Elapsed, meter.Loudness01));
            Elapsed += seconds;
        }
    }
}
