using System;
using System.Collections.Generic;

namespace VoiceHorror.Dsp
{
    /// <summary>
    /// Finds the beginnings of sounds in a stream of levels: a voice that starts, or that dips and rises again
    /// ("tan-tan-ta"). Used to read a rhythm out of whatever the player says, claps or hums.
    /// </summary>
    public sealed class OnsetTracker
    {
        public float ThresholdDb = -45f;
        /// <summary>How far the level must fall from its last peak before a new rise counts as a new beat.</summary>
        public float DipDb = 6f;
        public float RiseDb = 5f;
        public float MinGapSec = 0.09f;

        readonly List<float> _onsets = new List<float>();
        float _time, _peak, _valley;
        bool _on;

        public IReadOnlyList<float> Onsets => _onsets;
        public float Time => _time;
        public float SilentFor { get; private set; }

        public void Reset()
        {
            _onsets.Clear();
            _time = 0f;
            _on = false;
            _peak = _valley = DspMath.MinDb;
            SilentFor = 0f;
        }

        /// <returns>True on the chunk where a new beat starts.</returns>
        public bool Feed(float db, float dt)
        {
            float at = _time;
            _time += dt;
            if (db < ThresholdDb)
            {
                _on = false;
                SilentFor += dt;
                return false;
            }
            SilentFor = 0f;
            if (!_on)
            {
                _on = true;
                _peak = _valley = db;
                return Add(at);
            }
            if (db > _peak && _peak - _valley < DipDb) { _peak = db; _valley = db; return false; }
            _valley = Math.Min(_valley, db);
            if (_peak - _valley >= DipDb && db - _valley >= RiseDb)
            {
                _peak = _valley = db;
                return Add(at);
            }
            return false;
        }

        bool Add(float at)
        {
            if (_onsets.Count > 0 && at - _onsets[_onsets.Count - 1] < MinGapSec) return false;
            _onsets.Add(at);
            return true;
        }
    }

    /// <summary>Compares a played rhythm with a pattern, whatever tempo it was played at.</summary>
    public static class RhythmJudge
    {
        /// <param name="gaps">The pattern as the time between beats (any unit).</param>
        /// <param name="onsets">Times of the beats the player made.</param>
        /// <returns>0 (nothing alike) … 1 (the same rhythm). Always 0 when the number of beats differs.</returns>
        public static float Score(IReadOnlyList<float> gaps, IReadOnlyList<float> onsets)
        {
            if (gaps == null || onsets == null || gaps.Count == 0 || onsets.Count != gaps.Count + 1) return 0f;
            float want = 0f, got = onsets[onsets.Count - 1] - onsets[0];
            for (int i = 0; i < gaps.Count; i++) want += gaps[i];
            if (want <= 0f || got <= 0f) return 0f;
            float error = 0f;
            for (int i = 0; i < gaps.Count; i++)
                error += Math.Abs(gaps[i] / want - (onsets[i + 1] - onsets[i]) / got);
            // The error of a rhythm with one beat fully misplaced is about 2 / number of gaps.
            return Math.Max(0f, 1f - error * gaps.Count / 2.4f);
        }
    }

    /// <summary>A voice kept going inside a band of loudness. Progress fills while it holds and slips back when it stops.</summary>
    public sealed class SteadyHold
    {
        public float NeededSec = 6f;
        public float SlipPerSec = 0.35f;
        /// <summary>A breath this long does not count as stopping.</summary>
        public float GraceSec = 0.45f;

        float _held, _gap;

        public float Progress01 => NeededSec <= 0f ? 1f : Math.Min(1f, _held / NeededSec);
        public bool Done => _held >= NeededSec;
        public bool Slipping { get; private set; }

        public void Reset() { _held = 0f; _gap = 0f; Slipping = false; }

        public void Feed(bool holding, float dt)
        {
            if (Done) return;
            if (holding) { _held += dt; _gap = 0f; Slipping = false; return; }
            _gap += dt;
            if (_gap <= GraceSec) return;
            Slipping = _held > 0f;
            _held = Math.Max(0f, _held - NeededSec * SlipPerSec * dt);
        }
    }

    /// <summary>
    /// A ladder of notes measured from the player's own first note, so a deep voice and a high one climb the
    /// same ladder. Steps are in semitones relative to that first note; only direction and rough size matter.
    /// </summary>
    public sealed class PitchLadder
    {
        public float HoldSec = 0.55f;
        /// <summary>How far a held note may wobble (semitones) and still count as one note.</summary>
        public float WobbleSemitones = 1.2f;
        /// <summary>How close to the asked step the note must be.</summary>
        public float ToleranceSemitones = 2.0f;

        readonly float[] _steps;
        float _base, _note, _held;

        public PitchLadder(params float[] stepsFromFirst) { _steps = stepsFromFirst; }

        /// <summary>Notes found so far, the free first note included.</summary>
        public int Found { get; private set; }
        public int Count => _steps.Length + 1;
        public bool Done => Found >= Count;
        public float Held01 => Math.Min(1f, _held / HoldSec);
        /// <summary>Semitones from the first note to what is being sung now (0 before the first note is found).</summary>
        public float Current { get; private set; }
        public float Target => Found == 0 || Done ? 0f : _steps[Found - 1];

        public void Reset() { Found = 0; _base = _note = _held = 0f; Current = 0f; }

        /// <returns>True when this frame completed a note.</returns>
        public bool Feed(bool voiced, float hz, float dt)
        {
            if (Done) return false;
            if (!voiced || hz <= 0f) { _held = Math.Max(0f, _held - dt * 2f); return false; }
            float semi = 12f * (float)Math.Log(hz / 440.0, 2.0);
            if (Found > 0) Current = semi - _base;
            if (_held <= 0f || Math.Abs(semi - _note) > WobbleSemitones) { _note = semi; _held = 0.0001f; return false; }
            _note += (semi - _note) * Math.Min(1f, dt * 6f);
            if (Found > 0 && Math.Abs(_note - _base - Target) > ToleranceSemitones) { _held = 0.0001f; return false; }
            _held += dt;
            if (_held < HoldSec) return false;
            if (Found == 0) _base = _note;
            Found++;
            _held = 0f;
            return true;
        }
    }

    /// <summary>Counts quiet. Any sound at or above the limit for longer than a cough breaks it.</summary>
    public sealed class QuietWatch
    {
        public float NeededSec = 12f;
        public float ForgiveSec = 0.22f;
        float _quiet, _noise;

        public float Progress01 => NeededSec <= 0f ? 1f : Math.Min(1f, _quiet / NeededSec);
        public bool Done => _quiet >= NeededSec;

        public void Reset() { _quiet = 0f; _noise = 0f; }

        /// <returns>True when the quiet was just broken (progress starts again).</returns>
        public bool Feed(bool noisy, float dt)
        {
            if (Done) return false;
            if (!noisy) { _quiet += dt; _noise = Math.Max(0f, _noise - dt); return false; }
            _noise += dt;
            if (_noise < ForgiveSec) return false;
            Reset();
            return true;
        }
    }
}
