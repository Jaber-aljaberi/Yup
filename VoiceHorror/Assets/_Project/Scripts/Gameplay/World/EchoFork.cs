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
}
