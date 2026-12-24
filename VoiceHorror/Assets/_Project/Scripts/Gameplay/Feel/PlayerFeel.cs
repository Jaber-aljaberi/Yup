using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Puzzles;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>Everything the player does or has done to them, answered: listens to the player's own components and to the story.</summary>
    public sealed class PlayerFeel : MonoBehaviour
    {
        PlayerController _player;
        PlayerHealth _health;
        WeaponController _weapons;
        SamriRow _row;
        ThreatMeter _threat;
        bool _crouched, _hidden, _wasReady = true;
        int _selected = -1;
        float _started;

        void Awake()
        {
            FeelAudio.Warm();
            Moments.Reset();
            _player = GetComponent<PlayerController>();
            _health = GetComponent<PlayerHealth>();
            _weapons = GetComponent<WeaponController>();
            _started = Time.time;
            if (_weapons != null)
            {
                _row = gameObject.AddComponent<SamriRow>();
                gameObject.AddComponent<LiveSong>();
            }
            if (_health != null) gameObject.AddComponent<Relief>();
        }

        void Start()
        {
            if (_player != null) _player.Stepped += OnStep;
            if (_health != null) { _health.Damaged += OnHurt; _health.Died += OnDied; }
            if (_weapons != null) { _weapons.Fired += OnSong; _weapons.Began += OnBegan; _weapons.Dropped += OnDropped; _weapons.Unlocked += OnRelic; }
            _threat = ThreatMeter.Instance;
            if (_threat != null) _threat.CrossedUp += OnThreat;
        }

        void OnEnable()
        {
            StoryProgress.Changed += OnStory;
            Objectives.Changed += OnObjective;
            Checkpoint.Stored += OnSaved;
            Journal.TapeCollected += OnTape;
        }

        void OnDisable()
        {
            StoryProgress.Changed -= OnStory;
            Objectives.Changed -= OnObjective;
            Checkpoint.Stored -= OnSaved;
            Journal.TapeCollected -= OnTape;
        }

        void OnDestroy()
        {
            if (_player != null) _player.Stepped -= OnStep;
            if (_health != null) { _health.Damaged -= OnHurt; _health.Died -= OnDied; }
            if (_weapons != null) { _weapons.Fired -= OnSong; _weapons.Began -= OnBegan; _weapons.Dropped -= OnDropped; _weapons.Unlocked -= OnRelic; }
            if (_threat != null) _threat.CrossedUp -= OnThreat;
        }

        void Update()
        {
            if (GameState.Paused) return;
            if (_player != null)
            {
                if (_player.IsCrouching != _crouched)
                {
                    _crouched = _player.IsCrouching;
                    Juice.Own(FeelAudio.Cloth, 0.16f, _crouched ? 0.9f : 1.08f);
                }
                if (_player.IsHidden != _hidden)
                {
                    _hidden = _player.IsHidden;
                    Moments.Blink();
                    Juice.Own(FeelAudio.Cloth, 0.32f);
                    Juice.Own(FeelAudio.Latch, 0.3f, 0.85f);
                    Juice.Shake(0.15f);
                }
            }
            if (_weapons == null || _weapons.Selected == null) return;
            if (_selected != _weapons.SelectedIndex)
            {
                if (_selected >= 0) { Juice.Own(FeelAudio.Cloth, 0.24f, 1.1f); Juice.Own(FeelAudio.Tick, 0.22f); }
                _selected = _weapons.SelectedIndex;
                _wasReady = _weapons.Selected.cooldownLeft <= 0f;
            }
            bool ready = _weapons.Selected.cooldownLeft <= 0f;
            if (ready && !_wasReady) Juice.Own(FeelAudio.Ready, 0.3f);
            _wasReady = ready;
        }

        // ---------------- The body

        void OnStep()
        {
            Vector3 foot = transform.position + transform.forward * 0.15f + Vector3.up * 0.05f;
            bool run = _player.IsSprinting;
            if (_player.Wading)
            {
                Juice.Sound(FeelAudio.Splash, foot, run ? 0.55f : _player.IsCrouching ? 0.12f : 0.3f, run ? 1.1f : 0.95f, 12f);
                Bursts.At(Bursts.Kind.Water, foot, run ? 16 : _player.IsCrouching ? 2 : 6, 0.25f);
            }
            else if (!_player.IsCrouching) Bursts.At(_player.OnStone ? Bursts.Kind.Dust : Bursts.Kind.Sand, foot, run ? (_player.OnStone ? 2 : 7) : _player.OnStone ? 0 : 2, 0.15f);
            if (run) Juice.Shake(0.05f);
        }

        void OnHurt(float amount)
        {
            float k = Mathf.Clamp01(amount / 50f);
            Juice.Own(FeelAudio.Hurt, Mathf.Lerp(0.6f, 0.95f, k));
            Juice.Shake(Mathf.Lerp(0.55f, 0.85f, k));
            Juice.Punch(-5f);
            Bursts.At(Bursts.Kind.Dust, transform.position + Vector3.up * 1.1f + transform.forward * 0.6f, 10, 0.4f);
            GameState.Hitch(0.07f);
        }

        void OnDied()
        {
            Juice.Own(FeelAudio.Drum, 0.7f, 0.7f);
            StartCoroutine(Fall());
        }

        System.Collections.IEnumerator Fall()
        {
            yield return new WaitForSecondsRealtime(0.75f); // when the head meets the ground (CameraFx)
            Juice.Own(FeelAudio.Thump, 0.8f);
            Bursts.At(Bursts.Kind.Sand, transform.position + Vector3.up * 0.1f, 26, 0.7f);
        }

        // ---------------- The song

        void OnBegan(WeaponDefinition def)
        {
            Juice.Own(FeelAudio.Tick, 0.14f, 0.7f); // hardly there: the microphone is already listening
            Juice.Shake(0.06f);
        }

        /// <summary>Called off, or nothing was heard.</summary>
        void OnDropped(WeaponDefinition def) => Juice.Own(FeelAudio.Cloth, 0.28f, 0.85f);

        void OnSong(WeaponDefinition def, ScoreResult score, float damage)
        {
            var cam = _weapons.aimOrigin != null ? _weapons.aimOrigin : transform;
            Vector3 hand = cam.position + cam.forward * 0.8f + cam.right * 0.2f - cam.up * 0.15f;
            if (damage <= 0f)
            {
                Juice.Own(FeelAudio.Ash, 0.55f);
                Juice.Shake(0.3f);
                Bursts.At(Bursts.Kind.Ash, hand, 26, 0.25f);
                return;
            }
            Praise(def, score);
            float q = score.Final / 100f;
            Juice.Own(FeelAudio.Drum, 0.35f + 0.15f * def.tier, Mathf.Lerp(0.9f, 1.1f, q));
            Juice.Shake((0.16f + 0.09f * def.tier) * Mathf.Lerp(0.8f, 1.3f, q));
            Juice.Punch(Mathf.Lerp(2f, 4f, q) + def.tier);
            Bursts.At(Bursts.Kind.Ember, hand, Mathf.RoundToInt(Mathf.Lerp(10f, 45f, q)), 0.3f);
            if (def.delivery == WeaponDelivery.Shockwave)
                for (int i = 0; i < 14; i++)
                {
                    float a = i / 14f * Mathf.PI * 2f;
                    Bursts.At(_player.OnStone ? Bursts.Kind.Dust : Bursts.Kind.Sand, transform.position + new Vector3(Mathf.Cos(a), 0.05f, Mathf.Sin(a)) * 1.8f, 5, 0.5f);
                }
            else
                for (float d = 1.5f; d < Mathf.Min(def.range, 12f); d += 1.5f)
                    Bursts.At(Bursts.Kind.Ember, cam.position + cam.forward * d - cam.up * 0.1f, 2, 0.15f + 0.03f * d, def.color);
        }

        /// <summary>What a good song leaves behind besides its blow.</summary>
        void Praise(WeaponDefinition def, ScoreResult score)
        {
            float was = SongRecords.Best(def.id);
            if (SongRecords.Sung(def.id, score.Final))
            {
                Moments.Toast("toast.record", Mathf.RoundToInt(score.Final), Mathf.RoundToInt(was));
                Juice.Own(FeelAudio.Chime, 0.3f, 1.12f);
            }
            if (score.Final < SamriRow.Tarab) return;
            if (_health != null) _health.Heal(15f);
            Moments.Toast("toast.tarab");
            Bursts.At(Bursts.Kind.Ember, transform.position + Vector3.up * 1.2f, 60, new Vector3(2.4f, 0.8f, 2.4f));
        }

        void OnRelic(WeaponDefinition def)
        {
            if (Time.time - _started < 1f) return; // given back by a checkpoint
            Moments.Big("big.relic", def.DisplayName);
        }

        // ---------------- The night

        void OnThreat(float level)
        {
            if (level < 50f || WallSong.Here != null) return;
            Juice.Own(FeelAudio.Drum, level >= 75f ? 0.55f : 0.35f, level >= 75f ? 0.72f : 0.82f);
            Juice.Shake(level >= 75f ? 0.25f : 0.15f);
        }

        void OnObjective(string key)
        {
            if (string.IsNullOrEmpty(key) || Time.time - _started < 1f) return;
            Juice.Own(FeelAudio.Drum, 0.22f, 1.35f);
        }

        void OnSaved() => Moments.SavedAt = Time.time;

        void OnTape(string id) => Moments.Toast("toast.tape", Journal.Items.Count, Story.Tapes.Count);

        void OnStory(string flag)
        {
            if (flag == StoryProgress.Saud || flag == StoryProgress.Muznah || flag == StoryProgress.Fahd) Household("big." + flag);
            else if (flag == StoryProgress.WadhaCalm || flag == StoryProgress.Caller) Rest("big." + flag);
            else if (flag.StartsWith(StoryProgress.LampPrefix, System.StringComparison.Ordinal))
            {
                Moments.Toast("toast.lamp", StoryProgress.Lamps, StoryProgress.LampsTotal);
                if (StoryProgress.SquareIsLit) Household("big.lamps");
            }
            else if (flag.StartsWith(StoryProgress.EvidencePrefix, System.StringComparison.Ordinal)) Moments.Toast("toast.paper", StoryProgress.Evidence, StoryProgress.EvidenceTotal);
            else if (flag.StartsWith(StoryProgress.ItemPrefix, System.StringComparison.Ordinal)) Moments.Toast("toast.item", Loc.T("item." + flag.Substring(StoryProgress.ItemPrefix.Length)));
            else if (flag == StoryProgress.PlacedPrefix + StoryProgress.Swaddle || flag == StoryProgress.PlacedPrefix + StoryProgress.Camel) Moments.Toast("toast." + flag);
        }

        /// <summary>A household at rest: one more in the row, for good.</summary>
        void Household(string key)
        {
            Moments.BigWithHint(key, "big.row_hint", SamriRow.Places, Mathf.RoundToInt(SamriRow.PowerEach * SamriRow.Places * 100f));
            StartCoroutine(Welcome(SamriRow.Places));
            Embers();
        }

        void Rest(string key)
        {
            Moments.Big(key);
            Juice.Own(FeelAudio.Drum, 0.5f);
            Embers();
        }

        void Embers()
        {
            Juice.Shake(0.22f);
            var cam = Camera.main;
            if (cam != null) Bursts.At(Bursts.Kind.Ember, cam.transform.position + cam.transform.forward * 1.6f, 50, new Vector3(1.8f, 1f, 1.2f));
        }

        System.Collections.IEnumerator Welcome(int people)
        {
            Juice.Own(FeelAudio.Drum, 0.5f);
            for (int i = 0; i < people; i++)
            {
                yield return new WaitForSeconds(0.32f);
                Juice.Sound(ProceduralAudio.Clap, transform.position - transform.forward * 2f + transform.right * (i - people * 0.5f) + Vector3.up * 1.3f, 0.45f, 0.94f + 0.04f * i, 14f);
            }
        }
    }
}
