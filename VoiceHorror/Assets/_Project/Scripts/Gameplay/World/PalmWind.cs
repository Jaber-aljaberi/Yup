using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// The wind over the palm gardens. Gusts travel across the grove, so one palm moves after another; the leaves are
    /// bent by Art/Shaders/PalmLeaf.shader, and the rustle you hear is the gust that is passing over you.
    /// </summary>
    public sealed class PalmWind : MonoBehaviour
    {
        static readonly int Wind = Shader.PropertyToID("_PalmWind");

        [Tooltip("Where the wind blows to, in degrees about the vertical.")]
        public float heading = 130f;
        [Tooltip("How far the leaves give way. 0 = a dead calm.")]
        [Range(0f, 3f)] public float strength = 1.7f;
        [Range(0f, 1f)] public float rustleVolume = 0.32f;
        [Tooltip("The grove. The rustle fades out over the last metres outside it.")]
        public Bounds area = new Bounds(Vector3.zero, new Vector3(60f, 40f, 120f));
        public float fade = 15f;

        AudioSource _rustle;
        float _time;

        public Vector2 Direction => new Vector2(Mathf.Sin(heading * Mathf.Deg2Rad), Mathf.Cos(heading * Mathf.Deg2Rad));

        /// <summary>0.15 (barely a breath) to 1, at a place and a moment. The same sum as Gust in the shader.</summary>
        public static float Gust(Vector2 p, Vector2 direction, float t)
        {
            float s = Vector2.Dot(p, direction) * 0.08f;
            float a = Mathf.Sin(t * 0.45f - s) * 0.5f + 0.5f;
            float b = Mathf.Sin(t * 0.17f - s * 0.35f + 1.7f) * 0.5f + 0.5f;
            return 0.15f + 0.85f * a * a * b;
        }

        void Start()
        {
            _rustle = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Rustle, true, 0f, 0f);
            _rustle.Play();
        }

        void Update()
        {
            _time += Time.deltaTime;
            var d = Direction;
            Shader.SetGlobalVector(Wind, new Vector4(d.x, d.y, strength, _time));
            if (PlayerController.Instance == null) return;
            Vector3 p = PlayerController.Instance.transform.position;
            float near = 1f - Mathf.Clamp01(Mathf.Sqrt(area.SqrDistance(p)) / fade);
            float g = Gust(new Vector2(p.x, p.z), d, _time) * Mathf.Clamp01(strength);
            _rustle.volume = rustleVolume * near * g;
            _rustle.pitch = 0.85f + 0.25f * g;
        }

        void OnDisable() => Shader.SetGlobalVector(Wind, Vector4.zero);
    }
}
