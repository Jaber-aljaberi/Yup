using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// On top of the watchtower. Saad has one name left and says it a little further each time: "Na…", "Nay…".
    /// Sing across him and he loses his place: one step back. He comes back to it faster every time, and a song that
    /// misses lets him go straight on. When he has lost it three times, nobody has called HIM for twenty years:
    /// call him, anything, in your ordinary voice, and he answers.
    /// If he finishes the name, everything below looks up.
    /// </summary>
    [RequireComponent(typeof(CreatureBrain))]
    public sealed class CallerDuel : MonoBehaviour
    {
        public Transform platform;
        public float platformRadius = 3.4f;
        public float secondsPerSyllable = 6.5f;
        [Tooltip("He hurries: the time is multiplied by this after every song that reaches him.")]
        public float hurry = 0.85f;
        [Tooltip("How fast he goes on while you are singing (0 = he waits for you).")]
        public float whileSinging = 0.45f;
        public float neededScore = 55f;
        [Tooltip("Lowered by this after each attempt that falls short, down to lowestScore.")]
        public float mercy = 6f;
        public float lowestScore = 30f;
        public int songsNeeded = 3;
        public SamriChorus chorus;
        public GameObject key;

        static readonly string[] Syllables = { "caller.n1", "caller.n2", "caller.n3" };

        CreatureBrain _brain;
        WeaponController _weapons;
        int _songs, _syllable;
        float _timer, _spoken;
        float Pace => secondsPerSyllable * Mathf.Pow(hurry, _songs);
        bool _up, _waitingForCall, _done;

        void Start()
        {
            _brain = GetComponent<CreatureBrain>();
            _brain.cannotDie = true;
            _brain.harmless = true;
            if (key != null) key.SetActive(false);
            if (StoryProgress.Has(StoryProgress.Caller))
            {
                if (key != null) key.SetActive(!StoryProgress.Has(StoryProgress.EmirKey));
                Destroy(gameObject);
                return;
            }
            _weapons = FindFirstObjectByType<WeaponController>();
            if (_weapons != null) _weapons.Fired += OnSong;
        }

        void OnDestroy()
        {
            if (_weapons != null) _weapons.Fired -= OnSong;
        }

        void Update()
        {
            var pc = PlayerController.Instance;
            if (_done || pc == null || platform == null) return;
            Vector3 d = pc.transform.position - platform.position;
            bool up = Mathf.Abs(d.y) < 1.4f && new Vector2(d.x, d.z).magnitude < platformRadius;
            if (up && !_up)
            {
                _brain.deaf = true; // he is not listening any more, only calling
                _syllable = 0;
                _timer = 5f;
                RadioView.Say(_waitingForCall ? "self.call_him" : "caller.top");
            }
            if (!up && _up) _brain.deaf = false;
            _up = up;
            if (!up) return;

            if (_waitingForCall)
            {
                var m = VoiceLevelMeter.Instance;
                if (m != null && !RadioView.IsSpeaking && m.Level >= VoiceLevel.Talk) _spoken += Time.deltaTime;
                if (_spoken > 0.45f) StartCoroutine(Answered());
                return;
            }
            // Your voice slows him down but does not stop him; only a song that lands takes a piece of the name back.
            bool singing = _weapons != null && _weapons.Current != WeaponController.Phase.Ready && _weapons.Current != WeaponController.Phase.Cooldown;
            _timer -= Time.deltaTime * (singing ? whileSinging : 1f);
            if (_timer > 0f) return;
            RadioView.Say(Syllables[_syllable]);
            _brain.Cry();
            _syllable++;
            _timer = Pace;
            if (_syllable < Syllables.Length) return;
            _syllable = 0;
            _timer = Pace + 6f;
            FullName(pc);
        }

        void FullName(PlayerController pc)
        {
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.threat = 100f;
            var h = pc.GetComponent<PlayerHealth>();
            if (h != null) h.TakeDamage(45f, transform.position, 0, 0f);
            if (chorus != null) chorus.Rouse(2, pc.transform.position);
            NoiseSystem.Emit(new NoiseEvent { position = transform.position, target = pc.transform.position, radius = 60f, loudness01 = 1f, time = Time.time, source = NoiseSource.CreatureAlert });
        }

        void OnSong(WeaponDefinition def, ScoreResult score, float damage)
        {
            if (_done || !_up || _waitingForCall) return;
            if (score.Final < neededScore)
            {
                neededScore = Mathf.Max(lowestScore, neededScore - mercy);
                _timer = Mathf.Min(_timer, 1.5f);
                return;
            }
            _songs++;
            _syllable = Mathf.Max(0, _syllable - 1);
            _timer = Pace;
            if (_songs < songsNeeded) { RadioView.Say("caller.lost"); return; }
            _waitingForCall = true;
            _spoken = 0f;
            RadioView.Say("caller.who");
            RadioView.Say("self.call_him");
        }

        IEnumerator Answered()
        {
            _done = true;
            RadioView.Say("caller.labbeh");
            RadioView.Say("caller.thanks");
            StoryProgress.Set(StoryProgress.Caller);
            var pc = PlayerController.Instance;
            World.Checkpoint.Store(pc.transform.position, pc.transform.rotation);
            _brain.Calm();
            if (key == null) yield break;
            key.transform.SetParent(null, true);
            yield return new WaitForSeconds(4f);
            key.SetActive(true);
        }
    }
}
