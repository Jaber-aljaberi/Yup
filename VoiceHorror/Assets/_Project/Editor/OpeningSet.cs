using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.World;

namespace VoiceHorror.EditorTools
{
    /// <summary>
    /// What the opening is filmed on: a stretch of empty road far from everything, made of the station's own ground, one
    /// villager with a lantern, and the inside of a car (tools/blender/cab.py). All of it is switched off until it is shown.
    /// </summary>
    public static class OpeningSet
    {
        static readonly Vector3 At = new Vector3(-700f, 0f, 0f);
        const float GroundLength = 110f, PoleStep = 14f, LineStep = 9f, RoadZ = 13f;

        public static Opening Build(SceneKit k, ArtKit.World station, ArtKit.World hijra)
        {
            var set = new GameObject("Opening");
            var o = set.AddComponent<Opening>();
            o.village = hijra.root;
            o.moon = RenderSettings.sun;
            o.road = Road(set.transform, station.root);

            var camGo = new GameObject("Opening Camera");
            camGo.transform.SetParent(set.transform, false);
            o.view = camGo.AddComponent<Camera>();
            o.view.nearClipPlane = 0.03f;
            o.view.farClipPlane = 250f;
            o.view.clearFlags = CameraClearFlags.Skybox;
            o.view.enabled = false;
            camGo.AddComponent<AudioListener>().enabled = false;
            SceneKit.Film(o.view);

            o.father = new GameObject("Father").transform;
            o.father.SetParent(set.transform, false);
            ArtKit.Character("Radeed", o.father);
            foreach (var r in o.father.GetComponentsInChildren<SkinnedMeshRenderer>(true)) r.updateWhenOffscreen = true; // posed by hand
            o.lantern = new GameObject("Lantern").transform;
            o.lantern.SetParent(o.father, false);
            o.lantern.localPosition = new Vector3(0.40f, 0.86f, 0.20f);
            var model = ArtKit.HangingLantern(o.lantern, 1f, k.LanternGlass, k.CharGlow, out var flame);
            foreach (var r in model.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = ShadowCastingMode.Off; // the light is inside it
            o.glow = new[] { flame };
            o.flame = Lamp(o.lantern, "Flame", new Vector3(0f, -0.2f, 0f), LightType.Point, new Color(1f, 0.60f, 0.27f), 1f, 9f, true);

            // Somebody has got up from the rows.
            o.watcher = new GameObject("Watcher").transform;
            o.watcher.SetParent(set.transform, false);
            o.watcher.position = hijra.root.position + new Vector3(-0.55f, 0f, -22.4f);
            ArtKit.Character("Radeed", o.watcher);

            Car(o, set.transform);
            set.SetActive(false);
            return o;
        }

        /// <summary>Five lengths of the station's desert end to end, every other one mirrored so that the edges meet. Runs along +Z.</summary>
        static Transform Road(Transform parent, Transform station)
        {
            var road = new GameObject("Road").transform;
            road.SetParent(parent, false);
            road.position = At;
            var ground = new GameObject("Ground").transform;
            ground.SetParent(road, false);
            ground.localRotation = Quaternion.Euler(0f, -90f, 0f);
            void Copy(string part, Vector3 at, bool mirrored, bool solid)
            {
                var from = station.Find(part);
                if (from == null) throw new System.InvalidOperationException($"{part} is missing from {station.name}.");
                var hold = new GameObject(part).transform;
                hold.SetParent(ground, false);
                hold.localPosition = at;
                hold.localScale = new Vector3(mirrored ? -1f : 1f, 1f, 1f);
                var g = Object.Instantiate(from.gameObject, hold, false);
                g.isStatic = false;
                if (!solid) foreach (var c in g.GetComponents<Collider>()) Object.DestroyImmediate(c);
            }
            for (int i = -2; i <= 2; i++)
            {
                Copy("CO_Desert", new Vector3(i * GroundLength, 0f, -RoadZ), i % 2 != 0, true);
                Copy("CO_Road", new Vector3(i * GroundLength, 0f, -RoadZ), i % 2 != 0, true);
            }
            // One pole and the wire to the next, over and over. The pole stands at x = 6 in the station.
            for (float x = -GroundLength * 2.5f + 4f; x < GroundLength * 2.5f - PoleStep; x += PoleStep)
            {
                Copy("CO_-1_-2", new Vector3(x - 6f, 0f, -RoadZ), false, false);
                Copy("NC_-1_-2", new Vector3(x - 6f, 0f, -RoadZ), false, false);
            }
            var paint = ArtKit.WorldMaterial("Station_RoadLine");
            for (float x = -GroundLength * 2.5f + 2f; x < GroundLength * 2.5f; x += LineStep)
            {
                var line = GameObject.CreatePrimitive(PrimitiveType.Quad);
                Object.DestroyImmediate(line.GetComponent<Collider>());
                line.name = "Line";
                line.transform.SetParent(ground, false);
                line.transform.localPosition = new Vector3(x, 0.075f, 0f);
                line.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
                line.transform.localScale = new Vector3(3f, 0.12f, 1f);
                line.GetComponent<Renderer>().sharedMaterial = paint;
            }
            return road;
        }

        static void Car(Opening o, Transform parent)
        {
            var cab = ArtKit.Place("Cab", Vector3.zero, parent);
            PrefabUtility.UnpackPrefabInstance(cab.root.gameObject, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction); // the label has to ride on the tape
            foreach (var c in cab.root.GetComponentsInChildren<Collider>(true)) Object.DestroyImmediate(c);
            foreach (var t in cab.root.GetComponentsInChildren<Transform>(true)) t.gameObject.isStatic = false;
            o.cab = cab.root;
            o.eye = cab["EYE"];
            o.deck = cab["DECK"];
            o.tape = cab["TAPE_dad"];
            o.beads = cab["THREAD_beads"];
            cab["LABEL_dad"].SetParent(o.tape, true);
            var halogen = new Color(1f, 0.86f, 0.62f);
            o.headlights = new[] { Beam(o.cab, cab.Pos("LAMP_l"), halogen, true), Beam(o.cab, cab.Pos("LAMP_r"), halogen, false) };
            o.dash = new[]
            {
                Lamp(o.cab, "Radio light", cab.Pos("DECK") + new Vector3(0f, 0.10f, -0.13f), LightType.Point, new Color(1f, 0.62f, 0.28f), 0.55f, 0.55f, false),
                Lamp(o.cab, "Clock light", new Vector3(-0.37f, 0.72f, -0.10f), LightType.Point, new Color(0.45f, 0.95f, 0.70f), 0.40f, 0.60f, false),
                Lamp(o.cab, "Night through the glass", new Vector3(0f, 1.32f, 0.55f), LightType.Point, new Color(0.45f, 0.58f, 0.85f), 0.40f, 1.5f, false),
            };
            cab.root.gameObject.SetActive(false);
        }

        static Light Beam(Transform car, Vector3 at, Color color, bool shadows)
        {
            var l = Lamp(car, "Headlight", at, LightType.Spot, color, 1.5f, 60f, shadows);
            l.spotAngle = 74f;
            l.innerSpotAngle = 20f;
            l.transform.localRotation = Quaternion.Euler(3.5f, 2f, 0f);
            return l;
        }

        static Light Lamp(Transform parent, string name, Vector3 at, LightType type, Color color, float power, float range, bool shadows)
        {
            var l = new GameObject(name).AddComponent<Light>();
            l.transform.SetParent(parent, false);
            l.transform.localPosition = at;
            l.type = type;
            l.color = color;
            l.intensity = power;
            l.range = range;
            l.renderMode = LightRenderMode.ForcePixel;
            l.shadows = shadows ? LightShadows.Soft : LightShadows.None;
            l.shadowBias = 0.06f;
            return l;
        }
    }
}
