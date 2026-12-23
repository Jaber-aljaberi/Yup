using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;

namespace VoiceHorror.Gameplay.Player
{
    /// <summary>
    /// Nayef's arms in first person: the lantern in the left hand, the selected relic in the right.
    /// The model (tools/blender/hands.py) has one still pose per grip; this blends between them per arm and adds
    /// what moves with the player: walk bob, mouse sway, fearful trembling with threat, the lantern swinging and
    /// breathing with the live voice level, and a gesture per weapon while singing (the stick raised, the drum
    /// raised, a hand cupped to the mouth for the Word).
    /// </summary>
    [DefaultExecutionOrder(150)]
    public sealed class FirstPersonRig : MonoBehaviour
    {
        [Tooltip("NayefArms model under the camera: origin at the eye, facing +Z.")]
        public Transform arms;
        [Tooltip("NayefLantern model: origin where the fingers hold the bail. Has a child named Flame.")]
        public Transform lantern;
        [Tooltip("NayefStick and NayefDrum models: origin at the middle of the grip and at the middle of the skin.")]
        public Transform stick, drum;
        public Light lanternLight;
        /// <summary>What the dark leaves of the lantern (1 = all of it; the passages set this).</summary>
        public static float LanternScale = 1f;
        public float lanternIntensity = 1.4f;

        /// <summary>One arm: its bones, the pose they are in and the socket of the bar the hand closes on.</summary>
        sealed class Arm
        {
            public Transform[] bones;           // the forearm first, then wrist and fingers
            public Vector3[] pos;
            public Quaternion[] rot;
            public Transform grip, up, fwd;
        }

        sealed class Pose
        {
            public Vector3[] pos;
            public Quaternion[] rot;
        }

        readonly Dictionary<string, Pose> _poses = new Dictionary<string, Pose>();
        Arm _left, _right;
        Transform _propR, _flame;
        Vector3 _flameScale;
        string _held;
        float _switch = 1f;
        Vector2 _swing, _swingVel;
        Light _relicLight;
        WeaponController _weapons;
        PlayerController _player;
        PlayerHealth _health;
        Vector2 _sway;
        float _bobPhase, _perform, _lower, _punch, _hidden, _dead, _lastResultSeen = -1f;
        bool _lastWasSuccess;

        void Start()
        {
            _player = GetComponentInParent<PlayerController>();
            _weapons = GetComponentInParent<WeaponController>();
            _health = GetComponentInParent<PlayerHealth>();

            if (arms == null || lantern == null || stick == null || drum == null) { enabled = false; return; }

            _left = FindArm("L");
            _right = FindArm("R");
            var anim = arms.GetComponentInChildren<Animation>(true);
            foreach (AnimationState s in anim)
            {
                s.clip.SampleAnimation(anim.gameObject, 0f);
                var arm = s.name.StartsWith("L_") ? _left : _right;
                var p = new Pose { pos = new Vector3[arm.bones.Length], rot = new Quaternion[arm.bones.Length] };
                for (int i = 0; i < arm.bones.Length; i++) { p.pos[i] = arm.bones[i].localPosition; p.rot[i] = arm.bones[i].localRotation; }
                _poses[s.name] = p;
            }
            anim.enabled = false;
            Blend(_left, "L_Lantern", 1f);
            Blend(_right, "R_Open", 1f);

            _flame = Find(lantern, "Flame");
            _flameScale = _flame.localScale;
            if (lanternLight == null)
            {
                var lg = new GameObject("Lantern Light");
                lanternLight = lg.AddComponent<Light>();
                lanternLight.type = LightType.Point;
                lanternLight.range = 8f;
                lanternLight.color = new Color(1f, 0.72f, 0.42f);
                lanternLight.shadows = LightShadows.Soft; // the shadows swing with the hand
                lanternLight.shadowStrength = 0.9f;
                lanternLight.shadowNearPlane = 0.25f;
                lanternLight.shadowBias = 0.12f;
                lanternLight.renderMode = LightRenderMode.ForcePixel;
            }
            var ahead = transform.Find("Lantern");
            if (ahead != null) ahead.GetComponent<Light>().cookie = SoftEdge();
            lanternLight.transform.SetParent(lantern, false);
            lanternLight.transform.position = _flame.GetComponent<Renderer>().bounds.center;

            // The right hand's socket: +Y along the held bar (thumb side), +Z along the hand, -X out of the palm.
            _propR = new GameObject("Held").transform;
            _propR.SetParent(transform, false);
            stick.SetParent(_propR, false);
            drum.SetParent(_propR, false);
            // The rim sits in the hand; small enough that the crosshair and the way ahead stay in sight.
            drum.localRotation = Quaternion.Euler(-90f, 0f, 0f);
            drum.localPosition = new Vector3(-0.112f, 0f, -0.022f);
            drum.localScale = Vector3.one * 0.55f;
            var rl = new GameObject("Relic Light");
            rl.transform.SetParent(_propR, false);
            rl.transform.localPosition = new Vector3(-0.10f, 0.10f, -0.24f); // on the player's side, so the face of the drum is lit
            _relicLight = rl.AddComponent<Light>();
            _relicLight.type = LightType.Point;
            _relicLight.renderMode = LightRenderMode.ForcePixel; // else it is dropped next to brighter lamps
            _relicLight.intensity = 0f;
            _relicLight.shadows = LightShadows.None;
        }

        static Texture2D _softEdge;

        /// <summary>A lantern has no lens: the light ahead of it dies away without a rim, and not quite evenly.</summary>
        static Texture2D SoftEdge()
        {
            if (_softEdge != null) return _softEdge;
            const int N = 128;
            _softEdge = new Texture2D(N, N, TextureFormat.RGBA32, true, true) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
            var px = new Color[N * N];
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    float u = (x + 0.5f) / N * 2f - 1f, v = (y + 0.5f) / N * 2f - 1f, r = Mathf.Sqrt(u * u + v * v);
                    float a = Mathf.Pow(Mathf.Clamp01(1f - r), 1.4f) * (0.82f + 0.36f * Mathf.PerlinNoise(u * 2.3f + 5f, v * 2.3f + 9f));
                    if (x == 0 || y == 0 || x == N - 1 || y == N - 1) a = 0f;
                    px[y * N + x] = new Color(a, a, a, a);
                }
            _softEdge.SetPixels(px);
            _softEdge.Apply();
            return _softEdge;
        }

        Arm FindArm(string side)
        {
            var root = Find(arms, "lowerarm01." + side);
            var list = new List<Transform>();
            foreach (var b in root.GetComponentsInChildren<Transform>(true)) if (!b.name.StartsWith("grip")) list.Add(b);
            return new Arm
            {
                bones = list.ToArray(), pos = new Vector3[list.Count], rot = new Quaternion[list.Count],
                grip = Find(root, "grip." + side), up = Find(root, "grip_up." + side), fwd = Find(root, "grip_fwd." + side)
            };
        }

        static Transform Find(Transform root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            throw new System.InvalidOperationException($"'{name}' is missing from {root.name}. Re-export it with tools/blender/hands.py.");
        }

        /// <summary>Moves an arm's pose part of the way (k) to a named one.</summary>
        void Blend(Arm a, string name, float k)
        {
            var p = _poses[name];
            for (int i = 0; i < a.bones.Length; i++)
            {
                a.pos[i] = k >= 1f ? p.pos[i] : Vector3.Lerp(a.pos[i], p.pos[i], k);
                a.rot[i] = k >= 1f ? p.rot[i] : Quaternion.Slerp(a.rot[i], p.rot[i], k);
            }
        }

        /// <summary>Writes the pose to the bones, then shifts and turns the whole arm in view space about its elbow.</summary>
        void Apply(Arm a, Vector3 offset, Quaternion turn)
        {
            for (int i = 0; i < a.bones.Length; i++) { a.bones[i].localPosition = a.pos[i]; a.bones[i].localRotation = a.rot[i]; }
            var root = a.bones[0];
            root.position += transform.TransformVector(offset);
            root.rotation = transform.rotation * turn * Quaternion.Inverse(transform.rotation) * root.rotation;
        }

        void LateUpdate()
        {
            if (_left == null) return;
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            float t = Time.time;
            var meter = VoiceLevelMeter.Instance;
            float voice = meter != null ? meter.Loudness01 : 0f;
            float threat = ThreatMeter.Instance != null ? ThreatMeter.Instance.Threat01 : 0f;

            // --- Which relic is in the right hand.
            string relic = _weapons != null && _weapons.Selected != null && _weapons.Selected.unlocked ? _weapons.Selected.def.id : "";
            // Changing it takes the hand down out of sight and brings it back holding the other one.
            if (_held == null) _held = relic;
            _switch = Mathf.MoveTowards(_switch, relic == _held ? 1f : 0f, dt * 5f);
            bool swapped = _switch <= 0f && relic != _held;
            if (swapped) _held = relic;
            stick.gameObject.SetActive(_held == "w_sadafa");
            drum.gameObject.SetActive(_held == "w_tar");
            Color relicColor = _weapons?.Selected?.def != null ? _weapons.Selected.def.color : Color.white;

            // --- Targets.
            var phase = _weapons != null ? _weapons.Current : WeaponController.Phase.Ready;
            bool performing = phase == WeaponController.Phase.Performing || phase == WeaponController.Phase.Scoring;
            _perform = Mathf.MoveTowards(_perform, performing ? 1f : 0f, dt * 4f);
            _lower = Mathf.MoveTowards(_lower, phase == WeaponController.Phase.Cooldown ? 1f : 0f, dt * 3f);
            _hidden = Mathf.MoveTowards(_hidden, _player != null && _player.IsHidden ? 1f : 0f, dt * 3f);
            _dead = Mathf.MoveTowards(_dead, _health != null && !_health.IsAlive ? 1f : 0f, dt * 1.5f);
            if (_weapons != null && _weapons.LastResultTime != _lastResultSeen)
            {
                _lastResultSeen = _weapons.LastResultTime;
                _lastWasSuccess = _weapons.LastDamage > 0f;
                _punch = 1f;
            }
            _punch = Mathf.MoveTowards(_punch, 0f, dt * 2.5f);

            // --- Mouse sway (arms lag behind the view).
            Vector2 look = GameState.InputBlocked ? Vector2.zero : InputReader.Look * 0.0025f * PlayerSettingsData.Current.mouseSensitivity;
            _sway = Vector2.Lerp(_sway, Vector2.ClampMagnitude(-look, 0.04f), 1f - Mathf.Exp(-dt * 8f));

            // --- Walk bob.
            float speed = _player != null ? _player.Velocity.magnitude : 0f;
            _bobPhase += dt * speed * 2.2f;
            float bobAmp = Mathf.Clamp01(speed / 4.5f) * (_player != null && _player.IsSprinting ? 1.6f : 1f);
            Vector3 bob = new Vector3(Mathf.Sin(_bobPhase) * 0.012f, -Mathf.Abs(Mathf.Cos(_bobPhase)) * 0.014f, 0f) * bobAmp;

            // --- Breathing and fear.
            float breathe = Mathf.Sin(t * (1.3f + threat * 1.5f)) * (0.004f + threat * 0.006f);
            Vector3 tremble = new Vector3(Mathf.PerlinNoise(t * 9f, 1f) - 0.5f, Mathf.PerlinNoise(1f, t * 9f) - 0.5f, 0f) * (0.008f * threat);
            float hurt = _health != null ? _health.HurtFlash : 0f;

            Vector3 common = bob + new Vector3(_sway.x, _sway.y + breathe, 0f) + tremble
                           + Vector3.down * (_hidden * 0.3f + _dead * 0.5f + hurt * 0.04f);

            // --- Left hand: lantern held steady-ish, lifted slightly while singing to light the face.
            float ease = 1f - Mathf.Exp(-dt * 9f);
            Blend(_left, _perform > 0.5f ? "L_Raise" : "L_Lantern", ease);
            Apply(_left, common * 0.8f, Quaternion.Euler(_sway.y * 200f, _sway.x * 150f, 0f));

            // --- Right hand: the grip of what it holds, raised while singing.
            bool up = _perform > 0.5f;
            string pose = _held == "w_sadafa" ? (up ? "R_StickSing" : "R_Stick")
                        : _held == "w_tar" ? (up ? "R_DrumSing" : "R_Drum")
                        : up ? "R_Call" : "R_Open"; // a hand cupped to the mouth carries the Word
            Blend(_right, pose, swapped ? 1f : ease);
            float beat = _held == "w_tar" ? Mathf.Abs(Mathf.Sin(t * 7f)) * _perform * (0.3f + voice) : 0f;
            float strike = _punch * (_lastWasSuccess ? 1f : -0.6f);
            Apply(_right, common + new Vector3(0f, -0.06f * _lower - 0.35f * (1f - _switch) + 0.012f * beat, 0.09f * Mathf.Max(0f, strike) - 0.03f * Mathf.Max(0f, -strike)),
                  Quaternion.Euler(-12f * strike + 10f * _lower - 5f * beat + _sway.y * 220f, _sway.x * 160f, 0f));

            Vector3 along = _right.up.position - _right.grip.position, ahead = _right.fwd.position - _right.grip.position;
            _propR.SetPositionAndRotation(_right.grip.position, Quaternion.LookRotation(ahead, along));

            // --- The lantern hangs from the fingers and swings behind every movement.
            Vector2 pull = new Vector2(_sway.x * 700f + bob.x * 260f, _sway.y * 500f + (speed > 0.1f ? 3f : 0f));
            _swingVel += ((pull - _swing) * 60f - _swingVel * 5f) * Mathf.Min(dt, 0.033f);
            _swing = Vector2.ClampMagnitude(_swing + _swingVel * Mathf.Min(dt, 0.033f), 28f);
            Vector3 bail = transform.InverseTransformDirection(_left.up.position - _left.grip.position);
            float yaw = Mathf.Atan2(-bail.z, bail.x) * Mathf.Rad2Deg;
            lantern.SetPositionAndRotation(_left.grip.position, transform.rotation * Quaternion.Euler(_swing.y, 0f, _swing.x) * Quaternion.Euler(0f, yaw, 0f));

            // --- Lights: the lantern breathes with your voice; the relic glows as you sing.
            if (lanternLight != null)
            {
                float flicker = 0.9f + 0.1f * Mathf.PerlinNoise(t * 6f, 0.3f);
                lanternLight.intensity = LanternScale * lanternIntensity * flicker * (1f + voice * 0.6f) * (1f - _hidden * 0.7f) * (1f - _dead);
                _flame.localScale = _flameScale * (flicker * (1f + voice * 0.25f) * (1f - _dead));
            }
            if (_relicLight != null)
            {
                // At rest a little of the lantern's own light falls on what the hand holds.
                float glow = _perform * (0.4f + voice * 2.5f) + Mathf.Max(0f, strike) * 3f;
                float spill = 0.22f * LanternScale * (1f - _hidden) * (1f - _dead);
                Color warm = lanternLight != null ? lanternLight.color : relicColor;
                _relicLight.color = Color.Lerp(warm, relicColor, glow / (glow + spill + 1e-4f));
                _relicLight.intensity = glow + spill;
                _relicLight.range = glow > 0.01f ? 3f : 0.9f; // at rest it reaches the hand and no further
            }
        }
    }
}
