using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// The two kneeling rows in the square. Whisper and they keep swaying. Talk and every one of them stops
    /// at once, turns to you, and one repeats your words in your voice. Speak loudly and one stands up.
    /// Half-way through, whatever you do, they stop by themselves, and then the clapping starts from the far end.
    /// </summary>
    public sealed class SamriChorus : MonoBehaviour, INoiseListener
    {
        public Transform[] members;
        [Tooltip("Inactive standing creature that replaces a kneeler who gets up.")]
        public GameObject standingTemplate;
        public Transform midPoint;
        public float hearing = 1.4f;
        [Tooltip("Loudness (0..1) that makes one of them stand up.")]
        public float wakeLoudness = 0.62f;
        [Tooltip("Loudness (0..1) that stops the swaying. A whisper stays below it.")]
        public float stopLoudness = 0.22f;
        public int maxAwake = 3;
        public float wakeCooldown = 7f;
        public float mourningStillness = 3.5f;
        [Tooltip("The verse they sing under their breath while they sway. It stops when they do.")]
        public float songVolume = 0.16f;
        public float songDistance = 26f;

        enum Mood { Sway, Still, Clap }

        ClipPlayer[] _clips;
        readonly List<int> _seated = new List<int>();
        readonly List<GameObject> _awake = new List<GameObject>();
        Mood _mood = Mood.Sway;
        float _stillLeft, _cooldown, _headWeight;
        bool _midDone, _echoPending;
        bool _turned;
        Vector3 _heardAt;
        AudioSource _song;
        bool _named;

        public Vector3 ListenerPosition => transform.position + Vector3.up;
        public float HearingMultiplier => hearing;

        void Awake()
        {
            _clips = new ClipPlayer[members.Length];
            for (int i = 0; i < members.Length; i++) { _clips[i] = new ClipPlayer(members[i]); _seated.Add(i); }
        }

        void OnEnable() => NoiseSystem.Register(this);
        void OnDisable() => NoiseSystem.Unregister(this);
        void Start()
        {
            All("Idle", 0f, 0.03f);
            var at = new GameObject("Their song").transform;
            at.SetParent(transform, false);
            at.position = (midPoint != null ? midPoint.position : transform.position) + Vector3.up;
            _song = ProceduralAudio.MakeSource(at.gameObject, OldVoices.Rows, true, 0f, 1f, songDistance);
            _song.Play();
        }

        void All(string clip, float fade, float spread = 0f)
        {
            // The sway passes along the row like a slow wave; everything else happens to all of them together.
            foreach (int i in _seated) _clips[i].Play(clip, fade, 1f, spread > 0f ? 0.01f + (i * spread) % 0.98f : 0.001f, true);
        }

        public void OnNoise(in NoiseEvent e, float effectiveRadius)
        {
            if (e.source != NoiseSource.PlayerVoice) return;
            if (e.loudness01 < stopLoudness) return;
            _heardAt = e.position;
            if (e.loudness01 >= wakeLoudness && _cooldown <= 0f) StandUp(e.position);
            if (_mood == Mood.Clap) return; // nothing stops them any more
            if (_mood == Mood.Sway) { _mood = Mood.Still; All("Listen", 0.12f); _echoPending = true; }
            _stillLeft = Mathf.Max(_stillLeft, 3.2f);
        }

        void StandUp(Vector3 towards)
        {
            _awake.RemoveAll(g => g == null);
            if (_awake.Count >= maxAwake || _seated.Count == 0 || standingTemplate == null) return;
            // Not the nearest: someone at least a few metres away, so the player sees it happen.
            int best = -1;
            float bestScore = float.MaxValue;
            foreach (int i in _seated)
            {
                float d = Vector3.Distance(members[i].position, towards);
                float score = Mathf.Abs(d - 5f);
                if (score < bestScore) { bestScore = score; best = i; }
            }
            _seated.Remove(best);
            _cooldown = wakeCooldown;
            members[best].gameObject.SetActive(false);
            var go = Instantiate(standingTemplate, members[best].position, members[best].rotation);
            go.name = "Radeed (stood up)";
            go.SetActive(true);
            _awake.Add(go);
            StartCoroutine(Send(go.GetComponent<CreatureBrain>(), towards));
        }

        /// <summary>Several stand up at once (the caller finished your name).</summary>
        public void Rouse(int count, Vector3 towards)
        {
            for (int i = 0; i < count; i++) StandUp(towards);
        }

        static IEnumerator Send(CreatureBrain brain, Vector3 to)
        {
            yield return new WaitForSeconds(0.8f);
            if (brain != null && brain.IsAlive) brain.SendTo(to, true);
        }

        void Update()
        {
            if (GameState.Paused) { _song.volume = 0f; return; }
            float dt = Time.deltaTime;
            // Cut off in the middle of a word, and slow to come back.
            _song.volume = _mood == Mood.Sway ? Mathf.MoveTowards(_song.volume, songVolume, dt * 0.05f) : 0f;
            _cooldown -= dt;
            _headWeight = Mathf.MoveTowards(_headWeight, _mood == Mood.Still ? 1f : 0f, dt * (_mood == Mood.Still ? 5f : 0.8f));

            var pc = PlayerController.Instance;
            if (pc == null) return;
            if (!_named && _mood == Mood.Sway && Vector3.Distance(pc.transform.position, _song.transform.position) < songDistance * 0.55f)
            {
                _named = true;
                UI.RadioView.Say("samri.rows");
            }
            if (!_midDone && midPoint != null && Vector3.Distance(pc.transform.position, midPoint.position) < 2.2f)
            {
                _midDone = true;
                StartCoroutine(MidRow());
            }

            if (_mood != Mood.Still) return;
            _stillLeft -= dt;
            if (_echoPending && Time.time - VoiceEcho.LastUtteranceTime > 0.7f && _stillLeft < 2.4f && _seated.Count > 0)
            {
                _echoPending = false;
                Vector3 mouth = members[_seated[Random.Range(0, _seated.Count)]].position + Vector3.up * 0.9f;
                _stillLeft = Mathf.Max(_stillLeft, VoiceEcho.SayAt(mouth) + 1.2f);
            }
            if (_stillLeft <= 0f) { _mood = Mood.Sway; All("Idle", 1.2f, 0.03f); }
        }

        IEnumerator MidRow()
        {
            _heardAt = PlayerController.Instance.transform.position;
            _mood = Mood.Still;
            _stillLeft = 1000f;
            _echoPending = false;
            All("Listen", 0.1f);
            yield return new WaitForSeconds(mourningStillness);
            _mood = Mood.Clap;
            // One man at the far end, then the one beside him.
            var order = new List<int>(_seated);
            Vector3 p = PlayerController.Instance.transform.position;
            order.Sort((a, b) => Vector3.Distance(members[b].position, p).CompareTo(Vector3.Distance(members[a].position, p)));
            foreach (int i in order)
            {
                if (!members[i].gameObject.activeSelf) continue;
                _clips[i].Play("Clap", 0.25f, 0.62f);
                var src = ProceduralAudio.MakeSource(members[i].gameObject, ProceduralAudio.Clap, true, 0.32f, 1f, 32f);
                src.pitch = 0.62f; // the clip and the sound are both one 0.8 s beat, slowed by the same amount
                src.PlayDelayed(0.4f / 0.62f); // the palms meet half-way through it
                yield return new WaitForSeconds(0.8f / 0.62f);
            }
        }

        void LateUpdate()
        {
            if (_headWeight <= 0f && !_turned) return;
            _turned = _headWeight > 0f; // one more pass at zero puts every head back
            var pc = PlayerController.Instance;
            Vector3 target = pc != null && _midDone ? pc.transform.position : _heardAt;
            foreach (int i in _seated)
            {
                Vector3 to = target - members[i].position;
                to.y = 0f;
                float yaw = Mathf.Clamp(Vector3.SignedAngle(members[i].forward, to, Vector3.up), -85f, 85f);
                _clips[i].TurnHead(yaw, 0f, _headWeight);
            }
        }
    }
}
