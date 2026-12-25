using UnityEngine;
using VoiceHorror.Gameplay.Noise;

namespace VoiceHorror.Gameplay.Player
{
    /// <summary>
    /// The picture itself: contact shade, glow, film curve and grain (Art/Shaders/FilmLook.shader).
    /// Threat drains the colour and closes the frame in; a hit pulls the colours apart. Built-in pipeline only.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public sealed class FilmLook : MonoBehaviour
    {
        public Shader shader;
        [Range(0.3f, 3f)] public float exposure = 1.15f;
        [Range(0f, 1f)] public float glow = 0.16f;
        [Range(0f, 1f)] public float shade = 0.9f;
        [Range(0f, 0.2f)] public float grain = 0.010f;
        [Range(0f, 2f)] public float vignette = 0.75f;

        const int Shade = 0, ShadeBlur = 1, Bright = 2, Down = 3, Up = 4, Film = 5, Steps = 5;
        static readonly int GlowId = Shader.PropertyToID("_Glow"), ShadeId = Shader.PropertyToID("_Shade"), Ray = Shader.PropertyToID("_Ray"),
                            Look = Shader.PropertyToID("_Look"), Mood = Shader.PropertyToID("_Mood"), Spread = Shader.PropertyToID("_Spread");
        readonly RenderTexture[] _levels = new RenderTexture[Steps];
        Material _mat;
        Camera _cam;
        PlayerHealth _health;
        float _fear;

        void OnEnable()
        {
            _cam = GetComponent<Camera>();
            _health = GetComponentInParent<PlayerHealth>();
            if (shader == null || !shader.isSupported) { enabled = false; return; }
            _mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
            _cam.allowHDR = true;
            _cam.depthTextureMode |= DepthTextureMode.Depth;
        }

        void OnDisable()
        {
            if (_mat != null) Destroy(_mat);
        }

        void Update()
        {
            float threat = ThreatMeter.Instance != null ? ThreatMeter.Instance.Threat01 : 0f;
            _fear = Mathf.MoveTowards(_fear, Mathf.InverseLerp(0.35f, 1f, threat), Time.deltaTime * 0.6f);
        }

        void OnRenderImage(RenderTexture src, RenderTexture dst)
        {
            int w = src.width, h = src.height;
            float tan = Mathf.Tan(_cam.fieldOfView * 0.5f * Mathf.Deg2Rad);
            _mat.SetVector(Ray, new Vector4(tan * w / h, tan));
            _mat.SetVector(Look, new Vector4(exposure * Persistence.PlayerSettingsData.Current.brightness, glow, Core.Picture.Level == Core.Picture.Light ? 0f : shade, grain));
            _mat.SetVector(Mood, new Vector4(vignette, _fear, _health != null ? _health.HurtFlash : 0f, Time.unscaledTime % 64f));

            var raw = RenderTexture.GetTemporary(w / 2, h / 2, 0, RenderTextureFormat.R8, RenderTextureReadWrite.Linear);
            var soft = RenderTexture.GetTemporary(w / 2, h / 2, 0, RenderTextureFormat.R8, RenderTextureReadWrite.Linear);
            if (Core.Picture.Level == Core.Picture.Light) Graphics.Blit(Texture2D.whiteTexture, soft);
            else
            {
                Graphics.Blit(src, raw, _mat, Shade);
                Graphics.Blit(raw, soft, _mat, ShadeBlur);
            }
            RenderTexture.ReleaseTemporary(raw);

            RenderTexture from = src;
            for (int i = 0; i < Steps; i++)
            {
                _levels[i] = RenderTexture.GetTemporary(Mathf.Max(2, w >> (i + 1)), Mathf.Max(2, h >> (i + 1)), 0, RenderTextureFormat.DefaultHDR);
                _levels[i].filterMode = FilterMode.Bilinear;
                Graphics.Blit(from, _levels[i], _mat, i == 0 ? Bright : Down);
                from = _levels[i];
            }
            _mat.SetFloat(Spread, 0.9f);
            for (int i = Steps - 1; i > 0; i--) Graphics.Blit(_levels[i], _levels[i - 1], _mat, Up);

            _mat.SetTexture(GlowId, _levels[0]);
            _mat.SetTexture(ShadeId, soft);
            Graphics.Blit(src, dst, _mat, Film);
            RenderTexture.ReleaseTemporary(soft);
            for (int i = 0; i < Steps; i++) RenderTexture.ReleaseTemporary(_levels[i]);
        }
    }
}
