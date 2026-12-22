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
            if (_step == Step.Listening) _beats.Feed(db, dt);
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
            if (_misses % 3 == 0) Disturb(12f, 0f);
            RadioView.Say(o.Count == _rounds[_round].Length + 1 ? "saud.off" : "saud.count");
            StartCoroutine(PlayRound(0.8f));
        }

        protected override void OnLeft()
        {
            StopAllCoroutines();
            _step = Step.Playing;
        }
    }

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
