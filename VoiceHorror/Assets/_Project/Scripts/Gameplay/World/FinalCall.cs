using System;
using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The ending has no buttons. The father calls from the dark and the microphone stays open for sixty
    /// seconds: say anything and you answered; stay silent and it was not him; sing his own hida back and
    /// you did neither.
    /// </summary>
    public sealed class FinalCall : MonoBehaviour
    {
        public enum Ending { Answered, Silent, Sang }

        public string fatherSongWeaponId = "w_sadafa";
        public float listenSeconds = 60f;
        public float sangScore = 70f;
        public string[] lineKeys = { "father.call1", "father.call2", "father.call3" };

        EndOfPerformanceDetector _detector;
        EndOfPerformanceDetector.State _state;
        VoiceRecorder _recorder;

        public IEnumerator Run(Action<Ending> done)
        {
            yield return ScreenFade.To(1f, 3f);
            yield return new WaitForSecondsRealtime(3f);
            foreach (var k in lineKeys)
            {
                RadioView.Say(k);
                yield return null;
                while (RadioView.IsSpeaking) yield return null;
                yield return new WaitForSecondsRealtime(1.2f);
            }

            var meter = VoiceLevelMeter.Instance;
            _recorder = gameObject.AddComponent<VoiceRecorder>();
            _recorder.capacitySec = 16f;
            _detector = new EndOfPerformanceDetector
            {
                EndSilenceSec = 0.9f, MaxDurationSec = listenSeconds + 14f, NoVoiceTimeoutSec = listenSeconds,
                VoiceThresholdDb = meter != null ? meter.VoiceStartDb : -50f,
            };
            _detector.Reset();
            _state = EndOfPerformanceDetector.State.Running;
            if (meter != null) meter.ChunkLevel += OnLevel;
            float guard = 0f;
            while (_state == EndOfPerformanceDetector.State.Running && guard < listenSeconds + 20f)
            {
                guard += Time.unscaledDeltaTime;
                yield return null;
            }
            if (meter != null) meter.ChunkLevel -= OnLevel;

            if (_state != EndOfPerformanceDetector.State.EndedBySilence && _state != EndOfPerformanceDetector.State.EndedByMax)
            {
                _recorder.Cancel();
                done(Ending.Silent);
                yield break;
            }
            var audio = _recorder.End();
            VoiceEcho.Remember(audio, _recorder.SampleRate); // what you answered with is what you will hear
            var reference = ReferenceStore.Get(fatherSongWeaponId);
            if (reference == null) { done(Ending.Answered); yield break; }
            var job = ScoringService.ScoreAsync(reference, audio, _recorder.SampleRate);
            while (!job.IsDone) yield return null;
            ScoringService.LogIfFailed(job, "final call");
            done(!job.Failed && job.Result.score.Final >= sangScore ? Ending.Sang : Ending.Answered);
        }

        void OnLevel(float db, float dt)
        {
            if (_state != EndOfPerformanceDetector.State.Running) return;
            // The recorder keeps a short pre-roll, so starting it on the first voiced chunk loses nothing.
            if (!_detector.VoiceStarted && db >= _detector.VoiceThresholdDb) _recorder.Begin();
            _state = _detector.Feed(db, dt);
        }
    }
}
