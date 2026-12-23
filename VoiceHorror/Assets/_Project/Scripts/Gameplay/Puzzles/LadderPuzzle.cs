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
    /// Muznah's three threads. She hummed at the loom, each thread a little higher than the one before, and the
    /// child slept. Hum any low note; the next thread wants a higher one, the last higher still.
    /// </summary>
    public sealed class LadderPuzzle : VoicePuzzle
    {
        public float[] stepsFromFirst = { 3.5f, 7f };
        public Transform[] threads;
        public Transform cradle;

        PitchLadder _ladder;
        LivePitchTracker _pitch;
        float _stuck, _sway = 1f;
        float[] _shake;
        // Models come out of the FBX with their own axis conversion, so they are only ever turned from their rest pose.
        Quaternion[] _threadRest;
        Quaternion _cradleRest;
        AudioSource _hum;

        public override int StepsDone => _ladder != null ? _ladder.Found : 0;
        public override int StepsTotal => stepsFromFirst.Length + 1;
        public override float Progress01 => _ladder != null ? _ladder.Held01 : 0f;

        void Awake()
        {
            _ladder = new PitchLadder(stepsFromFirst);
            _shake = new float[threads != null ? threads.Length : 0];
            _threadRest = new Quaternion[_shake.Length];
            for (int i = 0; i < _shake.Length; i++) if (threads[i] != null) _threadRest[i] = threads[i].rotation;
            if (cradle != null) _cradleRest = cradle.rotation;
        }

        protected override void Start()
        {
            base.Start();
            _pitch = FindFirstObjectByType<LivePitchTracker>();
        }

        protected override void OnBegin()
        {
            _ladder.Reset();
            _ladder.ToleranceSemitones = 2.6f;
            _stuck = 0f;
            HintKey = "puz.ladder_first";
        }

        protected override void OnTick(float dt)
        {
            if (_pitch == null) return;
            bool loudEnough = Meter != null && Meter.RawDb >= Meter.VoiceStartDb;
            int i = Mathf.Min(_ladder.Found, _shake.Length - 1);
            if (_pitch.Voiced && loudEnough && i >= 0) _shake[i] = Mathf.MoveTowards(_shake[i], 0.3f + 0.7f * _ladder.Held01, dt * 2f);
            if (_ladder.Feed(_pitch.Voiced && loudEnough, _pitch.F0Hz, dt))
            {
                _stuck = 0f;
                if (_ladder.Found - 1 < _shake.Length) _shake[_ladder.Found - 1] = 2f;
                AudioSource.PlayClipAtPoint(ProceduralAudio.Pickup, VoiceAt, 0.25f);
                if (_ladder.Done) { Solve(); return; }
            }
            if (_ladder.Found == 0) { HintKey = "puz.ladder_first"; return; }

            _stuck += dt;
            // Someone who cannot find the step gets a wider one.
            _ladder.ToleranceSemitones = Mathf.Min(4.5f, 2.6f + _stuck * 0.06f);
            float off = _ladder.Current - _ladder.Target;
            HintKey = !(_pitch.Voiced && loudEnough) ? "puz.ladder_next" : off < -_ladder.ToleranceSemitones ? "puz.ladder_higher" : off > _ladder.ToleranceSemitones ? "puz.ladder_lower" : "puz.ladder_hold";
        }

        protected override void Update()
        {
            base.Update();
            float t = Time.time;
            for (int i = 0; threads != null && i < threads.Length; i++)
            {
                bool done = Solved || i < StepsDone;
                _shake[i] = Mathf.MoveTowards(_shake[i], done ? 0.35f : 0f, Time.deltaTime * 0.8f);
                if (threads[i] != null) threads[i].rotation = Quaternion.AngleAxis(Mathf.Sin(t * (26f + 7f * i)) * _shake[i] * 1.6f, Vector3.forward) * _threadRest[i];
            }
            if (cradle == null) return;
            // Nobody rocks it. It stops when she does.
            _sway = Mathf.MoveTowards(_sway, Solved ? 0f : 1f, Time.deltaTime * 0.12f);
            cradle.rotation = Quaternion.AngleAxis(Mathf.Sin(t * 1.5f) * 9f * _sway, Vector3.forward) * _cradleRest;
        }

        protected override void OnSolved()
        {
            _hum = ProceduralAudio.MakeSource(voice != null ? voice.gameObject : gameObject, ProceduralAudio.FatherHum, false, 0.4f, 1f, 16f);
            _hum.pitch = 1.5f;
            _hum.Play();
        }
    }
}
