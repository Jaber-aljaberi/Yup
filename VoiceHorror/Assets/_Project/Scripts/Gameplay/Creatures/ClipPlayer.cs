using System.Collections.Generic;
using UnityEngine;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// Plays a character's clips by short name through a ClipMixer, and turns the head afterwards.
    /// </summary>
    public sealed class ClipPlayer
    {
        /// <summary>Degrees. Any farther and the shemagh, which lies on the shoulders, tears at the neck.</summary>
        public const float MaxTurn = 42f;

        readonly ClipMixer _mixer;
        readonly Transform _neck, _chest;
        readonly float _chestShare;
        public readonly Transform Head;

        /// <param name="chestShare">How much of a turn of the head the chest takes over (0 when hands must stay where they lie).</param>
        public ClipPlayer(Transform root, float chestShare = 0f)
        {
            if (root == null) return;
            _chestShare = chestShare;
            var anim = root.GetComponentInChildren<Animation>(true);
            if (anim != null && !anim.TryGetComponent(out _mixer)) _mixer = anim.gameObject.AddComponent<ClipMixer>();
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (t.name == "head") Head = t;
                else if (t.name == "neck01") _neck = t;
                else if (t.name == "spine01") _chest = t;
            }
        }

        public bool Has(string clip) => _mixer != null && _mixer.Has(clip);
        public float Length(string clip) => _mixer != null ? _mixer.Length(clip) : 0f;
        /// <summary>Of the walk or run cycle: the left heel lands at 0, the right one at 0.5.</summary>
        public float StepPhase => _mixer != null ? _mixer.Phase : 0f;

        public void Play(string clip, float fade = 0.25f, float speed = 1f, float startAt = 0f, bool restart = false)
        {
            if (_mixer != null) _mixer.Play(clip, fade, speed, startAt, restart);
        }

        /// <summary>Plays a clip on everything above the hips, while the legs go on with what they were doing.</summary>
        public void PlayOver(string clip, float speed = 1f) { if (_mixer != null) _mixer.PlayOver(clip, speed); }
        public bool IsOver(string clip) => _mixer != null && _mixer.IsOver(clip);

        /// <summary>Standing, walking and running as one movement. See ClipMixer.Move.</summary>
        public void Move(string still, float move, float run, float cyclesPerSecond, float fade)
        {
            if (_mixer != null) _mixer.Move(still, move, run, cyclesPerSecond, fade);
        }

        /// <summary>
        /// Call every LateUpdate, after the clip has posed the bones. When the clip did not write this frame
        /// (culled off screen, finished) last frame's turn is taken off first, so it never accumulates.
        /// </summary>
        public void TurnHead(float yaw, float pitch = 0f, float weight = 1f)
        {
            yaw = Mathf.Clamp(yaw, -MaxTurn, MaxTurn) * weight;
            pitch *= weight;
            if (_chestShare > 0f) Turn(_chest, ref _chestBase, ref _chestSet, yaw * _chestShare, 0f);
            float rest = yaw * (1f - _chestShare);
            Turn(_neck, ref _neckBase, ref _neckSet, rest * 0.45f, pitch * 0.35f);
            Turn(Head, ref _headBase, ref _headSet, rest * 0.55f, pitch * 0.65f);
        }

        Quaternion _neckBase, _neckSet, _headBase, _headSet, _chestBase, _chestSet;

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

    /// <summary>
    /// Weighs the clips of a legacy Animation against each other every frame. The built-in cross-fade is linear (it starts and
    /// stops with a jerk), jumps when a clip is restarted, and lets walk and run drift out of step; this eases every fade,
    /// restarts into a twin of the clip, and keeps both gaits on one shared phase so the feet never skip.
    /// </summary>
    [DefaultExecutionOrder(200)] // after whoever decides what to play, before the animation is evaluated
    public sealed class ClipMixer : MonoBehaviour
    {
        const string Moving = "<move>";

        sealed class Track
        {
            public AnimationState state;    // null for the movement group
            public float u;                 // 0..1, linear; eased when applied
            public bool ending;             // an over-clip on its way out: a stopped state rewinds, and must not start again by itself
        }

        Animation _anim;
        readonly Dictionary<string, Track> _tracks = new Dictionary<string, Track>();
        readonly Dictionary<string, Track> _stills = new Dictionary<string, Track>();
        readonly Dictionary<string, Track> _over = new Dictionary<string, Track>();
        readonly Dictionary<AnimationState, float> _weights = new Dictionary<AnimationState, float>();
        readonly List<AnimationState> _all = new List<AnimationState>();
        AnimationState _walk, _run;
        string _clip, _current, _still;     // the clip asked for, the track that plays it (the clip or its twin), the stance under a stopped walk
        float _fade = 0.25f, _moveAmount, _runAmount, _cycles;

        public float Phase { get; private set; }

        void Awake() => Init();

        void Init()
        {
            if (_anim != null) return;
            _anim = GetComponent<Animation>();
            _anim.playAutomatically = false;
            _anim.Stop();
            foreach (AnimationState s in _anim) _all.Add(s);
            _walk = _anim["Walk"];
            _run = _anim["Run"];
        }

        public bool Has(string clip) { Init(); return _anim[clip] != null; }
        public float Length(string clip) { Init(); return _anim[clip] != null ? _anim[clip].length : 0f; }

        AnimationState Copy(string clip, string name)
        {
            var s = _anim[name];
            if (s != null) return s;
            _anim.AddClip(_anim[clip].clip, name);
            s = _anim[name];
            s.wrapMode = _anim[clip].wrapMode;
            _all.Add(s);
            return s;
        }

        static Track Get(Dictionary<string, Track> d, string name, AnimationState s)
        {
            if (!d.TryGetValue(name, out var t)) d[name] = t = new Track { state = s };
            return t;
        }

        public void Play(string clip, float fade, float speed, float startAt, bool restart)
        {
            if (!Has(clip)) return;
            bool same = _clip == clip;
            if (same && !restart) { _tracks[_current].state.speed = speed; return; }
            string name = clip;
            // A clip that is still showing goes on fading out while its twin starts from the top.
            if (restart && fade > 0f && _tracks.TryGetValue(clip, out var showing) && showing.u > 0.02f)
            {
                Copy(clip, clip + "~");
                if (!_tracks.TryGetValue(clip + "~", out var twin) || twin.u < showing.u) name = clip + "~";
            }
            var t = Get(_tracks, name, _anim[name]);
            t.state.speed = speed;
            if (restart || startAt > 0f || t.u <= 0f) t.state.normalizedTime = startAt;
            _clip = clip;
            _current = name;
            _fade = fade;
            if (fade <= 0f) { foreach (var o in _tracks.Values) o.u = 0f; t.u = 1f; Apply(0f); }
        }

        /// <summary>
        /// One movement from standing to running. move: how much of the stride is taken (0 = the still clip);
        /// run: 0 walk, 1 run; cyclesPerSecond: two steps each.
        /// </summary>
        public void Move(string still, float move, float run, float cyclesPerSecond, float fade)
        {
            if (!Has(still)) return;
            _moveAmount = _walk != null ? move : 0f;
            _runAmount = _run != null ? run : 0f;
            _cycles = cyclesPerSecond;
            var s = Get(_stills, still, _anim[still]);
            if (_still == null) { s.u = 1f; s.state.normalizedTime = Random.value; s.state.speed = Random.Range(0.92f, 1.08f); }
            else if (_still != still && s.u <= 0f) s.state.speed = Random.Range(0.92f, 1.08f);
            _still = still;
            if (_clip == Moving) return;
            Get(_tracks, Moving, null);
            _clip = _current = Moving;
            _fade = fade;
        }

        public void PlayOver(string clip, float speed)
        {
            if (!Has(clip)) return;
            string a = clip + "^", b = clip + "^~";
            string name = _over.TryGetValue(a, out var first) && first.u > 0.02f ? b : a;
            bool fresh = _anim[name] == null;
            var s = Copy(clip, name);
            if (fresh)
            {
                s.layer = 1;
                foreach (var t in GetComponentsInChildren<Transform>(true)) if (t.name == "spine05") { s.AddMixingTransform(t, true); break; }
            }
            s.speed = speed;
            s.time = 0f;
            Get(_over, name, s).ending = false;
        }

        public bool IsOver(string clip)
        {
            foreach (var o in _over) if (o.Key.StartsWith(clip) && o.Value.u > 0f) return true;
            return false;
        }

        void Update() => Apply(Time.deltaTime);

        /// <summary>The kneeling and standing models take turns: nothing half-played is left for the next time.</summary>
        void OnDisable() { foreach (var o in _over.Values) { o.u = 0f; o.ending = true; } }

        static float Ease(float u) => u * u * (3f - 2f * u);

        void Apply(float dt)
        {
            _weights.Clear();
            Phase = Mathf.Repeat(Phase + _cycles * dt, 1f);

            float step = _fade > 0f ? dt / _fade : 1f, sum = 0f;
            foreach (var t in _tracks)
            {
                if (dt > 0f) t.Value.u = Mathf.MoveTowards(t.Value.u, t.Key == _current ? 1f : 0f, step);
                sum += Ease(t.Value.u);
            }
            if (sum <= 0f) return;
            foreach (var t in _tracks)
            {
                float w = Ease(t.Value.u) / sum;
                if (w <= 0f) continue;
                if (t.Value.state != null) { Add(t.Value.state, w); continue; }

                float stillSum = 0f;
                foreach (var s in _stills)
                {
                    s.Value.u = Mathf.MoveTowards(s.Value.u, s.Key == _still ? 1f : 0f, dt / 0.6f);
                    stillSum += Ease(s.Value.u);
                }
                foreach (var s in _stills) Add(s.Value.state, w * (1f - _moveAmount) * Ease(s.Value.u) / Mathf.Max(stillSum, 1e-4f));
                if (_walk != null) { Add(_walk, w * _moveAmount * (1f - _runAmount)); _walk.speed = 0f; _walk.normalizedTime = Phase; }
                if (_run != null) { Add(_run, w * _moveAmount * _runAmount); _run.speed = 0f; _run.normalizedTime = Phase; }
            }
            foreach (var o in _over.Values)
            {
                if (o.ending && o.u <= 0f) continue;
                if ((o.state.length - o.state.time) / Mathf.Max(0.1f, o.state.speed) < 0.35f) o.ending = true;
                o.u = Mathf.MoveTowards(o.u, o.ending ? 0f : 1f, dt / (o.ending ? 0.35f : 0.10f));
                Add(o.state, Ease(o.u));
            }

            foreach (var s in _all)
            {
                _weights.TryGetValue(s, out float w);
                s.enabled = w > 0.0005f;
                s.weight = w;
            }
        }

        void Add(AnimationState s, float w)
        {
            _weights.TryGetValue(s, out float had);
            _weights[s] = had + w;
        }
    }
}
