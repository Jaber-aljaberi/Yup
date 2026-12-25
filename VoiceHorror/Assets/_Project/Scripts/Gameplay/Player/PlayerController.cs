using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Persistence;

namespace VoiceHorror.Gameplay.Player
{
    /// <summary>First-person movement (CharacterController), look, crouch and sprint footsteps.</summary>
    [RequireComponent(typeof(CharacterController))]
    public sealed class PlayerController : MonoBehaviour
    {
        public static PlayerController Instance { get; private set; }

        public Transform cameraPivot;
        public float standHeight = 1.75f;
        public float crouchHeight = 1.0f;
        public float eyeOffset = 0.1f;
        public float gravity = 18f;

        public bool IsCrouching { get; private set; }
        public bool IsSprinting { get; private set; }
        public bool IsHidden => CurrentHidingSpot != null;
        public HidingSpot CurrentHidingSpot { get; set; }
        public Vector3 Velocity { get; private set; }
        /// <summary>Above 0 while wading: ordinary and running steps are heard this far.</summary>
        public float WadeWalkRadius { get; set; }
        public float WadeSprintRadius { get; set; }
        public bool Wading => WadeWalkRadius > 0f;

        CharacterController _cc;
        float _pitch;
        float _yVel, _heightVel;
        Vector3 _walk, _walkVel;
        float _stepTimer;
        AudioSource _stepSource;

        void Awake()
        {
            Instance = this;
            GameState.CursorLockAllowed = true;
            _cc = GetComponent<CharacterController>();
            if (cameraPivot == null && Camera.main != null) cameraPivot = Camera.main.transform;
            _stepSource = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Step, false, 0.35f, 0f);
            if (GetComponent<Feel.PlayerFeel>() == null) gameObject.AddComponent<Feel.PlayerFeel>();
        }

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
            GameState.CursorLockAllowed = false;
            GameState.ApplyCursor();
        }

        void Start() => GameState.ApplyCursor();

        PlayerHealth _health;

        void Update()
        {
            if (GameState.Paused) return;
            if (_health == null) _health = GetComponent<PlayerHealth>();
            if (_health != null && !_health.IsAlive) { Velocity = Vector3.zero; return; }
            bool blocked = GameState.InputBlocked || IsHidden;
            var b = GameConfig.Balance;

            if (!GameState.InputBlocked)
            {
                float sens = b.mouseSensitivity * PlayerSettingsData.Current.mouseSensitivity;
                Vector2 look = InputReader.Look * sens + InputReader.PadLook * (165f * PlayerSettingsData.Current.padSensitivity * Time.deltaTime);
                if (PlayerSettingsData.Current.invertY) look.y = -look.y;
                transform.Rotate(0f, look.x, 0f, Space.Self);
                _pitch = Mathf.Clamp(_pitch - look.y, -85f, 85f);
                if (cameraPivot != null) cameraPivot.localRotation = Quaternion.Euler(_pitch, 0f, 0f);
            }

            if (IsHidden) { Velocity = _walk = _walkVel = Vector3.zero; return; }

            bool wantCrouch = !blocked && InputReader.IsHeld(InputReader.Action.Crouch);
            if (wantCrouch != IsCrouching && (wantCrouch || CanStandUp())) IsCrouching = wantCrouch;
            float targetHeight = IsCrouching ? crouchHeight : standHeight;
            _cc.height = Mathf.SmoothDamp(_cc.height, targetHeight, ref _heightVel, 0.13f);
            if (Mathf.Abs(_cc.height - targetHeight) < 0.004f) _cc.height = targetHeight;
            _cc.center = new Vector3(0f, _cc.height / 2f, 0f);
            if (cameraPivot != null)
                cameraPivot.localPosition = new Vector3(0f, _cc.height - eyeOffset, 0f);

            Vector2 move = blocked ? Vector2.zero : InputReader.Move;
            IsSprinting = !IsCrouching && !blocked && InputReader.IsHeld(InputReader.Action.Sprint) && move.y > 0.1f;
            float speed = IsCrouching ? b.crouchSpeed : IsSprinting ? b.sprintSpeed : b.walkSpeed;

            Vector3 wish = (transform.right * move.x + transform.forward * move.y) * speed;
            // Legs take a moment to start and to stop; short enough that the keys still answer at once.
            _walk = Vector3.SmoothDamp(_walk, wish, ref _walkVel, 0.07f);
            if (_cc.isGrounded && _yVel < 0f) _yVel = -2f;
            _yVel -= gravity * Time.deltaTime;
            Vector3 vel = _walk + Vector3.up * _yVel;
            _cc.Move(vel * Time.deltaTime);
            Velocity = _walk;

            UpdateFootsteps(wish.magnitude);
        }

        bool CanStandUp()
        {
            Vector3 bottom = transform.position + Vector3.up * (_cc.radius + 0.05f);
            Vector3 top = transform.position + Vector3.up * (standHeight - _cc.radius);
            return !Physics.CheckCapsule(bottom, top, _cc.radius * 0.9f, ~0, QueryTriggerInteraction.Ignore)
                   || _cc.height >= standHeight - 0.01f;
        }

        /// <summary>Muznah's wool round the sandals: how far a step carries, against the bare ones.</summary>
        public const float WoolSoles = 0.6f;
        /// <summary>One footstep was just taken.</summary>
        public event System.Action Stepped;
        /// <summary>Rock underfoot (no moon reaches here); everywhere else is sand.</summary>
        public bool OnStone { get { var z = World.ZoneMood.At(transform.position); return z != null && z.moon <= 0.01f; } }

        void UpdateFootsteps(float speed)
        {
            if (speed < 0.2f || !_cc.isGrounded) { _stepTimer = 0f; return; }
            float interval = IsSprinting ? 0.34f : IsCrouching ? 0.75f : 0.52f;
            _stepTimer += Time.deltaTime;
            if (_stepTimer < interval) return;
            _stepTimer = 0f;
            _stepSource.clip = ProceduralAudio.StepOn(OnStone);
            _stepSource.pitch = Random.Range(0.85f, 1.1f);
            _stepSource.volume = IsSprinting ? 0.5f : IsCrouching ? 0.08f : 0.2f;
            _stepSource.Play();
            Stepped?.Invoke();
            float heard = IsSprinting ? Mathf.Max(GameConfig.Balance.sprintFootstepRadius, WadeSprintRadius) : IsCrouching ? 0f : WadeWalkRadius;
            if (Persistence.StoryProgress.Placed(Persistence.StoryProgress.Swaddle)) { heard *= WoolSoles; _stepSource.volume *= 0.7f; }
            if (heard > 0f)
            {
                NoiseSystem.Emit(new NoiseEvent
                {
                    position = transform.position,
                    target = transform.position,
                    radius = heard,
                    loudness01 = 0.3f,
                    time = Time.time,
                    source = NoiseSource.PlayerFootsteps,
                });
            }
        }

        public void TeleportTo(Vector3 position, Quaternion rotation)
        {
            _cc.enabled = false;
            transform.SetPositionAndRotation(position, rotation);
            _cc.enabled = true;
            _yVel = 0f;
            _walk = _walkVel = Vector3.zero;
        }
    }
}
