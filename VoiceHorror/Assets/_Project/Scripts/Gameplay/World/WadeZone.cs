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
    /// <summary>Ankle-deep black water: every step but a crouched one is heard.</summary>
    public sealed class WadeZone : MonoBehaviour
    {
        public Bounds area;
        public float walkRadius = 7f, sprintRadius = 14f;

        void Update()
        {
            var pc = PlayerController.Instance;
            if (pc == null) return;
            bool inside = area.Contains(pc.transform.position);
            if (inside) { pc.WadeWalkRadius = walkRadius; pc.WadeSprintRadius = sprintRadius; _was = true; }
            else if (_was) { pc.WadeWalkRadius = pc.WadeSprintRadius = 0f; _was = false; }
        }
        bool _was;
    }
}
