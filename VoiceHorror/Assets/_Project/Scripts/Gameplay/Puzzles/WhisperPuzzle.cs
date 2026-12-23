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
    /// The emir's own voice is still in his house, repeating one order. It only listens to a whisper; anything
    /// louder and it repeats the order to the whole square.
    /// </summary>
    public sealed class WhisperPuzzle : VoicePuzzle
    {
        public float whisperSeconds = 7f;
        public GameObject[] reveal;
        public string[] whileWhispering = { "emir.w1", "emir.w2", "emir.w3" };

        readonly SteadyHold _hold = new SteadyHold { SlipPerSec = 0.06f, GraceSec = 1.2f };
        float _loud;
        int _said;

        public override float Progress01 => _hold.Progress01;

        void Awake()
        {
            foreach (var g in reveal) if (g != null) g.SetActive(false);
        }

        protected override void OnBegin()
        {
            _hold.NeededSec = whisperSeconds;
            _loud = 0f;
            HintKey = "puz.whisper";
        }

        protected override void OnVoice(float db, float dt)
        {
            if (Meter == null) return;
            _hold.Feed(Meter.Level == VoiceLevel.Whisper, dt);
            _loud = Meter.Level >= VoiceLevel.Talk ? _loud + dt : 0f;
            if (_loud < 0.4f) return;
            _loud = -2.5f; // one shout per outburst
            _hold.Reset();
            _said = 0;
            RadioView.Say("emir.order");
            Disturb(30f, 45f);
        }

        protected override void OnTick(float dt)
        {
            int due = Mathf.FloorToInt(_hold.Progress01 * whileWhispering.Length * 0.999f);
            if (_hold.Progress01 > 0.1f && due >= _said && _said < whileWhispering.Length) RadioView.Say(whileWhispering[_said++]);
            if (_hold.Done) Solve();
        }

        protected override void OnSolved() => Show();
        protected override void OnAlreadySolved() => Show();

        void Show()
        {
            foreach (var g in reveal) if (g != null) g.SetActive(true);
        }
    }
}
