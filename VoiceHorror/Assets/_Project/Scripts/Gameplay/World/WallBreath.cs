using UnityEngine;
using VoiceHorror.Gameplay.Creatures;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>The visual of the sinkhole's mouth: the whole wall breathes, the throat glows with its state.</summary>
    public sealed class WallBreath : MonoBehaviour, ICreatureVisual
    {
        public Transform wall;
        public Light throat;
        public float amount = 0.012f;
        /// <summary>How far the wall has come out of its place (WallSong).</summary>
        public Vector3 Shift { get; set; }
        /// <summary>0..1: the faces are lit by a song.</summary>
        public float Song { get; set; }
        Vector3 _pos, _scale;
        float _flinch, _strike, _dead = -1f, _base;
        CreatureBrain _brain;

        public bool ExternalControl { get; set; }
        public CreatureBody.Pose ExternalPose { get; set; }
        public Vector3 ExternalLookTarget { get; set; }
        public void Flinch(float amount01) => _flinch = Mathf.Clamp01(0.4f + amount01 * 2f);
        public void Strike() => _strike = 1f;
        public void Dissolve() { if (_dead < 0f) _dead = 0f; }
        public void Revive() => _dead = -1f;

        void Start()
        {
            _brain = GetComponent<CreatureBrain>();
            if (wall != null) { _pos = wall.position; _scale = wall.localScale; }
            if (throat != null) _base = throat.intensity;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            _flinch = Mathf.MoveTowards(_flinch, 0f, dt * 1.6f);
            _strike = Mathf.MoveTowards(_strike, 0f, dt * 1.8f);
            if (_dead >= 0f) _dead += dt;
            bool awake = _brain != null && _brain.TimeSinceHeard < 6f;
            float rate = awake ? 2.4f : 1.05f;
            float breath = _dead >= 0f ? -Mathf.Clamp01(_dead) : Mathf.Sin(Time.time * rate);
            float k = 1f + breath * amount + _strike * 0.05f - _flinch * 0.03f * Mathf.Abs(Mathf.Sin(Time.time * 40f));
            if (wall != null)
            {
                // Scale about the mouth, not about the model's origin.
                Vector3 pivot = transform.position + Vector3.up * 2.4f;
                wall.localScale = _scale * k;
                wall.position = pivot + (_pos + Shift - pivot) * k;
            }
            if (throat != null)
                throat.intensity = _dead >= 0f ? _base * Mathf.Clamp01(1f - _dead) : _base * (0.75f + 0.35f * breath + _flinch * 1.5f + (awake ? 0.6f : 0f) + Song * 1.2f);
        }
    }
}
