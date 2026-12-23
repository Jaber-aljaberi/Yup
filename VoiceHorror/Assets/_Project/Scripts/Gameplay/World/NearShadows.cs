using System.Collections.Generic;
using UnityEngine;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// A shadow from every lantern would cost too much, so only the flames nearest to the player throw one.
    /// It fades in with distance, so none is seen to appear.
    /// </summary>
    public sealed class NearShadows : MonoBehaviour
    {
        public int most = 2;
        public float full = 7f, none = 13f;

        readonly List<Light> _all = new List<Light>();
        float _next;

        void Start()
        {
            foreach (var f in FindObjectsByType<FlickerLight>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var l = f.GetComponent<Light>();
                if (l == null || l.type != LightType.Point || l.shadows != LightShadows.None) continue;
                l.shadowBias = 0.09f;
                l.shadowNearPlane = 0.18f; // the flame sits inside its own glass and frame
                _all.Add(l);
            }
        }

        void Update()
        {
            var player = PlayerController.Instance;
            if (player == null || _all.Count == 0) return;
            Vector3 p = player.transform.position + Vector3.up * 1.5f;
            if (Time.time >= _next)
            {
                _next = Time.time + 0.3f;
                _all.RemoveAll(l => l == null);
                _all.Sort((a, b) => (a.transform.position - p).sqrMagnitude.CompareTo((b.transform.position - p).sqrMagnitude));
            }
            // Beyond the last one that gets a shadow, the next lamp marks where the shadow must be gone.
            float edge = _all.Count > most ? Mathf.Min(none, Vector3.Distance(p, _all[most].transform.position)) : none;
            for (int i = 0; i < _all.Count; i++)
            {
                float k = i < most ? Mathf.InverseLerp(edge, Mathf.Min(full, edge * 0.8f), Vector3.Distance(p, _all[i].transform.position)) : 0f;
                _all[i].shadowStrength = 0.92f * k;
                _all[i].shadows = k > 0.02f ? LightShadows.Soft : LightShadows.None;
            }
        }
    }
}
