using UnityEngine;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>Tells the Surface shader where the player's lantern is, so that walls near it send some of its light back.</summary>
    public sealed class BounceLight : MonoBehaviour
    {
        static readonly int Pos = Shader.PropertyToID("_BouncePos"), Tint = Shader.PropertyToID("_BounceColor");

        /// <summary>The share of the lantern's light that comes back from a room of dry mud.</summary>
        public float share = 0.13f;
        public Light source;

        void LateUpdate()
        {
            if (source == null || !source.isActiveAndEnabled) { Off(); return; }
            Vector3 p = source.transform.position;
            Shader.SetGlobalVector(Pos, new Vector4(p.x, p.y, p.z, source.intensity * share));
            // Every bounce off mud takes more blue than red out of the light.
            Color c = source.color.linear;
            Shader.SetGlobalColor(Tint, new Color(c.r, c.g * 0.80f, c.b * 0.62f, 1f));
        }

        void OnDisable() => Off();

        static void Off() => Shader.SetGlobalVector(Pos, Vector4.zero);
    }
}
