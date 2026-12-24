using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// What fear does and what nerve does. Cry out while one of the Radeeda is after you and he says it again, in your
    /// voice, and the others come. Stop, turn to him and hum, low and even, and he slows, listens, and goes home.
    /// No click: a relic strikes, a bare voice soothes.
    /// </summary>
    [RequireComponent(typeof(CreatureBrain))]
    public sealed class RadeedCalm : MonoBehaviour
    {
        /// <summary>Set the first time it works; until then the screen says how.</summary>
        public const string KnownFlag = "knows_calm";

        [Header("Nerve")]
        public float reach = 10f;
        [Tooltip("The same through the wall of a house, when one of them is standing outside.")]
        public float wallReach = 7f;
        public float facingAngle = 50f;
        [Tooltip("Metres per second. Backing away slowly is allowed; running is not.")]
        public float steadySpeed = 1.7f;
        public float quietSec = 25f;
        public float threatRelief = 25f;

        [Header("Fear")]
        [Tooltip("Loudness (0..1) that counts as crying out. Ordinary talk is about 0.4.")]
        public float fearLoudness = 0.6f;
        public float fearSec = 0.3f;
        public float fearRange = 14f;
        public float gatherRadius = 26f;
        public float gatherCooldown = 8f;

        static readonly List<RadeedCalm> All = new List<RadeedCalm>();
        static float _nextGather;

        readonly SoftSong _song = new SoftSong();
        CreatureBrain _brain;
        WeaponController _weapons;
        LivePitchTracker _pitch;
        float _cry, _ember;

        public float Progress01 => _song.Progress;
        public bool Listening => _song.Listening;
        public bool TooLoud => _song.TooLoud;
        public float Distance { get; private set; } = 999f;

        /// <summary>The one the HUD should talk about: whoever is nearest among those after the player.</summary>
        public static RadeedCalm Here
        {
            get
            {
                RadeedCalm best = null;
                foreach (var r in All)
                    if (r.Engaged && (best == null || r.Distance < best.Distance)) best = r;
                return best;
            }
        }

        bool Engaged { get; set; }

        void Awake() => _brain = GetComponent<CreatureBrain>();
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        void Start()
        {
            _weapons = FindFirstObjectByType<WeaponController>();
            _pitch = FindFirstObjectByType<LivePitchTracker>();
            _nextGather = 0f;
        }

        void Update()
        {
            if (GameState.Paused) return;
            var pc = PlayerController.Instance;
            var meter = VoiceLevelMeter.Instance;
            Engaged = false;
            if (pc == null || meter == null || !AfterThePlayer()) { Release(); return; }

            Vector3 to = transform.position - pc.transform.position;
            to.y = 0f;
            Distance = to.magnitude;
            Fear(pc, meter);
            bool wall = NoiseSystem.OcclusionFactor(pc.transform.position, transform.position) < 0.99f;
            if (Distance > (wall ? wallReach : reach) || pc.IsHidden) { Release(); return; }

            Engaged = true;
            Vector3 v = pc.Velocity;
            v.y = 0f;
            bool steady = !pc.IsSprinting && v.magnitude < steadySpeed && Vector3.Angle(pc.transform.forward, to) < facingAngle
                          && (_weapons == null || _weapons.Current != WeaponController.Phase.Performing);
            _song.Step(steady, _pitch != null && _pitch.Voiced, meter.Loudness01, Time.deltaTime);
            _brain.Soothed = _song.Listening ? Mathf.Max(0.6f, _song.Progress) : _song.Progress * 0.5f;
            if (_song.Listening && (_ember += Time.deltaTime * 9f) >= 1f) { _ember = 0f; Feel.Bursts.At(Feel.Bursts.Kind.Ember, Vector3.Lerp(pc.transform.position, transform.position, Random.Range(0.35f, 1f)) + Vector3.up * 1.4f, 1, 0.3f); }
            if (_song.Done) Lull(pc);
        }

        bool AfterThePlayer()
        {
            if (!_brain.IsAlive || _brain.harmless || _brain.Held || WallSong.Here != null) return false;
            var s = _brain.Current;
            return s == CreatureBrain.State.Hunt || s == CreatureBrain.State.Investigate || s == CreatureBrain.State.Search || s == CreatureBrain.State.Stagger;
        }

        void Release()
        {
            _song.Reset();
            _brain.Soothed = 0f;
        }

        void Lull(PlayerController pc)
        {
            Release();
            Engaged = false;
            _brain.Lull(quietSec);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(-threatRelief);
            VoiceEcho.SayAt(transform.position + Vector3.up * 1.6f, 0, 0.35f, 0.8f, 14f); // he hums it back, low
            Feel.Bursts.At(Feel.Bursts.Kind.Ember, transform.position + Vector3.up * 1.3f, 36, new Vector3(0.6f, 1.2f, 0.6f));
            Feel.Juice.Sound(FeelAudio.Chime, transform.position + Vector3.up * 1.4f, 0.5f, 0.75f);
            if (StoryProgress.Has(KnownFlag)) return;
            StoryProgress.Set(KnownFlag);
            RadioView.Say("self.calmed");
        }

        void Fear(PlayerController pc, VoiceLevelMeter meter)
        {
            bool singing = _weapons != null && _weapons.Current == WeaponController.Phase.Performing;
            bool cry = _brain.Current == CreatureBrain.State.Hunt && Distance < fearRange && !singing && meter.Loudness01 >= fearLoudness;
            _cry = cry ? _cry + Time.deltaTime : 0f;
            if (_cry < fearSec || Time.time < _nextGather) return;
            _nextGather = Time.time + gatherCooldown;
            VoiceEcho.SayAt(transform.position + Vector3.up * 1.6f, 0, 1f, 0.9f, 34f);
            bool any = false;
            foreach (var r in All)
            {
                if (r == this || !r._brain.IsAlive || r._brain.IsLulled || Vector3.Distance(r.transform.position, transform.position) > gatherRadius) continue;
                if (r._brain.Current != CreatureBrain.State.Idle && r._brain.Current != CreatureBrain.State.Search) continue;
                r._brain.SendTo(pc.transform.position, false);
                any = true;
            }
            if (any) RadioView.Say("self.fear");
        }
    }
}
