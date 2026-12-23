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
}
