using System.Collections.Generic;
using UnityEngine;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>Fog and ambient light of one of the three places. The nearest zone to the player wins.</summary>
    public sealed class ZoneMood : MonoBehaviour
    {
        static readonly List<ZoneMood> All = new List<ZoneMood>();

        public enum Place { Open, Station, Village, Palms, Cave }
        [Tooltip("What the night sounds like here.")]
        public Place place = Place.Open;
        public Color fogColor = new Color(0.03f, 0.04f, 0.06f);
        public float fogDensity = 0.02f;
        public Color ambient = new Color(0.06f, 0.07f, 0.1f);
        [Tooltip("Intensity of the scene's moon while the player is here (0 underground).")]
        public float moon = 0.3f;

        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        public static ZoneMood At(Vector3 p)
        {
            ZoneMood best = null;
            float d = float.MaxValue;
            foreach (var z in All)
            {
                float k = (z.transform.position - p).sqrMagnitude;
                if (k < d) { d = k; best = z; }
            }
            return best;
        }
    }
}
