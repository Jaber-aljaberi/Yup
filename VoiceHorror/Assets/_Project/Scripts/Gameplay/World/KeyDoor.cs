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
        bool _open;

        void Start()
        {
            if (StoryProgress.Has(flag)) Open(true);
        }

        public void Interact(GameObject player)
        {
            if (_open) return;
            if (!StoryProgress.Has(keyFlag))
            {
                AudioSource.PlayClipAtPoint(ProceduralAudio.Knock, transform.position + Vector3.up, 0.5f);
                RadioView.Say(lockedKey);
                return;
            }
            Open(false);
        }

        void Open(bool silent)
        {
            _open = true;
            foreach (var c in GetComponents<Collider>()) c.enabled = false;
            if (leaf != null) StartCoroutine(DoorSwing.Run(leaf, hinge, openAngle, silent ? 0.01f : 2.4f));
            if (!silent)
            {
                AudioSource.PlayClipAtPoint(ProceduralAudio.Knock, transform.position + Vector3.up, 0.9f);
                if (!string.IsNullOrEmpty(openedLine)) RadioView.Say(openedLine);
                StoryProgress.Set(flag);
            }
            Opened?.Invoke();
        }
    }
}
