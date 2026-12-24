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
    /// <summary>Something to read: Jar Allah's cardboards and the papers that explain him.</summary>
    public sealed class Evidence : MonoBehaviour, IInteractable
    {
        [Tooltip("ev_1 … ev_6: StoryProgress flag, and the Loc key 'ev.N' of its text.")]
        public string id = "ev_1";
        public string Prompt => Loc.T("prompt.read_paper");
        public bool CanInteract => true;

        public void Interact(GameObject player)
        {
            string n = id.Substring(id.IndexOf('_') + 1);
            bool first = !StoryProgress.Has(id);
            StoryProgress.Set(id);
            Feel.Juice.Ui(FeelAudio.Paper, 0.6f);
            Feel.Bursts.At(Feel.Bursts.Kind.Dust, transform.position, 5, 0.25f);
            MessageView.Show(Loc.T("ev." + n + ".title"), Loc.T("ev." + n + ".body"), subtitle: Loc.F("ev.count", StoryProgress.Evidence, StoryProgress.EvidenceTotal), accent: Ui.Gold);
            if (first && StoryProgress.KnowsTheEmir && !StoryProgress.Has("ev-understood"))
            {
                StoryProgress.Set("ev-understood");
                RadioView.Say("self.understood");
            }
        }
    }
}
