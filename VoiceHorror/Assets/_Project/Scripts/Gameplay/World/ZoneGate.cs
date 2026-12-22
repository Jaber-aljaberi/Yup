using System.Collections;
using UnityEngine;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>Fades out, moves the player to the next place, sets its objective and a checkpoint, fades in.</summary>
    [RequireComponent(typeof(BoxCollider))]
    public sealed class ZoneGate : MonoBehaviour
    {
        public Transform destination;
        public string objectiveKey = "";
        public string lineKey = "";
        [Tooltip("The way stays shut until this weapon is found (empty = always open).")]
        public string requiredWeaponId = "";
        public string missingKey = "";
        public float blackSeconds = 1.6f;
        bool _used;

        void OnTriggerEnter(Collider other)
        {
            var pc = other.GetComponentInParent<PlayerController>();
            if (_used || pc == null || destination == null) return;
            if (!string.IsNullOrEmpty(requiredWeaponId))
            {
                var weapons = pc.GetComponentInChildren<WeaponController>();
                if (weapons != null && !weapons.Slots.Exists(s => s.unlocked && s.def.id == requiredWeaponId))
                {
                    if (!RadioView.IsSpeaking) RadioView.Say(missingKey);
                    return;
                }
            }
            _used = true;
            StartCoroutine(Travel(pc));
        }

        IEnumerator Travel(PlayerController pc)
        {
            GameState.Block(this, true);
            yield return ScreenFade.To(1f, 0.9f);
            pc.TeleportTo(destination.position, destination.rotation);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.threat = 0f;
            if (!string.IsNullOrEmpty(objectiveKey)) Objectives.Set(objectiveKey);
            Checkpoint.Store(destination.position, destination.rotation);
            yield return new WaitForSecondsRealtime(blackSeconds);
            GameState.Block(this, false);
            yield return ScreenFade.To(0f, 1.4f);
            if (!string.IsNullOrEmpty(lineKey)) RadioView.Say(lineKey);
        }

        void OnDestroy() => GameState.Block(this, false);
    }
}
