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
    /// Fahd is seven and has been hiding for twenty years. He counts; you keep quiet; he asks whether you are there,
    /// in your own voice. Do not answer. When he has finished counting, whisper that you found him.
    /// </summary>
    public sealed class HushPuzzle : VoicePuzzle
    {
        public float quietSeconds = 26f;
        [Tooltip("Seconds of whispering that wake him gently.")]
        public float whisperSeconds = 1.2f;
        public Transform blanket;
        public string[] counting = { "fahd.count1", "fahd.count2", "fahd.count3", "fahd.count4" };

        readonly QuietWatch _quiet = new QuietWatch();
        readonly SteadyHold _whisper = new SteadyHold { SlipPerSec = 0.05f, GraceSec = 1.5f };
        int _said;
        bool _counted;
        Vector3 _rest;
        float _loud, _echoUntil;

        public override float Progress01 => _counted ? _whisper.Progress01 : _quiet.Progress01;

        void Awake()
        {
            if (blanket != null) _rest = blanket.position;
        }

        protected override void OnBegin()
        {
            _quiet.NeededSec = quietSeconds;
            _whisper.NeededSec = whisperSeconds;
            Again();
        }

        void Again()
        {
            _quiet.Reset();
            _whisper.Reset();
            _said = 0;
            _counted = false;
            _loud = 0f;
            HintKey = "puz.hush_quiet";
        }

        protected override void OnVoice(float db, float dt)
        {
            if (Meter == null || RadioView.IsSpeaking && _said == 0) return;
            if (Time.time < _echoUntil) return; // on loudspeakers the microphone hears his copy of you: that is not cheating
            if (!_counted)
            {
                if (!_quiet.Feed(Meter.Level >= VoiceLevel.Whisper && db >= Meter.VoiceStartDb, dt)) return;
                RadioView.Say("fahd.heard");
                Disturb(18f, 0f);
                Again();
                return;
            }
            _whisper.Feed(Meter.Level == VoiceLevel.Whisper, dt);
            _loud = Meter.Level >= VoiceLevel.Loud ? _loud + dt : 0f;
            if (_loud < 0.35f) return;
            RadioView.Say("fahd.scared");
            Disturb(25f, 20f);
            Again();
        }

        protected override void OnTick(float dt)
        {
            if (!_counted)
            {
                int due = Mathf.FloorToInt(_quiet.Progress01 * counting.Length * 0.999f);
                if (_quiet.Progress01 > 0.02f && due >= _said && _said < counting.Length)
                {
                    RadioView.Say(counting[_said]);
                    // From the second line on he asks with a voice he has borrowed: yours.
                    if (_said >= 1) _echoUntil = Time.time + VoiceEcho.SayAt(VoiceAt + Random.insideUnitSphere * 1.5f, _said, 0.55f, 1.25f, 12f) + 0.4f;
                    _said++;
                }
                if (_quiet.Done) { _counted = true; HintKey = "puz.hush_whisper"; RadioView.Say("fahd.done"); }
            }
            else if (_whisper.Done) Solve();
        }

        protected override void Update()
        {
            base.Update();
            if (blanket == null) return;
            blanket.position = _rest + Vector3.up * (Solved ? -0.12f : Mathf.Sin(Time.time * 1.9f) * 0.02f); // someone is breathing under it
        }
    }
}
