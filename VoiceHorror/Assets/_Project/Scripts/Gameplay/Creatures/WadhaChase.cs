using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// The palm gardens after the drum leaves the well. Wadha comes for it, and this once she does not need to hear
    /// you. Follow the lanterns to the pen at the end; it has no way out until you turn round and sing to her.
    /// </summary>
    public sealed class WadhaChase : MonoBehaviour
    {
        public CreatureBrain wadha;
        public Transform well, pen;
        public float penRadius = 7.5f;
        [Tooltip("Faster when far behind, slower when close: she is always just behind you.")]
        public float farSpeed = 1.12f, nearSpeed = 0.74f;
        public float farDistance = 15f, nearDistance = 6f;
        [Tooltip("Speed once you are in the pen and have stopped running.")]
        public float corneredSpeed = 0.2f;
        public float neededScore = 55f, mercy = 7f, lowestScore = 30f;
        public Transform fallenPalm;
        public GameObject exit;
        public GameObject exitGate;

        WeaponController _weapons;
        AudioSource _heart;
        bool _running, _cornered, _calm;

        void Start()
        {
            _calm = StoryProgress.Has(StoryProgress.WadhaCalm);
            if (wadha != null) { wadha.cannotDie = true; wadha.gameObject.SetActive(false); }
            if (exit != null) exit.SetActive(_calm);
            if (exitGate != null) exitGate.SetActive(!_calm);
            if (fallenPalm != null && !StoryProgress.Has(StoryProgress.Drum)) fallenPalm.gameObject.SetActive(false);
            _weapons = FindFirstObjectByType<WeaponController>();
            if (_weapons != null)
            {
                _weapons.Fired += OnSong;
                _weapons.Unlocked += OnUnlocked;
                if (!_calm && _weapons.Slots.Exists(s => s.unlocked && s.def.id == "w_tar") && Near()) StartCoroutine(Begin(2.5f)); // back from a checkpoint
            }
        }

        void OnDestroy()
        {
            if (_weapons == null) return;
            _weapons.Fired -= OnSong;
            _weapons.Unlocked -= OnUnlocked;
        }

        bool Near()
        {
            var pc = PlayerController.Instance;
            return pc != null && Vector3.Distance(pc.transform.position, transform.position) < 130f;
        }

        void OnUnlocked(WeaponDefinition def)
        {
            // GameFlow restores weapons in its own Start, before or after this one.
            if (def.id == "w_tar" && !_calm && !_running) StartCoroutine(Begin(2f));
        }

        IEnumerator Begin(float wait)
        {
            if (_running) yield break;
            _running = true;
            yield return null;
            while (GameState.Paused || GameState.InputBlocked) yield return null; // the recording screen
            if (!Near()) { _running = false; yield break; }
            var pc = PlayerController.Instance;
            World.Checkpoint.Store(pc.transform.position, pc.transform.rotation);
            yield return new WaitForSeconds(wait);
            RadioView.Say("wadha.drum");
            if (fallenPalm != null && !fallenPalm.gameObject.activeSelf) StartCoroutine(PalmFalls());
            yield return new WaitForSeconds(2.2f);
            wadha.gameObject.SetActive(true);
            _heart = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Heartbeat, true, 0.7f, 0f);
            _heart.Play();
            yield return null; // her Start puts the agent on the NavMesh
            wadha.Cry();
            RadioView.Say("self.run");
        }

        /// <summary>It comes down behind you, across the way you came.</summary>
        IEnumerator PalmFalls()
        {
            AudioSource.PlayClipAtPoint(ProceduralAudio.Crumble, fallenPalm.position, 1f);
            yield return new WaitForSeconds(0.5f);
            fallenPalm.gameObject.SetActive(true);
            World.DustBurst.At(fallenPalm.position + Vector3.up * 0.3f, 80);
        }

        void Update()
        {
            if (!_running || _calm || wadha == null || !wadha.gameObject.activeSelf || !wadha.IsAlive) return;
            var pc = PlayerController.Instance;
            if (pc == null) return;
            Vector3 p = pc.transform.position;
            float d = Vector3.Distance(p, wadha.transform.position);
            if (_heart != null) _heart.pitch = Mathf.Lerp(1.7f, 1f, d / 22f);
            bool inPen = pen != null && Vector3.Distance(p, pen.position) < penRadius;
            if (inPen && !_cornered)
            {
                _cornered = true;
                RadioView.Say("self.sing_to_her");
                World.Checkpoint.Store(p, pc.transform.rotation);
                if (d > 16f) wadha.Warp(pen.position + (wadha.transform.position - pen.position).normalized * 16f);
            }
            if (!inPen && _cornered && Vector3.Distance(p, pen.position) > penRadius + 4f) _cornered = false;
            // While you sing she slows almost to a stop: she is trying to remember it.
            bool singing = _weapons != null && _weapons.Current == WeaponController.Phase.Performing && _weapons.VoiceStarted;
            wadha.lungeAllowed = !_cornered;
            wadha.speedScale = _cornered ? (singing ? 0.04f : corneredSpeed) : Mathf.Lerp(nearSpeed, farSpeed, Mathf.InverseLerp(nearDistance, farDistance, d));
            if (wadha.Current != CreatureBrain.State.Stagger && wadha.Current != CreatureBrain.State.Flee && wadha.Current != CreatureBrain.State.Wail) wadha.Track(p);
        }

        void OnSong(WeaponDefinition def, ScoreResult score, float damage)
        {
            if (!_running || _calm || wadha == null || !wadha.gameObject.activeSelf) return;
            var pc = PlayerController.Instance;
            if (pc == null || Vector3.Distance(pc.transform.position, wadha.transform.position) > 18f) return;
            if (!_cornered) return; // out in the lanes a song only staggers her
            if (score.Final < neededScore)
            {
                neededScore = Mathf.Max(lowestScore, neededScore - mercy);
                RadioView.Say("wadha.almost");
                return;
            }
            _calm = true;
            if (_heart != null) _heart.Stop();
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.threat = 0f;
            RadioView.Say("wadha.grown");
            RadioView.Say("wadha.goodnight");
            wadha.Calm();
            StoryProgress.Set(StoryProgress.WadhaCalm);
            World.Checkpoint.Store(pc.transform.position, pc.transform.rotation);
            if (exit != null) exit.SetActive(true);
            if (exitGate != null) exitGate.SetActive(false);
        }
    }

    /// <summary>In the alley she is only seen: something long, going away from you, dragging a drum.</summary>
    public sealed class WadhaGlimpse : MonoBehaviour
    {
        public CreatureBrain wadha;
        public World.KeyDoor gate;
        public Transform runTo;

        void Start()
        {
            if (wadha != null) wadha.cannotDie = true;
            if (gate != null) gate.Opened += OnOpened;
            var w = FindFirstObjectByType<WeaponController>();
            if (StoryProgress.Has("gate_alley") || w != null && w.Slots.Exists(s => s.unlocked && s.def.id == "w_tar")) Gone();
        }

        void OnOpened()
        {
            if (wadha == null || !wadha.isActiveAndEnabled) return;
            if (Time.timeSinceLevelLoad < 1f) { Gone(); return; } // restored from a checkpoint
            StartCoroutine(Run());
        }

        IEnumerator Run()
        {
            wadha.harmless = true;
            wadha.deaf = true;
            wadha.speedScale = 1.25f;
            for (float t = 0f; t < 14f && wadha != null; t += Time.deltaTime)
            {
                wadha.Track(runTo.position);
                if (Vector3.Distance(wadha.transform.position, runTo.position) < 1.6f) break;
                yield return null;
            }
            Gone();
        }

        void Gone()
        {
            if (wadha != null) wadha.gameObject.SetActive(false);
        }
    }
}
