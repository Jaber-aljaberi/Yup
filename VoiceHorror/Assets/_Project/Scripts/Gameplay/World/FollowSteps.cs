using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Puzzles;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// Something walks where you walked, a little behind and off the beat. When you stop it takes two steps more.
    /// When you turn round there is nothing, and it is behind you again: your name, or your own words. Do not answer.
    /// It never touches anyone; only answering costs you.
    /// </summary>
    public sealed class FollowSteps : MonoBehaviour
    {
        [Tooltip("Nothing follows near here: the shop, before the story starts.")]
        public Transform quietPlace;
        public float quietRadius = 60f;
        [Tooltip("Seconds of undisturbed play before the first time, and between one time and the next.")]
        public float firstWait = 20f;
        public Vector2 wait = new Vector2(80f, 150f);
        [Tooltip("How many of your steps it stays behind: at first, and when it has come close.")]
        public int farLag = 6, nearLag = 3;
        public int longest = 30;
        public float answeredThreat = 30f;

        enum Mode { Quiet, Following, Listening }
        enum Voice { Nothing, Name, Echo, Breath }

        static bool _told;
        static int _turn;

        readonly List<Vector3> _path = new List<Vector3>();
        readonly RaycastHit[] _hits = new RaycastHit[1];
        AudioSource _steps, _voice;
        PlayerController _pc;
        WeaponController _weapons;
        CreatureBrain[] _creatures = new CreatureBrain[0];
        Mode _mode;
        Coroutine _speak;
        float _left, _lastStep, _scan, _heard, _listenFrom, _listenUntil;
        int _lag, _count, _extra;
        bool _near, _seen, _spoke;

        /// <summary>True while its steps can be heard.</summary>
        public bool Following => _mode == Mode.Following;
        Vector3 At => _path.Count == 0 ? transform.position : _path[Mathf.Clamp(_path.Count - 1 - _lag, 0, _path.Count - 1)];

        void Start()
        {
            _left = firstWait;
            _steps = Source("Steps behind", 24f);
            _voice = Source("Voice behind", 12f);
            _weapons = FindFirstObjectByType<WeaponController>();
        }

        AudioSource Source(string label, float range)
        {
            var go = new GameObject(label);
            go.transform.SetParent(transform, false);
            return ProceduralAudio.MakeSource(go, null, false, 1f, 1f, range);
        }

        void OnDestroy()
        {
            if (_pc != null) _pc.Stepped -= OnStep;
        }

        void Update()
        {
            if (_pc == null)
            {
                _pc = PlayerController.Instance;
                if (_pc == null) return;
                _pc.Stepped += OnStep;
            }
            if (GameState.Paused) return;
            if (_mode == Mode.Listening) { Listen(); return; }
            if (!Alone())
            {
                if (_mode != Mode.Following) return;
                End();
                if (_count < 8) _left = 12f; // cut short before you could notice it
                return;
            }
            if (_mode == Mode.Quiet)
            {
                _left -= Time.deltaTime;
                if (_left <= 0f && _path.Count > farLag + 1 && Time.time - _lastStep < 0.7f) Begin();
                return;
            }

            if (!_seen && !_spoke && Looking()) { _seen = true; StopAllCoroutines(); _steps.Stop(); }
            float still = Time.time - _lastStep;
            if (still < 0.8f && !_seen) return;
            // You stopped. It has not noticed yet: two steps more, each one nearer.
            if (!_seen && _extra < 2)
            {
                if (still > 0.8f + _extra * 0.62f) { _extra++; _lag = Mathf.Max(1, _lag - 1); PlayStep(At, 0.6f); }
                return;
            }
            if (!_spoke) { _spoke = true; _speak = StartCoroutine(Speak()); }
            if (still > 9f) End();
        }

        /// <summary>Starts now (the wait is over, or an event asks for it).</summary>
        public void Begin()
        {
            _mode = Mode.Following;
            _lag = Mathf.Min(farLag, Mathf.Max(1, _path.Count - 1));
            _count = _extra = 0;
            _seen = _spoke = false;
        }

        void End()
        {
            StopAllCoroutines();
            _mode = Mode.Quiet;
            _left = Random.Range(wait.x, wait.y);
        }

        void OnStep()
        {
            Vector3 p = _pc.transform.position;
            if (_path.Count > 0 && Vector3.Distance(_path[_path.Count - 1], p) > 6f) _path.Clear(); // moved by a door or a checkpoint
            _path.Add(p);
            if (_path.Count > 24) _path.RemoveAt(0);
            float gap = Mathf.Clamp(Time.time - _lastStep, 0.3f, 0.8f);
            _lastStep = Time.time;
            if (_mode != Mode.Following) return;
            _count++;
            _extra = 0;
            if (_seen || _spoke)
            {
                // You walk on; so does it, from further back.
                if (_count > longest) { End(); return; }
                if (_speak != null) StopCoroutine(_speak);
                _speak = null;
                _seen = _spoke = false;
                _lag = farLag;
                return;
            }
            if (_count % 4 == 0 && _lag > nearLag) _lag--;
            if (_count > longest) { End(); return; }
            StartCoroutine(StepAfter(gap * 0.45f, At));
        }

        IEnumerator StepAfter(float delay, Vector3 at)
        {
            yield return new WaitForSeconds(delay);
            PlayStep(at, _pc.IsCrouching ? 0.22f : 0.4f);
        }

        void PlayStep(Vector3 at, float volume)
        {
            _steps.transform.position = at + Vector3.up * 0.1f;
            _steps.clip = ProceduralAudio.StepOn(_pc.OnStone);
            _steps.pitch = Random.Range(0.72f, 0.82f); // heavier than you
            _steps.volume = volume;
            _steps.Play();
        }

        bool Looking()
        {
            Vector3 to = At - _pc.transform.position;
            to.y = 0f;
            return to.sqrMagnitude > 0.5f && Vector3.Angle(_pc.transform.forward, to) < 65f;
        }

        /// <summary>Nobody else about: the thing behind you is only ever there when you are by yourself.</summary>
        bool Alone()
        {
            if (GameState.InputBlocked || _pc.IsHidden || SafeRoom.PlayerInside || WallSong.Here != null || VoicePuzzle.Active != null) return false;
            if (_pc.WadeWalkRadius > 0f) return false;
            if (_weapons != null && _weapons.Current != WeaponController.Phase.Ready && _weapons.Current != WeaponController.Phase.Cooldown) return false;
            Vector3 p = _pc.transform.position;
            if (quietPlace != null && Vector3.Distance(p, quietPlace.position) < quietRadius) return false;
            _scan -= Time.deltaTime;
            if (_scan <= 0f)
            {
                _scan = 0.5f;
                _near = false;
                _creatures = FindObjectsByType<CreatureBrain>(FindObjectsSortMode.None);
                foreach (var c in _creatures)
                {
                    if (!c.IsAlive || c.Current == CreatureBrain.State.Dormant) continue;
                    float d = Vector3.Distance(c.transform.position, p);
                    if (d < 12f || (c.Current == CreatureBrain.State.Hunt && d < 35f)) { _near = true; break; }
                }
            }
            return !_near;
        }

        Vector3 Behind(float metres)
        {
            Vector3 eye = _pc.transform.position + Vector3.up * 1.6f;
            Vector3 back = Quaternion.Euler(0f, Random.Range(-25f, 25f), 0f) * -_pc.transform.forward;
            if (Physics.SphereCastNonAlloc(eye, 0.15f, back, _hits, metres, ~0, QueryTriggerInteraction.Ignore) > 0) metres = Mathf.Max(0.5f, _hits[0].distance);
            return eye + back * metres;
        }

        IEnumerator Speak()
        {
            yield return new WaitForSeconds(Random.Range(1.4f, 2.6f));
            while (RadioView.IsSpeaking) yield return null;
            var meter = VoiceLevelMeter.Instance;
            if (meter != null && meter.Level >= VoiceLevel.Talk) yield break; // never over the player
            Voice what = (Voice)(_turn++ % 4);
            // Underground your voice is how you find the way, so nothing there may imitate it.
            if (_pc.OnStone && what != Voice.Nothing) what = Voice.Breath;
            if (what == Voice.Echo && !VoiceEcho.HasAny) what = Voice.Name;
            if (what == Voice.Nothing) yield break;
            if (what == Voice.Breath) { Say(ProceduralAudio.Breath, 0.35f, 1.15f); yield break; }
            float length;
            if (what == Voice.Echo) length = VoiceEcho.SayAt(Behind(3f), Random.Range(0, VoiceEcho.Count), 0.42f, 0.93f, 14f);
            else { Say(ProceduralAudio.WhisperedName, 0.5f, Random.Range(0.94f, 1f)); length = _voice.clip.length; }
            _mode = Mode.Listening;
            _heard = 0f;
            _listenFrom = Time.time + length + 0.2f;
            _listenUntil = _listenFrom + 5f;
        }

        void Say(AudioClip clip, float volume, float pitch)
        {
            _voice.transform.position = Behind(1.1f);
            _voice.clip = clip;
            _voice.volume = volume;
            _voice.pitch = pitch;
            _voice.Play();
        }

        /// <summary>It called. The village went because it answered.</summary>
        void Listen()
        {
            // Singing at a door or hiding from someone else is not an answer.
            if (!Alone()) { End(); return; }
            if (Time.time < _listenFrom) return;
            if (!_told) { _told = true; RadioView.Say("self.called"); }
            var meter = VoiceLevelMeter.Instance;
            if (meter != null && meter.Level >= VoiceLevel.Talk) _heard += Time.deltaTime;
            if (_heard > 0.3f)
            {
                End();
                StartCoroutine(Answered());
            }
            else if (Time.time > _listenUntil) End();
        }

        IEnumerator Answered()
        {
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.Add(answeredThreat);
            Vector3 from = Behind(9f);
            from.y = _pc.transform.position.y;
            for (int i = 1; i <= 8; i++)
            {
                Vector3 me = _pc.transform.position;
                PlayStep(Vector3.Lerp(from, me, i / 8.5f), 0.4f + i * 0.06f);
                yield return new WaitForSeconds(0.21f);
            }
            RadioView.Say("self.answered");
        }
    }
}
