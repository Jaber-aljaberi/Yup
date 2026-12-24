using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Puzzles
{
    /// <summary>
    /// Something in the world that listens to how you use your voice, not to what you say. Interact to begin;
    /// walking away ends it. The HUD draws <see cref="Active"/>. The creatures keep hearing you throughout.
    /// </summary>
    public abstract class VoicePuzzle : MonoBehaviour, IInteractable
    {
        public static VoicePuzzle Active { get; private set; }

        [Tooltip("StoryProgress flag set when solved. A solved puzzle stays solved after a checkpoint restart.")]
        public string flag = "";
        public string promptKey = "prompt.listen";
        public string titleKey = "";
        [Tooltip("Subtitle lines, one after the other, when it begins and when it is solved.")]
        public string[] beginLines = new string[0];
        public string[] solvedLines = new string[0];
        [Tooltip("Item this place is missing (StoryProgress.Items). Without it the puzzle only says so.")]
        public string needsItem = "";
        public string missingLine = "", missingFlag = "";
        [Tooltip("Shown once the item is back where it belongs.")]
        public GameObject itemModel;
        [Tooltip("Where the voice of this place comes from (defaults to this object).")]
        public Transform voice;
        [Tooltip("The puzzle ends when the player goes farther than this.")]
        public float leaveDistance = 6f;

        public bool Solved { get; private set; }
        /// <summary>Loc key of what to do right now.</summary>
        public string HintKey { get; protected set; } = "";
        public virtual float Progress01 => 0f;
        /// <summary>Steps done / total, drawn as pips (0 total = none).</summary>
        public virtual int StepsDone => 0;
        public virtual int StepsTotal => 0;

        bool Incomplete => !string.IsNullOrEmpty(needsItem) && !Solved && !StoryProgress.Placed(needsItem);
        public string Prompt => Incomplete && StoryProgress.Carries(needsItem) ? Loc.F("prompt.place", Loc.T("item." + needsItem)) : Loc.T(promptKey);
        public virtual bool CanInteract => !Solved && Active != this;

        protected static VoiceLevelMeter Meter => VoiceLevelMeter.Instance;
        protected Vector3 VoiceAt => voice != null ? voice.position : transform.position;

        protected virtual void Start()
        {
            // The meter may have been created after our OnEnable.
            if (Meter != null) { Meter.ChunkLevel -= OnChunk; Meter.ChunkLevel += OnChunk; }
            if (!string.IsNullOrEmpty(flag) && StoryProgress.Has(flag)) { Solved = true; OnAlreadySolved(); }
            if (itemModel != null) itemModel.SetActive(!Incomplete);
        }

        protected virtual void OnEnable()
        {
            if (Meter != null) Meter.ChunkLevel += OnChunk;
        }

        protected virtual void OnDisable()
        {
            if (Meter != null) Meter.ChunkLevel -= OnChunk;
            if (Active == this) End();
        }

        public void Interact(GameObject player)
        {
            if (!CanInteract) return;
            if (Incomplete)
            {
                if (!StoryProgress.Carries(needsItem))
                {
                    RadioView.Say(missingLine);
                    StoryProgress.Set(missingFlag);
                    return;
                }
                StoryProgress.Set(StoryProgress.PlacedPrefix + needsItem);
                Feel.Juice.Taken(transform.position);
                if (itemModel != null) itemModel.SetActive(true);
            }
            if (Active != null) Active.End();
            Active = this;
            foreach (var l in beginLines) RadioView.Say(l);
            Feel.Juice.Own(FeelAudio.Tick, 0.25f, 0.8f);
            OnBegin();
            _steps = StepsDone;
        }

        void OnChunk(float db, float dt)
        {
            if (Active == this && !GameState.Paused && !GameState.InputBlocked) OnVoice(db, dt);
        }

        protected virtual void Update()
        {
            if (Active != this || GameState.Paused) return;
            var pc = PlayerController.Instance;
            if (pc == null || Vector3.Distance(pc.transform.position, transform.position) > leaveDistance) { End(); return; }
            OnTick(Time.deltaTime);
            if (StepsDone > _steps && !Solved) { Feel.Juice.Step(VoiceAt, StepsDone); SteppedAt = Time.time; }
            _steps = StepsDone;
        }

        int _steps;
        /// <summary>When the last step fell into place, or the last mistake was made.</summary>
        public float SteppedAt { get; private set; } = -100f;
        public float SlippedAt { get; private set; } = -100f;

        /// <summary>A mistake: sour, felt, and nothing worse than that.</summary>
        protected void Slip()
        {
            SlippedAt = Time.time;
            Feel.Juice.Slip(VoiceAt);
        }

        protected void End()
        {
            if (Active == this) Active = null;
            OnLeft();
        }

        protected void Solve()
        {
            if (Solved) return;
            Solved = true;
            if (Active == this) Active = null;
            Feel.Juice.Step(VoiceAt, StepsTotal);
            Feel.Bursts.At(Feel.Bursts.Kind.Ember, VoiceAt + Vector3.up * 0.4f, 50, 0.9f);
            foreach (var l in solvedLines) RadioView.Say(l);
            OnSolved();
            StoryProgress.Set(flag);
            var pc = PlayerController.Instance;
            if (pc != null) World.Checkpoint.Store(pc.transform.position, pc.transform.rotation);
        }

        /// <summary>The house did not like that: it answers, and whoever is outside hears it.</summary>
        protected void Disturb(float threat, float radius)
        {
            Slip();
            VoiceEcho.SayAt(VoiceAt, 0, 1f, 0.86f, 24f);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(threat);
            if (radius > 0f)
                NoiseSystem.Emit(new NoiseEvent { position = VoiceAt, target = VoiceAt, radius = radius, loudness01 = 0.8f, time = Time.time, source = NoiseSource.CreatureAlert });
        }

        protected abstract void OnBegin();
        /// <summary>Every microphone chunk while active: level in dB and its length in seconds.</summary>
        protected virtual void OnVoice(float db, float dt) { }
        protected virtual void OnTick(float dt) { }
        protected virtual void OnLeft() { }
        protected virtual void OnSolved() { }
        protected virtual void OnAlreadySolved() { }
    }
}
