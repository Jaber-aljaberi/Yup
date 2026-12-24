using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The last samri (docs/STORY.md, scene 10). While you sing, with any relic, the faces listen: the wall stands
    /// still and whoever came out of the dark stops where they are. Every silence brings the wall closer. A song
    /// that lands pushes it back and buys a breath, long enough to change relics and go on.
    /// </summary>
    public sealed class WallSong : MonoBehaviour
    {
        /// <summary>The wall the player is facing right now, for the HUD.</summary>
        public static WallSong Here { get; private set; }

        /// <summary>wall_1 … wall_3: a quarter, half, three quarters of them are quiet. Kept, so a death does not start the samri over.</summary>
        const string QuarterFlag = "wall_";
        /// <summary>wall_fell_1 … wall_fell_3: times the player died here. Each makes the wall more patient.</summary>
        const string FellFlag = "wall_fell_";

        public CreatureBrain mouth;
        public WallBreath visual;
        [Tooltip("The collider that stands in for the breathing wall.")]
        public Transform solid;

        [Header("Approach")]
        public float engageDistance = 14.5f;
        public float firstBreath = 4f;
        public float slowSpeed = 0.6f, fastSpeed = 1.3f;
        [Tooltip("Seconds of silence until the wall comes at full speed.")]
        public float rampSec = 4f;
        [Tooltip("Once half of them are quiet the rest come this much faster.")]
        public float halfHaste = 1.4f;
        public float retreatSpeed = 0.05f;
        public float maxAdvance = 17.5f;

        [Header("A song that lands")]
        public float pushTier1 = 0.2f, pushTier2 = 0.6f, pushTier3 = 1.8f;
        public float breathTier1 = 0.6f, breathTier2 = 1.2f, breathTier3 = 2f;
        [Tooltip("A song that does not land brings it this much closer.")]
        public float failStep = 0.8f;

        [Header("Those who come out")]
        public float firstSummon = 9f;
        public float summonInterval = 16f;
        public int maxSummons = 2;

        [Header("Mercy")]
        [Tooltip("Slower wall, and longer between those who come out, for every death here (three count).")]
        public float mercyPerFall = 0.2f;

        public bool Engaged { get; private set; }
        /// <summary>They are listening: a song is under way, or its last note still hangs in the air.</summary>
        public bool Listening { get; private set; }
        public float Done01 => mouth != null ? 1f - mouth.Health01 : 1f;
        public float Advance => _advance;

        readonly List<CreatureBrain> _summons = new List<CreatureBrain>();
        Vector3 _mouthHome, _solidHome, _dir;
        float _advance, _target, _silence, _holdUntil, _summonIn, _dustIn;
        AudioSource _grind, _rows;
        WeaponController _weapons;
        PlayerHealth _health;
        float _patience = 1f;
        CharacterController _body;

        void Start()
        {
            _mouthHome = mouth.transform.position;
            _solidHome = solid.position;
            _dir = mouth.transform.forward;
            _dir.y = 0f;
            _dir.Normalize();
            mouth.summons = false; // from here on they come out by the rules below
            _grind = ProceduralAudio.MakeSource(mouth.gameObject, ProceduralAudio.Crumble, true, 0f, 1f, 30f);
            _grind.pitch = 0.45f;
            _rows = ProceduralAudio.MakeSource(mouth.gameObject, OldVoices.Rows, true, 0f, 0.6f, 40f);
            for (int q = 1; q <= 3; q++) if (StoryProgress.Has(QuarterFlag + q)) mouth.SetHealth01(Mathf.Min(mouth.Health01, 1f - q * 0.25f));
            for (int n = 1; n <= 3; n++) if (StoryProgress.Has(FellFlag + n)) _patience = 1f - n * mercyPerFall;
        }

        void OnDisable()
        {
            if (Here == this) Here = null;
            if (_weapons != null) _weapons.Fired -= OnSong;
            if (_health != null) _health.Died -= OnFell;
        }

        void Update()
        {
            if (GameState.Paused) return;
            var pc = PlayerController.Instance;
            if (pc == null || mouth == null || !mouth.IsAlive)
            {
                if (Here == this) Here = null;
                if (_grind != null) _grind.Stop();
                if (_rows != null) _rows.Stop();
                return;
            }
            if (!Engaged)
            {
                if (Vector3.Distance(pc.transform.position, _mouthHome) > engageDistance) return;
                Engage(pc);
            }

            float dt = Time.deltaTime;
            bool singing = _weapons != null && (_weapons.Current == WeaponController.Phase.Performing && _weapons.VoiceStarted || _weapons.Current == WeaponController.Phase.Scoring);
            Listening = singing || Time.time < _holdUntil;
            visual.Song = Mathf.MoveTowards(visual.Song, singing ? 1f : 0f, dt * 2f);
            mouth.harmless = Listening;
            // Low at first, and louder with every quarter of them that has gone quiet: they sing it with you.
            _rows.volume = Mathf.MoveTowards(_rows.volume, Listening ? Mathf.Lerp(0.04f, 0.13f, Done01) : 0f, dt * 0.25f);

            // ---- The wall.
            if (Listening)
            {
                _silence = 0f;
                _target -= retreatSpeed * dt;
            }
            else
            {
                _silence += dt;
                _target += Mathf.Lerp(slowSpeed, fastSpeed, _silence / rampSec) * (mouth.Health01 <= 0.5f ? halfHaste : 1f) * _patience * dt;
            }
            _target = Mathf.Clamp(_target, 0f, maxAdvance);
            float was = _advance;
            _advance = Mathf.MoveTowards(_advance, _target, 2.4f * dt);
            Place(pc);
            Grind(_advance - was, dt);

            // ---- Those who come out of it.
            _summons.RemoveAll(c => c == null || !c.IsAlive);
            foreach (var c in _summons) c.Held = Listening;
            _summonIn -= dt; // they come out while you sing too, and stand there
            if (_summonIn > 0f || _summons.Count >= maxSummons || CreatureDirector.Instance == null) return;
            _summonIn = summonInterval / _patience;
            var made = CreatureDirector.Instance.Spawn(CreatureDirector.Instance.stalkerTemplate, true, mouth.transform.position);
            if (made == null) return;
            made.Held = Listening;
            _summons.Add(made);
            mouth.Cry();
        }

        void Engage(PlayerController pc)
        {
            Engaged = true;
            Here = this;
            _weapons = pc.GetComponent<WeaponController>();
            _body = pc.GetComponent<CharacterController>();
            if (_weapons != null) _weapons.Fired += OnSong;
            _health = pc.GetComponent<PlayerHealth>();
            if (_health != null) _health.Died += OnFell;
            _holdUntil = Time.time + firstBreath;
            _summonIn = firstSummon;
            // Singing for this long would fill the hall with others; only the wall sends them here.
            if (CreatureDirector.Instance != null) CreatureDirector.Instance.directorEnabled = false;
            _grind.Play();
            _rows.Play();
            RadioView.Say("self.wall");
        }

        void OnFell()
        {
            if (mouth == null || !mouth.IsAlive) return;
            for (int n = 1; n <= 3; n++)
            {
                if (StoryProgress.Has(FellFlag + n)) continue;
                StoryProgress.Set(FellFlag + n);
                return;
            }
        }

        /// <summary>Writes the save again; the place to come back to stays the same.</summary>
        static void Keep()
        {
            if (Checkpoint.Has) Checkpoint.Store(Checkpoint.Position, Checkpoint.Rotation);
        }

        void OnSong(WeaponDefinition def, ScoreResult score, float damage)
        {
            if (!Engaged || mouth == null || !mouth.IsAlive) return;
            if (damage <= 0f)
            {
                _target += failStep;
                return;
            }
            float quality = Mathf.Lerp(0.6f, 1.2f, score.Final / 100f);
            float push = def.tier >= 3 ? pushTier3 : def.tier == 2 ? pushTier2 : pushTier1;
            float breath = def.tier >= 3 ? breathTier3 : def.tier == 2 ? breathTier2 : breathTier1;
            _target = Mathf.Max(0f, _target - push * quality);
            _holdUntil = Mathf.Max(_holdUntil, Time.time + breath);
            for (int q = 1; q <= 3; q++)
            {
                if (mouth.Health01 > 1f - q * 0.25f || StoryProgress.Has(QuarterFlag + q)) continue;
                StoryProgress.Set(QuarterFlag + q);
                Keep();
                if (q == 2) RadioView.Say("self.wall_half");
                RadioView.Say("samri." + q); // they take up the verse where it stopped twenty years ago
            }
        }

        void Place(PlayerController pc)
        {
            Vector3 shift = _dir * _advance;
            mouth.transform.position = _mouthHome + shift;
            solid.position = _solidHome + shift;
            visual.Shift = shift;
            // It pushes, it never swallows: the player always stays on this side of it.
            float gap = Vector3.Dot(pc.transform.position - mouth.transform.position, _dir);
            const float least = 2.2f;
            if (gap >= least || _body == null || !_body.enabled) return;
            Vector3 before = pc.transform.position;
            float step = Mathf.Min(least - gap, 3f * Time.deltaTime);
            _body.Move(_dir * step);
            // Caught in a side pocket of the rock: slide to the middle of the hall, where there is a way back.
            if (Vector3.Dot(pc.transform.position - before, _dir) > step * 0.3f) return;
            Vector3 middle = Vector3.ProjectOnPlane(mouth.transform.position - pc.transform.position, _dir);
            middle.y = 0f;
            _body.Move(Vector3.ClampMagnitude(middle, 3f * Time.deltaTime));
        }

        void Grind(float moved, float dt)
        {
            bool coming = moved > 0.0001f;
            if (coming && CameraFx.Instance != null) CameraFx.Instance.Rumble = Mathf.Lerp(0.22f, 0.42f, _silence / rampSec);
            _grind.volume = Mathf.MoveTowards(_grind.volume, coming ? Mathf.Lerp(0.25f, 0.8f, _silence / rampSec) : 0f, dt * 1.5f);
            _dustIn -= dt;
            if (!coming || _dustIn > 0f) return;
            _dustIn = 0.9f;
            Vector3 side = Vector3.Cross(Vector3.up, _dir) * Random.Range(-3.5f, 3.5f);
            DustBurst.At(mouth.transform.position + side + _dir * 1.2f + Vector3.up * 0.2f, 14);
        }
    }
}
