using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>
    /// The loose panels of a shemagh, an abaya or a bisht hang from bones called "sway.LENGTH.NAME". Each is a damped
    /// pendulum: it lags when the body starts, swings on when it stops, falls straight when the back bends, and never
    /// swings into the body.
    /// </summary>
    [DefaultExecutionOrder(200)] // after the clips and after the head has turned
    public sealed class ClothSway : MonoBehaviour
    {
        const float Pull = 34f;        // how hard the cloth wants its sewn shape
        const float Drag = 4.2f;       // air
        const float Fall = 0.45f;      // 0 = keeps its shape whatever the body does, 1 = always straight down
        const float MaxAngle = 48f;
        const float Step = 1f / 60f;

        sealed class Panel
        {
            public Transform bone;
            public Quaternion rest;        // local
            public Vector3 dir, outward;   // the panel, and away from the body, in the parent's space
            public float length, phase;
            public Vector3 tip, vel, seat;
        }

        readonly List<Panel> _panels = new List<Panel>();
        float _left;
        bool _placed;

        /// <summary>No clip moves these bones, so their local pose is always the sewn one, and their Y axis runs down the panel.</summary>
        public static ClothSway On(Transform model)
        {
            if (model == null) return null;
            ClothSway s = null;
            foreach (var t in model.GetComponentsInChildren<Transform>(true))
            {
                if (!t.name.StartsWith("sway") || t.parent == null) continue;
                var part = t.name.Split('.', '_');
                if (part.Length < 2 || !float.TryParse(part[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out float cm)) continue;
                if (s == null) s = model.gameObject.AddComponent<ClothSway>();
                Vector3 dir = (t.localRotation * Vector3.up).normalized, away = Vector3.ProjectOnPlane(t.localPosition, dir);
                s._panels.Add(new Panel
                {
                    bone = t, rest = t.localRotation, length = cm * 0.01f, phase = s._panels.Count * 1.7f,
                    dir = dir, outward = away.normalized,
                });
            }
            return s;
        }

        void OnEnable() => _placed = false;

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            _left = Mathf.Min(_left + dt, 4f * Step);
            int n = Mathf.FloorToInt(_left / Step);
            _left -= n * Step;
            foreach (var p in _panels) Swing(p, n);
            _placed = true;
        }

        void Swing(Panel p, int steps)
        {
            Transform par = p.bone.parent;
            Vector3 seat = p.bone.position, dir = par.TransformDirection(p.dir), outward = par.TransformDirection(p.outward);
            // Bent over, a panel in front falls free and one on the back lies on it.
            Vector3 want = Vector3.Slerp(dir, Vector3.down, Fall * Mathf.Clamp01(0.35f + Vector3.Dot(Vector3.down, outward)));
            if (!_placed || (seat - p.seat).sqrMagnitude > 1f) { p.tip = seat + want * p.length; p.vel = Vector3.zero; p.seat = seat; }
            float floor = transform.position.y + 0.025f;
            for (int i = 0; i < steps; i++)
            {
                Vector3 s = Vector3.Lerp(p.seat, seat, (i + 1f) / steps);
                float air = 0.10f * (Mathf.Sin(Time.time * 1.3f + p.phase) + 0.6f * Mathf.Sin(Time.time * 2.9f + p.phase * 2f));
                Vector3 goal = s + want * p.length;
                p.vel += ((goal - p.tip) * Pull + outward * air) * Step;
                p.vel *= Mathf.Exp(-Drag * Step);
                p.tip += p.vel * Step;
                Vector3 d = p.tip - s;
                float into = Vector3.Dot(d, outward) - Vector3.Dot(want, outward) * p.length + 0.02f * p.length;
                if (into < 0f) { d -= outward * into; float v = Vector3.Dot(p.vel, outward); if (v < 0f) p.vel -= outward * v; }
                d = Vector3.RotateTowards(want, d.normalized, MaxAngle * Mathf.Deg2Rad, 0f) * p.length;
                if (s.y + d.y < floor)            // someone who has fallen: the cloth lies on the ground
                {
                    d.y = Mathf.Clamp(floor - s.y, -0.99f * p.length, 0.99f * p.length);
                    Vector2 h = new Vector2(d.x, d.z).normalized * Mathf.Sqrt(p.length * p.length - d.y * d.y);
                    d = new Vector3(h.x, d.y, h.y);
                    if (p.vel.y < 0f) p.vel.y = 0f;
                }
                p.tip = s + d;
            }
            p.seat = seat;
            Quaternion shape = par.rotation * p.rest;
            p.bone.rotation = Quaternion.FromToRotation(dir, (p.tip - seat).normalized) * shape;
        }
    }
}
