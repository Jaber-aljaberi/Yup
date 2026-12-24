using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The place something was taken from. Bring it back from the house it ended up in and whoever lives here
    /// answers. Never needed to finish the night: what it gives is a kindness (quieter steps, a little more strength).
    /// </summary>
    public sealed class ItemSpot : MonoBehaviour, IInteractable
    {
        [Tooltip("One of StoryProgress.Items.")]
        public string item = "";
        public GameObject model;
        [Tooltip("The thing moves with this once it is home (a quilt in a rocking cradle).")]
        public Transform rideOn;
        [Tooltip("Said when the player looks at the empty place without having the thing.")]
        public string missingLine = "";
        public string[] placedLines = new string[0];

        public string Prompt => StoryProgress.Carries(item) ? Loc.F("prompt.place", Loc.T("item." + item)) : Loc.T("prompt.look");
        public bool CanInteract => !StoryProgress.Placed(item);

        void Start()
        {
            if (model != null && rideOn != null) model.transform.SetParent(rideOn, true);
            if (model != null) model.SetActive(StoryProgress.Placed(item));
        }

        public void Interact(GameObject player)
        {
            if (!CanInteract) return;
            if (!StoryProgress.Carries(item)) { RadioView.Say(missingLine); return; }
            StoryProgress.Set(StoryProgress.PlacedPrefix + item);
            if (model != null) model.SetActive(true);
            AudioSource.PlayClipAtPoint(ProceduralAudio.Pickup, transform.position, 0.6f);
            foreach (var l in placedLines) RadioView.Say(l);
            Checkpoint.Store(player.transform.position, player.transform.rotation);
        }
    }
}
