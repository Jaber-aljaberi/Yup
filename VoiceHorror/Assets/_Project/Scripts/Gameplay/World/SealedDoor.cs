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
            Feel.Juice.ShakeAt(transform.position, _left <= 0f ? 0.6f : 0.35f, 24f);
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
                    Feel.Juice.ShakeAt(transform.position, 0.45f, 40f);
                }
                Feel.Juice.Sound(NightAudio.Creak, transform.position + Vector3.up, 0.7f, 0.85f, 26f);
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
}
