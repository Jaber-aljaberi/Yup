using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Dsp;
using VoiceHorror.Config;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// Wadha was somebody's mother. Sing to her well enough instead of fighting and she lets you pass,
    /// says one word in her own voice, and leaves the drum behind.
    /// </summary>
    [RequireComponent(typeof(CreatureBrain))]
    public sealed class SiluwaMercy : MonoBehaviour
    {
        public string songWeaponId = "w_sadafa";
        public float neededScore = 60f;
        public float hearRange = 12f;
        public GameObject gift;
        WeaponController _weapons;
        CreatureBrain _brain;
        bool _done;

        void Start()
        {
            _brain = GetComponent<CreatureBrain>();
            _weapons = FindFirstObjectByType<WeaponController>();
            if (_weapons != null) _weapons.Fired += OnSong;
            CreatureBrain.AnyDied += OnAnyDied;
            if (gift != null) gift.SetActive(false);
        }

        void OnDestroy()
        {
            if (_weapons != null) _weapons.Fired -= OnSong;
            CreatureBrain.AnyDied -= OnAnyDied;
        }

        void Give()
        {
            if (gift == null) return;
            string id = gift.GetComponent<World.WeaponPickup>().weaponId;
            if (_weapons == null || !_weapons.Slots.Exists(s => s.unlocked && s.def.id == id)) gift.SetActive(true);
        }

        void OnAnyDied(CreatureBrain c)
        {
            if (c == _brain) Give(); // the drum is needed below either way
        }

        void OnSong(WeaponDefinition def, ScoreResult score, float damage)
        {
            if (_done || _brain == null || !_brain.IsAlive || def.id != songWeaponId || score.Final < neededScore) return;
            var pc = PlayerController.Instance;
            if (pc == null || Vector3.Distance(pc.transform.position, transform.position) > hearRange) return;
            _done = true;
            Give();
            RadioView.Say("mother.grown");
            _brain.Calm();
        }
    }
}
