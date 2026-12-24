using UnityEngine;
using VoiceHorror.Audio;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// Drives a sculpted character (FBX with legacy clips: Idle, Listen, Walk, Run, Attack, Stagger, Death, Wail)
    /// from the brain's state, and turns the head toward whatever it last heard. A creature that starts
    /// dormant can use a second, kneeling model; as it wakes the standing one takes over in the same pose and gets up (Rise).
    /// The body follows the navigation with weight: strides match the ground covered, it steps round when it turns on the
    /// spot, leans into speed and bends, and never snaps to a new heading.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public sealed class ModelBody : MonoBehaviour, ICreatureVisual
    {
        [Tooltip("Standing model (instance of the FBX, child of this object).")]
        public Transform model;
        [Tooltip("Optional kneeling model shown while dormant.")]
        public Transform kneelModel;
        [Tooltip("Ground speed, in m/s, at which the Walk / Run clips do not slide.")]
        public float walkClipSpeed = 0.87f;
        public float runClipSpeed = 3.52f;
        [Tooltip("Whether half-way between walk and run is a jog. Off when the run is on all fours.")]
        public bool mixGaits = true;
        public float headTurnLimit = ClipPlayer.MaxTurn;
        public float footstepVolume = 0.5f;
        [Tooltip("Mobile creatures switch between Walk and Run; others only use poses.")]
        public bool mobile = true;

        public bool externalControl;
        public CreatureBody.Pose externalPose = CreatureBody.Pose.Idle;
        public Vector3 externalLookTarget;

        public bool ExternalControl { get => externalControl; set => externalControl = value; }
        public CreatureBody.Pose ExternalPose { get => externalPose; set => externalPose = value; }
        public Vector3 ExternalLookTarget { get => externalLookTarget; set => externalLookTarget = value; }

        CreatureBrain _brain;
        ClipPlayer _stand, _kneel;
        CreatureBody.Pose _pose;
        Vector3 _lastPos;
        float _speed, _lock, _headYaw, _headVel, _stepPhase;
        float _move, _moveVel, _run, _runVel, _visYaw, _yawVel, _pace, _paceVel, _leanF, _leanFVel, _leanR, _leanRVel, _wakeT;
        bool _fast;
        Quaternion _modelRest;
        bool _dead;
        AudioSource _steps;

        void Awake()
        {
            _brain = GetComponent<CreatureBrain>();
            _stand = new ClipPlayer(model, 0.25f);
            if (model != null) _modelRest = model.localRotation;
            _kneel = new ClipPlayer(kneelModel);
            ClothSway.On(model);
            ClothSway.On(kneelModel);
            _lastPos = transform.position;
            _visYaw = transform.eulerAngles.y;
            _steps = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Step, false, footstepVolume, 1f, 18f);
        }

        void Start() => ShowKneeling(kneelModel != null && _brain != null && _brain.startDormant);

        void ShowKneeling(bool kneel)
        {
            if (kneelModel == null) return;
            kneelModel.gameObject.SetActive(kneel);
            if (model != null) model.gameObject.SetActive(!kneel);
            (kneel ? _kneel : _stand).Play("Idle", 0f, 1f, Random.value);
        }

        /// <summary>How long the kneeling model holds its breath before the standing one takes its place.</summary>
        const float RiseAfter = 0.5f;

        void StandUp()
        {
            ShowKneeling(false);
            if (!_stand.Has("Rise")) return;
            float time = _brain != null && _brain.Current == CreatureBrain.State.Waking ? Mathf.Max(0.8f, _brain.wakeDuration - RiseAfter) : 1f;
            _stand.Play("Rise", 0f, _stand.Length("Rise") / time, 0f, true);
            _lock = time - 0.12f;
        }

        // ------------------------------------------------------------ Events from the brain

        public void Flinch(float amount01)
        {
            if (_dead) return;
            // Hit while running, only the body above the hips gives; the legs keep their stride.
            if (_speed > 0.6f && (_brain == null || _brain.Current != CreatureBrain.State.Stagger)) { Active.PlayOver("Stagger", 1.2f); return; }
            Active.Play("Stagger", 0.09f, 1.1f, 0f, true);
            _lock = 0.45f;
        }

        public void Strike()
        {
            if (_dead) return;
            if (_speed > 0.6f) { Active.PlayOver("Attack", 1.1f); return; }
            Active.Play("Attack", 0.09f, 1.1f, 0f, true);
            _lock = 0.72f;
        }

        public void Dissolve()
        {
            if (_dead) return;
            _dead = true;
            Active.Play("Death", 0.18f, 1f, 0f, true);
        }

        public void Revive()
        {
            _dead = false;
            _lock = 0f;
            Active.Play("Idle", 0f, 1f, 0f, true);
        }

        ClipPlayer Active => kneelModel != null && kneelModel.gameObject.activeSelf ? _kneel : _stand;

        CreatureBody.Pose PoseNow()
        {
            if (externalControl || _brain == null) return externalPose;
            switch (_brain.Current)
            {
                case CreatureBrain.State.Investigate:
                case CreatureBrain.State.Search: return CreatureBody.Pose.Listen;
                case CreatureBrain.State.Hunt: return CreatureBody.Pose.Hunt;
                case CreatureBrain.State.Stagger: return CreatureBody.Pose.Stagger;
                case CreatureBrain.State.Flee: return CreatureBody.Pose.Flee;
                case CreatureBrain.State.Wail: return CreatureBody.Pose.Wail;
                case CreatureBrain.State.Dead: return CreatureBody.Pose.Dead;
                case CreatureBrain.State.Dormant: return CreatureBody.Pose.Dormant;
                case CreatureBrain.State.Waking: return CreatureBody.Pose.Waking;
                default: return CreatureBody.Pose.Idle;
            }
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            Vector3 d = transform.position - _lastPos;
            _lastPos = transform.position;
            d.y = 0f;
            float raw = d.magnitude / dt;
            bool jumped = raw > 20f;
            float before = _speed;
            _speed = Mathf.Lerp(_speed, jumped ? 0f : raw, 1f - Mathf.Exp(-dt * 10f));
            Carry(dt, jumped, (_speed - before) / dt);

            var pose = PoseNow();
            if (pose == CreatureBody.Pose.Dead) { Dissolve(); return; }
            if (_dead) return;
            _wakeT = pose == CreatureBody.Pose.Waking ? _wakeT + dt : 0f;
            if (kneelModel != null)
            {
                bool kneel = pose == CreatureBody.Pose.Dormant || (pose == CreatureBody.Pose.Waking && _wakeT < RiseAfter && kneelModel.gameObject.activeSelf);
                if (kneel != kneelModel.gameObject.activeSelf) { if (kneel) ShowKneeling(true); else StandUp(); }
            }
            _pose = pose;
            _lock -= dt;
            if (_lock > 0f) return;

            bool sitting = Active == _kneel;
            switch (pose)
            {
                case CreatureBody.Pose.Dormant: Active.Play("Idle", 0.6f); break;
                case CreatureBody.Pose.Waking when sitting: Active.Play("Listen", 0.12f); break;
                case CreatureBody.Pose.Stagger when !Active.IsOver("Stagger"): Active.Play("Stagger", 0.1f); break;
                case CreatureBody.Pose.Wail: Active.Play("Wail", 0.45f); break;
                default: Locomotion(pose, dt); break;
            }
        }

        /// <summary>The visible body lags a little behind the agent's heading and leans with its speed.</summary>
        void Carry(float dt, bool jumped, float accel)
        {
            if (!mobile || model == null) return;
            float yaw = transform.eulerAngles.y;
            if (jumped) { _visYaw = yaw; _yawVel = 0f; }
            _visYaw = Mathf.SmoothDampAngle(_visYaw, yaw, ref _yawVel, 0.13f, Mathf.Infinity, dt);
            float off = Mathf.Clamp(Mathf.DeltaAngle(yaw, _visYaw), -50f, 50f);
            _visYaw = yaw + off;
            bool up = !_dead && _lock <= 0f;
            _leanF = Mathf.SmoothDamp(_leanF, up ? Mathf.Clamp(accel * 0.9f, -5f, 6f) : 0f, ref _leanFVel, 0.18f, Mathf.Infinity, dt);
            _leanR = Mathf.SmoothDamp(_leanR, up ? Mathf.Clamp(-_yawVel * Mathf.Deg2Rad * _speed * 1.5f, -8f, 8f) : 0f, ref _leanRVel, 0.16f, Mathf.Infinity, dt);
            model.localRotation = Quaternion.Euler(0f, off, 0f) * Quaternion.Euler(_leanF, 0f, _leanR) * _modelRest;
        }

        void Locomotion(CreatureBody.Pose pose, float dt)
        {
            bool hunting = pose == CreatureBody.Pose.Hunt || pose == CreatureBody.Pose.Flee;
            float go = mobile ? _speed : 0f;
            // Turning on the spot is done with the feet too.
            if (mobile && go < walkClipSpeed * 0.4f) go = Mathf.Max(go, Mathf.Clamp01((Mathf.Abs(_yawVel) - 25f) / 90f) * walkClipSpeed * 0.5f);
            _pace = Mathf.SmoothDamp(_pace, go, ref _paceVel, 0.08f, Mathf.Infinity, dt);

            if (_pace > walkClipSpeed * (hunting ? 1.5f : 1.9f)) _fast = true;
            else if (_pace < walkClipSpeed * 1.25f) _fast = false;
            float run = mixGaits ? Mathf.InverseLerp(walkClipSpeed * 1.3f, runClipSpeed * 0.8f, _pace) : _fast ? 1f : 0f;
            _run = Mathf.SmoothDamp(_run, run, ref _runVel, mixGaits ? 0.12f : 0.18f, Mathf.Infinity, dt);
            // Slower than the walk, the stride gets shorter before it gets slower.
            _move = Mathf.SmoothDamp(_move, Mathf.Clamp01(_pace / (walkClipSpeed * 0.65f)), ref _moveVel, 0.10f, Mathf.Infinity, dt);
            float stride = Mathf.Lerp(walkClipSpeed * Active.Length("Walk"), runClipSpeed * Active.Length("Run"), _run) * Mathf.Max(0.3f, _move);
            float cycles = stride > 0.01f ? Mathf.Min(_pace / stride, 2.4f) : 0f;
            Active.Move(pose == CreatureBody.Pose.Idle ? "Idle" : "Listen", _move, _run, cycles, 0.28f);

            // Two steps per cycle, heard as each heel lands.
            float phase = Active.StepPhase * 2f;
            if (_move > 0.3f && Mathf.FloorToInt(phase) != Mathf.FloorToInt(_stepPhase) && _steps != null)
            {
                _steps.pitch = Random.Range(0.75f, 1f) * Mathf.Lerp(0.9f, 1.1f, _run);
                _steps.volume = footstepVolume * Mathf.Lerp(0.55f, 1f, _run) * _move;
                _steps.Play();
                if (hunting) Feel.Juice.ShakeAt(transform.position, 0.16f * _run, 9f);
            }
            _stepPhase = phase;
        }

        void LateUpdate()
        {
            // Blind: the whole head follows the sound, on top of whatever clip is playing.
            var player = Active;
            if (_dead || player.Head == null) return;
            Vector3 target = externalControl ? externalLookTarget : _brain != null && _brain.TimeSinceHeard < 12f ? _brain.LastHeardPosition : transform.position + transform.forward;
            Vector3 to = target - transform.position;
            to.y = 0f;
            Vector3 ahead = mobile ? Quaternion.Euler(0f, _visYaw, 0f) * Vector3.forward : transform.forward;
            bool attentive = _pose != CreatureBody.Pose.Dormant && _pose != CreatureBody.Pose.Stagger;
            float yaw = attentive && to.sqrMagnitude > 0.04f ? Mathf.Clamp(Vector3.SignedAngle(ahead, to, Vector3.up), -headTurnLimit, headTurnLimit) : 0f;
            _headYaw = Mathf.SmoothDamp(_headYaw, yaw, ref _headVel, 0.22f, 260f, Time.deltaTime);
            player.TurnHead(_headYaw);
        }
    }
}
