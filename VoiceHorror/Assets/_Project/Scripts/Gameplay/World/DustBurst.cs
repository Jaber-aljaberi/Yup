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
            if (GameConfig.Instance.effectMaterial != null) r.sharedMaterial = GameConfig.Instance.effectMaterial;
            ps.Play();
            UnityEngine.Object.Destroy(go, 4f);
        }
    }
}
