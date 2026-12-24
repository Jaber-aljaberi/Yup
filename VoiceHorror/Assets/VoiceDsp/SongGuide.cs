using System;
using System.Collections.Generic;

namespace VoiceHorror.Dsp
{
    /// <summary>
    /// Follows a song while it is being sung: where the voice is against the stored melody, in the singer's own key.
    /// It is a guide for the eye and never changes a score. <see cref="VoiceScorer"/> judges the finished performance.
    /// </summary>
    public sealed class SongGuide
    {
        public readonly struct Point
        {
            public readonly float Time, Semitones;
            public readonly bool Near;
            public Point(float time, float semitones, bool near) { Time = time; Semitones = semitones; Near = near; }
        }

        /// <summary>Singing a little ahead or behind is not a wrong note.</summary>
        public float SlackSec = 0.35f;
        public float NearSemitones = 1.6f;
        /// <summary>How many of the latest points <see cref="Match01"/> looks at.</summary>
        public int Window = 14;

        float[] _melody = Array.Empty<float>();
        float _hop = 0.01f;
        readonly List<float> _times = new List<float>(), _midi = new List<float>(), _gaps = new List<float>();
        readonly List<Point> _points = new List<Point>();

        /// <summary>The voice so far, in the same semitones as the melody (the singer's key taken out).</summary>
        public IReadOnlyList<Point> Points => _points;
        public bool HasMelody => _melody.Length > 0;
        public float Duration => _melody.Length * _hop;
        /// <summary>0..1: how much of the last second or so was on the melody.</summary>
        public float Match01 { get; private set; }
        public float Lowest { get; private set; }
        public float Highest { get; private set; }

        public void Begin(TakeFeatures take, float hopSec)
        {
            _times.Clear();
            _midi.Clear();
            _points.Clear();
            Match01 = 0f;
            _melody = take?.PitchSemitones ?? Array.Empty<float>();
            _hop = Math.Max(1e-4f, hopSec);
            Lowest = float.MaxValue;
            Highest = float.MinValue;
            foreach (var p in _melody)
            {
                if (float.IsNaN(p)) continue;
                Lowest = Math.Min(Lowest, p);
                Highest = Math.Max(Highest, p);
            }
            if (Lowest > Highest) { Lowest = -1f; Highest = 1f; _melody = Array.Empty<float>(); }
        }

        /// <summary>The melody at a time; NaN in its rests and outside it.</summary>
        public float MelodyAt(float time)
        {
            int i = (int)Math.Round(time / _hop);
            return i < 0 || i >= _melody.Length ? float.NaN : _melody[i];
        }

        public void Feed(float time, bool voiced, float hz)
        {
            if (!HasMelody || !voiced || hz <= 0f) return;
            float midi = DspMath.HzToMidi(hz);
            // A detector now and then answers an octave off; a voice does not jump like that between two moments.
            if (_midi.Count > 0)
            {
                float jump = midi - _midi[_midi.Count - 1];
                if (Math.Abs(jump) > 9f) midi -= 12f * (float)Math.Round(jump / 12f);
            }
            _times.Add(time);
            _midi.Add(midi);

            float key = Key();
            _points.Clear();
            for (int i = 0; i < _midi.Count; i++) _points.Add(new Point(_times[i], _midi[i] - key, IsNear(_times[i], _midi[i] - key)));

            int from = Math.Max(0, _points.Count - Window), near = 0;
            for (int i = from; i < _points.Count; i++) if (_points[i].Near) near++;
            Match01 = near / (float)(_points.Count - from);
        }

        /// <summary>The key being sung in: the middle distance between voice and melody. Sharper with every note.</summary>
        float Key()
        {
            _gaps.Clear();
            for (int i = 0; i < _midi.Count; i++)
            {
                float m = MelodyAt(_times[i]);
                if (!float.IsNaN(m)) _gaps.Add(_midi[i] - m);
            }
            return _gaps.Count == 0 ? _midi[0] : DspMath.Median(_gaps);
        }

        bool IsNear(float time, float semitones)
        {
            for (float d = -SlackSec; d <= SlackSec; d += _hop * 2f)
            {
                float m = MelodyAt(time + d);
                if (!float.IsNaN(m) && Math.Abs(m - semitones) <= NearSemitones) return true;
            }
            return false;
        }
    }
}
