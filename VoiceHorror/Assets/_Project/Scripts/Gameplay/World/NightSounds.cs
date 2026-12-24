using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Puzzles;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// What each place sounds like when nothing happens. The crickets sing at the station and in the palms, and stop
    /// when something is near; in the village there are none at all. Once in a while a place remembers its people: a quern
    /// turns, a well wheel cries, a foot crosses the roof. Come closer and it stops.
    /// Kept quiet and rare, because the player's microphone may hear the loudspeakers.
    /// </summary>
    public sealed class NightSounds : MonoBehaviour
    {
        [Tooltip("Seconds of nothing between two sounds.")]
        public Vector2 wait = new Vector2(22f, 55f);
        [Range(0f, 1f)] public float crickets = 0.055f;
        [Range(0f, 1f)] public float caveAir = 0.22f;
        [Tooltip("The crickets fall silent when a creature is this near, before you can see it.")]
        public float hush = 24f;
        [Tooltip("A quern or a well wheel stops when you come this close.")]
        public float shy = 9f;

        AudioSource _crickets, _cave, _far, _strike;
        PlayerController _pc;
        CreatureBrain[] _creatures = new CreatureBrain[0];
        ParticleSystem _dust;
        Vector3 _from;
        float _scan, _left = 14f, _near = 999f, _lastStrike = -99f;
        bool _hunted, _shyNow, _busy, _roofed;
        int _turn;

        void Start()
        {
            NightAudio.Warm();
            OldVoices.Warm();
            _crickets = Loop(NightAudio.Crickets);
            _cave = Loop(NightAudio.Cave);
            _strike = ProceduralAudio.MakeSource(gameObject, NightAudio.Strike, false, 0.5f, 0f);
            var go = new GameObject("Far sound");
            go.transform.SetParent(transform, false);
            _far = ProceduralAudio.MakeSource(go, null, false, 1f, 1f, 60f);
        }

        AudioSource Loop(AudioClip clip)
        {
            var s = ProceduralAudio.MakeSource(gameObject, clip, true, 0f, 0f);
            s.Play();
            return s;
        }

        void Update()
        {
            if (_pc == null) _pc = PlayerController.Instance;
            if (_pc == null) return;
            Vector3 p = _pc.transform.position;
            var zone = ZoneMood.At(p);
            var place = zone != null ? zone.place : ZoneMood.Place.Open;
            Scan(p);

            float threat = ThreatMeter.Instance != null ? ThreatMeter.Instance.Threat01 : 0f;
            bool still = _near < hush || threat > 0.3f;
            float sing = place == ZoneMood.Place.Station || place == ZoneMood.Place.Palms ? crickets * (_roofed ? 0.35f : 1f) : 0f;
            // They stop at once; they need a long time to trust the night again.
            Toward(_crickets, still ? 0f : sing, still ? 0.35f : sing <= 0f ? 0.08f : 0.006f);
            Toward(_cave, place == ZoneMood.Place.Cave ? caveAir : 0f, 0.1f);

            if (_shyNow && _far.isPlaying && Vector3.Distance(p, _from) < shy) { _shyNow = false; _far.Stop(); _left = Random.Range(wait.x, wait.y); }
            if (GameState.Paused || _busy) return;
            if (Quiet(threat)) _left -= Time.deltaTime;
            if (_left > 0f || _far.isPlaying) return;
            _left = Random.Range(wait.x, wait.y);
            StartCoroutine(Remember(place, p));
        }

        static void Toward(AudioSource s, float volume, float speed) => s.volume = Mathf.MoveTowards(s.volume, GameState.Paused ? 0f : volume, Time.deltaTime * speed);

        void Scan(Vector3 p)
        {
            _scan -= Time.deltaTime;
            if (_scan > 0f) return;
            _scan = 0.25f;
            if (Time.frameCount % 8 < 2 || _creatures.Length == 0) _creatures = FindObjectsByType<CreatureBrain>(FindObjectsSortMode.None);
            _near = 999f;
            bool hunted = false;
            foreach (var c in _creatures)
            {
                if (c == null || !c.IsAlive || c.Current == CreatureBrain.State.Dormant) continue;
                float d = Vector3.Distance(c.transform.position, p);
                _near = Mathf.Min(_near, d);
                hunted |= c.Current == CreatureBrain.State.Hunt && d < 45f;
            }
            if (hunted && !_hunted && Time.time - _lastStrike > 25f)
            {
                _lastStrike = Time.time;
                _far.Stop();
                _strike.Play();
            }
            _hunted = hunted;
            _roofed = Physics.Raycast(p + Vector3.up * 1.7f, Vector3.up, 4.5f, ~0, QueryTriggerInteraction.Ignore);
        }

        bool Quiet(float threat)
        {
            if (GameState.InputBlocked || _hunted || threat > 0.5f || VoicePuzzle.Active != null || WallSong.Here != null) return false;
            var meter = VoiceLevelMeter.Instance;
            return meter == null || meter.Level < VoiceLevel.Talk;
        }

        IEnumerator Remember(ZoneMood.Place place, Vector3 p)
        {
            _busy = true;
            int k = _turn++;
            switch (place)
            {
                case ZoneMood.Place.Station:
                    if (k % 2 == 0) Far(NightAudio.Sheet, p, 10f, 0.3f); else Far(NightAudio.Howl, p, 48f, 0.8f);
                    break;
                case ZoneMood.Place.Village:
                    if (_roofed)
                    {
                        if (k % 3 == 1) Far(NightAudio.Crack, p, 3f, 0.35f);
                        else if (!SafeRoom.PlayerInside) yield return OnTheRoof(p);
                        else Far(NightAudio.Creak, p, 9f, 0.3f);
                    }
                    else if (k % 4 == 0) Turning(NightAudio.Quern, p, 15f, 0.55f, 14f);
                    else if (k % 4 == 1) Far(NightAudio.Creak, p, 13f, 0.45f);
                    else if (k % 4 == 2) Far(NightAudio.Howl, p, 52f, 0.6f);
                    else Far(NightAudio.Crack, p, 11f, 0.4f);
                    break;
                case ZoneMood.Place.Palms:
                    if (k % 3 == 0) Turning(NightAudio.Pulley, p, 26f, 0.7f, 0f);
                    else if (k % 3 == 1) Far(NightAudio.Owl, p, 20f, 0.5f);
                    else Far(NightAudio.Howl, p, 50f, 0.6f);
                    break;
                case ZoneMood.Place.Cave:
                    if (k % 4 == 3) Far(NightAudio.Pebbles, p, 12f, 0.5f);
                    else
                        for (int i = 0; i < 2 + k % 3; i++)
                        {
                            Far(NightAudio.Drip, p, 8f, 0.35f);
                            yield return new WaitForSeconds(Random.Range(1.9f, 3.4f));
                        }
                    break;
            }
            _busy = false;
        }

        /// <summary>From behind or from the side, never from where you look: it is for the ears.</summary>
        void Far(AudioClip clip, Vector3 p, float metres, float volume)
        {
            float a = Random.Range(75f, 285f);
            _from = p + Quaternion.Euler(0f, _pc.transform.eulerAngles.y + a, 0f) * Vector3.forward * metres + Vector3.up * 1.5f;
            _far.transform.position = _from;
            _far.maxDistance = metres * 2.2f;
            _far.clip = clip;
            _far.loop = false;
            _far.volume = volume;
            _far.pitch = Random.Range(0.94f, 1.05f);
            _shyNow = false;
            _far.Play();
        }

        /// <summary>Work that goes on in the dark until somebody comes to look.</summary>
        void Turning(AudioClip clip, Vector3 p, float metres, float volume, float seconds)
        {
            Far(clip, p, metres, volume);
            _far.pitch = 1f;
            _shyNow = true;
            if (seconds <= 0f) return;
            _far.loop = true;
            StartCoroutine(StopAfter(seconds));
        }

        IEnumerator StopAfter(float seconds)
        {
            yield return new WaitForSeconds(seconds);
            _far.loop = false;
        }

        /// <summary>Steps come across the roof and stop right over your head. A little earth falls.</summary>
        IEnumerator OnTheRoof(Vector3 p)
        {
            Vector3 way = Quaternion.Euler(0f, Random.Range(0f, 360f), 0f) * Vector3.forward;
            const int steps = 6;
            for (int i = steps; i >= 0; i--)
            {
                if (!_roofed || _pc == null) { _busy = false; yield break; }
                Vector3 over = Vector3.Lerp(p, _pc.transform.position, 1f - i / (float)steps) + way * (i * 0.75f);
                over.y = p.y + 3.6f;
                _far.transform.position = _from = over;
                _far.maxDistance = 16f;
                _far.clip = NightAudio.RoofStep;
                _far.loop = false;
                _far.volume = Mathf.Lerp(0.7f, 0.35f, i / (float)steps);
                _far.pitch = Random.Range(0.9f, 1.02f);
                _shyNow = false;
                _far.Play();
                if (i < 4) Dust(over);
                yield return new WaitForSeconds(i == 1 ? 1.15f : 0.62f);
            }
        }

        void Dust(Vector3 at)
        {
            if (_dust == null)
            {
                var go = new GameObject("Roof dust");
                go.transform.SetParent(transform, false);
                _dust = go.AddComponent<ParticleSystem>();
                _dust.Stop();
                var main = _dust.main;
                main.playOnAwake = false;
                main.loop = false;
                main.startLifetime = 1.3f;
                main.startSpeed = 0.05f;
                main.startSize = new ParticleSystem.MinMaxCurve(0.006f, 0.022f);
                main.startColor = new Color(0.62f, 0.48f, 0.34f, 0.8f);
                main.gravityModifier = 0.35f;
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                var emission = _dust.emission;
                emission.enabled = false;
                var shape = _dust.shape;
                shape.shapeType = ParticleSystemShapeType.Box;
                shape.scale = new Vector3(0.5f, 0.02f, 0.5f);
                var r = go.GetComponent<ParticleSystemRenderer>();
                r.sharedMaterial = new Material(Shader.Find("Sprites/Default"));
            }
            _dust.transform.position = Physics.Raycast(at - Vector3.up * 1.9f, Vector3.up, out var hit, 4f, ~0, QueryTriggerInteraction.Ignore) ? hit.point - Vector3.up * 0.04f : at;
            _dust.Emit(26);
        }
    }
}
