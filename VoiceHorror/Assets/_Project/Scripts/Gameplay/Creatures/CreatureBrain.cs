using System;
using UnityEngine;
using UnityEngine.AI;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// Spec §2.5. Creatures are blind: they act only on what they hear.
    /// Idle → Investigate(last heard position) → Hunt → Search → Idle, with Stagger on damage.
    /// Archetypes add: Hunter lunge/flee, Sentinel wail-alert, Heart summoning.
    /// </summary>
    public sealed class CreatureBrain : MonoBehaviour, INoiseListener, IDamageable
    {
        public enum State { Idle, Investigate, Hunt, Search, Stagger, Flee, Wail, Dead, Dormant, Waking }

        public CreatureDefinition definition;
        [Tooltip("Optional patrol points for Idle; otherwise wanders around its spawn.")]
        public Transform[] patrol;
        [Tooltip("Starts slumped against a wall. Whispers do not wake it; talking nearby does.")]
        public bool startDormant;
        [Tooltip("Loudness (0..1, 1 = Loud) needed to wake a dormant creature.")]
        public float wakeLoudness = 0.3f;
        public float wakeDuration = 1.6f;
        [Header("Story control")]
        [Tooltip("Story characters are never killed: at a tenth of their health they break away instead.")]
        public bool cannotDie;
        [Tooltip("Never attacks (somebody else is running this encounter).")]
        public bool harmless;
        public bool deaf;
        public bool lungeAllowed = true;
        public float speedScale = 1f;
        [Tooltip("A Heart calls others by itself. Off when an encounter decides who comes.")]
        public bool summons = true;

        public State Current { get; private set; } = State.Idle;
        public float Health { get; private set; }
        public float Health01 => definition != null && definition.maxHealth > 0 ? Health / definition.maxHealth : 0f;
        public bool IsAlive => Current != State.Dead;

        /// <summary>A song has hold of it: it stands and listens, and does nothing else until the song ends.</summary>
        public bool Held
        {
            get => _held;
            set
            {
                if (_held == value) return;
                _held = value;
                if (AgentReady) _agent.isStopped = value || StandsStill(Current);
            }
        }
        bool _held;

        /// <summary>0..1: how far a soft voice has slowed it. Above a little it no longer strikes.</summary>
        public float Soothed { get; set; }
        /// <summary>Sung to and gone home. It hears nothing for a while, unless you scream or hit it.</summary>
        public bool IsLulled => Time.time < _lulledUntil;
        float _lulledUntil;

        public Vector3 LastHeardPosition { get; private set; }
        public float HearingAccum { get; private set; }
        public float TimeSinceHeard => Time.time - _lastHeardTime;
        public bool IsMobile => definition != null && (definition.archetype == CreatureArchetype.Stalker || definition.archetype == CreatureArchetype.Hunter);
        public bool IsLunging => _lungeTimer > 0f;

        public Vector3 ListenerPosition => transform.position;
        public float HearingMultiplier => (definition != null ? definition.hearingMultiplier : 1f) * World.Checkpoint.Edge;

        public static event Action<CreatureBrain> AnyDied;
        public event Action<State> StateChanged;

        NavMeshAgent _agent;
        Vector3 _home;
        float _stateTimer;
        float _lastHeardTime = -100f;
        float _attackTimer;
        float _shutOut, _boredUntil;
        float _lungeTimer, _lungeCooldown;
        float _alertCooldown;
        float _wanderTimer;
        float _summonTimer = 6f;
        int _patrolIndex;
        readonly System.Collections.Generic.List<CreatureBrain> _summons = new System.Collections.Generic.List<CreatureBrain>();
        AudioSource _breath, _voice;
        Transform _player;
        PlayerHealth _playerHealth;
        bool _calm;

        void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
            if (definition == null) definition = ScriptableObject.CreateInstance<CreatureDefinition>();
            Health = definition.maxHealth;
            _home = transform.position;
            _breath = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Breath, true, 0.5f, 1f, 12f);
            _voice = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Wail, false, 1f, 0.85f, 80f);
        }

        void OnEnable() => NoiseSystem.Register(this);
        void OnDisable() => NoiseSystem.Unregister(this);

        void Start()
        {
            var pc = PlayerController.Instance != null ? PlayerController.Instance : FindFirstObjectByType<PlayerController>();
            if (pc != null) { _player = pc.transform; _playerHealth = pc.GetComponent<PlayerHealth>(); }
            _breath.time = UnityEngine.Random.Range(0f, 2.5f);
            _breath.Play();

            if (_agent != null)
            {
                if (IsMobile)
                {
                    // The NavMesh is baked at runtime in Awake; agents are enabled only once it exists.
                    if (NavMesh.SamplePosition(transform.position, out var hit, 4f, NavMesh.AllAreas))
                    {
                        transform.position = hit.position; // place first so enabling the agent finds the mesh
                        _agent.enabled = true;
                        _home = hit.position;
                    }
                    else Debug.LogWarning($"[Creature] {name} is not near the NavMesh.");
                    _agent.radius = definition.radius;
                    _agent.height = definition.height;
                    _agent.angularSpeed = 360f;
                    _agent.acceleration = 12f;
                    _agent.stoppingDistance = 0.4f;
                }
                else _agent.enabled = false;
            }
            SetState(startDormant ? State.Dormant : State.Idle);
        }

        bool AgentReady => _agent != null && _agent.enabled && _agent.isOnNavMesh;

        void SetState(State s)
        {
            if (Current == State.Dead) return;
            Cue(Current, s);
            Current = s;
            _stateTimer = 0f;
            _wanderTimer = 0f;
            if (AgentReady)
            {
                _agent.isStopped = _held || StandsStill(s);
                _agent.speed = SpeedFor(s);
            }
            StateChanged?.Invoke(s);
        }

        float _cueAt = -100f;

        /// <summary>It turned its head: heard near you, so a slip of the voice is known at once.</summary>
        void Cue(State from, State to)
        {
            if (to != State.Investigate || from != State.Idle || _player == null || Time.time - _cueAt < 6f) return;
            if (Vector3.Distance(transform.position, _player.position) > 26f) return;
            _cueAt = Time.time;
            Feel.Juice.Sound(NightAudio.Crack, transform.position + Vector3.up * 1.5f, 0.55f, 0.8f, 28f);
            Feel.Juice.Shake(0.1f);
        }

        static bool StandsStill(State s) => s == State.Stagger || s == State.Wail || s == State.Dormant || s == State.Waking;

        /// <summary>For an encounter that goes on from where it was left.</summary>
        public void SetHealth01(float k)
        {
            if (IsAlive) Health = definition.maxHealth * Mathf.Clamp(k, 0.01f, 1f);
        }

        float SpeedFor(State s) => BaseSpeed(s) * speedScale;

        float BaseSpeed(State s)
        {
            switch (s)
            {
                case State.Investigate: return definition.investigateSpeed;
                case State.Hunt: return definition.huntSpeed;
                case State.Flee: return definition.huntSpeed * 1.1f;
                case State.Search: return definition.investigateSpeed * 0.8f;
                default: return definition.wanderSpeed;
            }
        }

        // ------------------------------------------------------------ Hearing

        public void OnNoise(in NoiseEvent e, float effectiveRadius)
        {
            if (Current == State.Dead || _calm || deaf) return;
            if (Time.time < _boredUntil)
            {
                if (!IsLulled || e.radius <= GameConfig.Tuning.loudRadius * 1.5f) return;
                Wake();
            }

            if (Current == State.Waking) return;
            if (Current == State.Dormant)
            {
                bool loudEnough = e.loudness01 >= wakeLoudness || e.source == NoiseSource.CreatureAlert;
                if (!loudEnough) return;
                LastHeardPosition = e.source == NoiseSource.CreatureAlert ? e.target : e.position;
                _lastHeardTime = Time.time;
                SetState(State.Waking);
                return;
            }

            if (e.source == NoiseSource.CreatureAlert)
            {
                if (!IsMobile) return;
                if (Current == State.Idle || Current == State.Search)
                {
                    LastHeardPosition = e.target;
                    _lastHeardTime = Time.time;
                    SetState(State.Investigate);
                }
                return;
            }

            LastHeardPosition = e.position;
            _lastHeardTime = Time.time;
            HearingAccum += Time.deltaTime * (0.5f + e.loudness01);
            bool scream = e.radius > GameConfig.Tuning.loudRadius * 1.5f;

            switch (definition.archetype)
            {
                case CreatureArchetype.Sentinel:
                case CreatureArchetype.Heart:
                    if (Current == State.Idle && _alertCooldown <= 0f && (HearingAccum >= definition.huntConfirmSec * 0.5f || scream))
                        SetState(State.Wail);
                    return;
            }

            switch (Current)
            {
                case State.Idle:
                case State.Search:
                    SetState(scream ? State.Hunt : State.Investigate);
                    break;
                case State.Investigate:
                    if (scream || HearingAccum >= definition.huntConfirmSec) SetState(State.Hunt);
                    break;
            }
        }

        // ------------------------------------------------------------ Damage

        public void TakeDamage(float amount, Vector3 from, int tier, float staggerSec)
        {
            if (Current == State.Dead || _calm) return;
            Wake();
            float dealt = amount * (tier > 0 ? definition.TierMultiplier(tier) : 1f);
            Health -= dealt;
            var body = GetComponent<ICreatureVisual>();
            if (body != null) body.Flinch(dealt / Mathf.Max(1f, definition.maxHealth));
            if (amount < 10000f) Feel.Juice.Struck(transform.position + Vector3.up * definition.height * 0.62f, dealt / Mathf.Max(1f, definition.maxHealth), Health <= 0f && !cannotDie);

            if (cannotDie && Health <= definition.maxHealth * 0.1f)
            {
                Health = definition.maxHealth * 0.5f;
                LastHeardPosition = from;
                SetState(IsMobile ? State.Flee : State.Stagger);
                if (!IsMobile) _stateTimer = -1.5f;
                return;
            }
            if (Health <= 0f) { Die(); return; }

            LastHeardPosition = from;
            _lastHeardTime = Time.time;

            if (definition.archetype == CreatureArchetype.Hunter && Health01 <= definition.fleeHealthFraction && dealt >= definition.maxHealth * 0.2f)
            {
                SetState(State.Flee);
                return;
            }
            float stagger = staggerSec * definition.staggerFactor;
            if (stagger > 0.05f)
            {
                SetState(State.Stagger);
                _stateTimer = -stagger; // counts up to 0
            }
            else if (IsMobile) SetState(State.Hunt);
        }

        void Die()
        {
            Health = 0f;
            Current = State.Dead;
            if (AgentReady) _agent.isStopped = true;
            if (_agent != null) _agent.enabled = false;
            _breath.Stop();
            foreach (var c in GetComponentsInChildren<Collider>()) c.enabled = false;
            var body = GetComponent<ICreatureVisual>();
            if (body != null) body.Dissolve();
            StateChanged?.Invoke(State.Dead);
            AnyDied?.Invoke(this);
            Destroy(gameObject, 3f);
        }

        // ------------------------------------------------------------ Update

        void Update()
        {
            if (Current == State.Dead || _calm || _held || GameState.Paused) return;
            float dt = Time.deltaTime;
            _stateTimer += dt;
            _attackTimer -= dt;
            _lungeTimer -= dt;
            _lungeCooldown -= dt;
            _alertCooldown -= dt;
            HearingAccum = Mathf.Max(0f, HearingAccum - definition.hearingDecayPerSec * dt * (TimeSinceHeard > 0.2f ? 1f : 0f));

            if (_player == null)
            {
                var pc = PlayerController.Instance;
                if (pc != null) { _player = pc.transform; _playerHealth = pc.GetComponent<PlayerHealth>(); }
            }

            if (!IsLulled) CloseSense();
            TryAttack();
            StandOutside(dt);
            if (definition.archetype == CreatureArchetype.Heart && summons) UpdateSummons(dt);

            switch (Current)
            {
                case State.Idle: UpdateIdle(dt); break;
                case State.Investigate: UpdateInvestigate(); break;
                case State.Hunt: UpdateHunt(); break;
                case State.Search: UpdateSearch(dt); break;
                case State.Stagger: if (_stateTimer >= 0f) SetState(IsMobile ? State.Hunt : State.Idle); break;
                case State.Flee: UpdateFlee(); break;
                case State.Wail: UpdateWail(); break;
                case State.Waking: if (_stateTimer >= wakeDuration) SetState(State.Investigate); break;
            }
            if (Soothed > 0f && AgentReady) _agent.speed = SpeedFor(Current) * Mathf.Clamp01(1.05f - Soothed);
        }

        /// <summary>
        /// You are somewhere it cannot walk to (inside a house). It waits at the door for a while, then loses interest
        /// and goes home; without this it would stand there for as long as you made a sound.
        /// </summary>
        void StandOutside(float dt)
        {
            if (!AgentReady || (Current != State.Hunt && Current != State.Investigate && Current != State.Search)) { _shutOut = 0f; return; }
            if (_agent.pathPending) return;
            if (_agent.pathStatus == NavMeshPathStatus.PathComplete) { _shutOut = Mathf.Max(0f, _shutOut - dt); return; }
            if (_agent.remainingDistance > 1.5f) return;
            _shutOut += dt;
            if (_shutOut < 9f) return;
            _shutOut = 0f;
            _boredUntil = Time.time + 15f;
            SetState(State.Idle);
            _wanderTimer = 6f;
            MoveTo(_home);
        }

        void CloseSense()
        {
            if (_player == null || definition.closeSenseRadius <= 0f || !IsMobile) return;
            var pc = PlayerController.Instance;
            if (pc != null && pc.IsHidden) return;
            if (Vector3.Distance(transform.position, _player.position) > definition.closeSenseRadius) return;
            LastHeardPosition = _player.position;
            _lastHeardTime = Time.time;
            if (Current == State.Dormant) { SetState(State.Waking); return; }
            if (Current == State.Waking) return;
            if (Current == State.Idle || Current == State.Search || Current == State.Investigate) SetState(State.Hunt);
        }

        void TryAttack()
        {
            if (Soothed > 0.55f || IsLulled) return;
            if (harmless || _player == null || _playerHealth == null || !_playerHealth.IsAlive || _attackTimer > 0f) return;
            if (Current == State.Stagger || Current == State.Flee || Current == State.Dormant || Current == State.Waking) return;
            float dist = Vector3.Distance(transform.position, _player.position);
            if (dist > definition.attackRange) return;
            var pc = PlayerController.Instance;
            // A hidden player is only found if they gave themselves away within the last second.
            if (pc != null && pc.IsHidden && TimeSinceHeard > 1f) return;
            if (IsMobile && NoiseSystem.OcclusionFactor(transform.position, _player.position) < 0.99f) return; // not through a wall
            _attackTimer = definition.attackCooldown;
            _playerHealth.TakeDamage(definition.attackDamage, transform.position, 0, 0f);
            var body = GetComponent<ICreatureVisual>();
            if (body != null) body.Strike();
        }

        void UpdateIdle(float dt)
        {
            if (!AgentReady) return;
            _wanderTimer -= dt;
            if (_wanderTimer > 0f && _agent.remainingDistance > 0.6f) return;
            _wanderTimer = UnityEngine.Random.Range(3f, 7f);
            Vector3 target;
            if (patrol != null && patrol.Length > 0)
            {
                _patrolIndex = (_patrolIndex + 1) % patrol.Length;
                target = patrol[_patrolIndex].position;
            }
            else target = _home + UnityEngine.Random.insideUnitSphere * definition.wanderRadius;
            MoveTo(target);
        }

        void UpdateInvestigate()
        {
            if (!AgentReady) return;
            MoveTo(LastHeardPosition);
            if (!_agent.pathPending && _agent.remainingDistance < 1f) SetState(State.Search);
        }

        void UpdateHunt()
        {
            if (!AgentReady) return;
            float speed = definition.huntSpeed;
            if (definition.archetype == CreatureArchetype.Hunter && _player != null)
            {
                float d = Vector3.Distance(transform.position, LastHeardPosition);
                if (lungeAllowed && _lungeCooldown <= 0f && d < definition.lungeRange && TimeSinceHeard < 0.5f)
                {
                    _lungeTimer = definition.lungeDuration;
                    _lungeCooldown = definition.lungeCooldown;
                }
                if (_lungeTimer > 0f) speed *= definition.lungeSpeedMultiplier;
            }
            _agent.speed = speed * speedScale;
            MoveTo(LastHeardPosition);
            bool arrived = !_agent.pathPending && _agent.remainingDistance < 1f;
            if (arrived && TimeSinceHeard > 1.5f) SetState(State.Search);
        }

        void UpdateSearch(float dt)
        {
            if (!AgentReady) return;
            _wanderTimer -= dt;
            if (_wanderTimer <= 0f || _agent.remainingDistance < 0.6f)
            {
                _wanderTimer = UnityEngine.Random.Range(2f, 4f);
                MoveTo(LastHeardPosition + UnityEngine.Random.insideUnitSphere * definition.searchRadius);
            }
            if (TimeSinceHeard > definition.searchTimeout) SetState(State.Idle);
        }

        void UpdateFlee()
        {
            if (AgentReady && _player != null && (_stateTimer < 0.1f || _agent.remainingDistance < 1f))
            {
                Vector3 away = (transform.position - _player.position).normalized;
                MoveTo(transform.position + away * 12f + UnityEngine.Random.insideUnitSphere * 3f);
            }
            if (_stateTimer > definition.fleeDuration) SetState(State.Search);
        }

        void UpdateWail()
        {
            if (_stateTimer < 0.02f && !_voice.isPlaying) _voice.Play();
            if (_stateTimer < definition.wailDuration) return;
            NoiseSystem.Emit(new NoiseEvent
            {
                position = transform.position,
                target = LastHeardPosition,
                radius = definition.alertRadius,
                loudness01 = 1f,
                time = Time.time,
                source = NoiseSource.CreatureAlert,
            });
            _alertCooldown = definition.alertCooldown;
            HearingAccum = 0f;
            SetState(State.Idle);
        }

        /// <summary>The Heart calls Maskut out of the dark while the player is near it.</summary>
        void UpdateSummons(float dt)
        {
            _summons.RemoveAll(c => c == null || !c.IsAlive);
            if (_player == null || Vector3.Distance(transform.position, _player.position) > definition.alertRadius) return;
            _summonTimer -= dt;
            if (_summonTimer > 0f || _summons.Count >= definition.maxSummons) return;
            _summonTimer = definition.summonInterval;
            var dir = CreatureDirector.Instance;
            if (dir == null) return;
            var c = dir.Spawn(dir.stalkerTemplate, true, transform.position);
            if (c != null)
            {
                _summons.Add(c);
                if (!_voice.isPlaying) _voice.Play();
            }
        }

        void MoveTo(Vector3 target)
        {
            if (!AgentReady) return;
            if (NavMesh.SamplePosition(target, out var hit, 3f, NavMesh.AllAreas))
                _agent.SetDestination(hit.position);
        }

        /// <summary>Stands a moment, then walks back to where it belongs and leaves you be.</summary>
        public void Lull(float seconds)
        {
            if (Current == State.Dead || _calm) return;
            _lulledUntil = _boredUntil = Time.time + seconds;
            HearingAccum = 0f;
            Soothed = 0f;
            _lungeTimer = 0f;
            SetState(State.Idle);
            _wanderTimer = 8f;
            StartCoroutine(GoHome());
        }

        System.Collections.IEnumerator GoHome()
        {
            if (AgentReady) _agent.isStopped = true;
            yield return new WaitForSeconds(2.5f);
            if (!IsLulled || Current != State.Idle || !AgentReady) yield break;
            _agent.isStopped = false;
            MoveTo(_home);
        }

        void Wake()
        {
            if (!IsLulled) return;
            _lulledUntil = _boredUntil = 0f;
            if (AgentReady) _agent.isStopped = StandsStill(Current);
        }

        /// <summary>Used by the director when it spawns a creature that should head for the player's noise.</summary>
        public void SendTo(Vector3 position, bool hunt)
        {
            LastHeardPosition = position;
            _lastHeardTime = Time.time;
            SetState(hunt ? State.Hunt : State.Investigate);
        }

        /// <summary>Keeps after a moving target without the start-up of a new hunt each time.</summary>
        public void Track(Vector3 position)
        {
            if (Current == State.Dead || _calm) return;
            LastHeardPosition = position;
            _lastHeardTime = Time.time;
            if (Current != State.Hunt) SetState(State.Hunt);
        }

        /// <summary>One cry, without calling the others.</summary>
        public void Cry()
        {
            if (Current == State.Dead || _calm) return;
            _voice.Stop();
            _voice.Play();
        }

        public void Warp(Vector3 position)
        {
            if (AgentReady && NavMesh.SamplePosition(position, out var hit, 6f, NavMesh.AllAreas)) _agent.Warp(hit.position);
        }

        /// <summary>The song reached her: she stops hunting for good, stands a while, then walks off into the dark.</summary>
        public void Calm()
        {
            if (Current == State.Dead || _calm) return;
            _calm = true;
            NoiseSystem.Unregister(this);
            SetState(State.Idle);
            foreach (var c in GetComponentsInChildren<Collider>()) c.enabled = false; // she must never block the alley
            if (AgentReady) { _agent.isStopped = true; _agent.speed = definition.wanderSpeed; }
            StartCoroutine(WalkAway());
        }

        System.Collections.IEnumerator WalkAway()
        {
            yield return new WaitForSeconds(6f);
            if (AgentReady && _player != null)
            {
                _agent.isStopped = false;
                MoveTo(transform.position + (transform.position - _player.position).normalized * 14f);
            }
            yield return new WaitForSeconds(12f);
            Destroy(gameObject);
        }

        public float CurrentSpeed => AgentReady ? _agent.velocity.magnitude : 0f;
    }
}
