using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Core;

namespace VoiceHorror.Audio
{
    /// <summary>
    /// The sinkhole keeps what it hears: the player's last few utterances, held in memory only, so the
    /// creatures can say them back. Nothing here is ever written to disk or sent anywhere, muted audio is
    /// never kept, and everything is dropped when the game quits or the player deletes their recordings.
    /// </summary>
    [DefaultExecutionOrder(-300)]
    public sealed class VoiceEcho : MonoBehaviour
    {
        public static VoiceEcho Instance { get; private set; }

        public int keep = 12;
        public float minSeconds = 0.25f;
        public float maxSeconds = 2.2f;
        public float endSilenceSeconds = 0.25f;

        sealed class Utterance { public float[] samples; public int rate; public float time; }

        // Static so it survives a checkpoint reload, but only ever in RAM.
        static readonly List<Utterance> Kept = new List<Utterance>();

        readonly List<float> _current = new List<float>();
        float[] _lead = new float[0];
        float _silence;
        bool _speaking;
        MicCapture _mic;

        public static bool HasAny => Kept.Count > 0;
        public static float LastUtteranceTime => Kept.Count > 0 ? Kept[Kept.Count - 1].time : -100f;
        public static void Forget() => Kept.Clear();

        void Awake() => Instance = this;
        void OnDestroy() { if (Instance == this) Instance = null; }
        void OnApplicationQuit() => Forget();

        void OnEnable()
        {
            _mic = MicCapture.Instance != null ? MicCapture.Instance : FindFirstObjectByType<MicCapture>();
            if (_mic != null) _mic.ChunkReady += OnChunk;
        }

        void OnDisable()
        {
            if (_mic != null) _mic.ChunkReady -= OnChunk;
        }

        void OnChunk(float[] chunk, int count, int rate)
        {
            var meter = VoiceLevelMeter.Instance;
            if (meter == null || meter.Muted || GameState.Paused || GameState.InputBlocked) { Drop(); return; }

            bool voice = meter.RawDb >= meter.VoiceStartDb;
            if (!_speaking)
            {
                if (!voice)
                {
                    if (_lead.Length != count) _lead = new float[count];
                    System.Array.Copy(chunk, _lead, count); // one chunk of lead-in keeps the first consonant
                    return;
                }
                _speaking = true;
                _silence = 0f;
                _current.Clear();
                _current.AddRange(_lead);
            }
            for (int i = 0; i < count; i++) _current.Add(chunk[i]);
            _silence = voice ? 0f : _silence + count / (float)rate;
            float length = _current.Count / (float)rate;
            if (_silence >= endSilenceSeconds || length >= maxSeconds) Store(rate, length - _silence);
        }

        void Drop()
        {
            _speaking = false;
            _current.Clear();
        }

        void Store(int rate, float voiced)
        {
            _speaking = false;
            if (voiced < minSeconds) { _current.Clear(); return; }
            var s = _current.ToArray();
            _current.Clear();
            Remember(s, rate);
        }

        /// <summary>Keeps a normalised, soft-edged copy of an utterance (RAM only).</summary>
        public static void Remember(float[] samples, int rate, float maxLength = 4f)
        {
            var s = new float[Mathf.Min(samples.Length, Mathf.CeilToInt(maxLength * rate))];
            System.Array.Copy(samples, s, s.Length);
            float peak = 0f;
            foreach (float x in s) peak = Mathf.Max(peak, Mathf.Abs(x));
            if (peak < 0.002f) return;
            float gain = Mathf.Min(12f, 0.7f / peak);
            int fade = Mathf.Min(s.Length / 4, rate / 60);
            for (int i = 0; i < s.Length; i++)
            {
                float edge = Mathf.Min(1f, Mathf.Min(i, s.Length - 1 - i) / (float)Mathf.Max(1, fade));
                s[i] *= gain * edge;
            }
            Kept.Add(new Utterance { samples = s, rate = rate, time = Time.time });
            int keep = Instance != null ? Instance.keep : 12;
            while (Kept.Count > keep) Kept.RemoveAt(0);
        }

        /// <summary>
        /// Says one of the player's own utterances from a point in the world. fromEnd 0 = the latest.
        /// Returns its length in seconds, or 0 when there is nothing to say yet.
        /// </summary>
        public static float SayAt(Vector3 position, int fromEnd = 0, float volume = 0.9f, float pitch = 0.94f, float maxDistance = 30f, bool cave = false)
        {
            if (Kept.Count == 0) return 0f;
            var u = Kept[Mathf.Clamp(Kept.Count - 1 - fromEnd, 0, Kept.Count - 1)];
            var clip = AudioClip.Create("echo", u.samples.Length, 1, u.rate, false);
            clip.SetData(u.samples, 0);
            var go = new GameObject("Voice Echo");
            go.transform.position = position;
            var src = go.AddComponent<AudioSource>();
            src.clip = clip;
            src.volume = volume;
            src.pitch = pitch;
            src.spatialBlend = 1f;
            src.rolloffMode = AudioRolloffMode.Linear;
            src.minDistance = 1.5f;
            src.maxDistance = maxDistance;
            go.AddComponent<AudioReverbFilter>().reverbPreset = cave ? AudioReverbPreset.Cave : AudioReverbPreset.StoneCorridor;
            src.Play();
            float seconds = u.samples.Length / (float)u.rate / pitch;
            Destroy(go, seconds + 3f);
            Destroy(clip, seconds + 3.1f);
            return seconds;
        }

        public static int Count => Kept.Count;
    }
}
