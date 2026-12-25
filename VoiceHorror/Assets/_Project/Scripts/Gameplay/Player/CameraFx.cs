using UnityEngine;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Persistence;

namespace VoiceHorror.Gameplay.Player
{
    /// <summary>
    /// Camera layer under the player's head pivot: walk bob, fear tremor (threat), hit kicks,
    /// a narrowed focus while singing, shakes and punches (asked for through <see cref="Feel.Juice"/>), and the fall to the ground on death.
    /// </summary>
    [DefaultExecutionOrder(140)]
    public sealed class CameraFx : MonoBehaviour
    {
        public float baseFov = 70f;
        public float performFov = 62f;
        public float bobAmount = 0.035f;
        [Header("Shake at full trauma")]
        public float shakeDegrees = 5.5f;
        public float shakeMetres = 0.055f;
        public float shakeHz = 13f;
        [Tooltip("Trauma lost per second.")]
        public float shakeFade = 1.5f;

        public static CameraFx Instance { get; private set; }
        /// <summary>0..1: how shaken the view is right now.</summary>
        public float Trauma { get; private set; }

        /// <summary>Set again every frame by whatever keeps the ground trembling (the wall coming).</summary>
        public float Rumble { get; set; }

        public void AddTrauma(float amount) => Trauma = Mathf.Clamp01(Trauma + amount);
        public void Punch(float degrees) => _punchVel += degrees * 18f;

        /// <summary>The walk as the body feels it, shared with the hands: radians, two steps a turn, a foot landing at a quarter and at three quarters.</summary>
        public float Stride { get; private set; }
        public float Pace { get; private set; }
        public float Run01 { get; private set; }

        Camera _cam;
        PlayerController _player;
        PlayerHealth _health;
        WeaponController _weapons;
        float _paceVel, _runVel, _low, _lowVel, _offBeat, _kickPitch, _kickRoll, _deathT = -1f, _fovVel;
        float _fov, _punch, _punchVel, _rumble;

        void Awake()
        {
            Instance = this;
            _fov = baseFov;
        }

        void Start()
        {
            _cam = GetComponent<Camera>();
            _player = GetComponentInParent<PlayerController>();
            _health = GetComponentInParent<PlayerHealth>();
            _weapons = GetComponentInParent<WeaponController>();
            if (_player != null) _player.Stepped += OnStep;
            if (_health != null)
            {
                _health.Damaged += amount =>
                {
                    _kickPitch -= Mathf.Clamp(amount * 0.25f, 3f, 12f);
                    // Thrown to the side away from the blow.
                    Vector3 from = transform.InverseTransformPoint(_health.HitFrom);
                    float side = Mathf.Abs(from.x) > 0.25f ? Mathf.Sign(from.x) : Random.value < 0.5f ? -1f : 1f;
                    _kickRoll += side * Mathf.Clamp(amount * 0.3f, 4f, 14f);
                };
                _health.Died += () => _deathT = 0f;
            }
        }

        void OnDestroy()
        {
            if (_player != null) _player.Stepped -= OnStep;
            if (Instance == this) Instance = null;
            InputReader.Rumble(0f);
        }

        void Update() => GameState.ApplyTime();

        void OnStep() => _offBeat = Mathf.Repeat(Mathf.PI * 0.5f - Stride + Mathf.PI * 0.5f, Mathf.PI) - Mathf.PI * 0.5f;

        void LateUpdate()
        {
            float dt = Time.unscaledDeltaTime;
            if (_deathT >= 0f)
            {
                // Collapse: drop to the floor and roll onto the side.
                _deathT += dt;
                InputReader.Rumble(0f);
                float f = Mathf.SmoothStep(0f, 1f, _deathT / 1.1f);
                float eye = _player != null ? _player.standHeight - _player.eyeOffset : 1.6f;
                transform.localPosition = new Vector3(0.1f * f, -(eye - 0.15f) * f, 0.15f * f);
                transform.localRotation = Quaternion.Euler(-15f * f, 10f * f, 72f * f);
                return;
            }
            if (Time.timeScale <= 0f) { InputReader.Rumble(0f); return; }
            dt = Time.deltaTime;

            Pace = Mathf.SmoothDamp(Pace, _player != null ? _player.Velocity.magnitude : 0f, ref _paceVel, 0.12f);
            Run01 = Mathf.SmoothDamp(Run01, _player != null && _player.IsSprinting && Pace > 1f ? 1f : 0f, ref _runVel, 0.18f);
            _low = Mathf.SmoothDamp(_low, _player != null && _player.IsCrouching ? 1f : 0f, ref _lowVel, 0.15f);
            float catchUp = _offBeat * (1f - Mathf.Exp(-dt * 6f)); // drawn onto the footsteps that are heard
            _offBeat -= catchUp;
            Stride = Mathf.Repeat(Stride + dt * Pace * Mathf.Lerp(Mathf.Lerp(2.32f, 2.0f, Run01), 3f, _low) + catchUp, Mathf.PI * 2f);
            // Sinks as each foot lands and rises over it, without a corner anywhere in the curve.
            float amp = bobAmount * Mathf.SmoothStep(0f, 1f, Pace / 3.6f) * Mathf.Lerp(1f + 0.5f * Run01, 0.5f, _low);
            Vector3 bob = new Vector3(Mathf.Sin(Stride) * 0.5f, (Mathf.Cos(2f * Stride) - 1f) * 0.5f, 0f) * amp;

            float threat = ThreatMeter.Instance != null ? ThreatMeter.Instance.Threat01 : 0f;
            float fear = Mathf.Clamp01((threat - 0.45f) / 0.55f);
            float t = Time.time;
            float shakePitch = (Mathf.PerlinNoise(t * 7f, 0.1f) - 0.5f) * 1.6f * fear;
            float shakeYaw = (Mathf.PerlinNoise(0.7f, t * 7f) - 0.5f) * 1.6f * fear;

            _kickPitch = Mathf.Lerp(_kickPitch, 0f, 1f - Mathf.Exp(-dt * 7f));
            _kickRoll = Mathf.Lerp(_kickRoll, 0f, 1f - Mathf.Exp(-dt * 5f));

            // Real time: the view goes on shaking through a held moment, which is what makes it hit.
            float real = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            Trauma = Mathf.MoveTowards(Trauma, 0f, real * shakeFade);
            _rumble = Mathf.MoveTowards(_rumble, Rumble, real * 1.5f);
            Rumble = 0f;
            float shake = Mathf.Max(Trauma * Trauma, _rumble * _rumble) * PlayerSettingsData.Current.screenShake;
            float s = Time.unscaledTime * shakeHz;
            InputReader.Rumble(shake);
            Vector3 turn = Vector3.zero, move = Vector3.zero;
            if (shake > 0.0001f)
            {
                turn = new Vector3(Wave(s, 1f), Wave(s, 2f) * 0.8f, Wave(s, 3f) * 0.9f) * (shakeDegrees * shake);
                move = new Vector3(Wave(s, 4f), Wave(s, 5f), 0f) * (shakeMetres * shake);
            }

            transform.localPosition = bob + move;
            transform.localRotation = Quaternion.Euler(shakePitch + _kickPitch + turn.x, shakeYaw + turn.y, Mathf.Sin(Stride - 0.3f) * amp * 14f + _kickRoll + turn.z);

            _punchVel += (-_punch * 210f - _punchVel * 21f) * real;
            _punch += _punchVel * real;

            if (_cam != null)
            {
                bool performing = _weapons != null && _weapons.Current == WeaponController.Phase.Performing;
                float wide = PlayerSettingsData.Current.fieldOfView;
                _fov = Mathf.SmoothDamp(_fov, performing ? wide - (baseFov - performFov) : wide + 3f * Run01, ref _fovVel, 0.35f);
                _cam.fieldOfView = _fov + Mathf.Clamp(_punch, -8f, 8f) * PlayerSettingsData.Current.screenShake;
            }
        }

        static float Wave(float t, float lane) => Mathf.PerlinNoise(t, lane * 17.3f) * 2f - 1f;
    }
}
