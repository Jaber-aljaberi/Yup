using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// Inside the house, after the camel stick is taken: three knocks and your mother's voice.
    /// Stay silent and something heavy walks away. Answer, and it knows where you are.
    /// </summary>
    public sealed class DoorKnock : MonoBehaviour
    {
        public string afterWeaponId = "w_sadafa";
        public Transform door;
        public CreatureBrain visitor;
        public float waitSeconds = 30f;
        bool _started;

        void Start()
        {
            var w = FindFirstObjectByType<WeaponController>();
            if (w != null) w.Unlocked += d => { if (d.id == afterWeaponId) Begin(); };
        }

        void Begin()
        {
            if (_started || !isActiveAndEnabled) return;
            _started = true;
            StartCoroutine(Knock());
        }

        IEnumerator Knock()
        {
            // Let the recording screen finish first.
            yield return new WaitForSeconds(2f);
            while (GameState.Paused || GameState.InputBlocked) yield return null;
            yield return new WaitForSeconds(5f);

            var src = ProceduralAudio.MakeSource(door.gameObject, ProceduralAudio.Knock, false, 1f, 1f, 25f);
            string[] lines = { "mother.knock1", "mother.knock2", "mother.knock3" };
            float voiced = 0f;
            for (int k = 0; k < lines.Length; k++)
            {
                for (int i = 0; i < 3; i++) { src.pitch = Random.Range(0.92f, 1.04f); src.Play(); Blow(0.3f + 0.12f * k); yield return new WaitForSeconds(0.55f - 0.08f * k); }
                RadioView.Say(lines[k]);
                float t = 0f;
                bool leaned = false;
                while (t < waitSeconds / lines.Length)
                {
                    float dt = Time.deltaTime;
                    t += dt;
                    // Between the knocks it leans on the wood.
                    if (!leaned && t > 5.5f) { leaned = true; Feel.Juice.Sound(NightAudio.Creak, door.position + Vector3.up * 1.4f, 0.55f + 0.15f * k, 0.7f, 20f); Blow(0.15f); }
                    var m = VoiceLevelMeter.Instance;
                    if (m != null && m.Level >= VoiceLevel.Talk) voiced += dt;
                    if (voiced > 0.45f) { Answered(); yield break; }
                    yield return null;
                }
            }
            RadioView.Say("mother.leaves");
            var steps = ProceduralAudio.MakeSource(door.gameObject, ProceduralAudio.Step, false, 0.9f, 1f, 30f);
            for (int i = 0; i < 9; i++)
            {
                steps.pitch = i % 2 == 0 ? 0.55f : 0.62f;
                steps.volume = 0.9f * (1f - i / 10f);
                steps.Play();
                yield return new WaitForSeconds(i % 2 == 0 ? 0.28f : 0.6f);
            }
            Feel.Juice.Own(FeelAudio.Exhale, 0.5f);
            Feel.Juice.Punch(-2f);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(-20f);
            Feel.Moments.Toast("toast.knock");
            Core.Marks.Earn(Core.Marks.Knock);
        }

        /// <summary>Felt in the floor, and the mud over the door comes down a little.</summary>
        void Blow(float trauma)
        {
            Feel.Juice.ShakeAt(door.position, trauma * 1.5f, 14f);
            Feel.Bursts.At(Feel.Bursts.Kind.Dust, door.position + Vector3.up * 1.9f, 10, new Vector3(0.9f, 0.2f, 0.9f));
        }

        void Answered()
        {
            VoiceEcho.SayAt(door.position + Vector3.up * 1.6f);
            RadioView.Say("mother.answered");
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(55f);
            if (visitor != null && visitor.IsAlive) visitor.SendTo(door.position, false);
        }
    }
}
