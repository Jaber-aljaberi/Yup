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
    /// <summary>Something to read: Jar Allah's cardboards and the papers that explain him, and the newspapers of the time.</summary>
    public sealed class Evidence : MonoBehaviour, IInteractable
    {
        [Tooltip("ev_1 … ev_6: StoryProgress flag, and the Loc key 'ev.N' of its text. news_N is a newspaper: it proves nothing and is not counted.")]
        public string id = "ev_1";
        public string Prompt => Loc.T("prompt.read_paper");
        public bool CanInteract => true;

        public void Interact(GameObject player)
        {
            string key = id.Replace('_', '.');
            bool counts = id.StartsWith(StoryProgress.EvidencePrefix, StringComparison.Ordinal);
            bool first = !StoryProgress.Has(id);
            StoryProgress.Set(id);
            Feel.Juice.Ui(FeelAudio.Paper, 0.6f);
            Feel.Bursts.At(Feel.Bursts.Kind.Dust, transform.position, 5, 0.25f);
            MessageView.Show(Loc.T(key + ".title"), Loc.T(key + ".body"), subtitle: counts ? Loc.F("ev.count", StoryProgress.Evidence, StoryProgress.EvidenceTotal) : null, accent: Ui.Gold);
            if (first && counts && StoryProgress.KnowsTheEmir && !StoryProgress.Has("ev-understood"))
            {
                StoryProgress.Set("ev-understood");
                RadioView.Say("self.understood");
            }
        }
    }
}
