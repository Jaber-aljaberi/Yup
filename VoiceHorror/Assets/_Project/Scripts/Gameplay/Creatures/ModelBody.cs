using UnityEngine;
using VoiceHorror.Audio;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// Drives a sculpted character (FBX with legacy clips: Idle, Listen, Walk, Run, Attack, Stagger, Death, Wail)
    /// from the brain's state, and turns the head toward whatever it last heard. A creature that starts
    /// dormant can use a second, kneeling model that is swapped for the standing one as it wakes.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public sealed class ModelBody : MonoBehaviour, ICreatureVisual
    {
        [Tooltip("Standing model (instance of the FBX, child of this object).")]
        public Transform model;
        [Tooltip("Optional kneeling model shown while dormant.")]
        public Transform kneelModel;
        [Tooltip("Ground speed, in m/s, at which the Walk / Run clips do not slide.")]
        public float walkClipSpeed = 0.86f;
        public float runClipSpeed = 3.5f;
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
        float _speed, _lock, _headYaw, _stepPhase;
        bool _dead;
        AudioSource _steps;

        void Awake()
        {
            _brain = GetComponent<CreatureBrain>();
            _stand = new ClipPlayer(model);
            _kneel = new ClipPlayer(kneelModel);
            _lastPos = transform.position;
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

        // ------------------------------------------------------------ Events from the brain

        public void Flinch(float amount01)
        {
            if (_dead) return;
            Active.Play("Stagger", 0.08f, 1.2f, 0f, true);
            _lock = 0.35f;
        }

        public void Strike()
        {
            if (_dead) return;
            Active.Play("Attack", 0.08f, 1.15f, 0f, true);
            _lock = 0.8f;
        }

        public void Dissolve()
        {
            if (_dead) return;
            _dead = true;
            Active.Play("Death", 0.12f, 1f, 0f, true);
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
            _speed = Mathf.Lerp(_speed, raw > 20f ? 0f : raw, 1f - Mathf.Exp(-dt * 10f));

            var pose = PoseNow();
            if (pose == CreatureBody.Pose.Dead) { Dissolve(); return; }
            if (_dead) return;
            if (kneelModel != null)
            {
                bool kneel = pose == CreatureBody.Pose.Dormant || pose == CreatureBody.Pose.Waking;
                if (kneel != kneelModel.gameObject.activeSelf) ShowKneeling(kneel);
            }
            _pose = pose;
            _lock -= dt;
            if (_lock > 0f) return;

            switch (pose)
            {
                case CreatureBody.Pose.Dormant: Active.Play("Idle", 0.4f); break;
                case CreatureBody.Pose.Waking: Active.Play("Listen", 0.15f); break;
                case CreatureBody.Pose.Stagger: Active.Play("Stagger", 0.1f); break;
                case CreatureBody.Pose.Wail: Active.Play("Wail", 0.2f); break;
                default: Locomotion(pose); break;
            }
        }

        void Locomotion(CreatureBody.Pose pose)
        {
            bool fast = pose == CreatureBody.Pose.Hunt || pose == CreatureBody.Pose.Flee;
            if (!mobile || _speed < 0.15f)
            {
                Active.Play(pose == CreatureBody.Pose.Idle ? "Idle" : "Listen", 0.3f);
                return;
            }
            bool run = fast && _speed > walkClipSpeed * 1.6f;
            float rate = Mathf.Clamp(_speed / (run ? runClipSpeed : walkClipSpeed), 0.5f, 2.4f);
            Active.Play(run ? "Run" : "Walk", 0.22f, rate);

            // Two steps per cycle.
            float phase = Active.NormalizedTime * 2f;
            if (Mathf.FloorToInt(phase) != Mathf.FloorToInt(_stepPhase) && _steps != null)
            {
                _steps.pitch = Random.Range(0.75f, 1f) * (run ? 1.1f : 0.9f);
                _steps.volume = footstepVolume * (run ? 1f : 0.55f);
                _steps.Play();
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
            bool attentive = _pose != CreatureBody.Pose.Dormant && _pose != CreatureBody.Pose.Stagger;
            float yaw = attentive && to.sqrMagnitude > 0.04f ? Mathf.Clamp(Vector3.SignedAngle(transform.forward, to, Vector3.up), -headTurnLimit, headTurnLimit) : 0f;
            _headYaw = Mathf.Lerp(_headYaw, yaw, 1f - Mathf.Exp(-Time.deltaTime * 5f));
            player.TurnHead(_headYaw);
        }
    }

    /// <summary>Thin wrapper over a legacy Animation component: play by short name, turn the head afterwards.</summary>
    public sealed class ClipPlayer
    {
        /// <summary>Degrees. Any farther and the shemagh, which lies on the shoulders, tears at the neck.</summary>
        public const float MaxTurn = 42f;

        readonly Animation _anim;
        readonly Transform _neck;
        public readonly Transform Head;
        string _current;

        public ClipPlayer(Transform root)
        {
            if (root == null) return;
            _anim = root.GetComponentInChildren<Animation>(true);
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (t.name == "head") Head = t;
                else if (t.name == "neck01") _neck = t;
            }
        }

        public bool Has(string clip) => _anim != null && _anim[clip] != null;
        public float NormalizedTime => _anim != null && _current != null && _anim[_current] != null ? _anim[_current].normalizedTime : 0f;

        public void Play(string clip, float fade = 0.25f, float speed = 1f, float startAt = 0f, bool restart = false)
        {
            if (!Has(clip)) return;
            var st = _anim[clip];
            st.speed = speed;
            if (_current == clip && !restart) return;
            if (restart || startAt > 0f) st.normalizedTime = startAt;
            _current = clip;
            if (fade <= 0f) _anim.Play(clip); else _anim.CrossFade(clip, fade);
        }

        /// <summary>
        /// Call every LateUpdate, after the clip has posed the bones. When the clip did not write this frame
        /// (culled off screen, finished) last frame's turn is taken off first, so it never accumulates.
        /// </summary>
        public void TurnHead(float yaw, float pitch = 0f, float weight = 1f)
        {
            yaw = Mathf.Clamp(yaw, -MaxTurn, MaxTurn);
            Turn(_neck, ref _neckBase, ref _neckSet, yaw * 0.5f * weight, 0f);
            Turn(Head, ref _headBase, ref _headSet, yaw * 0.5f * weight, pitch * weight);
        }

        Quaternion _neckBase, _neckSet, _headBase, _headSet;

        static void Turn(Transform bone, ref Quaternion rest, ref Quaternion written, float yaw, float pitch)
        {
            if (bone == null) return;
            if (bone.localRotation.Equals(written)) bone.localRotation = rest;
            else rest = bone.localRotation;
            if (Mathf.Abs(yaw) + Mathf.Abs(pitch) > 0.05f)
                bone.rotation = Quaternion.AngleAxis(yaw, Vector3.up) * Quaternion.AngleAxis(pitch, bone.right) * bone.rotation;
            written = bone.localRotation;
        }
    }
}
