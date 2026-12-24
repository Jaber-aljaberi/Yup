using System;
using UnityEngine;
using VoiceHorror.Core;

namespace VoiceHorror.Gameplay.Player
{
    public sealed class PlayerHealth : MonoBehaviour, IDamageable
    {
        public float Current { get; private set; }
        /// <summary>The dates Fahd shares are worth one more blow.</summary>
        public float Max => GameConfig.Balance.maxHealth * (Persistence.StoryProgress.Placed(Persistence.StoryProgress.Camel) ? 1.35f : 1f);
        public bool IsAlive => Current > 0f;
        public float Health01 => Max > 0 ? Current / Max : 0f;
        /// <summary>0..1 flash intensity after taking damage, for the HUD vignette.</summary>
        public float HurtFlash { get; private set; }
        /// <summary>Where the last blow came from.</summary>
        public Vector3 HitFrom { get; private set; }
        /// <summary>0..1 just after strength came back.</summary>
        public float HealFlash { get; private set; }

        public event Action Died;
        public event Action<float> Damaged;

        float _sinceHit;

        void Awake() => Current = Max;

        public void TakeDamage(float amount, Vector3 from, int tier, float staggerSec)
        {
            if (!IsAlive || amount <= 0f) return;
            amount *= World.Checkpoint.Edge;
            Current = Mathf.Max(0f, Current - amount);
            _sinceHit = 0f;
            HurtFlash = 1f;
            HitFrom = from;
            Damaged?.Invoke(amount);
            if (Current <= 0f) Died?.Invoke();
        }

        public void Heal(float amount)
        {
            if (!IsAlive || amount <= 0f) return;
            Current = Mathf.Min(Max, Current + amount);
            HealFlash = 1f;
        }

        public void Restore()
        {
            Current = Max;
            HurtFlash = 0f;
        }

        void Update()
        {
            HurtFlash = Mathf.MoveTowards(HurtFlash, 0f, Time.deltaTime * 1.5f);
            HealFlash = Mathf.MoveTowards(HealFlash, 0f, Time.deltaTime * 0.7f);
            if (!IsAlive) return;
            _sinceHit += Time.deltaTime;
            var b = GameConfig.Balance;
            if (_sinceHit > b.healthRegenDelay && Current < Max)
                Current = Mathf.Min(Max, Current + b.healthRegenPerSec * Time.deltaTime);
        }
    }
}
