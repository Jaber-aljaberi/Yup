using UnityEngine;

namespace VoiceHorror.Audio
{
    /// <summary>
    /// What people sang and listened to in 1977, made in code like every other sound here. Two old samri verses
    /// (docs/STORY.md §9) sung on the vowels of their own words, and a newsreader heard through a small loudspeaker.
    /// The words are in the subtitles; the melodies are written for the game, not taken from any recording.
    /// </summary>
    public static class OldVoices
    {
        const int Rate = NightAudio.Rate;
        const float Tau = Mathf.PI * 2f;

        /// <summary>One syllable: its vowel, semitones above the tonic (bayati: 1.5 is the quarter-flat second), eighths of a bar.</summary>
        readonly struct Syllable
        {
            public readonly char vowel;
            public readonly float semis;
            public readonly int beats;
            public Syllable(char vowel, float semis, int beats) { this.vowel = vowel; this.semis = semis; this.beats = beats; }
        }

        static Syllable S(char v, float semis, int beats) => new Syllable(v, semis, beats);

        /// <summary>«سقى صوب الحيا مزنٍ تهامى، على قبرٍ بتلعات الحجازي»: what the two rows never finished.</summary>
        static readonly Syllable[] Saqa =
        {
            S('a', 5f, 1), S('a', 7f, 2), S('o', 5f, 2), S('a', 3f, 3), S('a', 5f, 1), S('a', 5f, 2), S('u', 3f, 2), S('i', 1.5f, 3), S('i', 3f, 1), S('a', 1.5f, 2), S('a', 0f, 5),
            S('a', 3f, 1), S('a', 5f, 2), S('a', 7f, 2), S('i', 8f, 3), S('i', 7f, 1), S('a', 5f, 2), S('a', 3f, 2), S('i', 5f, 3), S('i', 3f, 1), S('a', 1.5f, 2), S('i', 0f, 5),
        };

        /// <summary>«يا ذا الحمام اللي سجع بلحون، وش بك على عيني تبكيها»: on Manahi's radio, and what Wadha hums.</summary>
        static readonly Syllable[] Hamam =
        {
            S('a', 0f, 2), S('a', 3f, 2), S('a', 5f, 1), S('a', 7f, 3), S('i', 8f, 2), S('i', 7f, 2), S('a', 5f, 1), S('a', 3f, 3), S('i', 5f, 3), S('u', 3f, 5),
            S('i', 5f, 2), S('i', 7f, 2), S('a', 5f, 1), S('a', 3f, 3), S('e', 5f, 2), S('i', 3f, 2), S('i', 1.5f, 1), S('a', 3f, 3), S('i', 1.5f, 3), S('a', 0f, 5),
        };

        static AudioClip _rows, _lullaby, _radioSong, _announcer, _murmur, _fatherCall, _child;

        /// <summary>The two rows, very low: men's voices together, the big drum and the palms. Loops.</summary>
        public static AudioClip Rows => _rows ? _rows : _rows = Sing("samri_rows", Saqa, 98f, 0.30f, 5, false, 0.55f, false);
        /// <summary>A woman putting a child to sleep. Loops.</summary>
        public static AudioClip Lullaby => _lullaby ? _lullaby : _lullaby = Sing("lullaby", Hamam, 220f, 0.36f, 1, true, 0f, false);
        /// <summary>The same song as a small battery set gives it. Loops.</summary>
        public static AudioClip RadioSong => _radioSong ? _radioSong : _radioSong = Sing("radio_song", Hamam, 146.8f, 0.27f, 3, false, 0.8f, true);

        static void Vowel(char v, bool woman, out float a, out float b, out float c)
        {
            switch (v)
            {
                case 'i': a = 310f; b = 2150f; c = 2850f; break;
                case 'e': a = 460f; b = 1850f; c = 2600f; break;
                case 'o': a = 480f; b = 900f; c = 2450f; break;
                case 'u': a = 330f; b = 780f; c = 2350f; break;
                default: a = 690f; b = 1180f; c = 2500f; break;
            }
            if (woman) { a *= 1.16f; b *= 1.16f; c *= 1.14f; }
        }

        /// <summary>A throat: a buzzing source and three resonances that slide from one vowel to the next.</summary>
        struct Throat
        {
            NightAudio.Ring _a, _b, _c;
            float _fa, _fb, _fc, _phase, _soft;

            public void Shape(char vowel, bool woman, float speed)
            {
                Vowel(vowel, woman, out float a, out float b, out float c);
                if (_fa <= 0f) { _fa = a; _fb = b; _fc = c; }
                _fa += (a - _fa) * speed; _fb += (b - _fb) * speed; _fc += (c - _fc) * speed;
                _a.Tune(_fa, 150f); _b.Tune(_fb, 120f); _c.Tune(_fc, 190f);
            }

            public float Run(float hz, float breath)
            {
                _phase += hz / Rate;
                _phase -= Mathf.Floor(_phase);
                float x = Mathf.Pow(1f - _phase, 3f) - 0.25f; // closes sharply, opens slowly
                _soft += (x - _soft) * 0.55f;
                x = _soft + breath;
                return _a.Run(x) * 1.0f + _b.Run(x) * 0.55f + _c.Run(x) * 0.22f;
            }
        }

        static AudioClip Sing(string name, Syllable[] verse, float tonic, float beat, int voices, bool woman, float drum, bool radio)
        {
            int beats = 0;
            foreach (var s in verse) beats += s.beats;
            const float tail = 1f;
            float total = beats * beat;
            var d = NightAudio.Buffer(total + tail);
            for (int v = 0; v < voices; v++)
            {
                // No two men start together or agree about the note.
                float late = v * 0.021f, off = (v - (voices - 1) * 0.5f) * 0.11f, wobble = 4.7f + v * 0.37f;
                uint noise = 0x3A71u + (uint)v * 977u;
                var throat = new Throat();
                int at = 0;
                float start = late, semis = verse[0].semis, from = semis, loud = 0f;
                float gain = 1f / Mathf.Sqrt(voices);
                for (int i = 0; i < d.Length; i++)
                {
                    float t = i / (float)Rate;
                    while (at < verse.Length - 1 && t >= start + verse[at].beats * beat) { start += verse[at].beats * beat; from = semis; at++; }
                    var s = verse[at];
                    float local = t - start, len = s.beats * beat;
                    if (local < 0f) continue;
                    if (local > len) break;
                    semis = Mathf.Lerp(from, s.semis, Mathf.SmoothStep(0f, 1f, local / 0.13f));
                    // The long notes are turned, as they are in Najd: up a step and back before they settle.
                    float turn = s.beats >= 3 && local > 0.35f * len && local < 0.35f * len + 0.24f ? 1.3f * Mathf.Sin(Mathf.PI * (local - 0.35f * len) / 0.24f) : 0f;
                    float vib = Mathf.Sin(Tau * wobble * t + v) * 0.20f * Mathf.Clamp01((local - 0.25f) / 0.5f);
                    if (i % 32 == 0) throat.Shape(s.vowel, woman, 0.05f);
                    float n = NightAudio.Noise(ref noise);
                    float env = 0.25f + 0.75f * Mathf.SmoothStep(0f, 1f, local / 0.07f);           // the consonant
                    if (s.beats >= 5) env *= Mathf.Clamp01((len - local) / 0.45f);                    // the breath at the end of a line
                    loud += (env - loud) * 0.006f; // a throat has no clicks in it
                    d[i] += throat.Run(tonic * Mathf.Pow(2f, (semis + turn + vib + off) / 12f), n * (woman ? 0.05f : 0.025f)) * loud * gain;
                }
            }
            Normalize(d, 1f);
            if (drum > 0f) Drum(d, beat, beats, drum);
            if (radio) Loudspeaker(d);
            return NightAudio.Finish(name, d, woman ? 0.5f : 0.6f, tail);
        }

        /// <summary>الطار: the open stroke on one and five, the rim between, and palms on the rim.</summary>
        static void Drum(float[] d, float beat, int beats, float level)
        {
            uint noise = 0x77A1u;
            for (int k = 0; k < beats; k++)
            {
                int step = k % 8;
                bool open = step == 0 || step == 5, rim = step == 3 || step == 6;
                if (!open && !rim) continue;
                int at = Mathf.RoundToInt(k * beat * Rate), n = Mathf.RoundToInt(0.5f * Rate);
                float lp = 0f;
                for (int i = 0; i < n && at + i < d.Length; i++)
                {
                    float t = i / (float)Rate, x = NightAudio.Noise(ref noise);
                    lp += (x - lp) * 0.35f;
                    d[at + i] += open
                        ? level * (Mathf.Sin(Tau * (82f + 38f * Mathf.Exp(-t * 34f)) * t) * Mathf.Exp(-t * 8f) + lp * 0.30f * Mathf.Exp(-t * 70f))
                        : level * ((x - lp) * 0.42f * Mathf.Exp(-t * 62f) + Mathf.Sin(Tau * 310f * t) * 0.22f * Mathf.Exp(-t * 30f));
                }
            }
        }

        /// <summary>
        /// A man reading the news: the rise and fall of speech and nothing that can be made out, because the
        /// words are in the subtitle. Loops.
        /// </summary>
        public static AudioClip Announcer => _announcer ? _announcer : _announcer = Speech("announcer", 98f, 142f, 0.11f, true);

        /// <summary>A man talking low, close by, with your ear against his back: no words, only the voice. Loops.</summary>
        public static AudioClip Murmur => _murmur ? _murmur : _murmur = Speech("murmur", 82f, 112f, 0.13f, false);

        static readonly Syllable[] Nayef = { S('a', 0f, 3), S('a', 3f, 5), S('a', 5f, 4), S('e', 3f, 3), S('e', 1.5f, 5) };
        static readonly Syllable[] Yubah = { S('u', 0f, 1), S('a', 3f, 2), S('a', 4.5f, 3) };

        /// <summary>«يا نايف»: called across open ground, the way herdsmen call, long and falling.</summary>
        public static AudioClip FatherCall => _fatherCall ? _fatherCall : _fatherCall = Sing("father_call", Nayef, 138f, 0.13f, 1, false, 0f, false);
        /// <summary>«يبه؟»: a boy of seven, asking.</summary>
        public static AudioClip Child => _child ? _child : _child = Sing("child", Yubah, 262f, 0.13f, 1, true, 0f, true);

        static AudioClip Speech(string name, float low, float high, float shortest, bool loudspeaker)
        {
            const float total = 12f, tail = 0.5f;
            var d = NightAudio.Buffer(total + tail);
            uint pick = 0x9E11u, noise = 0x1F35u;
            var throat = new Throat();
            const string vowels = "aaaiiueaaio";
            float t0 = 0f, loud = 0f, len = 0.18f, phrase = 0f, phraseLen = 2.7f, hz = high * 0.9f, stress = 1f, hiss = 0f;
            char vowel = 'a';
            bool pause = false;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)Rate;
                if (t - t0 >= len)
                {
                    t0 = t;
                    if (pause) { pause = false; phrase = t; phraseLen = 1.9f + 1.2f * Next(ref pick); }
                    else pause = t - phrase > phraseLen;
                    len = pause ? 0.34f : shortest + 0.12f * Next(ref pick);
                    vowel = vowels[Mathf.Min(vowels.Length - 1, (int)(Next(ref pick) * vowels.Length))];
                    stress = 0.6f + 0.4f * Next(ref pick);
                    hiss = Next(ref pick) > 0.68f ? 1f : 0f;
                }
                float u = (t - t0) / len, along = Mathf.Clamp01((t - phrase) / phraseLen);
                float want = Mathf.Lerp(high, low, along) * (0.94f + 0.16f * stress);              // every sentence comes down to its end
                hz += (want - hz) * 0.0009f;
                if (i % 32 == 0) throat.Shape(vowel, false, 0.10f);
                float n = NightAudio.Noise(ref noise);
                float env = pause ? 0f : stress * Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Clamp01(u * 0.92f + 0.04f)), 0.6f);
                loud += (env - loud) * 0.012f;
                d[i] = throat.Run(hz, n * 0.03f) * loud + (pause ? 0f : hiss * n * 0.10f * Mathf.Exp(-u * 9f));
            }
            Normalize(d, 1f);
            if (loudspeaker) Loudspeaker(d); else Through(d);
            return NightAudio.Finish(name, d, 0.6f, tail);
        }

        /// <summary>Cloth and a rib cage in the way: the top of the voice is gone.</summary>
        static void Through(float[] d)
        {
            float a = 0f, b = 0f;
            for (int i = 0; i < d.Length; i++) { a += (d[i] - a) * 0.16f; b += (a - b) * 0.16f; d[i] = b; }
        }

        static float Next(ref uint s) => 0.5f + 0.5f * NightAudio.Noise(ref s);

        /// <summary>A paper cone a hand wide: nothing low, nothing high, a little torn, and the band drifting under it.</summary>
        static void Loudspeaker(float[] d)
        {
            uint noise = 0x60D5u;
            float low = 0f, a = 0f, b = 0f;
            for (int i = 0; i < d.Length; i++)
            {
                float t = i / (float)Rate, n = NightAudio.Noise(ref noise);
                low += (d[i] - low) * 0.085f;
                float x = (float)System.Math.Tanh((d[i] - low) * 2.4f);
                a += (x - a) * 0.48f;
                b += (a - b) * 0.48f;
                d[i] = b * (0.82f + 0.18f * Mathf.Sin(Tau * 0.31f * t)) + n * 0.035f;
            }
        }

        static void Normalize(float[] d, float peak)
        {
            float top = 1e-5f;
            foreach (float x in d) top = Mathf.Max(top, Mathf.Abs(x));
            for (int i = 0; i < d.Length; i++) d[i] *= peak / top;
        }

        public static void Warm() { _ = Rows; _ = Lullaby; _ = RadioSong; _ = Announcer; }
    }
}
