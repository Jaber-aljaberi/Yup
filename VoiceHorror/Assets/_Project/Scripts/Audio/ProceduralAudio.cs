using UnityEngine;

namespace VoiceHorror.Audio
{
    /// <summary>
    /// Synthesized placeholder sounds so the prototype has atmosphere without any audio assets.
    /// Every clip is generated once and cached.
    /// </summary>
    public static class ProceduralAudio
    {
        const int Rate = 44100;
        static AudioClip _drone, _heartbeat, _breath, _wail, _hit, _fail, _step, _pickup, _tape, _waves;

        static AudioClip Make(string name, float seconds, System.Func<int, float, float> sample, int rate = Rate)
        {
            int n = Mathf.CeilToInt(seconds * rate);
            var data = new float[n];
            for (int i = 0; i < n; i++) data[i] = sample(i, i / (float)rate);
            var clip = AudioClip.Create(name, n, 1, rate, false);
            clip.SetData(data, 0);
            return clip;
        }

        static AudioClip _hum;

        /// <summary>
        /// The grandfather's echo: a sung "aa" vowel tracing a maqam bayati phrase on D
        /// (E half-flat is a quarter tone), with glides, vibrato and breath between phrases.
        /// </summary>
        public static AudioClip FatherHum
        {
            get
            {
                if (_hum) return _hum;
                const int rate = 22050;
                // (semitones above D3, seconds); NaN = breath.
                float[] notes =
                {
                    7f, 1.3f, 5f, 0.45f, 3f, 0.45f, 5f, 0.8f, 3f, 0.5f, 1.5f, 0.55f, 0f, 2.1f, float.NaN, 0.9f,
                    3f, 0.6f, 5f, 0.6f, 7f, 0.9f, 8f, 0.5f, 7f, 1.5f, 5f, 0.5f, 3f, 0.5f, 1.5f, 0.45f, 0f, 2.4f, float.NaN, 1.2f,
                };
                float total = 0f;
                for (int i = 1; i < notes.Length; i += 2) total += notes[i];
                double phase = 0;
                uint noise = 0x51A1u;
                float lastSemis = 0f;
                _hum = Make("father_hum", total, (i, t) =>
                {
                    // Find the current note.
                    float acc = 0f, semis = lastSemis, noteStart = 0f, noteLen = 1f;
                    bool breath = false;
                    for (int k = 0; k < notes.Length; k += 2)
                    {
                        if (t < acc + notes[k + 1])
                        {
                            noteStart = acc; noteLen = notes[k + 1];
                            if (float.IsNaN(notes[k])) breath = true; else semis = notes[k];
                            break;
                        }
                        acc += notes[k + 1];
                    }
                    float local = t - noteStart;
                    if (!breath)
                    {
                        // Portamento into each note, then vibrato that deepens on long notes.
                        float glide = Mathf.Clamp01(local / 0.12f);
                        semis = Mathf.Lerp(lastSemis, semis, glide);
                        if (glide >= 1f) lastSemis = semis;
                        semis += Mathf.Sin(t * 2f * Mathf.PI * 5.4f) * 0.22f * Mathf.Clamp01(local / 0.5f);
                    }
                    float f0 = 146.83f * Mathf.Pow(2f, semis / 12f);
                    phase += 2.0 * System.Math.PI * f0 / rate;
                    float voice = 0f;
                    for (int h = 1; h <= 22; h++)
                    {
                        float hf = f0 * h;
                        if (hf > 4200f) break;
                        float formant = Mathf.Exp(-Mathf.Pow((hf - 700f) / 180f, 2f)) + 0.6f * Mathf.Exp(-Mathf.Pow((hf - 1150f) / 220f, 2f)) + 0.04f;
                        voice += Mathf.Sin((float)(phase * h)) * formant / Mathf.Sqrt(h);
                    }
                    noise ^= noise << 13; noise ^= noise >> 17; noise ^= noise << 5;
                    float n = ((noise & 0xFFFF) / 32768f - 1f);
                    float env = breath ? 0f : Mathf.Clamp01(local / 0.08f) * Mathf.Clamp01((noteLen - local) / 0.05f + (local > noteLen - 0.05f ? 0f : 1f));
                    return breath ? n * 0.015f * Mathf.Sin(Mathf.PI * Mathf.Clamp01(local / noteLen)) : (voice * 0.12f + n * 0.01f) * env;
                }, rate);
                return _hum;
            }
        }

        static float Noise(ref uint state)
        {
            state ^= state << 13; state ^= state >> 17; state ^= state << 5;
            return (state & 0xFFFFFF) / (float)0x7FFFFF - 1f;
        }

        /// <summary>Low, slowly beating drone (loops seamlessly: 8 s with integer cycles).</summary>
        public static AudioClip Drone => _drone ? _drone : _drone = Make("drone", 8f, (i, t) =>
        {
            float a = Mathf.Sin(2 * Mathf.PI * 55f * t) * 0.35f;
            float b = Mathf.Sin(2 * Mathf.PI * 55.5f * t) * 0.3f;
            float c = Mathf.Sin(2 * Mathf.PI * 82.5f * t) * 0.12f * (0.5f + 0.5f * Mathf.Sin(2 * Mathf.PI * 0.25f * t));
            float d = Mathf.Sin(2 * Mathf.PI * 110.125f * t) * 0.05f;
            return (a + b + c + d) * 0.6f;
        });

        public static AudioClip Heartbeat => _heartbeat ? _heartbeat : _heartbeat = Make("heartbeat", 1f, (i, t) =>
        {
            float Beat(float t0) { float x = t - t0; return x < 0 ? 0 : Mathf.Exp(-x * 28f) * Mathf.Sin(2 * Mathf.PI * 48f * x); }
            return (Beat(0f) + 0.7f * Beat(0.22f)) * 0.9f;
        });

        public static AudioClip Waves
        {
            get
            {
                if (_waves) return _waves;
                uint s = 0x1234567u; float lp = 0f;
                _waves = Make("waves", 10f, (i, t) =>
                {
                    lp += (Noise(ref s) - lp) * 0.02f;
                    float swell = 0.4f + 0.6f * Mathf.Pow(0.5f + 0.5f * Mathf.Sin(2 * Mathf.PI * 0.1f * t), 2f);
                    return lp * swell * 3f;
                });
                return _waves;
            }
        }

        /// <summary>Creature breathing: filtered noise with a slow in/out envelope.</summary>
        public static AudioClip Breath
        {
            get
            {
                if (_breath) return _breath;
                uint s = 0xBEEFu; float lp = 0f;
                _breath = Make("breath", 3f, (i, t) =>
                {
                    lp += (Noise(ref s) - lp) * 0.08f;
                    float env = Mathf.Pow(Mathf.Sin(Mathf.PI * (t % 1.5f) / 1.5f), 2f);
                    return lp * env * 1.6f;
                });
                return _breath;
            }
        }

        /// <summary>Sentinel wail: falling, wavering tone with noise.</summary>
        public static AudioClip Wail
        {
            get
            {
                if (_wail) return _wail;
                // A woman's scream that breaks: a rough throat through three moving resonances, and its echo.
                const int rate = 22050;
                uint s = 0xC0FFEEu; float phase = 0f, drift = 0f;
                var y1 = new float[3]; var y2 = new float[3];
                var past = new float[Mathf.CeilToInt(2.8f * rate)];
                _wail = Make("wail", 2.8f, (i, t) =>
                {
                    float u = Mathf.Clamp01(t / 2f), n = Noise(ref s);
                    drift += (n - drift) * 0.004f;
                    float f = Mathf.Lerp(430f, 760f, Mathf.SmoothStep(0f, 1f, t / 0.28f)) * Mathf.Lerp(1f, 0.52f, Mathf.SmoothStep(0.45f, 1f, u));
                    f *= 1f + 0.035f * Mathf.Sin(2f * Mathf.PI * 6.3f * t) + drift * 1.4f;
                    phase += f / rate;
                    float saw = 2f * (phase % 1f) - 1f, under = 2f * ((phase * 0.5f) % 1f) - 1f;
                    float rough = Mathf.Clamp01((t - 0.35f) * 1.6f);              // the voice tears as it goes on
                    float src = saw * (1f - 0.45f * rough) + under * 0.6f * rough + n * (0.18f + 0.35f * rough);
                    src *= 1f - 0.5f * rough * Mathf.Max(0f, Mathf.Sin(2f * Mathf.PI * 71f * t));
                    float sum = 0f;
                    for (int r = 0; r < 3; r++)
                    {
                        float hz = r == 0 ? Mathf.Lerp(980f, 640f, u) : r == 1 ? Mathf.Lerp(1650f, 1150f, u) : 3100f, w = r == 0 ? 130f : r == 1 ? 170f : 260f;
                        float q = Mathf.Exp(-Mathf.PI * w / rate), y = src * (1f - q) + 2f * q * Mathf.Cos(2f * Mathf.PI * hz / rate) * y1[r] - q * q * y2[r];
                        y2[r] = y1[r]; y1[r] = y;
                        sum += y * (r == 0 ? 1f : r == 1 ? 0.8f : 0.45f);
                    }
                    float dry = sum * Mathf.Min(1f, t * 14f) * Mathf.Clamp01((2f - t) * 2.2f);
                    int back = i - (int)(0.21f * rate);
                    past[i] = dry + (back >= 0 ? past[back] * 0.34f : 0f);
                    return Mathf.Clamp(past[i] * 1.5f, -0.95f, 0.95f) * Mathf.Clamp01((2.8f - t) * 8f);
                }, rate);
                return _wail;
            }
        }

        /// <summary>A bright consonant chord: what a successful song sounds like.</summary>
        public static AudioClip Hit => _hit ? _hit : _hit = Make("hit", 1.4f, (i, t) =>
        {
            float env = Mathf.Exp(-t * 2.5f) * Mathf.Min(1f, t * 60f);
            float s = Mathf.Sin(2 * Mathf.PI * 220f * t) + 0.7f * Mathf.Sin(2 * Mathf.PI * 277.18f * t)
                    + 0.6f * Mathf.Sin(2 * Mathf.PI * 329.63f * t) + 0.3f * Mathf.Sin(2 * Mathf.PI * 440f * t);
            return s * env * 0.25f;
        });

        /// <summary>A sour, detuned cluster: the song failed.</summary>
        public static AudioClip Fail => _fail ? _fail : _fail = Make("fail", 1.0f, (i, t) =>
        {
            float env = Mathf.Exp(-t * 3.5f) * Mathf.Min(1f, t * 40f);
            float s = Mathf.Sin(2 * Mathf.PI * 196f * t) + Mathf.Sin(2 * Mathf.PI * 207.6f * t) + 0.6f * Mathf.Sin(2 * Mathf.PI * 293.7f * t);
            return s * env * 0.25f;
        });

        public static AudioClip Step
        {
            get
            {
                if (_step) return _step;
                uint s = 0xABCDu; float lp = 0f;
                _step = Make("step", 0.18f, (i, t) =>
                {
                    lp += (Noise(ref s) - lp) * 0.3f;
                    return lp * Mathf.Exp(-t * 30f) * 0.8f;
                });
                return _step;
            }
        }

        static AudioClip _sand, _stone, _name;

        /// <summary>A footstep in sand or on rock.</summary>
        public static AudioClip StepOn(bool stone) => stone ? StoneStep : SandStep;

        /// <summary>Heel sinks, then the toe pushes off: two soft bursts of grains.</summary>
        static AudioClip SandStep
        {
            get
            {
                if (_sand) return _sand;
                uint s = 0x5A4Du; float low = 0f, mid = 0f, grain = 0f;
                _sand = Make("sand_step", 0.34f, (i, t) =>
                {
                    float n = Noise(ref s);
                    low += (n - low) * 0.035f;
                    mid += (n - mid) * 0.45f;
                    if (i % 90 == 0) grain = 0.35f + 0.65f * Mathf.Abs(Noise(ref s));
                    float heel = Mathf.Clamp01(t / 0.008f) * Mathf.Exp(-t * 26f);
                    float u = t - 0.12f;
                    float toe = u < 0f ? 0f : Mathf.Clamp01(u / 0.03f) * Mathf.Exp(-u * 20f);
                    return low * heel * 2.6f + (mid - low) * grain * (heel * 0.5f + toe * 0.6f);
                });
                return _sand;
            }
        }

        static AudioClip StoneStep
        {
            get
            {
                if (_stone) return _stone;
                uint s = 0x7101u; float lp = 0f;
                _stone = Make("stone_step", 0.4f, (i, t) =>
                {
                    lp += (Noise(ref s) - lp) * 0.3f;
                    float body = Mathf.Sin(2f * Mathf.PI * 118f * t) * Mathf.Exp(-t * 34f) * 0.6f;
                    float scrape = lp * (Mathf.Exp(-t * 55f) + 0.12f * Mathf.Exp(-t * 9f)); // the rock keeps a little of it
                    return (body + scrape) * Mathf.Clamp01(t / 0.002f);
                });
                return _stone;
            }
        }

        /// <summary>
        /// "Naa-yef", whispered: breath noise through three moving resonances (n, aa, y, i), then the f at the lips.
        /// </summary>
        public static AudioClip WhisperedName
        {
            get
            {
                if (_name) return _name;
                const int rate = 22050;
                // time, F1, F2, F3, loudness of the throat, loudness of the f
                float[,] k =
                {
                    { 0.00f, 260f, 1050f, 2300f, 0.00f, 0.00f }, { 0.05f, 260f, 1050f, 2300f, 0.35f, 0.00f }, { 0.13f, 300f, 1200f, 2400f, 0.35f, 0.00f },
                    { 0.20f, 740f, 1280f, 2500f, 1.00f, 0.00f }, { 0.52f, 720f, 1300f, 2500f, 0.90f, 0.00f }, { 0.66f, 310f, 2200f, 2950f, 0.75f, 0.00f },
                    { 0.84f, 400f, 1950f, 2700f, 0.60f, 0.00f }, { 0.92f, 400f, 1700f, 2600f, 0.10f, 0.45f }, { 1.12f, 400f, 1700f, 2600f, 0.00f, 0.40f },
                    { 1.30f, 400f, 1700f, 2600f, 0.00f, 0.00f },
                };
                uint s = 0x2F6Bu; float last = 0f;
                var y1 = new float[3]; var y2 = new float[3]; var f = new float[6];
                float[] width = { 110f, 140f, 200f }, gain = { 1f, 1.9f, 1.3f };
                _name = Make("name", 1.3f, (i, t) =>
                {
                    int a = 0;
                    while (a < k.GetLength(0) - 2 && t > k[a + 1, 0]) a++;
                    float u = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(k[a, 0], k[a + 1, 0], t));
                    for (int c = 1; c < 6; c++) f[c] = Mathf.Lerp(k[a, c], k[a + 1, c], u);
                    float n = Noise(ref s), sum = 0f;
                    for (int r = 0; r < 3; r++)
                    {
                        float q = Mathf.Exp(-Mathf.PI * width[r] / rate);
                        float y = n * (1f - q) + 2f * q * Mathf.Cos(2f * Mathf.PI * f[r + 1] / rate) * y1[r] - q * q * y2[r];
                        y2[r] = y1[r]; y1[r] = y;
                        sum += y * gain[r];
                    }
                    float hiss = n - last; // f is all lips: the high end of the noise
                    last = n;
                    return Mathf.Clamp(sum * f[4] * 1.1f + hiss * f[5] * 0.3f, -0.95f, 0.95f);
                }, rate);
                return _name;
            }
        }

        static AudioClip _clap, _knock;

        /// <summary>One slow handclap per 0.8 s beat (samri).</summary>
        public static AudioClip Clap
        {
            get
            {
                if (_clap) return _clap;
                uint s = 0x7731u; float lp = 0f;
                _clap = Make("clap", 0.8f, (i, t) =>
                {
                    float n = Noise(ref s);
                    lp += (n - lp) * 0.55f;
                    float e = Mathf.Exp(-t * 55f) + 0.5f * Mathf.Exp(-Mathf.Abs(t - 0.011f) * 260f) + 0.12f * Mathf.Exp(-t * 11f);
                    return (n - lp * 0.6f) * e * 0.7f;
                });
                return _clap;
            }
        }

        /// <summary>A knuckle on an old plank door.</summary>
        public static AudioClip Knock
        {
            get
            {
                if (_knock) return _knock;
                uint s = 0x1A2Bu; float lp = 0f;
                _knock = Make("knock", 0.4f, (i, t) =>
                {
                    lp += (Noise(ref s) - lp) * 0.2f;
                    float body = Mathf.Sin(2f * Mathf.PI * 118f * t) * Mathf.Exp(-t * 22f) + 0.5f * Mathf.Sin(2f * Mathf.PI * 263f * t) * Mathf.Exp(-t * 38f);
                    return body * 0.75f + lp * Mathf.Exp(-t * 90f);
                });
                return _knock;
            }
        }

        static AudioClip _mortar, _crumble, _gust, _wind;

        /// <summary>النجر: a brass pestle in a brass mortar.</summary>
        public static AudioClip Mortar => _mortar ? _mortar : _mortar = Make("mortar", 1.6f, (i, t) =>
        {
            float s = Mathf.Sin(2f * Mathf.PI * 1180f * t) * Mathf.Exp(-t * 4.2f) + 0.7f * Mathf.Sin(2f * Mathf.PI * 1893f * t) * Mathf.Exp(-t * 5.5f)
                    + 0.5f * Mathf.Sin(2f * Mathf.PI * 3170f * t) * Mathf.Exp(-t * 9f) + 0.9f * Mathf.Sin(2f * Mathf.PI * 210f * t) * Mathf.Exp(-t * 30f);
            return s * 0.24f * Mathf.Min(1f, t * 900f);
        });

        /// <summary>Dry mud letting go of a door.</summary>
        public static AudioClip Crumble
        {
            get
            {
                if (_crumble) return _crumble;
                uint s = 0x51CEu; float lp = 0f, hit = 0f;
                _crumble = Make("crumble", 2.2f, (i, t) =>
                {
                    float n = Noise(ref s);
                    if (n > 0.9965f) hit = 1f;              // clods landing
                    hit *= 0.9992f;
                    lp += (n - lp) * 0.16f;
                    return lp * (Mathf.Exp(-t * 2.4f) * 1.1f + hit * Mathf.Exp(-t * 1.2f) * 0.8f);
                });
                return _crumble;
            }
        }

        /// <summary>One long gust in a tunnel (the cave breathing).</summary>
        public static AudioClip Gust
        {
            get
            {
                if (_gust) return _gust;
                uint s = 0x9E37u; float a = 0f, b = 0f;
                _gust = Make("gust", 6f, (i, t) =>
                {
                    float n = Noise(ref s), k = Mathf.Sin(Mathf.PI * t / 6f);
                    a += (n - a) * (0.01f + 0.05f * k);
                    b += (a - b) * 0.2f;
                    return b * k * 3.2f;
                });
                return _gust;
            }
        }

        /// <summary>A light wind in the open: soft, low air with no whistle in it. Loops.</summary>
        public static AudioClip Wind
        {
            get
            {
                if (_wind) return _wind;
                const float length = 14f, join = 2f;
                uint s = 0x51EEDu;
                float a = 0f, b = 0f, c = 0f, floor = 0f;
                double sum = 0;
                int n = Mathf.CeilToInt(length * Rate), over = Mathf.CeilToInt(join * Rate);
                var d = new float[n + over];
                for (int i = 0; i < d.Length; i++)
                {
                    float w = 2f * Mathf.PI * i / n;                         // everything slow comes round with the loop
                    float open = 0.5f + 0.3f * Mathf.Sin(2f * w) + 0.2f * Mathf.Sin(5f * w + 1.3f);
                    float k = 0.030f + 0.035f * open;                        // 200 to 450 Hz
                    a += (Noise(ref s) - a) * k;
                    b += (a - b) * k;
                    c += (b - c) * 0.16f;
                    floor += (c - floor) * 0.009f;                           // no rumble under 60 Hz
                    d[i] = (c - floor) * (0.65f + 0.35f * open);
                }
                for (int i = 0; i < over; i++) { float x = i / (float)over; d[i] = d[i] * Mathf.Sqrt(x) + d[n + i] * Mathf.Sqrt(1f - x); }
                for (int i = 0; i < n; i++) sum += d[i] * d[i];
                float gain = 0.12f / Mathf.Sqrt((float)(sum / n));
                _wind = Make("wind", length, (i, t) => Mathf.Clamp(d[i] * gain, -1f, 1f));
                return _wind;
            }
        }

        public static AudioClip Pickup => _pickup ? _pickup : _pickup = Make("pickup", 0.6f, (i, t) =>
        {
            float f = t < 0.15f ? 660f : 880f;
            return Mathf.Sin(2 * Mathf.PI * f * t) * Mathf.Exp(-t * 5f) * 0.3f;
        });

        /// <summary>Cassette click + hiss (tape logs).</summary>
        public static AudioClip Tape
        {
            get
            {
                if (_tape) return _tape;
                uint s = 0x7A7Eu;
                _tape = Make("tape", 1.2f, (i, t) =>
                {
                    float click = t < 0.02f ? Noise(ref s) * 0.9f : 0f;
                    return click + Noise(ref s) * 0.04f;
                });
                return _tape;
            }
        }

        public static AudioSource MakeSource(GameObject host, AudioClip clip, bool loop, float volume, float spatial, float maxDistance = 30f)
        {
            var src = host.AddComponent<AudioSource>();
            src.clip = clip;
            src.loop = loop;
            src.volume = volume;
            src.spatialBlend = spatial;
            src.rolloffMode = AudioRolloffMode.Linear;
            src.minDistance = 1f;
            src.maxDistance = maxDistance;
            src.playOnAwake = false;
            return src;
        }
    }
}
