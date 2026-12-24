using System;
using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Config;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;
using VoiceHorror.Persistence;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>
    /// The row behind you. Every household laid to rest leaves someone standing in it. Songs that land one after the
    /// other bring them in, clap by clap, and with each of them the next song strikes harder and the relic rests less.
    /// A song that falls apart sends one away; a long silence sends them all home, unless a lamp is lit beside you.
    /// </summary>
    public sealed class SamriRow : MonoBehaviour
    {
        public const float PowerEach = 0.12f, RestEach = 0.07f;
        /// <summary>From this score the song is tarab: it brings two of them in, and strength back to the singer.</summary>
        public const float Tarab = 90f;
        [Tooltip("Seconds without a song before the first of them leaves, and then the next.")]
        public float patience = 45f, leaving = 10f;

        /// <summary>One for yourself, one for each household at rest, one for the neighbours once the square is lit.</summary>
        public static int Places => 1 + StoryProgress.HousesAtRest + (StoryProgress.SquareIsLit ? 1 : 0);
        /// <summary>How many are clapping now.</summary>
        public int Clapping { get; private set; }
        public int Best { get; private set; }
        public float ChangedAt { get; private set; } = -100f;
        public float Power => 1f + PowerEach * Clapping;
        public float Rest => 1f - RestEach * Clapping;
        public event Action<int> Changed;

        float _left;
        WeaponController _weapons;

        void Start()
        {
            _weapons = GetComponent<WeaponController>();
            if (_weapons != null) _weapons.Fired += OnSong;
        }

        void OnDestroy()
        {
            if (_weapons != null) _weapons.Fired -= OnSong;
        }

        void OnSong(WeaponDefinition def, ScoreResult score, float damage)
        {
            if (damage <= 0f) { Set(Clapping - 1); _left = patience; return; }
            _left = patience;
            // A single word keeps them where they are; it takes a melody to bring another one in.
            Set(Mathf.Max(1, Clapping + (score.Final >= Tarab ? 2 : def.tier >= 2 ? 1 : 0)));
            StartCoroutine(Clap(Clapping));
        }

        void Set(int n)
        {
            n = Mathf.Clamp(n, 0, Places);
            if (n == Clapping) return;
            Clapping = n;
            Best = Mathf.Max(Best, n);
            ChangedAt = Time.time;
            Changed?.Invoke(n);
        }

        void Update()
        {
            if (Clapping == 0) return;
            if (Siraj.Warm) return; // nobody walks off out of the light
            // Nor in the middle of a song.
            if (_weapons != null && (_weapons.Current == WeaponController.Phase.Performing || _weapons.Current == WeaponController.Phase.Scoring)) return;
            _left -= Time.deltaTime;
            if (_left > 0f) return;
            _left = leaving;
            Set(Clapping - 1);
        }

        /// <summary>Behind you, side by side, not quite together.</summary>
        IEnumerator Clap(int people)
        {
            for (int beat = 0; beat < 3; beat++)
            {
                yield return new WaitForSeconds(beat == 0 ? 0.35f : beat == 1 ? 0.3f : 0.6f);
                for (int i = 0; i < people; i++)
                {
                    float side = (i - (people - 1) * 0.5f) * 1.1f;
                    Juice.Sound(ProceduralAudio.Clap, transform.position - transform.forward * 2.2f + transform.right * side + Vector3.up * 1.3f, 0.34f, 0.92f + 0.05f * i, 14f);
                    if (i < people - 1) yield return new WaitForSeconds(0.018f);
                }
            }
        }
    }
}
