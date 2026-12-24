using UnityEngine;

namespace VoiceHorror.Audio
{
    /// <summary>
    /// The small sounds of doing things: cloth, wood, paper, water, a blow, the drum of the samri. All dry, short and low,
    /// so they answer the hand at once and never fill a silence or a microphone.
    /// </summary>
    public static class FeelAudio
    {
        const int Rate = NightAudio.Rate;
        const float Tau = Mathf.PI * 2f;
        static AudioClip _thump, _hurt, _cloth, _latch, _paper, _splash, _chime, _drum, _tick, _exhale, _ash, _blow, _ready, _match, _engine;

        delegate float Shape(float t, float noise);

        static AudioClip Make(string name, float seconds, float peak, uint seed, Shape shape)
        {
            var d = NightAudio.Buffer(seconds);
            for (int i = 0; i < d.Length; i++) d[i] = shape(i / (float)Rate, NightAudio.Noise(ref seed));
            return NightAudio.Finish(name, d, peak);
        }

        static float Decay(float t, float perSec) => t < 0f ? 0f : Mathf.Exp(-t * perSec);

        /// <summary>A small four-cylinder engine at a steady pace, heard from inside, and the road under it. Loops.</summary>
        public static AudioClip Engine
        {
            get
            {
                if (_engine) return _engine;
                const float total = 6f, join = 0.6f;
                var d = NightAudio.Buffer(total + join);
                uint seed = 0x3E61u;
                float phase = 0f, low = 0f, road = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, n = NightAudio.Noise(ref seed);
                    low += (n - low) * 0.0006f;
                    road += (n - road) * 0.035f;
                    phase += Tau * (74f + 2.2f * Mathf.Sin(t * 1.7f) + low * 60f) / Rate;
                    float beat = Mathf.Sin(phase) + 0.55f * Mathf.Sin(phase * 0.5f + 0.4f) + 0.34f * Mathf.Sin(phase * 1.5f) + 0.28f * Mathf.Sin(phase * 2f + 1f) + 0.12f * Mathf.Sin(phase * 3f);
                    d[i] = beat * (0.30f + 0.05f * Mathf.Sin(phase * 0.25f)) + road * 1.5f;
                }
                return _engine = NightAudio.Finish("engine", d, 0.7f, join);
            }
        }

        /// <summary>Something heavy meets the ground.</summary>
        public static AudioClip Thump
        {
            get
            {
                if (_thump) return _thump;
                float phase = 0f, low = 0f;
                return _thump = Make("thump", 0.6f, 0.9f, 0x7401u, (t, n) =>
                {
                    phase += Tau * Mathf.Lerp(48f, 105f, Decay(t, 22f)) / Rate;
                    low += (n - low) * 0.08f;
                    return Mathf.Sin(phase) * Decay(t, 9f) + low * 1.6f * Decay(t, 26f);
                });
            }
        }

        /// <summary>A blow to the ribs, and the breath it knocks out of you.</summary>
        public static AudioClip Hurt
        {
            get
            {
                if (_hurt) return _hurt;
                float phase = 0f, low = 0f;
                NightAudio.Ring a = default, b = default;
                a.Tune(760f, 260f);
                b.Tune(1650f, 420f);
                return _hurt = Make("hurt", 0.95f, 0.9f, 0x4817u, (t, n) =>
                {
                    phase += Tau * Mathf.Lerp(52f, 130f, Decay(t, 30f)) / Rate;
                    low += (n - low) * 0.12f;
                    float hit = Mathf.Sin(phase) * Decay(t, 12f) + low * 1.8f * Decay(t, 30f);
                    float u = t - 0.09f;
                    float breath = u < 0f ? 0f : Mathf.Clamp01(u / 0.05f) * Decay(u, 6.5f);
                    return hit + (a.Run(n) * 3.2f + b.Run(n) * 1.4f) * breath;
                });
            }
        }

        /// <summary>A thobe moving: crouching, reaching, changing hands.</summary>
        public static AudioClip Cloth
        {
            get
            {
                if (_cloth) return _cloth;
                float lp = 0f, hp = 0f, grain = 0f;
                int k = 0;
                uint g = 0x33A1u;
                return _cloth = Make("cloth", 0.42f, 0.5f, 0xC107u, (t, n) =>
                {
                    if (k++ % 160 == 0) grain = 0.45f + 0.55f * Mathf.Abs(NightAudio.Noise(ref g));
                    lp += (n - lp) * 0.32f;
                    hp += (lp - hp) * 0.06f;
                    float first = Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Clamp01(t / 0.2f)), 2f);
                    float second = Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Clamp01((t - 0.17f) / 0.25f)), 2f) * 0.6f;
                    return (lp - hp) * grain * (first + second);
                });
            }
        }

        /// <summary>A wooden bolt: it slides, and stops.</summary>
        public static AudioClip Latch
        {
            get
            {
                if (_latch) return _latch;
                NightAudio.Ring a = default, b = default;
                a.Tune(410f, 70f);
                b.Tune(1130f, 160f);
                return _latch = Make("latch", 0.4f, 0.75f, 0x1A7Cu, (t, n) =>
                {
                    float knock = Decay(t, 160f) * 0.6f + Decay(t - 0.16f, 120f);
                    float slide = t < 0.16f ? 0.05f : 0f;
                    float x = n * (knock + slide);
                    return a.Run(x) * 5f + b.Run(x) * 2f + x * 0.1f;
                });
            }
        }

        /// <summary>Old paper being turned to the light.</summary>
        public static AudioClip Paper
        {
            get
            {
                if (_paper) return _paper;
                float lp = 0f, crack = 0f;
                return _paper = Make("paper", 0.55f, 0.5f, 0x9A9Eu, (t, n) =>
                {
                    lp += (n - lp) * 0.25f;
                    if (Mathf.Abs(n) > 0.9925f) crack = 1f;
                    crack *= 0.9965f;
                    float move = Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Clamp01(t / 0.55f)), 0.8f);
                    return (n - lp) * (0.12f + crack) * move;
                });
            }
        }

        /// <summary>A leg through water.</summary>
        public static AudioClip Splash
        {
            get
            {
                if (_splash) return _splash;
                NightAudio.Ring a = default, b = default;
                float phase = 0f;
                int k = 0;
                return _splash = Make("splash", 0.6f, 0.6f, 0x5B1Au, (t, n) =>
                {
                    if (k++ % 64 == 0) { a.Tune(Mathf.Lerp(620f, 1500f, t / 0.6f), 420f); b.Tune(Mathf.Lerp(2300f, 3400f, t / 0.6f), 900f); }
                    phase += Tau * (240f + 520f * Mathf.Repeat(t * 7f, 1f)) / Rate;
                    float body = Mathf.Clamp01(t / 0.02f) * Decay(t, 8f);
                    float drops = Mathf.Sin(phase) * Decay(Mathf.Repeat(t, 0.143f), 40f) * Decay(t, 5f) * 0.12f;
                    return (a.Run(n) * 2.2f + b.Run(n)) * body + drops;
                });
            }
        }

        /// <summary>Two plucked strings and a little brass: something was worth finding.</summary>
        public static AudioClip Chime
        {
            get
            {
                if (_chime) return _chime;
                return _chime = Make("chime", 1.5f, 0.5f, 0xC41Eu, (t, n) => Pluck(t, 293.66f) + 0.8f * Pluck(t - 0.13f, 440f) + 0.10f * Brass(t - 0.13f, 1760f));
            }
        }

        static float Pluck(float t, float hz)
        {
            if (t < 0f) return 0f;
            float s = 0f;
            for (int h = 1; h <= 5; h++) s += Mathf.Sin(Tau * hz * h * t) / (h * h) * Decay(t, 2.6f + 1.9f * h);
            return s * Mathf.Clamp01(t / 0.003f);
        }

        static float Brass(float t, float hz) => t < 0f ? 0f : (Mathf.Sin(Tau * hz * t) + 0.6f * Mathf.Sin(Tau * hz * 1.504f * t)) * Decay(t, 6f);

        /// <summary>One beat of the frame drum, heard through the wall of the chest.</summary>
        public static AudioClip Drum
        {
            get
            {
                if (_drum) return _drum;
                float phase = 0f, lp = 0f;
                return _drum = Make("drum", 0.9f, 0.85f, 0xD201u, (t, n) =>
                {
                    phase += Tau * Mathf.Lerp(82f, 128f, Decay(t, 18f)) / Rate;
                    lp += (n - lp) * 0.2f;
                    return Mathf.Sin(phase) * Decay(t, 6f) + 0.35f * Mathf.Sin(phase * 1.59f) * Decay(t, 11f) + lp * 0.8f * Decay(t, 60f);
                });
            }
        }

        /// <summary>A fingernail on wood, for menus and small changes.</summary>
        public static AudioClip Tick
        {
            get
            {
                if (_tick) return _tick;
                NightAudio.Ring a = default;
                a.Tune(1240f, 260f);
                return _tick = Make("tick", 0.07f, 0.45f, 0x71C2u, (t, n) => a.Run(n * Decay(t, 260f)) * 4f);
            }
        }

        /// <summary>The breath you let go once they have gone past.</summary>
        public static AudioClip Exhale
        {
            get
            {
                if (_exhale) return _exhale;
                NightAudio.Ring a = default, b = default;
                int k = 0;
                return _exhale = Make("exhale", 1.7f, 0.55f, 0xEA1Eu, (t, n) =>
                {
                    if (k++ % 64 == 0) { a.Tune(Mathf.Lerp(900f, 480f, t / 1.7f), 330f); b.Tune(Mathf.Lerp(2100f, 1500f, t / 1.7f), 700f); }
                    float e = Mathf.Clamp01(t / 0.12f) * Mathf.Pow(Mathf.Clamp01(1f - t / 1.7f), 1.6f) * (1f + 0.12f * Mathf.Sin(Tau * 9f * t));
                    return (a.Run(n) * 2.2f + b.Run(n) * 0.8f) * e;
                });
            }
        }

        /// <summary>A song that falls apart in the mouth: a low string let go, and ash.</summary>
        public static AudioClip Ash
        {
            get
            {
                if (_ash) return _ash;
                float phase = 0f, lp = 0f;
                return _ash = Make("ash", 0.95f, 0.5f, 0xA5A5u, (t, n) =>
                {
                    phase += Tau * Mathf.Lerp(98f, 185f, Decay(t, 3.2f)) / Rate;
                    lp += (n - lp) * 0.1f;
                    return (Mathf.Sin(phase) + 0.5f * Mathf.Sin(phase * 1.06f) + 0.3f * Mathf.Sin(phase * 2.03f)) * Decay(t, 4.5f) * 0.6f + lp * Mathf.Clamp01(t / 0.1f) * Decay(t, 3.5f);
                });
            }
        }

        /// <summary>The song reaching one of them: dry cloth, dry bone.</summary>
        public static AudioClip Blow
        {
            get
            {
                if (_blow) return _blow;
                NightAudio.Ring a = default, b = default;
                a.Tune(230f, 60f);
                b.Tune(690f, 130f);
                float lp = 0f;
                return _blow = Make("blow", 0.7f, 0.9f, 0xB10Bu, (t, n) =>
                {
                    lp += (n - lp) * 0.22f;
                    float hit = n * Decay(t, 85f);
                    return a.Run(hit) * 7f + b.Run(hit) * 3f + lp * (0.7f * Decay(t, 13f) + 0.4f * Decay(t - 0.09f, 18f));
                });
            }
        }

        /// <summary>A match along the box, and the hiss as it takes.</summary>
        public static AudioClip Match
        {
            get
            {
                if (_match) return _match;
                NightAudio.Ring a = default;
                a.Tune(3300f, 1900f);
                float lp = 0f;
                return _match = Make("match", 0.75f, 0.4f, 0x3A7Cu, (t, n) =>
                {
                    lp += (n - lp) * 0.3f;
                    float scratch = t < 0.16f ? 0.5f + 0.5f * Mathf.Sin(Tau * 70f * t) : 0f;
                    float flare = t < 0.16f ? 0f : Decay(t - 0.16f, 9f) + 0.12f * Decay(t - 0.16f, 2.5f);
                    return a.Run(n) * scratch * 1.6f + lp * flare;
                });
            }
        }

        /// <summary>The relic has rested.</summary>
        public static AudioClip Ready => _ready ? _ready : _ready = Make("ready", 0.7f, 0.35f, 0x4EADu, (t, n) => Pluck(t, 587.33f) * 0.7f + 0.12f * Brass(t, 2349f));

        /// <summary>Made while the scene loads, like the sounds of the night.</summary>
        public static void Warm()
        {
            _ = Thump; _ = Hurt; _ = Cloth; _ = Latch; _ = Paper; _ = Splash; _ = Chime; _ = Drum; _ = Tick; _ = Exhale; _ = Ash; _ = Blow; _ = Ready; _ = Match;
        }
    }
}
