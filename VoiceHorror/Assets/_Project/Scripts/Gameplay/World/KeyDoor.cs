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
    /// <summary>A wooden door that needs a key found somewhere else.</summary>
    public sealed class KeyDoor : MonoBehaviour, IInteractable
    {
        public Transform leaf;
        public Transform hinge;
        public string keyFlag = "";
        public string flag = "";
        public string lockedKey = "self.locked";
        public string openedLine = "";
        public float openAngle = 105f;

        public event Action Opened;
        public string Prompt => Loc.T(StoryProgress.Has(keyFlag) ? "prompt.unlock" : "prompt.try_door");
        public bool CanInteract => !_open;
        bool _open, _rattling;

        void Start()
        {
            if (StoryProgress.Has(flag)) Open(true);
        }

        public void Interact(GameObject player)
        {
            if (_open) return;
            if (!StoryProgress.Has(keyFlag))
            {
                Feel.Juice.Door(transform.position + Vector3.up, false);
                if (leaf != null && !_rattling) StartCoroutine(Rattle());
                RadioView.Say(lockedKey);
                return;
            }
            Open(false);
        }

        /// <summary>Locked: it gives as far as the bolt and no further.</summary>
        IEnumerator Rattle()
        {
            _rattling = true;
            Vector3 at = hinge != null ? hinge.position : leaf.position;
            float was = 0f;
            for (float t = 0f; t < 0.45f && !_open; t += Time.deltaTime)
            {
                float now = Mathf.Sin(t * 48f) * 1.6f * (1f - t / 0.45f);
                leaf.RotateAround(at, Vector3.up, now - was);
                was = now;
                yield return null;
            }
            leaf.RotateAround(at, Vector3.up, -was);
            _rattling = false;
        }

        void Open(bool silent)
        {
            _open = true;
            foreach (var c in GetComponents<Collider>()) c.enabled = false;
            if (leaf != null) StartCoroutine(DoorSwing.Run(leaf, hinge, openAngle, silent ? 0.01f : 2.4f));
            if (!silent)
            {
                Feel.Juice.Door(transform.position + Vector3.up, true);
                if (!string.IsNullOrEmpty(openedLine)) RadioView.Say(openedLine);
                StoryProgress.Set(flag);
            }
            Opened?.Invoke();
        }
    }
}
