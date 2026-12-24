using System;
using System.Linq;
using Xunit;

namespace VoiceHorror.Dsp.Tests
{
    public class SongGuideTests
    {
        const float Hop = 0.01f, Every = 0.05f;

        /// <summary>Three notes with a rest between the second and the third.</summary>
        static float Note(float t) => t < 0.8f ? 0f : t < 1.6f ? 4f : t < 1.8f ? float.NaN : 7f;

        static TakeFeatures Melody() => new TakeFeatures { PitchSemitones = Enumerable.Range(0, 260).Select(i => Note(i * Hop)).ToArray(), Onset = new float[260], DurationSec = 2.6f };

        static SongGuide Sing(Func<float, float> midiAt, float length = 2.6f)
        {
            var g = new SongGuide();
            g.Begin(Melody(), Hop);
            for (float t = 0f; t < length; t += Every)
            {
                float m = midiAt(t);
                g.Feed(t, !float.IsNaN(m), float.IsNaN(m) ? 0f : DspMath.MidiToHz(m));
            }
            return g;
        }

        [Theory]
        [InlineData(45f)]
        [InlineData(57f)]
        [InlineData(68.4f)]
        public void AnyKeyFollowsTheMelody(float key)
        {
            var g = Sing(t => key + Note(t));
            Assert.True(g.Match01 > 0.95f);
            Assert.All(g.Points, p => Assert.True(p.Near));
        }

        [Fact]
        public void ALittleLateIsStillOnTheMelody() => Assert.True(Sing(t => 57f + Note(Math.Max(0f, t - 0.2f))).Match01 > 0.9f);

        [Fact]
        public void AnotherTuneIsNot() => Assert.True(Sing(t => 57f + (t < 1.3f ? 0f : -8f)).Match01 < 0.2f);

        [Fact]
        public void OneOctaveSlipOfTheDetectorIsFolded()
        {
            int n = 0;
            var g = Sing(t => 57f + Note(t) + (n++ == 8 ? 12f : 0f));
            Assert.All(g.Points, p => Assert.True(p.Near));
        }

        [Fact]
        public void SilenceAndPhrasesDrawNothing()
        {
            Assert.Empty(Sing(t => float.NaN).Points);
            var g = new SongGuide();
            g.Begin(new TakeFeatures { Onset = new float[50] }, Hop);
            g.Feed(0f, true, 220f);
            Assert.False(g.HasMelody);
            Assert.Empty(g.Points);
        }
    }
}
