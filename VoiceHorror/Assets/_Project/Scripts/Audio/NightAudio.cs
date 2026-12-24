using UnityEngine;

namespace VoiceHorror.Audio
{
    /// <summary>
    /// The sounds of a Najdi night and of an empty village, made on the spot like the rest of <see cref="ProceduralAudio"/>.
    /// Things that turned, creaked and dripped when people lived here; nothing in them is a melody.
    /// </summary>
    public static class NightAudio
    {
        internal const int Rate = 22050;
        const float Tau = 2f * Mathf.PI;

        static AudioClip _crickets, _cave, _dread, _strike, _howl, _creak, _crack, _quern, _pulley, _drip, _pebbles, _owl, _sheet, _roof, _static, _gasp;

        internal static float Noise(ref uint s)
        {
            s ^= s << 13; s ^= s >> 17; s ^= s << 5;
            return (s & 0xFFFFFF) / (float)0x7FFFFF - 1f;
        }

        /// <summary>One resonance: what gives noise a body (wood, a throat, a cave).</summary>
        internal struct Ring
        {
            float _a, _b, _g, _y1, _y2;
            public void Tune(float hz, float width)
            {
                float q = Mathf.Exp(-Mathf.PI * width / Rate);
                _a = 2f * q * Mathf.Cos(Tau * hz / Rate);
                _b = -q * q;
                _g = 1f - q;
            }
            public float Run(float x)
            {
                float y = x * _g + _a * _y1 + _b * _y2;
                _y2 = _y1; _y1 = y;
                return y;
            }
        }

        /// <summary>Loops without a seam when asked to, and always comes out at the given peak.</summary>
        internal static AudioClip Finish(string name, float[] d, float peak, float join = 0f)
        {
            int over = Mathf.CeilToInt(join * Rate), n = d.Length - over;
            for (int i = 0; i < over; i++)
            {
                float x = i / (float)over;
                d[i] = d[i] * Mathf.Sqrt(x) + d[n + i] * Mathf.Sqrt(1f - x);
            }
            float top = 1e-5f;
            for (int i = 0; i < n; i++) top = Mathf.Max(top, Mathf.Abs(d[i]));
            var data = new float[n];
            for (int i = 0; i < n; i++) data[i] = d[i] * peak / top;
            if (over == 0) for (int i = 0; i < 64 && i < n; i++) { data[i] *= i / 64f; data[n - 1 - i] *= i / 64f; }
            var clip = AudioClip.Create(name, n, 1, Rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        internal static float[] Buffer(float seconds) => new float[Mathf.CeilToInt(seconds * Rate)];

        /// <summary>صرصور الليل: three of them, never quite together. Loops.</summary>
        public static AudioClip Crickets
        {
            get
            {
                if (_crickets) return _crickets;
                var d = Buffer(12f);
                float[] pitch = { 4350f, 4720f, 3980f }, every = { 0.75f, 1f, 1.2f }, loud = { 1f, 0.55f, 0.4f };
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate;
                    for (int c = 0; c < 3; c++)
                    {
                        float u = (t + c * 0.31f) % every[c];
                        if (u > 0.24f) continue;
                        float pulse = Mathf.Max(0f, Mathf.Sin(Tau * 30f * u)); // the wing opens and closes
                        d[i] += Mathf.Sin(Tau * pitch[c] * t) * pulse * pulse * Mathf.Sin(Mathf.PI * u / 0.24f) * loud[c];
                    }
                }
                return _crickets = Finish("crickets", d, 0.5f);
            }
        }

        /// <summary>The air inside the rock: you feel it more than you hear it. Loops.</summary>
        public static AudioClip Cave
        {
            get
            {
                if (_cave) return _cave;
                var d = Buffer(18f);
                uint s = 0xCA7Eu;
                Ring a = default, b = default, c = default;
                float lp = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float w = Tau * i / (16f * Rate);
                    if (i % 64 == 0)
                    {
                        a.Tune(52f + 5f * Mathf.Sin(w), 9f);
                        b.Tune(87f + 6f * Mathf.Sin(2f * w + 1f), 14f);
                        c.Tune(171f + 14f * Mathf.Sin(w + 2f), 30f);
                    }
                    lp += (Noise(ref s) - lp) * 0.2f;
                    d[i] = a.Run(lp) * 3f + b.Run(lp) * 1.6f + c.Run(lp) * 0.5f * (0.5f + 0.5f * Mathf.Sin(3f * w));
                }
                return _cave = Finish("cave_air", d, 0.7f, 2f);
            }
        }

        /// <summary>What is left when the silence itself becomes wrong: close tones that rub against each other. Loops.</summary>
        public static AudioClip Dread
        {
            get
            {
                if (_dread) return _dread;
                var d = Buffer(18f);
                uint s = 0xD12Eu;
                float[] hz = { 61.7f, 65.4f, 92.6f, 98.3f, 311.1f, 329.6f, 338.4f };
                float[] amp = { 1f, 0.9f, 0.5f, 0.45f, 0.10f, 0.12f, 0.09f };
                var bow = new Ring[hz.Length];
                var phase = new float[hz.Length];
                for (int k = 0; k < hz.Length; k++) bow[k].Tune(hz[k], 2.2f);
                for (int i = 0; i < d.Length; i++)
                {
                    float w = Tau * i / (16f * Rate), n = Noise(ref s);
                    for (int k = 0; k < hz.Length; k++)
                    {
                        // Half string, half rosin: a tone that shakes, with noise tuned to the same place.
                        float shake = 1f + 0.0035f * Mathf.Sin((5f + k) * w * 6f + k);
                        phase[k] += Tau * hz[k] * shake / Rate;
                        float swell = 0.55f + 0.45f * Mathf.Sin((1 + k % 3) * w + k * 1.7f);
                        d[i] += (Mathf.Sin(phase[k]) * 0.35f + bow[k].Run(n) * 9f) * amp[k] * swell;
                    }
                }
                return _dread = Finish("dread", d, 0.7f, 2f);
            }
        }

        /// <summary>Something has made up its mind: a blow under the floor and a scrape that climbs away from it.</summary>
        public static AudioClip Strike
        {
            get
            {
                if (_strike) return _strike;
                var d = Buffer(3.2f);
                uint s = 0x57A1u;
                Ring r1 = default, r2 = default;
                float ph = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, n = Noise(ref s);
                    ph += Tau * (34f + 46f * Mathf.Exp(-t * 7f)) / Rate;
                    if (i % 32 == 0) { r1.Tune(420f + 520f * t, 26f); r2.Tune(447f + 580f * t, 26f); }
                    float grind = 0.6f + 0.4f * Mathf.Sin(Tau * 23f * t);
                    d[i] = Mathf.Sin(ph) * Mathf.Exp(-t * 2.4f) * 1.1f + n * Mathf.Exp(-t * 60f) * 0.5f
                         + (r1.Run(n) + r2.Run(n)) * 2.6f * grind * Mathf.Min(1f, t * 9f) * Mathf.Exp(-t * 1.7f);
                }
                return _strike = Finish("strike", d, 0.9f);
            }
        }

        /// <summary>الذيب, far out in the Dahna: rises, holds, breaks and falls.</summary>
        public static AudioClip Howl
        {
            get
            {
                if (_howl) return _howl;
                var d = Buffer(5.2f);
                uint s = 0x0D1Bu;
                Ring f1 = default, f2 = default;
                f1.Tune(520f, 160f); f2.Tune(1080f, 240f);
                float ph = 0f, lp = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate;
                    float hz = t < 0.7f ? Mathf.Lerp(250f, 510f, Mathf.SmoothStep(0f, 1f, t / 0.7f)) : t < 2.7f ? 510f + 14f * Mathf.Sin(t * 3f) : Mathf.Lerp(505f, 270f, Mathf.SmoothStep(0f, 1f, (t - 2.7f) / 1.4f));
                    if (t > 2.05f && t < 2.2f) hz *= 1.12f;
                    ph += Tau * hz * (1f + 0.007f * Mathf.Sin(Tau * 5.5f * t)) / Rate;
                    float v = Mathf.Sin(ph) + 0.45f * Mathf.Sin(2f * ph) + 0.22f * Mathf.Sin(3f * ph) + 0.1f * Mathf.Sin(4f * ph);
                    v = f1.Run(v) * 6f + f2.Run(v) * 4f + v * 0.25f + Noise(ref s) * 0.03f;
                    lp += (v - lp) * 0.22f; // the distance keeps the high end
                    d[i] = lp * Mathf.Clamp01(t / 0.25f) * Mathf.Clamp01((4.2f - t) / 1.2f);
                }
                Tail(d, 0.34f, 0.32f); Tail(d, 0.71f, 0.22f);
                return _howl = Finish("howl", d, 0.7f);
            }
        }

        /// <summary>The sound comes back off a cliff or a far wall.</summary>
        static void Tail(float[] d, float delay, float gain)
        {
            int k = Mathf.CeilToInt(delay * Rate);
            for (int i = d.Length - 1; i >= k; i--) d[i] += d[i - k] * gain;
        }

        /// <summary>A tamarisk door on its wooden pivot, moved by nobody.</summary>
        public static AudioClip Creak
        {
            get
            {
                if (_creak) return _creak;
                var d = Buffer(2.6f);
                uint s = 0xC4EAu;
                Ring a = default, b = default, c = default;
                a.Tune(390f, 45f); b.Tune(810f, 60f); c.Tune(1630f, 110f);
                float next = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, x = 0f;
                    // Stick and slip: the slower the door, the further apart the clicks.
                    float speed = 26f + 70f * Mathf.Pow(Mathf.Max(0f, Mathf.Sin(Mathf.PI * t / 2.4f)), 2f) + 14f * Mathf.Sin(t * 9f);
                    next -= speed / Rate;
                    if (next <= 0f && t < 2.35f) { next += 1f + 0.35f * Noise(ref s); x = 1f; }
                    d[i] = a.Run(x) * 22f + b.Run(x) * 18f + c.Run(x) * 10f;
                }
                return _creak = Finish("creak", d, 0.6f);
            }
        }

        /// <summary>A roof beam giving a little after the day's heat.</summary>
        public static AudioClip Crack
        {
            get
            {
                if (_crack) return _crack;
                var d = Buffer(1.1f);
                uint s = 0xBEA3u;
                Ring a = default, b = default;
                a.Tune(205f, 24f); b.Tune(640f, 60f);
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, x = 0f;
                    foreach (float at in new[] { 0.01f, 0.09f, 0.13f, 0.42f }) if (t >= at) x += Noise(ref s) * Mathf.Exp(-(t - at) * 420f) * (at < 0.1f ? 1f : 0.45f);
                    d[i] = a.Run(x) * 14f + b.Run(x) * 9f + x * 0.35f;
                }
                return _crack = Finish("crack", d, 0.8f);
            }
        }

        /// <summary>الرحى: stone turning on stone, once every second and a half. Somebody is grinding. Loops.</summary>
        public static AudioClip Quern
        {
            get
            {
                if (_quern) return _quern;
                const float turn = 1.5f;
                var d = Buffer(turn * 4f + 0.5f);
                uint s = 0x4A1Au;
                Ring a = default, b = default, c = default;
                a.Tune(150f, 60f); b.Tune(430f, 150f); c.Tune(1500f, 700f);
                float grain = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, w = Tau * t / turn;
                    if (i % 70 == 0) grain = Mathf.Abs(Noise(ref s));
                    float push = 0.35f + 0.65f * Mathf.Pow(0.5f + 0.5f * Mathf.Sin(w), 1.5f); // the arm pushes, then the stone coasts
                    float n = Noise(ref s) * push * (0.4f + 0.6f * grain);
                    float u = t % turn;
                    d[i] = a.Run(n) * 5f + b.Run(n) * 3f + c.Run(n) * 1.3f + (u < 0.05f ? Mathf.Sin(Tau * 240f * u) * Mathf.Exp(-u * 90f) * 0.25f : 0f);
                }
                return _quern = Finish("quern", d, 0.6f, 0.5f);
            }
        }

        /// <summary>المحّالة: the well wheel crying on its axle as if the camels still drew water.</summary>
        public static AudioClip Pulley
        {
            get
            {
                if (_pulley) return _pulley;
                var d = Buffer(7f);
                uint s = 0x3A11u;
                float ph = 0f, lp = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, u = (t % 1.7f) / 1.7f;
                    float hz = 430f + 210f * Mathf.Sin(Mathf.PI * u) + 60f * Mathf.Sin(Tau * t * 0.31f);
                    ph += Tau * hz * (1f + 0.02f * Mathf.Sin(Tau * 31f * t)) / Rate;
                    float dry = Mathf.Sin(ph) + 0.6f * Mathf.Sin(2.01f * ph) + 0.35f * Mathf.Sin(3.02f * ph);
                    float v = dry * (0.7f + 0.3f * Noise(ref s)) * Mathf.Pow(Mathf.Sin(Mathf.PI * u), 1.4f);
                    lp += (v - lp) * 0.35f;
                    d[i] = lp * Mathf.Clamp01(t / 0.6f) * Mathf.Clamp01((6.1f - t) / 0.12f); // it stops dead
                }
                Tail(d, 0.27f, 0.28f);
                return _pulley = Finish("pulley", d, 0.55f);
            }
        }

        /// <summary>One drop into still water, and the rock repeating it.</summary>
        public static AudioClip Drip
        {
            get
            {
                if (_drip) return _drip;
                var d = Buffer(1.8f);
                float ph = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate;
                    ph += Tau * (880f + 1500f * Mathf.Min(t, 0.05f) * 14f) / Rate;
                    d[i] = t < 0.09f ? Mathf.Sin(ph) * Mathf.Exp(-t * 42f) * Mathf.Min(1f, t * 700f) : 0f;
                }
                Tail(d, 0.19f, 0.42f); Tail(d, 0.31f, 0.34f);
                return _drip = Finish("drip", d, 0.6f);
            }
        }

        /// <summary>Small stones let go by a foot that is not yours.</summary>
        public static AudioClip Pebbles
        {
            get
            {
                if (_pebbles) return _pebbles;
                var d = Buffer(2.4f);
                uint s = 0x9EBBu;
                Ring a = default, b = default;
                a.Tune(1250f, 190f); b.Tune(2700f, 330f);
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate;
                    float x = Noise(ref s) > 0.9991f - 0.0009f * Mathf.Exp(-t * 1.6f) - (t < 1.2f ? 0.0006f : 0f) ? Mathf.Exp(-t * 1.5f) : 0f;
                    d[i] = a.Run(x) * 9f + b.Run(x) * 12f;
                }
                Tail(d, 0.23f, 0.35f);
                return _pebbles = Finish("pebbles", d, 0.55f);
            }
        }

        /// <summary>البومة, in the palms.</summary>
        public static AudioClip Owl
        {
            get
            {
                if (_owl) return _owl;
                var d = Buffer(2.6f);
                uint s = 0x0A71u;
                float ph = 0f, lp = 0f;
                float[] at = { 0.05f, 0.72f, 1.02f }, len = { 0.42f, 0.2f, 0.75f };
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, e = 0f, bend = 0f;
                    for (int k = 0; k < 3; k++)
                    {
                        float u = (t - at[k]) / len[k];
                        if (u > 0f && u < 1f) { e = Mathf.Pow(Mathf.Sin(Mathf.PI * u), 0.7f); bend = Mathf.Sin(Mathf.PI * u); }
                    }
                    ph += Tau * (318f + 32f * bend) / Rate;
                    lp += (Noise(ref s) - lp) * 0.1f;
                    d[i] = (Mathf.Sin(ph) + 0.12f * Mathf.Sin(2f * ph) + lp * 0.5f) * e;
                }
                Tail(d, 0.24f, 0.2f);
                return _owl = Finish("owl", d, 0.5f);
            }
        }

        /// <summary>The tin roof of the station ticking as it cools.</summary>
        public static AudioClip Sheet
        {
            get
            {
                if (_sheet) return _sheet;
                var d = Buffer(2f);
                uint s = 0x7E57u;
                var r = new Ring[4];
                float[] hz = { 212f, 537f, 911f, 1740f };
                for (int k = 0; k < 4; k++) r[k].Tune(hz[k], 6f + 5f * k);
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, x = 0f;
                    foreach (float at in new[] { 0.01f, 0.36f, 0.45f }) if (t >= at && t < at + 0.01f) x += Noise(ref s) * (at < 0.1f ? 1f : 0.35f);
                    for (int k = 0; k < 4; k++) d[i] += r[k].Run(x) * (9f - 1.5f * k);
                }
                return _sheet = Finish("sheet", d, 0.5f);
            }
        }

        /// <summary>A bare foot on a mud roof, heard from the room below: only the weight comes through.</summary>
        public static AudioClip RoofStep
        {
            get
            {
                if (_roof) return _roof;
                var d = Buffer(0.7f);
                uint s = 0x400Fu;
                float lp = 0f, dust = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, n = Noise(ref s);
                    lp += (n - lp) * 0.05f;
                    dust += (n - dust) * 0.3f;
                    d[i] = Mathf.Sin(Tau * 58f * t) * Mathf.Exp(-t * 17f) + lp * Mathf.Exp(-t * 22f) * 3f + dust * 0.07f * Mathf.Exp(-t * 6f) * Mathf.Min(1f, t * 12f);
                }
                return _roof = Finish("roof_step", d, 0.8f);
            }
        }

        /// <summary>A radio with no station to find: hiss, and a carrier that wanders through. Loops.</summary>
        public static AudioClip Static
        {
            get
            {
                if (_static) return _static;
                var d = Buffer(13f);
                uint s = 0x57A7u;
                Ring box = default;
                box.Tune(1150f, 900f);
                float ph = 0f;
                for (int i = 0; i < d.Length; i++)
                {
                    float w = Tau * i / (12f * Rate), n = Noise(ref s);
                    ph += Tau * (740f + 420f * Mathf.Sin(w) + 160f * Mathf.Sin(3f * w + 1f)) / Rate;
                    float fade = 0.35f + 0.65f * Mathf.Pow(0.5f + 0.5f * Mathf.Sin(2f * w + 0.6f), 2f);
                    d[i] = box.Run(n) * 2.2f * fade + Mathf.Sin(ph) * 0.10f * (1f - fade) + (Noise(ref s) > 0.9996f ? 0.8f : 0f);
                }
                return _static = Finish("static", d, 0.5f, 1f);
            }
        }

        /// <summary>Your own breath when you are afraid: in through the mouth, out unsteady. Loops.</summary>
        public static AudioClip Gasp
        {
            get
            {
                if (_gasp) return _gasp;
                var d = Buffer(3.6f);
                uint s = 0x6A59u;
                Ring a = default, b = default;
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate, u = t % 1.8f;
                    bool into = u < 0.7f;
                    if (i % 64 == 0) { a.Tune(into ? 1450f : 820f, 420f); b.Tune(into ? 2700f : 1900f, 700f); }
                    float e = into ? Mathf.Pow(Mathf.Sin(Mathf.PI * u / 0.7f), 1.5f) : u < 1.65f && u > 0.8f ? Mathf.Pow(Mathf.Sin(Mathf.PI * (u - 0.8f) / 0.85f), 1.2f) * (0.8f + 0.2f * Mathf.Sin(Tau * 11f * u)) : 0f;
                    float n = Noise(ref s);
                    d[i] = (a.Run(n) * 2f + b.Run(n)) * e * (into ? 0.8f : 1f);
                }
                return _gasp = Finish("gasp", d, 0.5f);
            }
        }

        /// <summary>Everything is made while the scene loads; none of it may cost a frame in the dark.</summary>
        public static void Warm()
        {
            _ = Crickets; _ = Cave; _ = Dread; _ = Strike; _ = Howl; _ = Creak; _ = Crack; _ = Quern; _ = Pulley;
            _ = Drip; _ = Pebbles; _ = Owl; _ = Sheet; _ = RoofStep; _ = Static; _ = Gasp;
        }
    }
}
