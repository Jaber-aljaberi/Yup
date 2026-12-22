using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// Under the sinkhole a lantern does not help. Your voice does: it runs along the rock as a cold light, as far
    /// as it is loud, and fades when you stop. What you light up has heard you.
    /// </summary>
    public sealed class EchoSight : MonoBehaviour
    {
        [Tooltip("Active while the player is inside this box.")]
        public Bounds area;
        public Color color = new Color(0.55f, 0.82f, 1f);
        public float whisperRange = 6f, talkRange = 14f, loudRange = 30f;
        public float intensity = 2.1f;
        [Tooltip("Seconds for the light to die after the voice stops.")]
        public float fadeSeconds = 2.8f;
        [Tooltip("What is left of the lantern down here.")]
        [Range(0f, 1f)] public float lantern = 0.16f;

        Light _light, _pulse, _lantern;
        float _lanternBase, _reach, _pulseT = 1f;
        Vector3 _pulseFrom, _pulseDir;
        float _lastEcho;
        bool _inside;

        void Start()
        {
            _light = Make("Echo light");
            _pulse = Make("Echo pulse");
            var cam = Camera.main;
            var l = cam != null ? cam.transform.Find("Lantern") : null;
            if (l != null) { _lantern = l.GetComponent<Light>(); _lanternBase = _lantern.intensity; }
            _lastEcho = VoiceEcho.LastUtteranceTime;
        }

        Light Make(string n)
        {
            var go = new GameObject(n);
            go.transform.SetParent(transform, false);
            var l = go.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = color;
            l.renderMode = LightRenderMode.ForcePixel;
            l.enabled = false;
            return l;
        }

        void Update()
        {
            var pc = PlayerController.Instance;
            var m = VoiceLevelMeter.Instance;
            if (pc == null || m == null) return;
            bool inside = area.Contains(pc.transform.position);
            if (inside != _inside)
            {
                _inside = inside;
                if (_lantern != null) _lantern.intensity = inside ? _lanternBase * lantern : _lanternBase;
                FirstPersonRig.LanternScale = inside ? lantern : 1f;
                if (!inside) { _light.enabled = _pulse.enabled = false; _reach = 0f; }
            }
            if (!inside || GameState.Paused) return;

            float want = 0f;
            if (m.Level >= VoiceLevel.Loud) want = loudRange;
            else if (m.Level == VoiceLevel.Talk) want = Mathf.Lerp(talkRange * 0.75f, talkRange * 1.3f, m.Loudness01);
            else if (m.Level == VoiceLevel.Whisper) want = whisperRange;
            _reach = want > _reach ? Mathf.MoveTowards(_reach, want, Time.deltaTime * 45f) : Mathf.MoveTowards(_reach, want, Time.deltaTime * loudRange / fadeSeconds);
            _light.enabled = _reach > 0.3f;
            _light.transform.position = pc.transform.position + Vector3.up * 1.5f;
            _light.range = _reach;
            _light.intensity = intensity * Mathf.Clamp01(_reach / whisperRange);

            // After a sentence, the sound travels on down the passage you were facing.
            if (VoiceEcho.LastUtteranceTime > _lastEcho)
            {
                _lastEcho = VoiceEcho.LastUtteranceTime;
                if (_pulseT >= 1f && Camera.main != null)
                {
                    _pulseFrom = pc.transform.position + Vector3.up * 1.4f;
                    _pulseDir = Vector3.ProjectOnPlane(Camera.main.transform.forward, Vector3.up).normalized;
                    float far = Physics.Raycast(_pulseFrom, _pulseDir, out var hit, 26f, ~0, QueryTriggerInteraction.Ignore) ? hit.distance - 0.8f : 26f;
                    _pulseDir *= Mathf.Max(2f, far);
                    _pulseT = 0f;
                }
            }
            _pulse.enabled = _pulseT < 1f;
            if (_pulseT >= 1f) return;
            _pulseT += Time.deltaTime / 1.7f;
            _pulse.transform.position = _pulseFrom + _pulseDir * _pulseT;
            _pulse.range = 7f;
            _pulse.intensity = intensity * 0.9f * Mathf.Sin(Mathf.PI * Mathf.Clamp01(_pulseT));
        }

        void OnDisable()
        {
            if (_lantern != null) _lantern.intensity = _lanternBase;
            FirstPersonRig.LanternScale = 1f;
        }
    }

    /// <summary>
    /// The old men said the sinkhole has no echo: it listens and keeps quiet. So at a fork, speak. The passages that
    /// give your voice back are dead ends. The one that says nothing goes down.
    /// </summary>
    public sealed class EchoFork : MonoBehaviour
    {
        public Transform[] deadEnds;
        public float radius = 5f;
        [Tooltip("The dead ends also call by themselves, in something you said earlier.")]
        public bool callsByItself;
        public float callEvery = 17f;
        float _lastEcho, _call;
        bool _here, _busy;

        void Start() => _lastEcho = VoiceEcho.LastUtteranceTime;

        void Update()
        {
            var pc = PlayerController.Instance;
            if (pc == null || GameState.Paused) return;
            bool here = Vector3.Distance(pc.transform.position, transform.position) < radius;
            if (here && !_here) { _lastEcho = VoiceEcho.LastUtteranceTime; _call = 5f; }
            _here = here;
            if (!here) return;
            if (callsByItself)
            {
                _call -= Time.deltaTime;
                if (_call <= 0f && !_busy && VoiceEcho.Count > 0)
                {
                    _call = callEvery;
                    StartCoroutine(Answer(Random.Range(0, VoiceEcho.Count), 0f));
                    return;
                }
            }
            if (_busy || VoiceEcho.LastUtteranceTime <= _lastEcho) return;
            _lastEcho = VoiceEcho.LastUtteranceTime;
            StartCoroutine(Answer(0, 0.55f));
        }

        IEnumerator Answer(int which, float wait)
        {
            _busy = true;
            yield return new WaitForSeconds(wait);
            foreach (var d in deadEnds)
            {
                if (d == null) continue;
                // From inside the mouth of that passage, so left and right are unmistakable.
                Vector3 from = Vector3.MoveTowards(transform.position, d.position, 6.5f) + Vector3.up * 1.4f;
                yield return new WaitForSeconds(VoiceEcho.SayAt(from, which, 1f, 0.92f, 30f, true) + 0.35f);
            }
            _lastEcho = VoiceEcho.LastUtteranceTime; // the speakers must not count as you
            _busy = false;
        }
    }

    /// <summary>Ankle-deep black water: every step but a crouched one is heard.</summary>
    public sealed class WadeZone : MonoBehaviour
    {
        public Bounds area;
        public float walkRadius = 7f, sprintRadius = 14f;

        void Update()
        {
            var pc = PlayerController.Instance;
            if (pc == null) return;
            bool inside = area.Contains(pc.transform.position);
            if (inside) { pc.WadeWalkRadius = walkRadius; pc.WadeSprintRadius = sprintRadius; _was = true; }
            else if (_was) { pc.WadeWalkRadius = pc.WadeSprintRadius = 0f; _was = false; }
        }
        bool _was;
    }

    /// <summary>
    /// The lowest storey breathes. While it breathes out the wind covers you: speak, walk, look around.
    /// When it draws in, stand still and be silent: it is listening, and it takes whatever it hears.
    /// </summary>
    public sealed class CaveBreath : MonoBehaviour
    {
        public Bounds area;
        public float outSeconds = 11f, warnSeconds = 1.8f, inSeconds = 5.5f;
        [Tooltip("How much of your voice gets through the wind while it breathes out.")]
        public float windCover = 0.3f;
        public float graceSeconds = 0.7f;
        public Transform mouth;
        public CreatureBrain[] listeners;

        public enum Phase { Out, Warn, In }
        public static CaveBreath Here { get; private set; }
        public Phase Now { get; private set; } = Phase.Out;
        public float Left01 { get; private set; } = 1f;

        AudioSource _gust;
        float _t, _slip;
        bool _caught, _told;

        void Start() => _gust = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Gust, true, 0f, 0f);

        void OnDisable()
        {
            if (Here == this) { Here = null; PlayerNoiseEmitter.RadiusScale = 1f; }
        }

        void Update()
        {
            var pc = PlayerController.Instance;
            if (pc == null || GameState.Paused) return;
            bool inside = area.Contains(pc.transform.position);
            if (!inside)
            {
                if (Here == this) { Here = null; PlayerNoiseEmitter.RadiusScale = 1f; _gust.Stop(); }
                return;
            }
            if (Here != this)
            {
                Here = this;
                Enter(Phase.Out);
                _gust.Play();
                if (!_told) { _told = true; RadioView.Say("radio.breath"); }
            }
            _t += Time.deltaTime;
            float len = Now == Phase.Out ? outSeconds : Now == Phase.Warn ? warnSeconds : inSeconds;
            Left01 = Mathf.Clamp01(1f - _t / len);
            _gust.volume = Mathf.MoveTowards(_gust.volume, Now == Phase.Out ? 0.8f : Now == Phase.Warn ? 0.05f : 0.35f, Time.deltaTime * 1.2f);
            _gust.pitch = Mathf.MoveTowards(_gust.pitch, Now == Phase.In ? 0.45f : 0.9f, Time.deltaTime);
            PlayerNoiseEmitter.RadiusScale = Now == Phase.Out ? windCover : Now == Phase.In ? 2f : 1f;
            if (Now == Phase.In) Listen(pc);
            if (_t >= len) Enter(Now == Phase.Out ? Phase.Warn : Now == Phase.Warn ? Phase.In : Phase.Out);
        }

        void Enter(Phase p)
        {
            Now = p;
            _t = 0f;
            _slip = 0f;
            _caught = false;
        }

        void Listen(PlayerController pc)
        {
            if (_caught) return;
            var m = VoiceLevelMeter.Instance;
            bool voice = m != null && m.Level >= VoiceLevel.Whisper && m.RawDb >= m.VoiceStartDb;
            bool moving = pc.Velocity.magnitude > 0.3f;
            _slip += voice || moving ? Time.deltaTime : -Time.deltaTime * 0.5f;
            _slip = Mathf.Max(0f, _slip);
            if (_slip < graceSeconds) return;
            _caught = true;
            RadioView.Say("cave.heard");
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(30f);
            VoiceEcho.SayAt(mouth != null ? mouth.position + Vector3.up * 1.5f : pc.transform.position - pc.transform.forward * 4f + Vector3.up, 0, 1f, 0.7f, 60f, true);
            var h = pc.GetComponent<PlayerHealth>();
            if (h != null) h.TakeDamage(18f, pc.transform.position, 0, 0f);
            CreatureBrain best = null;
            float d = float.MaxValue;
            foreach (var c in listeners)
            {
                if (c == null || !c.IsAlive) continue;
                float k = Vector3.Distance(c.transform.position, pc.transform.position);
                if (k < d) { d = k; best = c; }
            }
            if (best != null) best.SendTo(pc.transform.position, false);
        }
    }
}
