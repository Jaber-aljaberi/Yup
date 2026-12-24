using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// A battery set that can be switched on and off. Near it, and only while nobody else is speaking, it reads its
    /// lines one at a time; any other voice in the story cuts in. The sets in the village still give the winter of 1977.
    /// </summary>
    public sealed class OldRadio : MonoBehaviour, IInteractable
    {
        [Tooltip("Saved as 'radio_<id>' once it has said everything.")]
        public string id = "home";
        [Tooltip("Story keys, in order. A key that begins with 'self.' is Nayef's own remark.")]
        public string[] lines = new string[0];
        [Tooltip("The line that is a song, or empty.")]
        public string song = "";
        public bool on = true;
        [Tooltip("Until this story flag is set the set gives nothing but static.")]
        public string waitsFor = "";
        public float reach = 6.5f;
        public float volume = 0.34f, staticVolume = 0.10f, maxDistance = 14f;
        [Tooltip("Seconds of nobody speaking before it takes its turn.")]
        public float gap = 1.6f;

        AudioSource _static, _voice;
        int _next;
        float _quiet, _songLeft;
        string _saying;

        string Flag => "radio_" + id;
        public string Prompt => Loc.T(on ? "prompt.radio_off" : "prompt.radio_on");
        public bool CanInteract => true;

        void Start()
        {
            _static = ProceduralAudio.MakeSource(gameObject, NightAudio.Static, true, on ? staticVolume : 0f, 1f, maxDistance * 0.65f);
            _voice = ProceduralAudio.MakeSource(gameObject, OldVoices.Announcer, true, 0f, 1f, maxDistance);
            _static.Play();
            if (StoryProgress.Has(Flag)) _next = lines.Length;
        }

        public void Interact(GameObject player)
        {
            on = !on;
            Feel.Juice.Sound(FeelAudio.Latch, transform.position, 0.45f, on ? 1.5f : 1.2f, 8f);
            if (on) { _next = 0; _quiet = gap; } // asked for, so it answers at once
            else if (_saying != null) RadioView.Hush(_saying);
        }

        void Update()
        {
            if (GameState.Paused) { _static.volume = _voice.volume = 0f; return; }
            float dt = Time.unscaledDeltaTime;
            if (_saying != null && !RadioView.Holds(_saying))
            {
                _saying = null;
                _quiet = 0f;
                if (++_next >= lines.Length) StoryProgress.Set(Flag);
            }
            bool talking = on && _saying != null && RadioView.Current == _saying && !_saying.StartsWith("self.", System.StringComparison.Ordinal);
            _songLeft = on ? Mathf.Max(0f, _songLeft - dt) : 0f;
            if (talking && !_voice.isPlaying)
            {
                bool sings = _saying == song;
                _voice.clip = sings ? OldVoices.RadioSong : OldVoices.Announcer;
                _voice.Play();
                if (sings) _songLeft = _voice.clip.length - 0.4f;
            }
            talking |= _songLeft > 0f; // the verse is sung to its end, whatever is said over it
            _voice.volume = Mathf.MoveTowards(_voice.volume, talking ? volume : 0f, dt * 1.6f);
            if (!talking && _voice.volume <= 0f && _voice.isPlaying) _voice.Stop();
            _static.volume = Mathf.MoveTowards(_static.volume, !on ? 0f : talking ? staticVolume * 0.4f : staticVolume, dt * 0.8f);

            if (!on || _saying != null || _next >= lines.Length) return;
            if (!string.IsNullOrEmpty(waitsFor) && !StoryProgress.Has(waitsFor)) return;
            var pc = PlayerController.Instance;
            _quiet = RadioView.IsSpeaking ? 0f : _quiet + dt;
            if (_quiet < gap || pc == null || Vector3.Distance(pc.transform.position, transform.position) > reach) return;
            _saying = lines[_next];
            RadioView.Chatter(_saying);
        }
    }
}
