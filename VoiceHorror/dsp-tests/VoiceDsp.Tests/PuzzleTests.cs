using System.Collections.Generic;
using System.Linq;
using Xunit;

namespace VoiceHorror.Dsp.Tests
{
    public class PuzzleTests
    {
        const float Dt = 0.02f;

        static List<float> Beats(float[] times, float length, float beat = 0.12f, float loud = -20f, float between = -70f)
        {
            var t = new OnsetTracker { ThresholdDb = -45f };
            t.Reset();
            for (float x = 0; x < length; x += Dt)
                t.Feed(times.Any(b => x >= b - 1e-4f && x < b + beat) ? loud : x < times[0] ? -70f : between, Dt);
            return t.Onsets.ToList();
        }

        static readonly float[] Mortar = { 0.5f, 0.25f, 0.25f, 0.5f };

        static float[] At(float start, float tempo) => Mortar.Aggregate(new List<float> { start }, (l, g) => { l.Add(l[l.Count - 1] + g * tempo); return l; }).ToArray();

        [Fact]
        public void Onsets_CountSeparateSounds() => Assert.Equal(5, Beats(At(0.3f, 1f), 3f).Count);

        [Fact]
        public void Onsets_CountDipsInsideOneBreath() => Assert.Equal(5, Beats(At(0.3f, 1f), 3f, 0.14f, -20f, -32f).Count);

        [Fact]
        public void Onsets_SteadyVoiceIsOneBeat() => Assert.Single(Beats(new[] { 0.2f }, 2f, 1.5f));

        [Theory]
        [InlineData(1f)]
        [InlineData(0.8f)]
        [InlineData(1.5f)]
        public void Rhythm_AnyTempoPasses(float tempo) => Assert.True(RhythmJudge.Score(Mortar, Beats(At(0.3f, tempo), 5f)) > 0.8f);

        [Fact]
        public void Rhythm_EvenBeatsScoreLower()
        {
            float even = RhythmJudge.Score(Mortar, Beats(new[] { 0.3f, 0.7f, 1.1f, 1.5f, 1.9f }, 3f));
            Assert.True(even < 0.55f, $"even beats scored {even}");
        }

        [Fact]
        public void Rhythm_WrongCountIsZero() => Assert.Equal(0f, RhythmJudge.Score(Mortar, Beats(new[] { 0.3f, 0.8f, 1.1f }, 3f)));

        [Fact]
        public void Rhythm_HumanTimingStillPasses()
        {
            var x = At(0.3f, 1.1f);
            float[] slip = { 0f, 0.05f, -0.04f, 0.05f, -0.03f };
            Assert.True(RhythmJudge.Score(Mortar, Beats(x.Select((b, i) => b + slip[i]).ToArray(), 4f)) > 0.6f);
        }

        [Fact]
        public void Hold_SurvivesABreathAndSlipsOnSilence()
        {
            var h = new SteadyHold { NeededSec = 2f };
            for (int i = 0; i < 50; i++) h.Feed(true, Dt);
            for (int i = 0; i < 15; i++) h.Feed(false, Dt);
            Assert.InRange(h.Progress01, 0.49f, 0.51f);
            for (int i = 0; i < 60; i++) h.Feed(false, Dt);
            Assert.True(h.Slipping);
            Assert.InRange(h.Progress01, 0.05f, 0.25f);
            for (int i = 0; i < 120; i++) h.Feed(true, Dt);
            Assert.True(h.Done);
        }

        static bool Sing(PitchLadder l, float hz, float sec)
        {
            bool found = false;
            for (float t = 0; t < sec; t += Dt) found |= l.Feed(true, hz, Dt);
            for (int i = 0; i < 40; i++) l.Feed(false, 0f, Dt);
            return found;
        }

        [Theory]
        [InlineData(95f)]
        [InlineData(230f)]
        public void Ladder_SameForDeepAndHighVoices(float first)
        {
            var l = new PitchLadder(4f, 7f);
            Assert.True(Sing(l, first, 0.8f));
            Assert.True(Sing(l, first * 1.26f, 0.8f));
            Assert.True(Sing(l, first * 1.5f, 0.8f));
            Assert.True(l.Done);
        }

        [Fact]
        public void Ladder_RepeatingTheFirstNoteDoesNotClimb()
        {
            var l = new PitchLadder(5f, 9f);
            Sing(l, 120f, 0.8f);
            Assert.False(Sing(l, 120f, 2f));
            Assert.Equal(1, l.Found);
        }

        [Fact]
        public void Quiet_CoughForgivenTalkIsNot()
        {
            var q = new QuietWatch { NeededSec = 1f };
            for (int i = 0; i < 30; i++) q.Feed(false, Dt);
            for (int i = 0; i < 5; i++) Assert.False(q.Feed(true, Dt));
            Assert.True(q.Progress01 > 0.5f);
            bool broke = false;
            for (int i = 0; i < 20; i++) broke |= q.Feed(true, Dt);
            Assert.True(broke);
            Assert.Equal(0f, q.Progress01);
        }

        static SoftSong Hum(float seconds, System.Func<float, float> loud, bool steady = true, System.Func<float, bool> voiced = null)
        {
            var s = new SoftSong();
            for (float t = 0f; t < seconds && !s.Done; t += 0.02f) s.Step(steady, voiced == null || voiced(t), loud(t), 0.02f);
            return s;
        }

        [Fact]
        public void SoftSong_LowEvenHum_Soothes()
        {
            Assert.True(Hum(3.3f, _ => 0.3f).Done);
            Assert.False(Hum(2f, _ => 0.3f).Done);
        }

        [Fact]
        public void SoftSong_BreathsBetweenNotes_CostNothing()
            => Assert.True(Hum(4.6f, _ => 0.25f, true, t => t % 1.4f < 1f).Done);

        [Fact]
        public void SoftSong_LoudOrRunningOrBreathOnly_DoesNot()
        {
            Assert.True(Hum(10f, _ => 0.8f).TooLoud);
            Assert.Equal(0f, Hum(10f, _ => 0.8f).Progress);
            Assert.Equal(0f, Hum(10f, _ => 0.3f, false).Progress);
            Assert.Equal(0f, Hum(10f, _ => 0.1f, true, _ => false).Progress);
        }

        [Fact]
        public void SoftSong_ShakingVoice_IsSlower_AndACryUndoesIt()
        {
            float even = Hum(2f, _ => 0.3f).Progress, shaky = Hum(2f, t => 0.3f + 0.2f * (float)System.Math.Sin(t * 9)).Progress;
            Assert.InRange(shaky, 0.2f * even, 0.85f * even);
            var s = Hum(2f, _ => 0.3f);
            for (int i = 0; i < 40; i++) s.Step(true, true, 0.9f, 0.02f);
            Assert.Equal(0f, s.Progress);
        }
    }
}
