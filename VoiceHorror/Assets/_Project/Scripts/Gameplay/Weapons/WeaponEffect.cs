using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Config;

namespace VoiceHorror.Gameplay.Weapons
{
    /// <summary>
    /// Procedural visual + audio feedback for a fired weapon: the song leaves as rings of sound. How many, how bright and
    /// the chord reflect the score, so the player hears and sees how well they sang (spec §2.6 step 4).
    /// </summary>
    public sealed class WeaponEffect : MonoBehaviour
    {
        struct Ring
        {
            public Transform at;
            public Material paint;
            public float delay;
        }

        const float Between = 0.07f;
        static Texture2D _ringDot;

        Ring[] _rings;
        Vector3 _origin, _dir;
        float _age, _life, _reach, _from, _to, _peak, _alpha;
        bool _flat, _broken;
        Color _color;
        Light _light;

        public static void Spawn(WeaponDefinition def, Vector3 origin, Vector3 dir, float quality, bool success, Material material)
        {
            if (def.effectPrefab != null)
            {
                var p = Instantiate(def.effectPrefab, origin + dir * 1f, Quaternion.LookRotation(dir));
                Destroy(p, 4f);
            }

            var root = new GameObject("WeaponEffect_" + def.id);
            root.transform.position = origin;
            var fx = root.AddComponent<WeaponEffect>();
            fx._color = success ? Color.Lerp(def.color * 0.7f, def.color, quality) : new Color(0.42f, 0.24f, 0.18f);
            fx._broken = !success;
            fx._dir = dir;
            fx._origin = origin + dir * 0.5f - Vector3.up * 0.25f; // from the mouth and the hand, under the line of sight
            fx._alpha = success ? Mathf.Lerp(0.35f, 0.75f, quality) : 0.4f;
            int count = success ? Mathf.RoundToInt(Mathf.Lerp(3f, 7f, quality)) : 2;
            switch (def.delivery)
            {
                case WeaponDelivery.Beam: // narrow and far
                    fx._life = 0.55f; fx._reach = def.range; fx._from = 0.15f; fx._to = 1.5f;
                    break;
                case WeaponDelivery.Cone: // wide and near
                    fx._life = 0.45f; fx._reach = def.range; fx._from = 0.25f; fx._to = def.range * 0.7f;
                    break;
                default: // along the ground, all the way round
                    fx._life = 0.8f; fx._from = 0.5f; fx._to = def.range * 2f; fx._flat = true;
                    fx._origin = origin - Vector3.up * 1.45f;
                    break;
            }
            if (!success) { fx._life = 0.5f; fx._reach = 1.2f; fx._from = 0.15f; fx._to = 0.7f; fx._flat = false; }

            fx._rings = new Ring[count];
            for (int i = 0; i < count; i++)
            {
                var quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
                Destroy(quad.GetComponent<Collider>());
                quad.transform.SetParent(root.transform, false);
                quad.SetActive(false);
                var r = quad.GetComponent<Renderer>();
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                if (material != null) r.sharedMaterial = material;
                r.material.mainTexture = RingDot();
                fx._rings[i] = new Ring { at = quad.transform, paint = r.material, delay = i * Between };
            }

            var lightGo = new GameObject("Flash");
            lightGo.transform.SetParent(root.transform, false);
            fx._light = lightGo.AddComponent<Light>();
            fx._light.type = LightType.Point;
            fx._light.color = fx._color;
            fx._light.range = success ? Mathf.Max(6f, def.range) : 4f;
            fx._peak = success ? Mathf.Lerp(1.5f, 5f, quality) : 0.8f;

            var src = ProceduralAudio.MakeSource(root, success ? ProceduralAudio.Hit : ProceduralAudio.Fail, false, success ? Mathf.Lerp(0.4f, 0.8f, quality) : 0.35f, 0.3f, 60f);
            src.pitch = success ? Mathf.Lerp(0.8f, 1.25f, quality) : 0.9f;
            src.Play();

            fx.Update();
            Destroy(root, 2.5f);
        }

        void Update()
        {
            if (_rings == null) return;
            _age += Time.deltaTime;
            foreach (var r in _rings)
            {
                float t = (_age - r.delay) / _life;
                bool on = t >= 0f && t < 1f;
                if (r.at.gameObject.activeSelf != on) r.at.gameObject.SetActive(on);
                if (!on) continue;
                float ease = 1f - (1f - t) * (1f - t);
                Vector3 at = _flat ? _origin : _origin + _dir * (_reach * t);
                if (_broken) at += new Vector3(Mathf.Sin(_age * 31f) * 0.05f, -0.5f * t * t, 0f); // it drops at your feet
                r.at.SetPositionAndRotation(at, _flat ? Quaternion.Euler(90f, 0f, 0f) : Quaternion.LookRotation(_dir));
                float size = Mathf.Lerp(_from, _to, _flat ? ease : t);
                r.at.localScale = new Vector3(size, _broken ? size * (1f - 0.5f * t) : size, 1f);
                var c = _color;
                c.a = _alpha * Mathf.Clamp01(t / 0.12f) * (1f - t);
                r.paint.color = c;
            }
            float whole = Mathf.Clamp01(_age / (_life + _rings.Length * Between));
            _light.intensity = _peak * (1f - whole) * (1f - whole);
            _light.transform.position = _flat ? _origin + Vector3.up : _origin + _dir * (Mathf.Min(_reach, 8f) * whole);
        }

        void OnDestroy()
        {
            if (_rings == null) return;
            foreach (var r in _rings) if (r.paint != null) Destroy(r.paint);
        }

        /// <summary>A soft ring: bright at the edge, a breath of haze inside.</summary>
        static Texture2D RingDot()
        {
            if (_ringDot != null) return _ringDot;
            const int n = 128;
            _ringDot = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float d = new Vector2(x - (n - 1) * 0.5f, y - (n - 1) * 0.5f).magnitude / (n * 0.5f);
                    float edge = Mathf.Exp(-Mathf.Pow((d - 0.86f) / 0.045f, 2f));
                    float haze = d < 0.86f ? 0.10f * d * d : 0f;
                    _ringDot.SetPixel(x, y, new Color(1f, 1f, 1f, Mathf.Clamp01(edge + haze) * Mathf.Clamp01((1f - d) * 12f)));
                }
            _ringDot.Apply();
            return _ringDot;
        }
    }
}
