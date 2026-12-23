using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>In the alley she is only seen: something long, going away from you, dragging a drum.</summary>
    public sealed class WadhaGlimpse : MonoBehaviour
    {
        public CreatureBrain wadha;
        public World.KeyDoor gate;
        public Transform runTo;

        void Start()
        {
            if (wadha != null) wadha.cannotDie = true;
            if (gate != null) gate.Opened += OnOpened;
            var w = FindFirstObjectByType<WeaponController>();
            if (StoryProgress.Has("gate_alley") || w != null && w.Slots.Exists(s => s.unlocked && s.def.id == "w_tar")) Gone();
        }

        void OnOpened()
        {
            if (wadha == null || !wadha.isActiveAndEnabled) return;
            if (Time.timeSinceLevelLoad < 1f) { Gone(); return; } // restored from a checkpoint
            StartCoroutine(Run());
        }

        IEnumerator Run()
        {
            wadha.harmless = true;
            wadha.deaf = true;
            wadha.speedScale = 1.25f;
            for (float t = 0f; t < 14f && wadha != null; t += Time.deltaTime)
            {
                wadha.Track(runTo.position);
                if (Vector3.Distance(wadha.transform.position, runTo.position) < 1.6f) break;
                yield return null;
            }
            Gone();
        }

        void Gone()
        {
            if (wadha != null) wadha.gameObject.SetActive(false);
        }
    }
}
