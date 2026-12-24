using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Puzzles
{
    /// <summary>
    /// Saud's coffee mortar (النجر). It beats a rhythm to call guests, as it did every evening; the guest answers.
    /// Listen, then give the same rhythm back with your voice, a clap or a tap. Any tempo will do.
    /// </summary>
    public sealed class RhythmPuzzle : VoicePuzzle
    {
        [Tooltip("Rounds as the gaps between beats in seconds, separated by '/'.")]
        public string rounds = "0.5 0.5 0.5/0.5 0.25 0.25 0.5/0.4 0.2 0.4 0.2 0.6";
        [Range(0f, 1f)] public float needed = 0.55f;
        [Tooltip("Each miss makes the next try this much more forgiving.")]
        public float mercy = 0.05f;
        public Transform pestle;

        enum Step { Playing, Listening }

        readonly OnsetTracker _beats = new OnsetTracker();
        float[][] _rounds;
        int _round, _misses;
        Step _step;
        AudioSource _src;
        Vector3 _rest;
        float _lift;

        public override int StepsDone => _round;
        public override int StepsTotal => _rounds != null ? _rounds.Length : 0;
        public override float Progress01 => _step == Step.Listening && _rounds != null ? Mathf.Clamp01(_beats.Onsets.Count / (float)(_rounds[_round].Length + 1)) : 0f;

        void Awake()
        {
            var parts = rounds.Split('/');
            _rounds = new float[parts.Length][];
            for (int i = 0; i < parts.Length; i++)
            {
                var n = parts[i].Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
                _rounds[i] = new float[n.Length];
                for (int k = 0; k < n.Length; k++) _rounds[i][k] = float.Parse(n[k], System.Globalization.CultureInfo.InvariantCulture);
            }
            _src = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Mortar, false, 0.9f, 1f, 26f);
            if (pestle != null) _rest = pestle.position;
        }

        protected override void OnBegin()
        {
            _round = 0;
            StartCoroutine(PlayRound(2.5f));
        }

        IEnumerator PlayRound(float wait)
        {
            _step = Step.Playing;
            HintKey = "puz.rhythm_listen";
            yield return new WaitForSeconds(wait);
            while (RadioView.IsSpeaking) yield return null;
            Beat();
            foreach (float g in _rounds[_round]) { yield return new WaitForSeconds(g); Beat(); }
            yield return new WaitForSeconds(0.6f);
            _beats.ThresholdDb = Meter != null ? Meter.VoiceStartDb + 3f : -42f;
            _beats.Reset();
            _step = Step.Listening;
            HintKey = "puz.rhythm_answer";
        }

        void Beat()
        {
            _src.pitch = Random.Range(0.97f, 1.03f);
            _src.Play();
            _lift = 1f;
        }

        protected override void OnVoice(float db, float dt)
        {
            if (_step == Step.Listening && _beats.Feed(db, dt)) { _lift = 0.6f; Feel.Bursts.At(Feel.Bursts.Kind.Ember, VoiceAt + Vector3.up * 0.3f, 6, 0.15f); } // it answers every beat it hears
        }

        protected override void Update()
        {
            base.Update();
            if (pestle == null) return;
            _lift = Mathf.MoveTowards(_lift, 0f, Time.deltaTime * 5f);
            pestle.position = _rest + Vector3.up * (0.14f * Mathf.Sin(_lift * Mathf.PI));
        }

        protected override void OnTick(float dt)
        {
            if (_step != Step.Listening) return;
            var o = _beats.Onsets;
            if (o.Count == 0)
            {
                if (_beats.Time > 9f) StartCoroutine(PlayRound(0.2f)); // nothing came: it asks again
                return;
            }
            // Finished when the beats have come, or when the player clearly stopped.
            if (_beats.SilentFor < 1.3f) return;
            float score = RhythmJudge.Score(_rounds[_round], o);
            if (score >= Mathf.Max(0.3f, needed - mercy * _misses))
            {
                _misses = 0;
                _round++;
                if (_round >= _rounds.Length) { _round = _rounds.Length; Solve(); return; }
                StartCoroutine(PlayRound(1.2f));
                return;
            }
            _misses++;
            if (_misses % 3 == 0) Disturb(12f, 0f); else Slip();
            RadioView.Say(o.Count == _rounds[_round].Length + 1 ? "saud.off" : "saud.count");
            StartCoroutine(PlayRound(0.8f));
        }

        protected override void OnLeft()
        {
            StopAllCoroutines();
            _step = Step.Playing;
        }
    }
}
