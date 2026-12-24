using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>
    /// The one place that answers an action: a shake, a held moment, a sound, something in the air. Gameplay says what
    /// happened; how strong it feels is decided here, and the player's own shake setting scales all of it.
    /// </summary>
    public static class Juice
    {
        // ---------------- Camera

        /// <summary>0..1. The view moves with its square: small things are barely there, big ones are not.</summary>
        public static void Shake(float trauma)
        {
            if (CameraFx.Instance != null) CameraFx.Instance.AddTrauma(trauma);
        }

        /// <summary>The same, dying away with distance.</summary>
        public static void ShakeAt(Vector3 position, float trauma, float range)
        {
            if (CameraFx.Instance == null) return;
            float near = 1f - Vector3.Distance(CameraFx.Instance.transform.position, position) / range;
            if (near > 0f) CameraFx.Instance.AddTrauma(trauma * near);
        }

        /// <summary>Degrees of view: above 0 it opens and falls back, below 0 it closes in.</summary>
        public static void Punch(float degrees)
        {
            if (CameraFx.Instance != null) CameraFx.Instance.Punch(degrees);
        }

        // ---------------- Sound

        const int Voices = 10;
        static AudioSource[] _voices;
        static AudioSource _ui;
        static int _next;

        /// <summary>A sound at a place, from a small pool of sources.</summary>
        public static void Sound(AudioClip clip, Vector3 position, float volume = 0.6f, float pitch = 1f, float range = 22f) => Play(clip, position, volume, pitch, 1f, range);

        /// <summary>A sound the player makes, or feels: no direction.</summary>
        public static void Own(AudioClip clip, float volume = 0.4f, float pitch = 1f) => Play(clip, Vector3.zero, volume, pitch, 0f, 22f);

        static void Play(AudioClip clip, Vector3 position, float volume, float pitch, float spatial, float range)
        {
            Ready();
            var s = _voices[_next];
            _next = (_next + 1) % Voices;
            s.transform.position = position;
            s.clip = clip;
            s.volume = volume;
            s.pitch = pitch * Random.Range(0.96f, 1.04f);
            s.spatialBlend = spatial;
            s.maxDistance = range;
            s.Play();
        }

        /// <summary>Menus: heard while the game stands still.</summary>
        public static void Ui(AudioClip clip, float volume = 0.25f, float pitch = 1f)
        {
            Ready();
            _ui.pitch = pitch;
            _ui.PlayOneShot(clip, volume);
        }

        static void Ready()
        {
            if (_ui != null) return;
            var root = new GameObject("Juice");
            _voices = new AudioSource[Voices];
            for (int i = 0; i < Voices; i++)
            {
                var go = new GameObject("Voice " + i);
                go.transform.SetParent(root.transform, false);
                _voices[i] = ProceduralAudio.MakeSource(go, null, false, 1f, 1f);
            }
            _ui = ProceduralAudio.MakeSource(root, null, false, 1f, 0f);
            _ui.ignoreListenerPause = true;
        }

        // ---------------- Whole moments

        /// <summary>Something small was taken, or put back where it belongs.</summary>
        public static void Taken(Vector3 at)
        {
            Own(FeelAudio.Cloth, 0.3f);
            Sound(FeelAudio.Chime, at, 0.45f);
            Bursts.At(Bursts.Kind.Ember, at, 14, 0.25f);
            Shake(0.12f);
        }

        /// <summary>A step in the right direction; each one a little higher.</summary>
        public static void Step(Vector3 at, int number)
        {
            Sound(FeelAudio.Chime, at, 0.4f, Mathf.Pow(2f, Mathf.Min(number, 6) * 2f / 12f));
            Bursts.At(Bursts.Kind.Ember, at + Vector3.up * 0.2f, 12, 0.4f);
            Shake(0.12f);
        }

        /// <summary>A step in the wrong one.</summary>
        public static void Slip(Vector3 at)
        {
            Sound(FeelAudio.Ash, at, 0.5f);
            Bursts.At(Bursts.Kind.Ash, at + Vector3.up * 0.2f, 14, 0.4f);
            Shake(0.28f);
        }

        /// <summary>One of them is hit. Share: how much of all it had; ended: it will not get up again.</summary>
        public static void Struck(Vector3 at, float share, bool ended)
        {
            Sound(FeelAudio.Blow, at, Mathf.Lerp(0.6f, 1f, share), ended ? 0.8f : 1f, 34f);
            Bursts.At(Bursts.Kind.Shred, at, ended ? 60 : Mathf.RoundToInt(Mathf.Lerp(14f, 40f, share)), new Vector3(0.45f, 0.9f, 0.45f));
            ShakeAt(at, ended ? 0.55f : Mathf.Lerp(0.3f, 0.5f, share), 26f);
            Moments.Hit(ended);
            GameState.Hitch(ended ? 0.13f : Mathf.Lerp(0.045f, 0.08f, share));
            if (!ended) return;
            // Whoever he was, he is let go.
            Bursts.At(Bursts.Kind.Ember, at + Vector3.up * 0.4f, 40, new Vector3(0.5f, 1.2f, 0.5f));
            Sound(FeelAudio.Drum, at, 0.8f, 0.8f, 34f);
        }

        /// <summary>A door gives, or does not.</summary>
        public static void Door(Vector3 at, bool opens)
        {
            Sound(FeelAudio.Latch, at, 0.8f, opens ? 1f : 1.15f);
            if (opens) Sound(NightAudio.Creak, at, 0.7f, 0.9f, 26f);
            Bursts.At(Bursts.Kind.Dust, at + Vector3.up * 0.8f, opens ? 14 : 4, new Vector3(0.9f, 1.2f, 0.3f));
            Shake(opens ? 0.16f : 0.12f);
        }
    }
}
