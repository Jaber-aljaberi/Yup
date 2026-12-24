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
    /// Everything the hands do goes through springs or eased curves: they start late, pass their mark a little and settle.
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
            public float[] lag;                 // 0 the forearm .. 1 the tip of the little finger
            public int[] finger;                // 0 thumb .. 4 little finger, -1 for the rest
            public Vector3[] curl;              // the axis, in the bone's own space, about which that finger closes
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
        float _perform, _lower, _punch, _hidden, _dead, _lastResultSeen = -1f;
        float _strikeVel, _strike;
        CameraFx _walk;
        Vector2 _swayVel;
        Vector3 _drift, _driftVel;
        readonly Settle _raiseL = new Settle(), _raiseR = new Settle();

        /// <summary>A value on a spring: goes where it is told with weight, a touch past it, and back.</summary>
        sealed class Settle
        {
            public float x, v;
            public float To(float target, float hz, float damping, float dt)
            {
                float w = hz * Mathf.PI * 2f;
                // Small fixed steps: stable at any frame rate.
                for (float left = Mathf.Min(dt, 0.1f); left > 0f; left -= 0.008f)
                {
                    float h = Mathf.Min(left, 0.008f);
                    v += ((target - x) * w * w - 2f * damping * w * v) * h;
                    x += v * h;
                }
                return x;
            }
        }
        bool _lastWasSuccess;

        void Start()
        {
            _player = GetComponentInParent<PlayerController>();
            _weapons = GetComponentInParent<WeaponController>();
            _health = GetComponentInParent<PlayerHealth>();
            _walk = GetComponentInParent<CameraFx>();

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
            FindCurls(_left, "L_Raise", "L_Lantern");
            FindCurls(_right, "R_Open", "R_Stick");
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
            gameObject.AddComponent<World.BounceLight>().source = lanternLight;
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
            var arm = new Arm
            {
                bones = list.ToArray(), pos = new Vector3[list.Count], rot = new Quaternion[list.Count],
                grip = Find(root, "grip." + side), up = Find(root, "grip_up." + side), fwd = Find(root, "grip_fwd." + side),
                lag = new float[list.Count], finger = new int[list.Count], curl = new Vector3[list.Count]
            };
            for (int i = 0; i < list.Count; i++)
            {
                string n = list[i].name; // "finger2-3.R"
                bool finger = n.StartsWith("finger");
                arm.finger[i] = finger ? n[6] - '1' : -1;
                arm.lag[i] = finger ? 0.45f + 0.09f * arm.finger[i] + 0.06f * (n[8] - '1') : n.StartsWith("wrist") ? 0.3f : 0f;
            }
            return arm;
        }

        /// <summary>
        /// The axis each finger closes about, read from the poses themselves: how its bones turn from an open hand to a fist round something.
        /// </summary>
        void FindCurls(Arm a, string open, string closed)
        {
            Pose p = _poses[open], q = _poses[closed];
            for (int i = 0; i < a.bones.Length; i++)
            {
                if (a.finger[i] < 0) continue;
                (Quaternion.Inverse(p.rot[i]) * q.rot[i]).ToAngleAxis(out float deg, out Vector3 axis);
                if (deg > 180f) { deg = 360f - deg; axis = -axis; }
                a.curl[i] = deg > 4f ? axis : Vector3.zero; // hardly moves between the two: leave it be
            }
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

        /// <summary>
        /// The arm between two named poses. The wrist and each finger, from the thumb out, follow the forearm a little later,
        /// so a hand closes and opens instead of changing shape all at once.
        /// </summary>
        void Between(Arm a, string from, string to, float k, float late)
        {
            Pose p = _poses[from], q = _poses[to];
            for (int i = 0; i < a.bones.Length; i++)
            {
                float t = Mathf.LerpUnclamped(k, late, a.lag[i]);
                a.pos[i] = Vector3.LerpUnclamped(p.pos[i], q.pos[i], t);
                a.rot[i] = Quaternion.SlerpUnclamped(p.rot[i], q.rot[i], t);
            }
        }

        /// <summary>The living hand: every finger gives and takes a degree or two in its own time, more when afraid or moving.</summary>
        void Fingers(Arm a, float t, float amount, float grip)
        {
            for (int i = 0; i < a.bones.Length; i++)
            {
                if (a.finger[i] < 0) continue;
                float f = a.finger[i], own = Mathf.PerlinNoise(t * 0.55f + f * 7.3f, 3.1f + f) - 0.5f;
                a.rot[i] *= Quaternion.AngleAxis(own * 5f * amount + grip * (1f - 0.12f * f), a.curl[i]);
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

            // --- Mouse sway: the arms hang back from the view, then catch up and pass it a little.
            Vector2 look = GameState.InputBlocked ? Vector2.zero : InputReader.Look * 0.0025f * PlayerSettingsData.Current.mouseSensitivity;
            float h = Mathf.Min(dt, 0.033f);
            _swayVel += ((Vector2.ClampMagnitude(-look, 0.045f) - _sway) * 95f - _swayVel * 13f) * h;
            _sway += _swayVel * h;

            // --- Walking: hands trace a flat figure of eight, low as each foot lands; it grows and dies away with the pace.
            Vector3 vel = _player != null ? _player.Velocity : Vector3.zero;
            float stride = _walk != null ? _walk.Stride : 0f, pace = _walk != null ? _walk.Pace : 0f, run = _walk != null ? _walk.Run01 : 0f;
            float bobAmp = Mathf.SmoothStep(0f, 1f, pace / 3.2f) * (1f + 0.8f * run);
            Vector3 Step(float late) => new Vector3(Mathf.Sin(stride - late) * 0.013f,
                                                    (Mathf.Cos(2f * (stride - late)) - 0.35f * Mathf.Sin(4f * (stride - late)) * run) * 0.007f - 0.006f,
                                                    Mathf.Sin(stride - late) * 0.010f * (0.4f + run)) * bobAmp;
            Vector3 bob = Step(0f);

            // The arms trail behind a start and swing on through a stop.
            Vector3 local = transform.InverseTransformDirection(vel);
            Vector3 lagTo = Vector3.ClampMagnitude(new Vector3(-local.x, 0f, -local.z) * 0.006f, 0.03f);
            _driftVel += ((lagTo - _drift) * 60f - _driftVel * 9f) * h;
            _drift += _driftVel * h;

            // --- Breathing and fear.
            float breath = t * (1.3f + threat * 1.5f);
            float breathe = (Mathf.Sin(breath) + 0.25f * Mathf.Sin(2f * breath + 0.6f)) * (0.004f + threat * 0.006f);
            Vector3 tremble = new Vector3(Mathf.PerlinNoise(t * 9f, 1f) - 0.5f, Mathf.PerlinNoise(1f, t * 9f) - 0.5f, 0f) * (0.008f * threat);
            float hurt = _health != null ? _health.HurtFlash : 0f;

            Vector3 common = new Vector3(_sway.x, _sway.y + breathe, 0f) + _drift + tremble
                           + Vector3.down * (Mathf.SmoothStep(0f, 1f, _hidden) * 0.3f + Mathf.SmoothStep(0f, 1f, _dead) * 0.5f + hurt * 0.04f);
            float alive = (1f + 1.6f * threat + 0.8f * bobAmp) * (1f - _dead);

            // --- Left hand: lantern held steady-ish, lifted slightly while singing to light the face.
            bool up = _perform > 0.02f && performing;
            float kl = _raiseL.To(up ? 1f : 0f, 1.35f, 0.72f, dt);
            Between(_left, "L_Lantern", "L_Raise", kl, kl - _raiseL.v * 0.09f);
            Fingers(_left, t, alive * 0.8f, 1.2f * threat);
            Vector3 stepL = Step(0.35f);
            Apply(_left, common * 0.8f + new Vector3(-stepL.x, stepL.y, -stepL.z) * 0.8f,
                  Quaternion.Euler(_sway.y * 200f + stepL.y * 160f, _sway.x * 150f, -_sway.x * 60f + stepL.x * 90f));

            // --- Right hand: the grip of what it holds, raised while singing.
            string rest = _held == "w_sadafa" ? "R_Stick" : _held == "w_tar" ? "R_Drum" : "R_Open";
            string sing = _held == "w_sadafa" ? "R_StickSing" : _held == "w_tar" ? "R_DrumSing" : "R_Call"; // a hand cupped to the mouth carries the Word
            float kr = _raiseR.To(up ? 1f : 0f, 1.55f, 0.70f, dt);
            Between(_right, rest, sing, kr, kr - _raiseR.v * 0.09f);
            // A frame drum is struck: the hand falls fast and is lifted slowly.
            float hit = Mathf.Repeat(t * 2.2f, 1f), beat = _held == "w_tar" ? Mathf.Pow(1f - hit, 2.2f) * Mathf.SmoothStep(0f, 1f, hit / 0.12f) * _perform * (0.35f + voice) : 0f;
            _strikeVel += ((_punch * (_lastWasSuccess ? 1f : -0.6f) - _strike) * 260f - _strikeVel * 20f) * h;
            _strike += _strikeVel * h;
            float strike = _strike, lower = Mathf.SmoothStep(0f, 1f, _lower), away = 1f - Mathf.SmoothStep(0f, 1f, _switch);
            Fingers(_right, t + 40f, alive * (_held == "" ? 1.6f : 0.6f), 1.5f * threat + 3f * Mathf.Max(0f, strike));
            Apply(_right, common + bob + new Vector3(0.03f * away, -0.06f * lower - 0.35f * away + 0.012f * beat, 0.09f * Mathf.Max(0f, strike) - 0.03f * Mathf.Max(0f, -strike)),
                  Quaternion.Euler(-12f * strike + 10f * lower + 22f * away - 6f * beat + _sway.y * 220f + bob.y * 160f, _sway.x * 160f, -_sway.x * 70f + bob.x * 90f));

            Vector3 along = _right.up.position - _right.grip.position, ahead = _right.fwd.position - _right.grip.position;
            _propR.SetPositionAndRotation(_right.grip.position, Quaternion.LookRotation(ahead, along));

            // --- The lantern hangs from the fingers and swings behind every movement.
            Vector2 pull = new Vector2(_sway.x * 700f - stepL.x * 420f, _sway.y * 500f + _drift.z * -260f + stepL.z * 260f + Mathf.Clamp01(pace) * 3f);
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
