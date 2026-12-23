using System;
using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    static class DoorSwing
    {
        public static IEnumerator Run(Transform leaf, Transform hinge, float angle, float seconds)
        {
            foreach (var c in leaf.GetComponentsInChildren<Collider>()) c.enabled = false; // never traps the player against the frame
            Vector3 at = hinge != null ? hinge.position : leaf.position;
            float done = 0f, t = 0f;
            while (done < Mathf.Abs(angle) - 0.01f)
            {
                t += Time.deltaTime / Mathf.Max(0.001f, seconds);
                float want = Mathf.SmoothStep(0f, Mathf.Abs(angle), t);
                leaf.RotateAround(at, Vector3.up, (want - done) * Mathf.Sign(angle));
                done = want;
                yield return null;
            }
        }
    }
}
