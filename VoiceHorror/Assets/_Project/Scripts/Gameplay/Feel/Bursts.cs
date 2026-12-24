using UnityEngine;
using VoiceHorror.Core;

namespace VoiceHorror.Gameplay.Feel
{
    /// <summary>What flies when something happens. One particle system for each kind, asked for more grains each time: nothing is made in the middle of play.</summary>
    public static class Bursts
    {
        public enum Kind { Dust, Sand, Ember, Ash, Water, Shred }

        sealed class Style
        {
            public Vector2 life, speed, size;
            public Color color;
            public float gravity, drag, wander;
            public int most;
        }

        static readonly Style[] Styles =
        {
            // Mud dust, hanging in the lantern light.
            new Style { life = new Vector2(0.8f, 2.4f), speed = new Vector2(0.3f, 2f), size = new Vector2(0.04f, 0.3f), color = new Color(0.42f, 0.31f, 0.21f, 0.35f), gravity = 0.12f, drag = 1.2f, most = 400 },
            // Sand off a running foot.
            new Style { life = new Vector2(0.35f, 0.8f), speed = new Vector2(0.2f, 1.1f), size = new Vector2(0.03f, 0.16f), color = new Color(0.50f, 0.39f, 0.27f, 0.30f), gravity = 0.25f, drag = 1.5f, most = 200 },
            // Embers: a song, a kindness, something found.
            new Style { life = new Vector2(0.7f, 1.7f), speed = new Vector2(0.15f, 0.9f), size = new Vector2(0.006f, 0.022f), color = new Color(1f, 0.74f, 0.32f, 0.95f), gravity = -0.06f, drag = 1.4f, wander = 0.35f, most = 300 },
            // Ash: a song that fell apart.
            new Style { life = new Vector2(0.6f, 1.4f), speed = new Vector2(0.1f, 0.7f), size = new Vector2(0.01f, 0.05f), color = new Color(0.20f, 0.18f, 0.17f, 0.75f), gravity = 0.14f, drag = 1.6f, wander = 0.25f, most = 200 },
            new Style { life = new Vector2(0.25f, 0.6f), speed = new Vector2(0.8f, 2.4f), size = new Vector2(0.01f, 0.045f), color = new Color(0.55f, 0.62f, 0.68f, 0.55f), gravity = 1.1f, most = 200 },
            // Threads and dust out of old cloth.
            new Style { life = new Vector2(0.5f, 1.3f), speed = new Vector2(0.8f, 3.4f), size = new Vector2(0.015f, 0.09f), color = new Color(0.72f, 0.66f, 0.56f, 0.55f), gravity = 0.35f, drag = 2.2f, wander = 0.2f, most = 300 },
        };

        static ParticleSystem[] _systems;
        static Material _soft;

        /// <summary>Bursts from a box this wide around a point.</summary>
        public static void At(Kind kind, Vector3 position, int count, Vector3 spread, Color? tint = null)
        {
            if (count <= 0) return;
            if (_systems == null || _systems[0] == null) Make();
            var ps = _systems[(int)kind];
            ps.transform.position = position;
            var shape = ps.shape;
            shape.scale = spread;
            var p = new ParticleSystem.EmitParams { applyShapeToPosition = true };
            if (tint.HasValue)
            {
                var c = tint.Value;
                c.a = Styles[(int)kind].color.a;
                p.startColor = c;
            }
            ps.Emit(p, count);
        }

        public static void At(Kind kind, Vector3 position, int count, float spread = 0.3f, Color? tint = null) => At(kind, position, count, Vector3.one * spread, tint);

        static void Make()
        {
            var root = new GameObject("Bursts");
            _systems = new ParticleSystem[Styles.Length];
            for (int i = 0; i < Styles.Length; i++)
            {
                var s = Styles[i];
                var go = new GameObject(((Kind)i).ToString());
                go.transform.SetParent(root.transform, false);
                var ps = _systems[i] = go.AddComponent<ParticleSystem>();
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                var main = ps.main;
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                main.maxParticles = s.most;
                main.startLifetime = new ParticleSystem.MinMaxCurve(s.life.x, s.life.y);
                main.startSpeed = new ParticleSystem.MinMaxCurve(s.speed.x, s.speed.y);
                main.startSize = new ParticleSystem.MinMaxCurve(s.size.x, s.size.y);
                main.startColor = s.color;
                main.gravityModifier = s.gravity;
                main.playOnAwake = false;
                var emission = ps.emission;
                emission.rateOverTime = 0f;
                var shape = ps.shape;
                shape.shapeType = ParticleSystemShapeType.Box;
                shape.randomDirectionAmount = 1f;
                var limit = ps.limitVelocityOverLifetime;
                limit.enabled = s.drag > 0f;
                limit.limit = 100f;
                limit.drag = s.drag;
                var noise = ps.noise;
                noise.enabled = s.wander > 0f;
                noise.strength = s.wander;
                noise.frequency = 0.7f;
                var fade = ps.colorOverLifetime;
                fade.enabled = true;
                var g = new Gradient();
                g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                          new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.08f), new GradientAlphaKey(0.7f, 0.5f), new GradientAlphaKey(0f, 1f) });
                fade.color = g;
                var r = go.GetComponent<ParticleSystemRenderer>();
                var source = GameConfig.Instance.effectMaterial;
                if (source != null) r.sharedMaterial = Soft(source);
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
            }
        }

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
