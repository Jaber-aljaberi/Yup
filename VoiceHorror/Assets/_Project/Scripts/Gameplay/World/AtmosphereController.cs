using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// Threat drives the mood (spec §2.4): drone volume and pitch, heartbeat, fog density,
    /// and flicker of the lamps marked with <see cref="FlickerLight"/>.
    /// </summary>
    public sealed class AtmosphereController : MonoBehaviour
    {
        public Color calmFog = new Color(0.05f, 0.07f, 0.09f);
        public Color dangerFog = new Color(0.12f, 0.04f, 0.04f);
        public float calmFogDensity = 0.035f;
        public float dangerFogDensity = 0.06f;
        public bool playWaves = true;
        [Tooltip("1 = sea swell; about 0.5 turns the same swell into desert wind.")]
        public float wavesPitch = 0.5f;

        AudioSource _drone, _dread, _breath, _heart, _waves;

        void Start()
        {
            // The worlds are merged into a few big meshes, each touched by many lanterns.
            QualitySettings.pixelLightCount = Mathf.Max(QualitySettings.pixelLightCount, 12);
            QualitySettings.shadowDistance = Mathf.Max(QualitySettings.shadowDistance, 60f);
            _drone = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Drone, true, 0.15f, 0f);
            _heart = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Heartbeat, true, 0f, 0f);
            _dread = ProceduralAudio.MakeSource(gameObject, NightAudio.Dread, true, 0f, 0f);
            _breath = ProceduralAudio.MakeSource(gameObject, NightAudio.Gasp, true, 0f, 0f);
            _drone.Play();
            _dread.Play();
            _breath.Play();
            _heart.Play();
            if (playWaves)
            {
                _waves = ProceduralAudio.MakeSource(gameObject, ProceduralAudio.Waves, true, 0.12f, 0f);
                _waves.pitch = wavesPitch;
                _waves.Play();
            }
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;
        }

        void Update()
        {
            float th = ThreatMeter.Instance != null ? ThreatMeter.Instance.Threat01 : 0f;
            var hp = PlayerController.Instance != null ? PlayerController.Instance.GetComponent<PlayerHealth>() : null;
            float hurt = hp != null ? 1f - hp.Health01 : 0f;

            // Almost nothing while you are safe: silence is what makes the first sound heard.
            _drone.volume = Mathf.Lerp(0.035f, 0.30f, th * th);
            _dread.volume = Mathf.MoveTowards(_dread.volume, 0.42f * Mathf.InverseLerp(0.25f, 0.9f, th), Time.deltaTime * 0.25f);
            _breath.volume = Mathf.MoveTowards(_breath.volume, 0.16f * Mathf.Max(Mathf.InverseLerp(0.55f, 1f, th), hurt > 0.5f ? hurt * 0.7f : 0f), Time.deltaTime * 0.2f);
            _breath.pitch = Mathf.Lerp(0.95f, 1.25f, th);
            _drone.pitch = Mathf.Lerp(1f, 1.18f, th);
            float heart = Mathf.Max(Mathf.InverseLerp(0.45f, 1f, th), hurt * 0.8f);
            _heart.volume = Mathf.Lerp(0f, 0.8f, heart);
            _heart.pitch = Mathf.Lerp(0.9f, 1.6f, heart);

            Color calm = calmFog;
            float density = calmFogDensity;
            var zone = PlayerController.Instance != null ? ZoneMood.At(PlayerController.Instance.transform.position) : null;
            if (zone != null)
            {
                calm = zone.fogColor;
                density = zone.fogDensity;
                RenderSettings.ambientLight = zone.ambient;
                if (RenderSettings.sun != null) RenderSettings.sun.intensity = zone.moon;
            }
            RenderSettings.fogColor = Color.Lerp(calm, dangerFog, th);
            RenderSettings.fogDensity = Mathf.Lerp(density, Mathf.Max(density, dangerFogDensity), th);
            FlickerLight.GlobalInstability = th;
        }
    }
}
