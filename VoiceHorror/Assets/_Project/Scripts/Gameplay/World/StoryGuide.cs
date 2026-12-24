using UnityEngine;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The village can be walked in any order, so its objective is worked out from what has been done instead of
    /// from the last trigger crossed. Active while the player is within <see cref="radius"/> of the village or the palms.
    /// </summary>
    public sealed class StoryGuide : MonoBehaviour
    {
        public Transform village, palms;
        public Transform fatherHouse;
        public float radius = 110f;

        WeaponController _weapons;
        float _next;

        void Update()
        {
            if (Time.time < _next) return;
            _next = Time.time + 0.4f;
            var pc = PlayerController.Instance;
            if (pc == null) return;
            if (_weapons == null) _weapons = pc.GetComponent<WeaponController>();
            Vector3 p = pc.transform.position;
            string key = palms != null && Vector3.Distance(p, palms.position) < radius ? InPalms() : village != null && Vector3.Distance(p, village.position) < radius ? InVillage(p) : null;
            if (key != null) Objectives.Set(key);
        }

        bool Owns(string weapon) => _weapons != null && _weapons.Slots.Exists(s => s.unlocked && s.def.id == weapon);

        string InVillage(Vector3 p)
        {
            if (!Owns("w_sadafa")) return fatherHouse != null && Vector3.Distance(p, fatherHouse.position) < 7f ? "obj.take_mishaab" : "obj.find_house";
            if (Owns("w_tar")) return "obj.reach_dahl";
            int n = StoryProgress.HousesAtRest;
            if (n < 3 && !StoryProgress.Has(StoryProgress.Saud))
            {
                if (StoryProgress.Carries(StoryProgress.Pestle)) return "obj.return_pestle";
                if (StoryProgress.Has(StoryProgress.AskedPestle) && !StoryProgress.Placed(StoryProgress.Pestle)) return "obj.find_pestle";
            }
            if (n < 3) return "obj.houses_" + n;
            if (!StoryProgress.Has(StoryProgress.Caller)) return "obj.climb_tower";
            if (!StoryProgress.Has(StoryProgress.EmirKey)) return "obj.take_emir_key";
            if (!StoryProgress.Has(StoryProgress.Emir)) return "obj.emir_house";
            if (!StoryProgress.Has(StoryProgress.AlleyKey)) return "obj.take_alley_key";
            return "obj.follow_drag";
        }

        string InPalms()
        {
            if (!StoryProgress.Has(StoryProgress.Drum)) return "obj.raise_drum";
            if (!Owns("w_tar")) return "obj.take_drum";
            return StoryProgress.Has(StoryProgress.WadhaCalm) ? "obj.leave_palms" : "obj.run_lanterns";
        }
    }
}
