using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The first minute (docs/STORY.md §5). 1977: on your father's back, out of the village; the roadside, and the voice
    /// you must not answer. Twenty years later: his tape in a car. The world stays paused throughout, so nothing in it
    /// can hear, move or be met early; this runs on its own clock and poses what it shows by hand.
    /// The microphone is open while the father calls: a player who makes a sound is told so.
    /// </summary>
    [DefaultExecutionOrder(500)] // after the atmosphere has set the fog and the moon
    public sealed class Opening : MonoBehaviour
    {
        public Camera view;
        public Transform village, road, cab, eye, deck, tape, beads;
        [Tooltip("A villager: only ever seen from behind, or without his face.")]
        public Transform father;
        [Tooltip("Stands at the far end of the lane when the child looks back.")]
        public Transform watcher;
        public Transform lantern;
        public Light flame, moon;
        public float brightness = 0.95f;
        public Light[] headlights = new Light[0], dash = new Light[0];
        public Renderer[] glow = new Renderer[0];

        /// <summary>The screen belongs to the opening: no HUD.</summary>
        public static bool Playing { get; private set; }
        public bool Skipped { get; private set; }

        const float RunSpeed = 3.4f, RunClipSpeed = 3.52f, CarSpeed = 15f, HoldToSkip = 0.8f;

        readonly List<AudioSource> _voices = new List<AudioSource>();
        readonly List<Animation> _rows = new List<Animation>();
        readonly List<Renderer> _hidden = new List<Renderer>();
        Animation _body;
        Camera _playerCam;
        AudioListener _playerEars;
        AudioSource _singing, _steps, _breath, _night, _heart, _song, _hiss, _engine;
        string _line, _card;
        float _lineA, _cardA, _black = 1f, _title, _held, _hint, _bars = 1f;
        float _t, _phase, _runBlend, _ground, _yaw, _pitch, _fog, _moonlight, _swing, _flicker;
        Transform _palm;
        Quaternion _hang;
        static float _longest = 0.1f;

        // ------------------------------------------------------------ Running it

        public IEnumerator Run()
        {
            Begin();
            yield return Village();
            if (!Skipped) yield return Roadside();
            if (!Skipped) yield return Car();
            yield return ScreenFade.To(1f, 0.01f);
            End();
        }

        void Begin()
        {
            Playing = true;
            Skipped = false;
            _playerCam = Camera.main;
            _playerEars = _playerCam != null ? _playerCam.GetComponent<AudioListener>() : null;
            if (_playerCam != null) _playerCam.enabled = false;
            if (_playerEars != null) _playerEars.enabled = false;
            gameObject.SetActive(true);
            view.enabled = true;
            view.GetComponent<AudioListener>().enabled = true;

            _body = father.GetComponentInChildren<Animation>(true);
            _body.Stop();
            // A child on his back and a lantern in his hand: his arms do not swing as a runner's do.
            _body.AddClip(_body["Idle"].clip, "Arms");
            var arms = _body["Arms"];
            arms.layer = 1;
            foreach (var bone in father.GetComponentsInChildren<Transform>(true))
            {
                if (bone.name.StartsWith("upperarm01")) arms.AddMixingTransform(bone);
                if (bone.name.StartsWith("finger3-1") && father.InverseTransformPoint(bone.position).x > 0f) _palm = bone;
            }
            _hang = Quaternion.Inverse(cab.rotation) * beads.rotation;
            foreach (var brain in FindObjectsByType<CreatureBrain>(FindObjectsSortMode.None))
                if (brain.startDormant && Vector3.Distance(brain.transform.position, village.position) < 60f)
                    foreach (var a in brain.GetComponentsInChildren<Animation>()) _rows.Add(a);
            foreach (var t in FindObjectsByType<TapeLog>(FindObjectsSortMode.None)) // nobody has left them there yet
                foreach (var r in t.GetComponentsInChildren<Renderer>()) if (r.enabled) { r.enabled = false; _hidden.Add(r); }

            _singing = Sound(OldVoices.Rows, true);
            _steps = Sound(ProceduralAudio.Step, false);
            _breath = Sound(NightAudio.Gasp, true);
            _night = Sound(NightAudio.Crickets, true);
            _heart = Sound(ProceduralAudio.Heartbeat, true);
            _song = Sound(ProceduralAudio.FatherHum, true);
            _hiss = Sound(NightAudio.Static, true);
            _engine = Sound(FeelAudio.Engine, true);
            foreach (var s in new[] { _song, _hiss }) // the size of a car's loudspeaker
            {
                s.gameObject.AddComponent<AudioHighPassFilter>().cutoffFrequency = 420f;
                s.gameObject.AddComponent<AudioLowPassFilter>().cutoffFrequency = 3200f;
            }
            Lights(false);
        }

        void End()
        {
            foreach (var s in _voices) if (s != null) Destroy(s.gameObject);
            foreach (var r in _hidden) if (r != null) r.enabled = true;
            foreach (var a in _rows) if (a != null) a.Stop(); // their own mixer takes over with the first unpaused frame
            view.enabled = false;
            view.GetComponent<AudioListener>().enabled = false;
            if (_playerCam != null) _playerCam.enabled = true;
            if (_playerEars != null) _playerEars.enabled = true;
            Playing = false;
            gameObject.SetActive(false);
        }

        void OnDestroy() => Playing = false;

        /// <summary>One stretch of time: calls back every frame with the seconds since it began.</summary>
        IEnumerator Shot(float seconds, Action<float, float> each)
        {
            _t = 0f;
            while (_t < seconds && !Skipped)
            {
                yield return null;
                float dt = Mathf.Min(Time.unscaledDeltaTime, _longest); // a hitch must not swallow a sentence
                _t += dt;
                each(_t, dt);
                Skip(dt);
            }
        }

        void Skip(float dt)
        {
            bool holding = InputReader.IsHeld(InputReader.Action.Skip) || InputReader.IsHeld(InputReader.Action.Pause);
            _held = holding ? _held + dt : 0f;
            _hint = Mathf.MoveTowards(_hint, holding ? 1f : 0f, dt * (holding ? 6f : 0.35f));
            if (_held >= HoldToSkip) Skipped = true;
        }

        /// <summary>0 before a, 1 between a and b, 0 after, with a short fade on either side.</summary>
        static float Window(float t, float a, float b, float fade = 0.45f) => Mathf.Clamp01((t - a) / fade) * Mathf.Clamp01((b - t) / fade);
        static float Ease(float t, float a, float b) => Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(a, b, t));

        void Say(string key, float alpha) { if (alpha > 0f) _line = Loc.T(key); if (alpha > 0f || _line == Loc.T(key)) _lineA = alpha; }
        void Card(string key, float alpha) { if (alpha > 0f) _card = Loc.T(key); if (alpha > 0f || _card == Loc.T(key)) _cardA = alpha; }

        // ------------------------------------------------------------ 1977: out of the village

        IEnumerator Village()
        {
            Weather(0.017f, 0.55f);
            Vector3 at = village.position + new Vector3(0f, 0f, -21.5f);
            _ground = Floor(at);
            view.fieldOfView = 62f;
            watcher.position = new Vector3(watcher.position.x, Floor(watcher.position), watcher.position.z);
            var standing = watcher.GetComponentInChildren<Animation>(true);
            _hint = 1.6f;

            _black = 1f;
            yield return Shot(4.6f, (t, dt) =>
            {
                Card("open.1977", Window(t, 0.6f, 4.3f, 0.7f));
                _singing.volume = 0.34f * Ease(t, 0.2f, 3f);
                _breath.volume = 0.10f * Ease(t, 2f, 4f);
                Carried(ref at, dt, 0f);
            });
            if (Skipped) yield break;

            at = village.position + new Vector3(0f, 0f, -21.5f);
            yield return Shot(8.0f, (t, dt) =>
            {
                _black = 1f - Ease(t, 0f, 0.8f) + Ease(t, 7.75f, 7.95f);
                // The child looks back once, at the lamps and the two rows, and is told not to.
                float back = Ease(t, 1.5f, 2.2f) * (1f - Ease(t, 4.5f, 5.0f));
                Carried(ref at, dt, back);
                watcher.gameObject.SetActive(t > 1.2f && t < 5.2f); // not there when they passed
                Sample(standing, "Listen", 1.2f, 1f); // quite still
                Say("open.dont_look", Window(t, 3.7f, 5.5f, 0.25f));
                Say("open.close_eyes", Window(t, 5.8f, 7.9f, 0.25f));
                Murmur(t, dt, 3.7f, 4.6f, 5.8f, 7.0f);
                // They stop, all of them, in the middle of a word: he has been missed.
                _singing.volume = t < 6.9f ? Mathf.Lerp(0.40f, 0.22f, t / 7f) : 0f;
            });
            _steps.Stop();
            watcher.gameObject.SetActive(false);
        }

        /// <summary>On his back: over his right shoulder, with his stride in it.</summary>
        void Carried(ref Vector3 at, float dt, float back)
        {
            at += Vector3.forward * RunSpeed * dt;
            _ground = Mathf.Lerp(_ground, Floor(at), 1f - Mathf.Exp(-dt * 9f));
            at.y = _ground;
            father.SetPositionAndRotation(at, Quaternion.identity);
            Pose(1f, dt);
            Hold();
            float s = Mathf.Sin(_phase * Mathf.PI * 4f), sway = Mathf.Sin(_phase * Mathf.PI * 2f), k = 0.4f + 0.6f * PlayerSettingsData.Current.screenShake;
            Vector3 shoulder = new Vector3(0.25f + sway * 0.022f * k, 1.60f + s * 0.034f * k, Mathf.Lerp(-0.30f, -0.12f, back));
            float yaw = -4f + 171f * back + sway * 1.3f * k, pitch = 3f + s * 1.1f * k + 2f * back;
            view.transform.SetPositionAndRotation(at + shoulder, Quaternion.Euler(pitch, yaw, sway * 1.6f * k));
            foreach (var a in _rows) Sample(a, "Idle", Time.realtimeSinceStartup * 0.9f + a.transform.position.z, 1f);
        }

        // ------------------------------------------------------------ 1977: the road

        IEnumerator Roadside()
        {
            Weather(0.022f, 0.42f);
            view.fieldOfView = 55f;
            Vector3 seat = road.TransformPoint(new Vector3(-1.2f, 0.93f, 0f));
            Vector3 dir = Quaternion.Euler(0f, -52f, 0f) * Vector3.forward; // the open desert
            Vector3 stand = seat + dir * 1.12f;
            stand.y = road.position.y + 0.05f;
            Quaternion facing = Quaternion.LookRotation(-dir);
            Vector3 set = facing * Vector3.right * 0.52f + stand + dir * 0.02f; // the lantern, on the asphalt
            float baseYaw = Quaternion.LookRotation(dir).eulerAngles.y;
            _yaw = baseYaw; _pitch = 40f;
            _runBlend = 0f;
            _black = 1f;
            _breath.volume = 0f;
            _night.volume = 0f;

            yield return Shot(18.6f, (t, dt) =>
            {
                _black = 1f - Ease(t, 0.7f, 1.8f);
                _night.volume = 0.045f * Ease(t, 0.5f, 3f);
                _breath.volume = 0.12f * (1f - Ease(t, 3f, 9f));
                Say("open.road1", Window(t, 1.9f, 4.7f, 0.3f));
                Say("open.road2", Window(t, 5.0f, 9.7f, 0.3f));
                Say("open.road3", Window(t, 10.0f, 12.6f, 0.3f));
                Murmur(t, dt, 1.9f, 3.6f, 5.0f, 8.6f, 10.0f, 11.8f);

                // He picks the lantern up, turns, and is gone. He never says goodbye.
                float turn = Ease(t, 12.9f, 13.7f), run = Mathf.Max(0f, t - 13.4f);
                Vector3 p = stand + dir * (RunSpeed * 1.1f * Mathf.Max(0f, run - 0.35f * (1f - Mathf.Exp(-run * 3f))));
                father.SetPositionAndRotation(new Vector3(p.x, Mathf.Max(p.y - 0.2f, Floor(p)), p.z), facing * Quaternion.Euler(0f, 180f * turn, 0f));
                Pose(Mathf.MoveTowards(_runBlend, run > 0f ? 1f : 0f, dt * 2.4f), dt);
                if (turn <= 0f) lantern.SetPositionAndRotation(set + Vector3.up * 0.33f, Quaternion.identity);
                else lantern.position = Vector3.Lerp(set + Vector3.up * 0.33f, Grip, Ease(t, 12.9f, 13.5f));
                Burn(t < 17.6f ? 1f : 0f);

                // A child looks at the ground while he is being told, and up when it is too late.
                float up = Ease(t, 6f, 9f) * 0.5f + Ease(t, 13.0f, 14.2f) * 0.5f;
                Look(seat, baseYaw + 7f * Mathf.Sin(t * 0.4f), Mathf.Lerp(40f, 1f, up), dt, 3f);
            });
            if (Skipped) yield break;

            // Nothing. Then his voice, from where he went; from behind; and then no distance at all.
            father.gameObject.SetActive(false);
            _steps.Stop();
            bool called1 = false, called2 = false, called3 = false, heard = false;
            float speaking = 0f, stop = 12.4f;
            yield return Shot(12.4f, (t, dt) =>
            {
                if (heard && t > stop) { _black = 1f; return; }
                _night.volume = t < 1.6f ? 0.045f : 0f; // the crickets know first
                _heart.volume = 0.42f * Ease(t, 2.5f, 9f);
                _heart.pitch = Mathf.Lerp(0.95f, 1.5f, t / 12f);
                if (!called1 && t > 2.8f) { called1 = true; At(OldVoices.FatherCall, seat + dir * 24f, 0.75f, 60f); }
                if (!called2 && t > 6.4f) { called2 = true; At(OldVoices.FatherCall, seat - dir * 9f, 0.85f, 40f, 0.94f); }
                if (!called3 && t > 10.2f && !heard) { called3 = true; At(ProceduralAudio.WhisperedName, seat + Quaternion.Euler(0f, _yaw, 0f) * new Vector3(0.45f, 0f, -0.1f), 1f, 6f, 0.86f); }
                Say("open.call1", Window(t, 2.9f, 5.2f, 0.3f));
                Say("open.call2", Window(t, 6.5f, 9.1f, 0.3f));
                if (!heard) Say("open.call3", Window(t, 10.3f, 12.4f, 0.12f));

                var meter = VoiceLevelMeter.Instance;
                bool voice = meter != null && !meter.Muted && called1 && !heard && meter.RawDb >= meter.VoiceStartDb + 4f;
                speaking = voice ? speaking + dt : Mathf.Max(0f, speaking - dt * 2f);
                if (speaking > 0.28f)
                {
                    heard = true;
                    stop = Mathf.Min(12.3f, t + 2.0f);
                    At(ProceduralAudio.WhisperedName, view.transform.position + view.transform.right * 0.3f, 1f, 6f, 0.8f);
                }
                if (heard) Say("open.heard_you", Mathf.Clamp01((stop - t) * 8f));

                // The head goes to each voice, and shakes.
                float want = baseYaw + 6f * Mathf.Sin(t * 0.5f), rate = 2f;
                if (t > 6.9f) { want = baseYaw + 168f; rate = 5.5f; }
                if (t > 10.7f || heard) { want = baseYaw + 168f + 46f; rate = 3f; }
                Look(seat, want, 1f, dt, rate, 0.25f + 0.7f * Ease(t, 2.5f, 11f));
                _black = t > 12.05f ? 1f : 0f;
            });
            _heart.volume = 0f;
            _night.volume = 0f;
            _black = 1f;
            if (Skipped) yield break;

            yield return Shot(6.4f, (t, dt) =>
            {
                Card("open.until_dawn", Window(t, 0.7f, 3.0f));
                Card("open.no_answer", Window(t, 3.4f, 6.1f));
            });
        }

        // ------------------------------------------------------------ 1997: the tape

        IEnumerator Car()
        {
            Weather(0.024f, 0.34f);
            Burn(0f);
            Lights(true);
            cab.gameObject.SetActive(true);
            tape.gameObject.SetActive(true);
            Vector3 home = tape.localPosition;
            Vector3 Car0(float along) => road.TransformPoint(new Vector3(1.75f, 0.42f, -255f + along));
            float along0 = 0f;
            bool latch = false;

            // His hand is not needed: the tape goes in, and a dead man sings.
            yield return Shot(5.6f, (t, dt) =>
            {
                Card("open.twenty", Window(t, 0.2f, 1.9f, 0.35f));
                _black = 1f - Ease(t, 1.7f, 2.5f);
                along0 += CarSpeed * dt;
                Drive(Car0(along0), dt);
                _engine.volume = 0.30f * Ease(t, 0.4f, 2f);
                tape.localPosition = home + Vector3.back * (0.052f * (1f - Ease(t, 3.0f, 3.75f)));
                if (!latch && t > 3.7f) { latch = true; At(FeelAudio.Latch, view.transform.position + view.transform.forward * 0.2f, 0.9f, 4f); At(ProceduralAudio.Tape, view.transform.position + view.transform.forward * 0.2f, 0.8f, 4f); }
                Playback(t > 3.95f, dt);
                Vector3 look = deck.position + new Vector3(0f, 0.004f, -0.02f);
                view.fieldOfView = 38f;
                view.transform.position = cab.TransformPoint(cab.InverseTransformPoint(deck.position) + new Vector3(-0.055f, 0.115f, -0.27f + 0.03f * Ease(t, 1.7f, 5.6f)));
                view.transform.rotation = Quaternion.LookRotation(look - view.transform.position) * Quaternion.Euler(Rumble(1f), Rumble(2f), 0f);
            });
            if (Skipped) yield break;

            // The road, and what is standing beside it.
            Vector3 spot = road.TransformPoint(new Vector3(4.6f, 0f, -255f + along0 + CarSpeed * 14.4f));
            spot.y = Floor(spot);
            father.gameObject.SetActive(true);
            father.SetPositionAndRotation(spot, road.rotation * Quaternion.Euler(0f, -14f, 0f));
            lantern.gameObject.SetActive(false);
            _runBlend = 0f;
            bool child = false;
            yield return Shot(18.4f, (t, dt) =>
            {
                along0 += CarSpeed * dt;
                Drive(Car0(along0), dt);
                Pose(0f, dt);
                _black = Ease(t, 17.4f, 18.2f);
                Say("open.tape1", Window(t, 0.7f, 3.4f));
                Say("open.tape2", Window(t, 3.8f, 6.2f));
                _title = Window(t, 7.0f, 12.0f, 1.1f);
                // The singing breaks off just before the headlights find him.
                if (t < 12.4f) Playback(true, dt); else { _song.volume = 0f; _hiss.volume = Mathf.MoveTowards(_hiss.volume, t > 17f ? 0f : 0.05f, dt); }
                if (!child && t > 15.6f) { child = true; At(OldVoices.Child, view.transform.position + view.transform.forward * 0.4f, 0.8f, 5f); }
                Say("open.child", Window(t, 15.7f, 17.9f, 0.25f));
                _engine.volume = 0.30f * (1f - Ease(t, 17.2f, 18.3f));
                view.fieldOfView = 58f;
                float glance = Ease(t, 13.7f, 14.5f) * (1f - Ease(t, 14.9f, 15.7f));
                view.transform.position = eye.position + new Vector3(Rumble(3f), Rumble(4f), 0f) * 0.004f;
                view.transform.rotation = cab.rotation * Quaternion.Euler(4.5f + Rumble(1f) * 0.6f, 4f + 30f * glance + Rumble(5f) * 0.5f, 0f);
            });
            tape.localPosition = home;
        }

        void Drive(Vector3 at, float dt)
        {
            cab.position = at + Vector3.up * Rumble(4f) * 0.006f;
            cab.rotation = road.rotation * Quaternion.Euler(Rumble(1f) * 0.25f, 0f, Rumble(2f) * 0.35f);
            _swing += dt;
            beads.rotation = cab.rotation * Quaternion.Euler(5f * Mathf.Sin(_swing * 3.1f), 14f * Mathf.Sin(_swing * 0.9f), 7f * Mathf.Sin(_swing * 2.3f)) * _hang;
        }

        /// <summary>A slow, uneven shake of about one unit: an old road under old springs.</summary>
        static float Rumble(float seed)
        {
            float t = Time.realtimeSinceStartup;
            return ((Mathf.PerlinNoise(t * 2.3f, seed * 7.1f) - 0.5f) * 1.4f + (Mathf.PerlinNoise(t * 11f, seed * 3.7f) - 0.5f) * 0.6f) * PlayerSettingsData.Current.screenShake;
        }

        void Playback(bool on, float dt)
        {
            _song.volume = Mathf.MoveTowards(_song.volume, on ? 0.75f : 0f, dt * 2f);
            _hiss.volume = Mathf.MoveTowards(_hiss.volume, on ? 0.05f : 0f, dt);
            if (on && _song.volume <= dt * 2.1f) _song.time = 0f;
            _song.pitch = 0.96f + 0.012f * Mathf.Sin(Time.realtimeSinceStartup * 3.3f); // the belt slips
        }

        // ------------------------------------------------------------ Parts

        void Look(Vector3 at, float yaw, float pitch, float dt, float rate, float shiver = 0.2f)
        {
            float k = 1f - Mathf.Exp(-rate * dt), time = Time.realtimeSinceStartup;
            _yaw = Mathf.LerpAngle(_yaw, yaw, k);
            _pitch = Mathf.Lerp(_pitch, pitch, k);
            float breath = Mathf.Sin(time * 2.6f) * 0.008f;
            view.transform.SetPositionAndRotation(at + Vector3.up * breath, Quaternion.Euler(
                _pitch + shiver * (Mathf.PerlinNoise(time * 9f, 0.3f) - 0.5f) * 1.6f, _yaw + shiver * (Mathf.PerlinNoise(0.7f, time * 9f) - 0.5f) * 1.6f, 0f));
        }

        /// <summary>His stride: standing at 0, running at 1. A step sounds as each heel lands.</summary>
        void Pose(float run, float dt)
        {
            _runBlend = run;
            float length = _body["Run"].length, was = _phase;
            _phase = Mathf.Repeat(_phase + dt * RunSpeed / (RunClipSpeed * length), 1f);
            var idle = _body["Idle"];
            var gait = _body["Run"];
            var arms = _body["Arms"];
            idle.enabled = gait.enabled = arms.enabled = true;
            arms.weight = 0.88f;
            arms.time = 0f;
            idle.weight = 1f - run;
            gait.weight = run;
            idle.normalizedTime = Mathf.Repeat(Time.realtimeSinceStartup / idle.length, 1f);
            gait.normalizedTime = _phase;
            _body.Sample();
            idle.enabled = gait.enabled = arms.enabled = false;
            if (run > 0.5f && ((was < 0.5f && _phase >= 0.5f) || _phase < was))
            {
                float far = Vector3.Distance(view.transform.position, father.position);
                _steps.pitch = UnityEngine.Random.Range(0.85f, 1f);
                _steps.PlayOneShot(_steps.clip, 0.55f / (1f + far * 0.25f));
            }
        }

        static void Sample(Animation a, string clip, float time, float weight)
        {
            var s = a[clip];
            if (s == null || !a.gameObject.activeInHierarchy) return;
            s.enabled = true;
            s.weight = weight;
            s.time = Mathf.Repeat(time, s.length);
            a.Sample();
            s.enabled = false;
        }

        /// <summary>Just clear of the cloth, below his knuckles.</summary>
        Vector3 Grip => _palm.position + father.right * 0.11f + father.forward * 0.05f;

        void Hold()
        {
            lantern.position = Grip;
            lantern.localRotation = Quaternion.Euler(14f * Mathf.Sin(_phase * Mathf.PI * 4f), 0f, 0f);
            Burn(1f);
        }

        void Burn(float level)
        {
            _flicker = Mathf.Lerp(_flicker, 0.8f + 0.4f * Mathf.PerlinNoise(Time.realtimeSinceStartup * 7f, 2f), 0.3f);
            flame.intensity = brightness * level * _flicker;
            flame.enabled = level > 0f;
            foreach (var r in glow) r.enabled = level > 0f;
        }

        void Lights(bool car)
        {
            foreach (var l in headlights) l.enabled = car;
            foreach (var l in dash) l.enabled = car;
        }

        /// <summary>His voice through his own back: the rise and fall of it. The words are in the subtitle.</summary>
        void Murmur(float t, float dt, params float[] spans)
        {
            bool on = false;
            for (int i = 0; i < spans.Length; i += 2) on |= t >= spans[i] && t < spans[i + 1];
            if (_murmur == null) { _murmur = Sound(OldVoices.Murmur, true); _murmur.time = 2f; }
            _murmur.volume = Mathf.MoveTowards(_murmur.volume, on ? 0.55f : 0f, dt * 7f);
        }

        AudioSource _murmur;

        void Weather(float fog, float moonlight) { _fog = fog; _moonlight = moonlight; }

        void LateUpdate()
        {
            if (!Playing) return;
            RenderSettings.fogColor = new Color(0.020f, 0.026f, 0.040f);
            RenderSettings.fogDensity = _fog;
            RenderSettings.ambientLight = new Color(0.150f, 0.175f, 0.245f);
            if (moon != null) moon.intensity = _moonlight;
        }

        float Floor(Vector3 p) => Physics.Raycast(new Vector3(p.x, p.y + 1.2f, p.z), Vector3.down, out var hit, 4f, ~0, QueryTriggerInteraction.Ignore) ? hit.point.y : road.position.y;

        AudioSource Sound(AudioClip clip, bool loop)
        {
            var go = new GameObject("Opening sound");
            go.transform.SetParent(transform, false);
            var s = ProceduralAudio.MakeSource(go, clip, loop, loop ? 0f : 1f, 0f);
            s.ignoreListenerPause = true;
            _voices.Add(s);
            if (loop) s.Play();
            return s;
        }

        void At(AudioClip clip, Vector3 where, float volume, float reach, float pitch = 1f)
        {
            var s = Sound(clip, false);
            s.transform.position = where;
            s.spatialBlend = 1f;
            s.maxDistance = reach;
            s.volume = volume;
            s.pitch = pitch;
            s.Play();
        }

        // ------------------------------------------------------------ Words

        void OnGUI()
        {
            if (!Playing) return;
            GUI.depth = 12;
            Ui.Begin();
            if (_black > 0f) Ui.Fill(new Rect(0f, 0f, Ui.W, Ui.H), new Color(0f, 0f, 0f, _black));
            float bar = Ui.H * 0.105f * _bars;
            Ui.Fill(new Rect(0f, 0f, Ui.W, bar), Color.black);
            Ui.Fill(new Rect(0f, Ui.H - bar, Ui.W, bar), Color.black);
            if (_title > 0f)
            {
                Words(new Rect(0f, Ui.H * 0.5f - 210f, Ui.W, 240f), Loc.T("game.title"), 190, new Color(0.95f, 0.90f, 0.80f), _title, true);
                Words(new Rect(0f, Ui.H * 0.5f + 62f, Ui.W, 60f), Loc.T("game.tagline"), 36, Ui.Ink, _title, true);
            }
            if (_cardA > 0f) Words(new Rect(200f, Ui.H * 0.5f - 60f, Ui.W - 400f, 120f), _card, 46, Ui.Ink, _cardA, false);
            if (_lineA > 0f) Words(new Rect(200f, Ui.H - bar - 130f, Ui.W - 400f, 100f), _line, 38, Ui.Ink, _lineA, true);
            if (_hint > 0f) Words(new Rect(0f, Ui.H - bar + 26f, Ui.W, 40f), Loc.T("open.skip"), 20, Ui.InkDim, Mathf.Clamp01(_hint), false);
        }

        static void Words(Rect r, string text, int size, Color c, float alpha, bool bold)
        {
            Ui.Text(new Rect(r.x + 2f, r.y + 2f, r.width, r.height), text, size, TextAnchor.MiddleCenter, new Color(0f, 0f, 0f, alpha * 0.8f), bold);
            Ui.Text(r, text, size, TextAnchor.MiddleCenter, new Color(c.r, c.g, c.b, alpha), bold);
        }
    }
}
