using UnityEngine;
using VoiceHorror.Gameplay.Feel;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>A small cloud of mud dust.</summary>
    public static class DustBurst
    {
        public static void At(Vector3 position, int count) => Bursts.At(Bursts.Kind.Dust, position, count, new Vector3(1.2f, 1.8f, 0.6f));
    }
}
