using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// Once the player walks through, their own last words are said back from somewhere they did not expect.
    /// If they have been silent so far it waits: the fright only exists because they spoke.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public sealed class EchoTrigger : MonoBehaviour
    {
        public Transform source;
        public float delay = 1.5f;
        [Tooltip("How many utterances to say back, oldest first (the sinkhole replays the whole night).")]
        public int count = 1;
        public float gap = 1.4f;
        public bool cave;
        bool _armed;

        void OnTriggerEnter(Collider other)
        {
            if (_armed || other.GetComponentInParent<PlayerController>() == null) return;
            _armed = true;
            StartCoroutine(Say());
        }

        IEnumerator Say()
        {
            while (!VoiceEcho.HasAny) yield return null;
            while (Time.time - VoiceEcho.LastUtteranceTime < delay) yield return null; // never over the player
            Vector3 at = source != null ? source.position : transform.position;
            for (int i = Mathf.Min(count, VoiceEcho.Count) - 1; i >= 0; i--)
                yield return new WaitForSeconds(VoiceEcho.SayAt(at + Random.insideUnitSphere * (count > 1 ? 3f : 0f), i, 0.9f, 0.92f, 45f, cave) + gap);
        }
    }
}
