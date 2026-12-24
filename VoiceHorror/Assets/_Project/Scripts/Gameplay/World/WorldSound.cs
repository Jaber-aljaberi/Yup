using UnityEngine;
using VoiceHorror.Audio;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>A looping 3D sound that belongs to a place or a creature: a hummed tune, a drone.</summary>
    public sealed class WorldSound : MonoBehaviour
    {
        public enum Kind { Hum, Drone, Breath, Static, Lullaby }
        public Kind kind = Kind.Hum;
        public float volume = 0.4f;
        public float pitch = 1f;
        public float maxDistance = 25f;
        AudioSource _src;

        void Start()
        {
            var clip = kind == Kind.Static ? NightAudio.Static : kind == Kind.Lullaby ? OldVoices.Lullaby : kind == Kind.Hum ? ProceduralAudio.FatherHum : kind == Kind.Drone ? ProceduralAudio.Drone : ProceduralAudio.Breath;
            _src = ProceduralAudio.MakeSource(gameObject, clip, true, volume, 1f, maxDistance);
            _src.pitch = pitch;
            _src.Play();
        }

        void Update()
        {
            if (_src != null) _src.volume = Core.GameState.Paused ? 0f : volume;
        }
    }
}
