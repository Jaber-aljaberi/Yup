using System.Collections.Generic;
using UnityEngine;

namespace VoiceHorror.Core
{
    /// <summary>
    /// Below full quality only the nearest lamps are drawn. The engine would otherwise fold the rest into a rough glow that
    /// passes through walls, so a lamp over the limit is hidden from every layer instead; its script goes on flickering it.
    /// </summary>
    public sealed class LightBudget : MonoBehaviour
    {
        sealed class Lamp { public Light light; public int mask; public float order; }

        readonly List<Lamp> _lamps = new List<Lamp>();
        float _look, _sort;
        bool _limited;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Begin()
        {
            var go = new GameObject("_LightBudget") { hideFlags = HideFlags.DontSave };
            DontDestroyOnLoad(go);
            go.AddComponent<LightBudget>();
        }

        void Collect()
        {
            _lamps.RemoveAll(l => l.light == null);
            foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (l.type != LightType.Directional && !_lamps.Exists(x => x.light == l)) _lamps.Add(new Lamp { light = l, mask = l.cullingMask });
        }

        void Update()
        {
            int most = Picture.Level == Picture.Light ? 6 : Picture.Level == Picture.Balanced ? 8 : int.MaxValue;
            if (most == int.MaxValue)
            {
                if (_limited) foreach (var l in _lamps) if (l.light != null) l.light.cullingMask = l.mask;
                _limited = false;
                return;
            }
            var cam = Camera.main;
            float now = Time.unscaledTime;
            if (cam == null || now < _sort) return;
            _sort = now + 0.2f;
            if (now >= _look || !_limited) { _look = now + 1.5f; Collect(); }
            _limited = true;
            Vector3 eye = cam.transform.position;
            foreach (var l in _lamps)
            {
                if (l.light == null || !l.light.isActiveAndEnabled) { l.order = float.MaxValue; continue; }
                Vector3 to = l.light.transform.position - eye;
                float d = to.magnitude;
                // What is ahead counts for more than what is behind; the lantern in the hand is always the nearest.
                l.order = d - l.light.range * 1.2f + (d > 3f && Vector3.Dot(to, cam.transform.forward) < 0f ? 6f : 0f);
            }
            _lamps.Sort((a, b) => a.order.CompareTo(b.order));
            for (int i = 0; i < _lamps.Count; i++)
                if (_lamps[i].light != null) _lamps[i].light.cullingMask = i < most ? _lamps[i].mask : 0;
        }
    }
}
