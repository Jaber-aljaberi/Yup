using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.World;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>
    /// Being hunted has an end, and the end is worth something: when the last of them loses you the breath goes out, the
    /// heart comes down and a little strength returns. Nerve is what is rewarded here, not killing.
    /// </summary>
    public sealed class Relief : MonoBehaviour
    {
        public float huntedWithin = 14f, clearWithin = 24f;
        public float huntedFor = 1.5f, clearFor = 1.6f;
        public float strength = 18f, calm = 22f;

        /// <summary>Times the player got away tonight, for the last page. Kept through a checkpoint.</summary>
        public static int Escapes;

        [Header("One that was looking for you, and went past")]
        public float passedWithin = 4f, passedBeyond = 7f, passedRest = 25f, passedCalm = 10f;

        float _hunted, _clear, _scan, _passedAt = -100f;
        CreatureBrain _passing;
        bool _after;
        PlayerHealth _health;
        CreatureBrain[] _all = new CreatureBrain[0];

        void Start() => _health = GetComponent<PlayerHealth>();
        void OnEnable() => CreatureBrain.AnyDied += OnDied;
        void OnDisable() => CreatureBrain.AnyDied -= OnDied;

        // Beaten rather than lost: that has its own reward.
        void OnDied(CreatureBrain c) { if (_after && Vector3.Distance(c.transform.position, transform.position) < clearWithin) { _after = false; _hunted = 0f; } }

        void Update()
        {
            _scan -= Time.deltaTime;
            if (_scan > 0f) return;
            const float every = 0.2f;
            _scan = every;
            if (_health == null || !_health.IsAlive || WallSong.Here != null) { _after = false; _hunted = 0f; _passing = null; return; }
            if (Time.frameCount % 5 == 0 || _all.Length == 0) _all = FindObjectsByType<CreatureBrain>(FindObjectsSortMode.None);

            bool hunted = false, about = false;
            foreach (var c in _all)
            {
                if (c == null || !c.IsAlive || c.harmless || !c.IsMobile) continue;
                float d = Vector3.Distance(c.transform.position, transform.position);
                var s = c.Current;
                bool after = s == CreatureBrain.State.Hunt || s == CreatureBrain.State.Stagger;
                hunted |= after && d < huntedWithin;
                // Close enough to touch, looking, and it did not find you.
                bool looking = s == CreatureBrain.State.Investigate || s == CreatureBrain.State.Search;
                if (_passing == null && looking && d < passedWithin && Time.time - _passedAt > passedRest) _passing = c;
                else if (_passing == c && after) _passing = null;
                else if (_passing == c && d > passedBeyond) Passed();
                about |= (after || s == CreatureBrain.State.Investigate || s == CreatureBrain.State.Search || s == CreatureBrain.State.Waking) && d < clearWithin;
            }
            if (_passing != null && (hunted || !_passing.IsAlive)) _passing = null;
            if (hunted) { _hunted += every; _clear = 0f; if (_hunted >= huntedFor) _after = true; return; }
            if (!_after) { _hunted = Mathf.Max(0f, _hunted - every * 0.5f); return; }
            _clear = about ? 0f : _clear + every;
            if (_clear < clearFor) return;
            _after = false;
            _hunted = _clear = 0f;
            Escapes++;
            Juice.Own(FeelAudio.Exhale, 0.55f);
            Juice.Punch(-3f);
            _health.Heal(strength);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(-calm);
            Moments.Toast("toast.escaped");
        }

        void Passed()
        {
            _passing = null;
            _passedAt = Time.time;
            Juice.Own(FeelAudio.Exhale, 0.35f, 1.1f);
            Juice.Punch(-1.5f);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(-passedCalm);
            Moments.Toast("toast.passed");
        }
    }
}
