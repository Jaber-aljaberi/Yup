using System;
using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>Things the NavMesh must not treat as a wall (a gate that will open later).</summary>
    public sealed class NavIgnore : MonoBehaviour { }

    /// <summary>
    /// A door closed with mud from the outside. A sung weapon cracks the seal; a word is too light for it.
    /// With <see cref="openFlagCount"/> it cannot be broken at all and falls by itself once enough families rest.
    /// </summary>
    public sealed class SealedDoor : MonoBehaviour, IDamageable
    {
        public Transform seal;
        public Transform leaf;
        public Transform hinge;
        [Tooltip("StoryProgress flag remembering that it is open.")]
        public string flag = "";
        public float strength = 55f;
        public int minTier = 2;
        [Tooltip("When above 0: opens by itself once this many houses are at rest, and songs do nothing.")]
        public int openAtHouses;
        public string tooWeakKey = "self.word_too_light";
        public string waitKey = "self.tower_closed";
        public string openedLine = "";
        public float openAngle = 105f;

        public bool IsAlive => !_open && openAtHouses == 0;
        public event Action Opened;

        bool _open;
        float _left, _shake, _lastTold = -100f;
        Vector3 _rest;

        void Start()
        {
            _left = strength;
            if (seal != null) _rest = seal.position;
            if (openAtHouses > 0)
            {
                StoryProgress.Changed += OnProgress;
                if (StoryProgress.HousesAtRest >= openAtHouses) OpenNow(true);
            }
            else if (StoryProgress.Has(flag)) OpenNow(true);
        }

        void OnDestroy() => StoryProgress.Changed -= OnProgress;

        void OnProgress(string f)
        {
            if (!_open && StoryProgress.HousesAtRest >= openAtHouses) StartCoroutine(OpenAfter(6f));
        }

        IEnumerator OpenAfter(float s)
        {
            yield return new WaitForSeconds(s);
            OpenNow(false);
        }

        public void TakeDamage(float amount, Vector3 from, int tier, float staggerSec)
        {
            if (_open || openAtHouses > 0) return;
            if (tier < minTier)
            {
                Tell(tooWeakKey);
                return;
            }
            _left -= amount;
            _shake = 0.5f;
            AudioSource.PlayClipAtPoint(ProceduralAudio.Crumble, seal != null ? seal.position + Vector3.up : transform.position, _left <= 0f ? 1f : 0.55f);
            DustBurst.At(transform.position + Vector3.up, _left <= 0f ? 70 : 25);
            if (_left <= 0f) OpenNow(false);
            else Tell("self.seal_cracks");
        }

        void Tell(string key)
        {
            if (Time.time - _lastTold < 6f || RadioView.IsSpeaking) return;
            _lastTold = Time.time;
            RadioView.Say(key);
        }

        void OpenNow(bool silent)
        {
            if (_open) return;
            _open = true;
            if (seal != null) seal.gameObject.SetActive(false);
            foreach (var c in GetComponents<Collider>()) c.enabled = false;
            if (leaf != null) StartCoroutine(Swing(silent ? 0.01f : 2.2f));
            if (!silent)
            {
                if (openAtHouses > 0)
                {
                    AudioSource.PlayClipAtPoint(ProceduralAudio.Crumble, transform.position + Vector3.up, 1f);
                    DustBurst.At(transform.position + Vector3.up, 90);
                }
                if (!string.IsNullOrEmpty(openedLine)) RadioView.Say(openedLine);
                StoryProgress.Set(flag);
            }
            Opened?.Invoke();
        }

        IEnumerator Swing(float seconds) => DoorSwing.Run(leaf, hinge, openAngle, seconds);

        void Update()
        {
            if (seal == null || _open) return;
            if (_shake > 0f)
            {
                _shake -= Time.deltaTime;
                seal.position = _rest + UnityEngine.Random.insideUnitSphere * (0.02f * Mathf.Max(0f, _shake));
            }
            if (openAtHouses <= 0) return;
            var pc = PlayerController.Instance;
            if (pc != null && Vector3.Distance(pc.transform.position, transform.position) < 3.5f && StoryProgress.HousesAtRest < openAtHouses)
            {
                if (Time.time - _lastTold > 25f) Tell(waitKey);
            }
        }
    }

    /// <summary>A wooden door that needs a key found somewhere else.</summary>
    public sealed class KeyDoor : MonoBehaviour, IInteractable
    {
        public Transform leaf;
        public Transform hinge;
        public string keyFlag = "";
        public string flag = "";
        public string lockedKey = "self.locked";
        public string openedLine = "";
        public float openAngle = 105f;

        public event Action Opened;
        public string Prompt => Loc.T(StoryProgress.Has(keyFlag) ? "prompt.unlock" : "prompt.try_door");
        public bool CanInteract => !_open;
        bool _open;

        void Start()
        {
            if (StoryProgress.Has(flag)) Open(true);
        }

        public void Interact(GameObject player)
        {
            if (_open) return;
            if (!StoryProgress.Has(keyFlag))
            {
                AudioSource.PlayClipAtPoint(ProceduralAudio.Knock, transform.position + Vector3.up, 0.5f);
                RadioView.Say(lockedKey);
                return;
            }
            Open(false);
        }

        void Open(bool silent)
        {
            _open = true;
            foreach (var c in GetComponents<Collider>()) c.enabled = false;
            if (leaf != null) StartCoroutine(DoorSwing.Run(leaf, hinge, openAngle, silent ? 0.01f : 2.4f));
            if (!silent)
            {
                AudioSource.PlayClipAtPoint(ProceduralAudio.Knock, transform.position + Vector3.up, 0.9f);
                if (!string.IsNullOrEmpty(openedLine)) RadioView.Say(openedLine);
                StoryProgress.Set(flag);
            }
            Opened?.Invoke();
        }
    }

    static class DoorSwing
    {
        public static IEnumerator Run(Transform leaf, Transform hinge, float angle, float seconds)
        {
            foreach (var c in leaf.GetComponentsInChildren<Collider>()) c.enabled = false; // never traps the player against the frame
            Vector3 at = hinge != null ? hinge.position : leaf.position;
            float done = 0f, t = 0f;
            while (done < Mathf.Abs(angle) - 0.01f)
            {
                t += Time.deltaTime / Mathf.Max(0.001f, seconds);
                float want = Mathf.SmoothStep(0f, Mathf.Abs(angle), t);
                leaf.RotateAround(at, Vector3.up, (want - done) * Mathf.Sign(angle));
                done = want;
                yield return null;
            }
        }
    }

    /// <summary>A small cloud of mud dust.</summary>
    public static class DustBurst
    {
        public static void At(Vector3 position, int count)
        {
            var go = new GameObject("Dust");
            go.transform.position = position;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.duration = 1f;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.8f, 2.4f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 2f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.04f, 0.3f);
            main.startColor = new Color(0.42f, 0.31f, 0.21f, 0.35f);
            main.gravityModifier = 0.12f;
            var emission = ps.emission;
            emission.rateOverTime = 0f;
            emission.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)count) });
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(1.2f, 1.8f, 0.6f);
            var r = go.GetComponent<ParticleSystemRenderer>();
            if (GameConfig.Instance.effectMaterial != null) r.sharedMaterial = GameConfig.Instance.effectMaterial;
            ps.Play();
            UnityEngine.Object.Destroy(go, 4f);
        }
    }

    /// <summary>Something to read: Jar Allah's cardboards and the papers that explain him.</summary>
    public sealed class Evidence : MonoBehaviour, IInteractable
    {
        [Tooltip("ev_1 … ev_6: StoryProgress flag, and the Loc key 'ev.N' of its text.")]
        public string id = "ev_1";
        public string Prompt => Loc.T("prompt.read_paper");
        public bool CanInteract => true;

        public void Interact(GameObject player)
        {
            string n = id.Substring(id.IndexOf('_') + 1);
            bool first = !StoryProgress.Has(id);
            StoryProgress.Set(id);
            AudioSource.PlayClipAtPoint(ProceduralAudio.Step, transform.position, 0.6f);
            MessageView.Show(Loc.T("ev." + n + ".title"), Loc.T("ev." + n + ".body"), subtitle: Loc.F("ev.count", StoryProgress.Evidence, StoryProgress.EvidenceTotal), accent: Ui.Gold);
            if (first && StoryProgress.KnowsTheEmir && !StoryProgress.Has("ev-understood"))
            {
                StoryProgress.Set("ev-understood");
                RadioView.Say("self.understood");
            }
        }
    }

    /// <summary>A key (or anything small) that sets a story flag when picked up.</summary>
    public sealed class StoryPickup : MonoBehaviour, IInteractable
    {
        public string flag = "";
        public string lineKey = "";
        public string Prompt => Loc.T("prompt.take_relic");
        public bool CanInteract => true;

        void Start()
        {
            if (StoryProgress.Has(flag)) gameObject.SetActive(false);
        }

        public void Interact(GameObject player)
        {
            AudioSource.PlayClipAtPoint(ProceduralAudio.Pickup, transform.position, 0.6f);
            if (!string.IsNullOrEmpty(lineKey)) RadioView.Say(lineKey);
            StoryProgress.Set(flag);
            Checkpoint.Store(player.transform.position, player.transform.rotation);
            gameObject.SetActive(false);
        }
    }
}
