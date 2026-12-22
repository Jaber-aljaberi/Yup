using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Puzzles
{
    /// <summary>
    /// The drum is at the bottom. A well was never drawn in silence: someone sang so the pull stayed even. Keep any
    /// voice going, not too loud, and the rope comes up; stop and it slips.
    /// The well also throws your voice: while you stand over it, everything that hunts by ear hears you somewhere else.
    /// </summary>
    public sealed class WellPuzzle : VoicePuzzle
    {
        public float singSeconds = 15f;
        public Transform[] throwPoints;
        public float throwRadius = 3.2f;
        public GameObject drum;
        [Tooltip("The bucket that rises with the song.")]
        public Transform load;
        public Vector3 loadBottom, loadTop;

        readonly SteadyHold _hold = new SteadyHold { SlipPerSec = 0.05f, GraceSec = 0.9f };
        AudioSource _creak;
        int _point;
        float _lastEcho;
        bool _throwing;

        public override float Progress01 => _hold.Progress01;

        void Awake()
        {
            _creak = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Breath, true, 0f, 1f, 18f);
            _creak.pitch = 0.45f;
        }

        protected override void Start()
        {
            if (drum != null) drum.SetActive(false);
            base.Start();
            if (load != null) load.position = Solved ? loadTop : loadBottom;
            _creak.Play();
            _lastEcho = VoiceEcho.LastUtteranceTime;
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            if (_throwing) PlayerNoiseEmitter.HeardAt = null;
        }

        protected override void OnBegin()
        {
            _hold.NeededSec = singSeconds;
            HintKey = "puz.well";
        }

        protected override void OnVoice(float db, float dt)
        {
            if (Meter == null) return;
            bool tooLoud = Meter.Level >= VoiceLevel.Scream;
            _hold.Feed(Meter.Level >= VoiceLevel.Talk && !tooLoud, dt);
            HintKey = tooLoud ? "puz.well_loud" : _hold.Slipping ? "puz.well_slip" : "puz.well";
        }

        protected override void OnTick(float dt)
        {
            if (load != null) load.position = Vector3.Lerp(loadBottom, loadTop, _hold.Progress01);
            if (_hold.Done) Solve();
        }

        protected override void Update()
        {
            base.Update();
            bool pulling = Active == this && Meter != null && Meter.Level >= VoiceLevel.Talk;
            _creak.volume = Mathf.MoveTowards(_creak.volume, pulling ? 0.5f : 0f, Time.deltaTime);

            var pc = PlayerController.Instance;
            bool over = pc != null && throwPoints != null && throwPoints.Length > 0 && Vector3.Distance(pc.transform.position, transform.position) < throwRadius;
            if (over != _throwing)
            {
                _throwing = over;
                PlayerNoiseEmitter.HeardAt = null;
            }
            if (!over) return;
            PlayerNoiseEmitter.HeardAt = throwPoints[_point].position;
            if (VoiceEcho.LastUtteranceTime <= _lastEcho) return;
            _lastEcho = VoiceEcho.LastUtteranceTime;
            VoiceEcho.SayAt(throwPoints[_point].position + Vector3.up * 1.4f, 0, 1f, 0.96f, 45f, true);
            _point = (_point + 1) % throwPoints.Length;
        }

        protected override void OnSolved() => Raised();
        protected override void OnAlreadySolved() => Raised();

        void Raised()
        {
            if (load != null) load.position = loadTop;
            var w = FindFirstObjectByType<Weapons.WeaponController>();
            bool taken = w != null && w.Slots.Exists(s => s.unlocked && s.def.id == "w_tar");
            if (drum != null) drum.SetActive(!taken); // GameFlow hides it too when it restores a checkpoint after this
        }
    }
}
