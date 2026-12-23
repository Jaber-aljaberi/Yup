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
    /// <summary>A key (or anything small) that sets a story flag when picked up.</summary>
    public sealed class StoryPickup : MonoBehaviour, IInteractable
    {
        public string flag = "";
        public string lineKey = "";
        public string Prompt => Loc.T("prompt.take_relic");
        public bool CanInteract => true;

        void Start()
        {
            if (StoryProgress.Has(flag)) gameObject.SetActive(false);
        }

        public void Interact(GameObject player)
        {
            AudioSource.PlayClipAtPoint(ProceduralAudio.Pickup, transform.position, 0.6f);
            if (!string.IsNullOrEmpty(lineKey)) RadioView.Say(lineKey);
            StoryProgress.Set(flag);
            Checkpoint.Store(player.transform.position, player.transform.rotation);
            gameObject.SetActive(false);
        }
    }
}
