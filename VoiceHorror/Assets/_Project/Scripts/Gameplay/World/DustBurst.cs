using System;
using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>A small cloud of mud dust.</summary>
    public static class DustBurst
    {
        public static void At(Vector3 position, int count)
        {
            var go = new GameObject("Dust");
            go.transform.position = position;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.duration = 1f;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.8f, 2.4f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 2f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.04f, 0.3f);
            main.startColor = new Color(0.42f, 0.31f, 0.21f, 0.35f);
            main.gravityModifier = 0.12f;
            var emission = ps.emission;
            emission.rateOverTime = 0f;
            emission.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)count) });
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(1.2f, 1.8f, 0.6f);
            var r = go.GetComponent<ParticleSystemRenderer>();
            if (GameConfig.Instance.effectMaterial != null) r.sharedMaterial = Soft(GameConfig.Instance.effectMaterial);
            ps.Play();
            UnityEngine.Object.Destroy(go, 4f);
        }

        static Material _soft;

        /// <summary>The effect material with a round, fading dot on it: without one every grain is a square up close.</summary>
        static Material Soft(Material source)
        {
            if (_soft != null) return _soft;
            const int n = 32;
            var dot = new Texture2D(n, n, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float d = new Vector2(x - (n - 1) * 0.5f, y - (n - 1) * 0.5f).magnitude / (n * 0.5f);
                    dot.SetPixel(x, y, new Color(1f, 1f, 1f, Mathf.SmoothStep(1f, 0f, d)));
                }
            dot.Apply();
            _soft = new Material(source) { mainTexture = dot, hideFlags = HideFlags.DontSave };
            return _soft;
        }
    }
}
