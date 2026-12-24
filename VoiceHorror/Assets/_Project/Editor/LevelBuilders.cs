using System.Collections.Generic;
using UnityEditor.SceneManagement;
using UnityEngine;
using VoiceHorror.Art;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Puzzles;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.EditorTools
{
    /// <summary>The five milestone scenes (spec §8). Every scene is generated; nothing is hand-placed.</summary>
    public static class LevelBuilders
    {
        static SceneKit Begin(bool prompt)
        {
            if (prompt)
            {
                if (!SceneKit.PrepareNewScene()) return null;
            }
            else EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            return new SceneKit(ConfigAssets.EnsureAll());
        }

        // ================================================================ M0 — Mic Test

        public static void MicTest(bool prompt)
        {
            var k = Begin(prompt);
            if (k == null) return;
            k.DimRoomLighting();
            k.Floor("Floor", Vector3.zero, new Vector2(12, 12), k.Stone);
            k.StaticCamera(new Vector3(0, 2.2f, -6f), new Vector3(0, 1f, 0));
            var sys = k.Systems(SceneMode.MicTest, false, false, false);
            sys.GetComponent<GameFlow>().requireRecording = false;
            k.UiRoot(true, true, false, false);
            SceneKit.Save("M0_MicTest");
        }

        // ================================================================ M1 — Score Lab

        public static void ScoreLab(bool prompt)
        {
            var k = Begin(prompt);
            if (k == null) return;
            k.DimRoomLighting();
            k.StaticCamera(new Vector3(0, 2f, -6f), Vector3.zero);
            var sys = k.Systems(SceneMode.ScoreLab, false, false, false);
            sys.GetComponent<GameFlow>().requireRecording = false;
            k.UiRoot(false, false);
            var lab = new GameObject("ScoreLab");
            lab.AddComponent<Audio.VoiceRecorder>();
            lab.AddComponent<ScoreLab>();
            SceneKit.Save("M1_ScoreLab");
        }

        // ================================================================ M2 — Weapon Range

        public static void WeaponRange(bool prompt)
        {
            var k = Begin(prompt);
            if (k == null) return;
            k.NightLighting(0.4f);
            RenderSettings.fogDensity = 0.012f;
            k.Floor("Yard", new Vector3(0, 0, 12), new Vector2(30, 44), k.Sand);
            k.Wall(new Vector3(-15, 0, -10), new Vector3(15, 0, -10));
            k.Wall(new Vector3(-15, 0, 34), new Vector3(15, 0, 34));
            k.Wall(new Vector3(-15, 0, -10), new Vector3(-15, 0, 34));
            k.Wall(new Vector3(15, 0, -10), new Vector3(15, 0, 34));
            for (int i = 0; i < 4; i++) k.LampPost(new Vector3(i % 2 == 0 ? -6f : 6f, 0, i * 8f), 1.8f, 12f);

            float[] distances = { 6f, 12f, 20f };
            float[] xs = { -2.5f, 0f, 2.5f };
            for (int i = 0; i < distances.Length; i++) Dummy(k, new Vector3(xs[i], 0, distances[i]));
            // A wall with a dummy behind it: beams stop at walls.
            k.Box("Cover Wall", new Vector3(7f, 1.5f, 10f), new Vector3(4f, 3f, 0.4f), k.Coral, true);
            Dummy(k, new Vector3(7f, 0, 12f));

            k.Relic("w_sadafa", new Vector3(-3f, 0.4f, 2f), "NayefStick", new Vector3(0f, 0f, 14f));
            k.Relic("w_tar", new Vector3(-4.5f, 0.4f, 2f), "NayefDrum", new Vector3(70f, 0f, 0f));
            k.Systems(SceneMode.WeaponRange, true, false, false);
            k.UiRoot(true, false);
            k.Player(new Vector3(0, 0.05f, -4f), 0f);
            SceneKit.Save("M2_WeaponRange");
        }

        static void Dummy(SceneKit k, Vector3 pos)
        {
            var root = new GameObject("Target Dummy");
            root.transform.position = pos;
            var body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Body";
            body.transform.SetParent(root.transform, false);
            body.transform.localPosition = new Vector3(0, 1f, 0);
            body.transform.localScale = new Vector3(0.8f, 1f, 0.8f);
            body.GetComponent<Renderer>().sharedMaterial = k.Cloth;
            var head = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            head.name = "Head";
            Object.DestroyImmediate(head.GetComponent<Collider>());
            head.transform.SetParent(root.transform, false);
            head.transform.localPosition = new Vector3(0, 2.2f, 0);
            head.transform.localScale = Vector3.one * 0.45f;
            head.GetComponent<Renderer>().sharedMaterial = k.Wood;
            root.AddComponent<TargetDummy>();
        }

        // ================================================================ M3 — Creature Greybox

        public static void CreatureGreybox(bool prompt)
        {
            var k = Begin(prompt);
            if (k == null) return;
            k.NightLighting(0.25f);
            k.Floor("Floor", Vector3.zero, new Vector2(44, 44), k.Stone);
            // Outer walls.
            k.Wall(new Vector3(-22, 0, -22), new Vector3(22, 0, -22));
            k.Wall(new Vector3(-22, 0, 22), new Vector3(22, 0, 22));
            k.Wall(new Vector3(-22, 0, -22), new Vector3(-22, 0, 22));
            k.Wall(new Vector3(22, 0, -22), new Vector3(22, 0, 22));
            // Interior: two rooms and a corridor so occlusion matters.
            k.Wall(new Vector3(-22, 0, 4), new Vector3(-6, 0, 4));
            k.Wall(new Vector3(-2, 0, 4), new Vector3(8, 0, 4));
            k.Wall(new Vector3(8, 0, 4), new Vector3(8, 0, 14));
            k.Wall(new Vector3(8, 0, 18), new Vector3(8, 0, 22));
            k.Wall(new Vector3(-8, 0, -22), new Vector3(-8, 0, -10));
            k.Wall(new Vector3(-8, 0, -6), new Vector3(-8, 0, 4));
            k.Box("Crates", new Vector3(10, 0.6f, -8), new Vector3(3, 1.2f, 2), k.Wood);
            k.Box("Crates", new Vector3(-14, 0.6f, 12), new Vector3(2, 1.2f, 3), k.Wood);
            k.Closet(new Vector3(-20.5f, 0, -12f), 90f);
            k.Closet(new Vector3(16f, 0, 20.4f), 180f);
            k.Closet(new Vector3(0f, 0, 3.3f), 180f);
            k.LampPost(new Vector3(-15, 0, -15));
            k.LampPost(new Vector3(15, 0, -15));
            k.LampPost(new Vector3(-15, 0, 15));
            k.LampPost(new Vector3(15, 0, 12));
            k.LampPost(new Vector3(0, 0, -4));

            var patrol = new List<Transform>
            {
                k.Point("Patrol A", new Vector3(14, 0, -14)),
                k.Point("Patrol B", new Vector3(14, 0, 0)),
                k.Point("Patrol C", new Vector3(-2, 0, -2)),
                k.Point("Patrol D", new Vector3(0, 0, -16)),
            };
            k.Creature(k.Config.maskut, new Vector3(14, 0, -10), 0f, patrol.ToArray());
            // A dormant one slumped against the west wall: whispering past it is safe, talking wakes it.
            k.Creature(k.Config.maskut, new Vector3(-21.3f, 0, -2f), 90f, null, true, "Maskut (dormant)", 2, true);

            var sys = k.Systems(SceneMode.CreatureGreybox, true, true, true, new Bounds(Vector3.zero, new Vector3(60, 20, 60)));
            sys.GetComponent<AtmosphereController>().playWaves = false;
            k.UiRoot(true, true);
            k.Player(new Vector3(-17f, 0.05f, 17f), 135f);
            SceneKit.Save("M3_CreatureGreybox");
        }

        // ================================================================ M4 — «الدحل» (docs/STORY.md)

        static readonly Vector3 StationAt = Vector3.zero, HijraAt = new Vector3(400f, 0f, 0f), DahlAt = new Vector3(800f, 0f, 0f), NakhlAt = new Vector3(1200f, 0f, 0f), MasaribAt = new Vector3(1600f, 0f, 0f);
        static readonly Color NightFog = new Color(0.020f, 0.026f, 0.040f), NightAmbient = new Color(0.185f, 0.212f, 0.290f);

        static bool HasWorlds()
        {
            if (System.Array.TrueForAll(new[] { "Station", "Hijra", "Nakhl", "Masarib", "Dahl" }, ArtKit.HasWorld)) return true;
            Debug.LogError("[VoiceHorror] Assets/_Project/Art/Worlds is incomplete. Pull the repository again (the FBX, JSON and Textures are committed), or export them with tools/blender/export_worlds.py.");
            return false;
        }

        static void Mood(ZoneMood.Place place, Vector3 at, Color fog, float density, Color ambient, float moon)
        {
            var z = new GameObject("Zone Mood").AddComponent<ZoneMood>();
            z.transform.position = at;
            z.place = place;
            z.fogColor = fog;
            z.fogDensity = density;
            z.ambient = ambient;
            z.moon = moon;
        }

        static ZoneGate Gate(SceneKit k, ArtKit.World from, string exit, Vector3 size, ArtKit.World to, string objective, string arrival = "SPAWN_player")
        {
            var go = new GameObject("Gate to " + to.root.name);
            go.transform.SetParent(k.Geometry, false);
            go.transform.position = from.Pos(exit) + Vector3.up * size.y / 2f;
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = size;
            var g = go.AddComponent<ZoneGate>();
            var spawn = new GameObject("Arrival").transform;
            spawn.SetParent(go.transform, false);
            spawn.SetPositionAndRotation(to.Pos(arrival) + Vector3.up * 0.1f, to.Rot(arrival));
            g.destination = spawn;
            g.objectiveKey = objective;
            return g;
        }

        static EchoTrigger Echo(SceneKit k, Vector3 at, Vector3 size, Transform source, int count, float delay, bool cave)
        {
            var go = new GameObject("Echo");
            go.transform.SetParent(k.Geometry, false);
            go.transform.position = at + Vector3.up * size.y / 2f;
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = size;
            var e = go.AddComponent<EchoTrigger>();
            e.source = source;
            e.count = count;
            e.delay = delay;
            e.cave = cave;
            return e;
        }

        static GameObject Point(SceneKit k, Vector3 at, string name)
        {
            var go = new GameObject(name);
            go.transform.SetParent(k.Geometry, false);
            go.transform.position = at;
            return go;
        }

        /// <summary>Walls answer: steps, doors and voices take the size of the place they are in.</summary>
        static void Room(SceneKit k, Vector3 at, float radius, AudioReverbPreset preset)
        {
            var z = Point(k, at, "Echo of the place").AddComponent<AudioReverbZone>();
            z.minDistance = radius;
            z.maxDistance = radius * 1.25f;
            z.reverbPreset = preset;
        }

        static WorldSound Sound(GameObject on, WorldSound.Kind kind, float volume, float pitch, float distance)
        {
            var w = on.AddComponent<WorldSound>();
            w.kind = kind;
            w.volume = volume;
            w.pitch = pitch;
            w.maxDistance = distance;
            return w;
        }

        // ---------------------------------------------------------------- Story pieces

        static T Spot<T>(SceneKit k, string name, Vector3 at, float radius) where T : Component
        {
            var go = new GameObject(name);
            go.transform.SetParent(k.Geometry, false);
            go.transform.position = at;
            var c = go.AddComponent<SphereCollider>();
            c.isTrigger = true;
            c.radius = radius;
            return go.AddComponent<T>();
        }

        static T Puzzle<T>(SceneKit k, ArtKit.World w, string id, string flag, string begin, string done) where T : VoicePuzzle
        {
            var p = Spot<T>(k, "Puzzle " + id, w.Pos("PUZ_" + id), 0.55f);
            p.flag = flag;
            p.titleKey = "puz." + id;
            p.voice = w["VOICE_" + id];
            p.beginLines = new[] { begin };
            p.solvedLines = new[] { done };
            return p;
        }

        static Evidence Paper(SceneKit k, ArtKit.World w, int n)
        {
            var e = Spot<Evidence>(k, "Evidence " + n, w.Pos("EV_" + n), 0.32f);
            e.id = "ev_" + n;
            return e;
        }

        /// <summary>A newspaper: something to read that proves nothing.</summary>
        static void News(SceneKit k, ArtKit.World w, int n)
        {
            var e = Spot<Evidence>(k, "Newspaper " + n, w.Pos("NEWS_" + n), 0.3f);
            e.id = "news_" + n;
        }

        static void Radio(SceneKit k, ArtKit.World w, string id, bool on, string waitsFor, string song, params string[] lines)
        {
            var r = Spot<OldRadio>(k, "Radio " + id, w.Pos("RADIO_" + id), 0.26f);
            r.id = id;
            r.on = on;
            r.waitsFor = waitsFor;
            r.song = song;
            r.lines = lines;
        }

        /// <summary>A door closed with mud from the outside. The solid box in front of it is what a song hits.</summary>
        static SealedDoor Sealed(SceneKit k, ArtKit.World w, string id, string flag)
        {
            var seal = w["OC_SEAL_" + id];
            var b = seal.GetComponent<Renderer>().bounds;
            var go = new GameObject("Sealed door " + id);
            go.transform.SetParent(k.Geometry, false);
            go.transform.position = new Vector3(b.center.x, b.min.y, b.center.z);
            var box = go.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, b.extents.y, 0f);
            box.size = b.size + new Vector3(0.12f, 0f, 0.12f);
            go.AddComponent<NavIgnore>();
            var d = go.AddComponent<SealedDoor>();
            d.seal = seal;
            d.flag = flag;
            if (w.Has("CO_LEAF_" + id)) { d.leaf = w["CO_LEAF_" + id]; d.hinge = w["HINGE_" + id]; }
            return d;
        }

        static KeyDoor Locked(ArtKit.World w, string id, string key, string flag, string lockedLine)
        {
            var leaf = w["CO_LEAF_" + id];
            var d = leaf.gameObject.AddComponent<KeyDoor>();
            d.leaf = leaf;
            d.hinge = w["HINGE_" + id];
            d.keyFlag = key;
            d.flag = flag;
            d.lockedKey = lockedLine;
            return d;
        }

        /// <summary>Something to take to another house: a copy of the thing itself, lying where it was left, with a small glint.</summary>
        static StoryPickup Carry(SceneKit k, ArtKit.World w, string item, Transform model, Vector3 turn, Vector3 lift)
        {
            var p = Spot<StoryPickup>(k, "Carry " + item, w.Pos("ITEM_" + item), 0.4f);
            p.flag = StoryProgress.ItemPrefix + item;
            p.lineKey = "self.got_" + item;
            var m = Object.Instantiate(model.gameObject, p.transform);
            m.name = item;
            foreach (var t in m.GetComponentsInChildren<Transform>()) t.gameObject.isStatic = false;
            m.transform.localPosition = lift;
            m.transform.rotation = Quaternion.Euler(turn) * model.rotation;
            Glint(p.transform);
            return p;
        }

        /// <summary>The lamps the square used to be lit with, one beside each door and gate.</summary>
        static void Lamps(SceneKit k, ArtKit.World w)
        {
            var doors = new[] { "DOOR_muznah", "DOOR_saud", "DOOR_fahd", "DOOR_emir", "DOOR_tower", "DOOR_alley" };
            for (int i = 0; i < doors.Length; i++)
            {
                Vector3 door = w.Pos(doors[i]), front = w.Pos(doors[i] + "__F") - door;
                front.y = 0f;
                front.Normalize();
                Vector3 from = door + front * 1.4f + Vector3.Cross(Vector3.up, front) * 1.45f + Vector3.up * 1.72f;
                if (!Physics.Raycast(from, -front, out var wall, 4f, ~0, QueryTriggerInteraction.Ignore)) { Debug.LogWarning("[Lamps] no wall beside " + doors[i]); continue; }
                Vector3 peg = wall.point + wall.normal * 0.2f;
                var s = Spot<Siraj>(k, "Siraj " + i, peg, 0.45f);
                s.GetComponent<SphereCollider>().center = Vector3.down * 0.3f;
                s.flag = StoryProgress.LampPrefix + i;

                // A tamarisk peg in the mud, as in every Najdi house, and the lamp on it.
                var wood = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                wood.name = "Peg";
                Object.DestroyImmediate(wood.GetComponent<Collider>());
                wood.transform.SetParent(s.transform, false);
                wood.transform.position = wall.point + wall.normal * 0.1f + Vector3.up * 0.01f;
                wood.transform.rotation = Quaternion.FromToRotation(Vector3.up, wall.normal + Vector3.up * 0.18f);
                wood.transform.localScale = new Vector3(0.035f, 0.17f, 0.035f);
                wood.GetComponent<Renderer>().sharedMaterial = k.DarkWood;
                ArtKit.HangingLantern(s.transform, 1.35f, k.LanternGlass, k.CharGlow, out s.flameModel);

                var l = new GameObject("Flame light").AddComponent<Light>();
                l.transform.SetParent(s.transform, false);
                l.transform.position = peg + wall.normal * 0.25f + Vector3.down * 0.3f;
                l.type = LightType.Point;
                l.range = 9f;
                l.color = new Color(1f, 0.66f, 0.34f);
                l.enabled = false;
                s.flame = l;
            }
        }

        static ItemSpot Home(SceneKit k, Vector3 at, string item, Transform model, string missing, params string[] lines)
        {
            var s = Spot<ItemSpot>(k, "Home of " + item, at, 0.45f);
            s.item = item;
            s.model = model.gameObject;
            s.missingLine = missing;
            s.placedLines = lines;
            return s;
        }

        static void Glint(Transform on)
        {
            var l = new GameObject("Glint").AddComponent<Light>();
            l.transform.SetParent(on, false);
            l.transform.localPosition = Vector3.up * 0.25f;
            l.type = LightType.Point;
            l.range = 1.6f;
            l.intensity = 0.9f;
            l.color = new Color(1f, 0.85f, 0.55f);
        }

        /// <summary>A Najdi wooden key: a flat bar with pegs, and a small glint so it can be found.</summary>
        static StoryPickup Key(SceneKit k, string name, Vector3 at, string flag, string line)
        {
            var p = Spot<StoryPickup>(k, name, at + Vector3.up * 0.04f, 0.4f);
            p.flag = flag;
            p.lineKey = line;
            void Part(Vector3 c, Vector3 s)
            {
                var g = k.Box("Key part", Vector3.zero, s, k.Wood, false, p.transform);
                Object.DestroyImmediate(g.GetComponent<Collider>());
                g.transform.localPosition = c;
                g.isStatic = false;
            }
            Part(Vector3.zero, new Vector3(0.26f, 0.025f, 0.035f));
            for (int i = 0; i < 3; i++) Part(new Vector3(0.05f + i * 0.03f, 0.025f, 0f), new Vector3(0.01f, 0.03f, 0.01f));
            Glint(p.transform);
            return p;
        }

        public static void VerticalSlice(bool prompt)
        {
            if (!HasWorlds()) return;
            var k = Begin(prompt);
            if (k == null) return;
            k.StoryNight(0.32f, NightFog, 0.012f, NightAmbient);
            var station = ArtKit.Place("Station", StationAt, k.Geometry);
            var hijra = ArtKit.Place("Hijra", HijraAt, k.Geometry);
            var dahl = ArtKit.Place("Dahl", DahlAt, k.Geometry);
            var nakhl = ArtKit.Place("Nakhl", NakhlAt, k.Geometry);
            var masarib = ArtKit.Place("Masarib", MasaribAt, k.Geometry);
            ArtKit.DarkReflections(dahl, k.Geometry);
            ArtKit.DarkReflections(masarib, k.Geometry);
            Mood(ZoneMood.Place.Station, StationAt, NightFog, 0.012f, NightAmbient, 0.52f);
            Mood(ZoneMood.Place.Village, HijraAt, NightFog, 0.017f, NightAmbient, 0.55f);
            Mood(ZoneMood.Place.Cave, DahlAt, new Color(0.012f, 0.010f, 0.012f), 0.030f, new Color(0.030f, 0.028f, 0.034f), 0f);
            Mood(ZoneMood.Place.Palms, NakhlAt + Vector3.forward * 40f, new Color(0.018f, 0.024f, 0.036f), 0.020f, new Color(0.180f, 0.207f, 0.283f), 0.58f);
            Mood(ZoneMood.Place.Cave, MasaribAt, new Color(0.004f, 0.005f, 0.007f), 0.022f, new Color(0.008f, 0.009f, 0.012f), 0f);
            Vector3 Up(Vector3 p, float h) => p + Vector3.up * h;

            // ---------------- 1. The station: an old man who will not speak
            var keeper = new GameObject("Jar Allah");
            keeper.transform.SetPositionAndRotation(station.Pos("CREATURE_jarallah"), station.Rot("CREATURE_jarallah"));
            var body = keeper.AddComponent<CapsuleCollider>();
            body.height = 1.7f; body.radius = 0.35f; body.center = new Vector3(0f, 0.85f, 0f);
            keeper.AddComponent<SignKeeper>().model = ArtKit.Character("Jarallah", keeper.transform);
            k.Cassette("tape_01", station.Pos("TAPE_01"));
            k.Trigger("shop", Up(station.Pos("TRIG_shop"), 1.5f), new Vector3(7f, 3f, 5f), "obj.follow_road", "");
            Echo(k, station.Pos("TRIG_shop"), new Vector3(7f, 3f, 5f), station["ECHO_pickup"], 1, 6f, false);
            Sound(station["ECHO_pickup"].gameObject, WorldSound.Kind.Hum, 0.16f, 0.9f, 30f); // the chant from the tape, out there
            Radio(k, station, "shop", true, "", "", "shopradio.1", "shopradio.2", "shopradio.3");
            News(k, station, 2);
            Gate(k, station, "EXIT_hijra", new Vector3(3f, 3f, 10f), hijra, "obj.find_house");

            // ---------------- 2. The village
            // Dry batteries, twenty years dead. Manahi's set waits for a hand; the emir's starts by itself once he has confessed.
            Radio(k, hijra, "home", false, "", "homeradio.3", "self.radio_home", "homeradio.1", "homeradio.2", "homeradio.3", "self.radio_song");
            Radio(k, hijra, "emir", true, StoryProgress.Emir, "", "oldradio.1", "oldradio.2", "oldradio.3");
            News(k, hijra, 1);
            Room(k, DahlAt, 90f, AudioReverbPreset.Cave);
            Room(k, MasaribAt, 120f, AudioReverbPreset.Cave);
            foreach (var h in new[] { "PUZ_saud", "PUZ_muznah", "PUZ_fahd", "SAFE_house" }) if (hijra.Has(h)) Room(k, hijra.Pos(h), 4.5f, AudioReverbPreset.Livingroom);
            k.Cassette("tape_02", hijra.Pos("TAPE_02"));
            k.Cassette("tape_03", hijra.Pos("TAPE_03"));
            k.Cassette("tape_04", hijra.Pos("TAPE_04"));
            k.Cassette("tape_05", hijra.Pos("TAPE_05"));
            k.Trigger("gate", Up(hijra.Pos("TRIG_gate"), 1.5f), new Vector3(7f, 3f, 1.2f), "", "radio.gate");
            // Objectives in the village come from StoryGuide: the houses can be opened in any order.
            k.Trigger("house", Up(hijra.Pos("TRIG_house"), 1.5f), new Vector3(2.4f, 3f, 2.4f), "", "radio.house");
            k.Trigger("square", Up(hijra.Pos("TRIG_square"), 1.5f), new Vector3(20f, 3f, 1.2f), "", "caller.names").unlessFlag = StoryProgress.Caller;
            k.Trigger("square whisper", Up(hijra.Pos("TRIG_square"), 1.5f), new Vector3(20f, 3f, 1.2f), "", "self.square_whisper", false);
            k.Trigger("alley", Up(hijra.Pos("TRIG_alley"), 1.5f), new Vector3(5f, 3f, 1.2f), "", "radio.alley");
            k.Trigger("drag", Up(Vector3.Lerp(hijra.Pos("TRIG_alley"), hijra.Pos("TRIG_pit"), 0.6f), 1.5f), new Vector3(8f, 3f, 1.2f), "", "radio.drag").unlessFlag = StoryProgress.Drum;
            k.Trigger("pit", Up(hijra.Pos("TRIG_pit"), 1.5f), new Vector3(18f, 3f, 1.2f), "", "radio.pit");
            k.Relic("w_sadafa", hijra.Pos("RELIC_mishaab"), "NayefStick", new Vector3(0f, 0f, 14f));
            k.SafeRoomVolume(hijra.Pos("SAFE_house"), new Vector3(7.8f, 3f, 9.6f));
            for (int i = 0; hijra.Has("HIDE_" + i); i++) k.HideAt(hijra.Pos("HIDE_" + i), i * 90f);

            k.Creature(k.Config.maskut, hijra.Pos("PATROL_b0"), 90f, new[] { hijra["PATROL_b0"], hijra["PATROL_b1"], hijra["PATROL_b2"], hijra["PATROL_b3"] }, true, "Radeed (square)");
            var saad = k.Creature(k.Config.budaryah, hijra.Pos("CREATURE_munadi"), hijra.Yaw("CREATURE_munadi"), null, true, "Saad the Caller (watchtower)");
            var wadha = k.Creature(k.Config.siluwa, hijra.Pos("CREATURE_siluwa"), hijra.Yaw("CREATURE_siluwa"), new[] { hijra["PATROL_c0"], hijra["PATROL_c1"] }, true, "Wadha (alley)");
            Sound(wadha.gameObject, WorldSound.Kind.Lullaby, 0.3f, 1f, 20f); // the song from the radio, high above your head

            // Three families, each in the last thing they were doing.
            foreach (var h in new[] { "saud", "muznah", "fahd" }) Sealed(k, hijra, h, "open_" + h);
            var rhythm = Puzzle<RhythmPuzzle>(k, hijra, "saud", StoryProgress.Saud, "saud.begin", "saud.done");
            rhythm.pestle = hijra["NC_PESTLE"];
            var ladder = Puzzle<LadderPuzzle>(k, hijra, "muznah", StoryProgress.Muznah, "muznah.begin", "muznah.done");
            ladder.threads = new[] { hijra["NC_THREAD_0"], hijra["NC_THREAD_1"], hijra["NC_THREAD_2"] };
            ladder.cradle = hijra["NC_CRADLE"];
            var hush = Puzzle<HushPuzzle>(k, hijra, "fahd", StoryProgress.Fahd, "fahd.begin", "fahd.found");
            hush.blanket = hijra["CO_BLANKET"];
            k.HideAt(hijra.Pos("HIDE_fahd"), hijra.Yaw("HIDE_fahd"));
            k.Cassette("tape_07", hijra.Pos("TAPE_07"));
            Paper(k, hijra, 1); Paper(k, hijra, 2); Paper(k, hijra, 3);

            // What one house is missing lies in another. Only Saud's pestle has to be carried; the other two are kindnesses.
            rhythm.needsItem = StoryProgress.Pestle;
            rhythm.missingLine = "saud.no_pestle";
            rhythm.missingFlag = StoryProgress.AskedPestle;
            rhythm.itemModel = hijra["NC_PESTLE"].gameObject;
            Carry(k, hijra, StoryProgress.Pestle, hijra["NC_PESTLE"], new Vector3(90f, 34f, 0f), new Vector3(0f, 0.02f, 0f));
            Carry(k, hijra, StoryProgress.Swaddle, hijra["NC_SWADDLE"], new Vector3(0f, 78f, 0f), Vector3.zero);
            Carry(k, hijra, StoryProgress.Camel, hijra["NC_CAMEL"], new Vector3(0f, 130f, 0f), Vector3.zero);
            Home(k, hijra["NC_CRADLE"].GetComponent<Renderer>().bounds.min + new Vector3(0.28f, 0.25f, 0.5f), StoryProgress.Swaddle, hijra["NC_SWADDLE"], "muznah.no_quilt", "muznah.quilt", "self.wool").rideOn = hijra["NC_CRADLE"];
            Home(k, hijra.Pos("NC_CAMEL") + Vector3.up * 0.2f, StoryProgress.Camel, hijra["NC_CAMEL"], "fahd.no_camel", "fahd.camel", "self.dates");

            Lamps(k, hijra);

            // With all three asleep the mud falls from the watchtower's stair.
            var tower = Sealed(k, hijra, "tower", "");
            tower.openAtHouses = 3;
            tower.openedLine = "self.tower_opens";
            k.Cassette("tape_08", hijra.Pos("TAPE_08"));
            var duel = saad.gameObject.AddComponent<CallerDuel>();
            duel.platform = hijra["TOWER_top"];
            duel.key = Key(k, "Emir's key", Vector3.Lerp(hijra.Pos("TOWER_top"), hijra.Pos("CREATURE_munadi"), 0.4f), StoryProgress.EmirKey, "self.got_emir_key").gameObject;

            // The emir's house keeps the key to the alley and the truth about the man at the station.
            Locked(hijra, "emir", StoryProgress.EmirKey, "open_emir", "self.emir_locked");
            var emir = Puzzle<WhisperPuzzle>(k, hijra, "emir", StoryProgress.Emir, "emir.begin", "emir.done");
            emir.reveal = new[] { Paper(k, hijra, 4).gameObject, Key(k, "Alley key", hijra.Pos("KEY_alley"), StoryProgress.AlleyKey, "self.got_alley_key").gameObject };
            var alley = Locked(hijra, "alley", StoryProgress.AlleyKey, "gate_alley", "self.alley_locked");
            var glimpse = new GameObject("Wadha glimpse").AddComponent<WadhaGlimpse>();
            glimpse.transform.SetParent(k.Geometry, false);
            glimpse.wadha = wadha;
            glimpse.gate = alley;
            glimpse.runTo = hijra["EXIT_nakhl"];

            var knock = new GameObject("The Knock").AddComponent<DoorKnock>();
            knock.transform.SetParent(k.Geometry, false);
            knock.door = hijra["KNOCK_door"];
            knock.visitor = wadha;

            var templates = new GameObject("_Templates").transform;
            var radeedT = k.Creature(k.Config.maskut, new Vector3(0, -50, 0), 0f, null, false, "Template_Radeed");
            var siluwaT = k.Creature(k.Config.siluwa, new Vector3(0, -50, 0), 0f, null, false, "Template_Siluwa");
            radeedT.transform.SetParent(templates, true);
            siluwaT.transform.SetParent(templates, true);

            // The two rows. Only the visuals live here; SamriChorus is their single pair of ears.
            var rows = new GameObject("The Samri");
            rows.transform.SetParent(k.Geometry, false);
            rows.transform.position = hijra.Pos("TRIG_mid");
            var members = new List<Transform>();
            for (int i = 0; hijra.Has($"CREATURE_radeed_{i:00}"); i++)
            {
                string m = $"CREATURE_radeed_{i:00}";
                var seat = new GameObject("Radeed " + i);
                seat.transform.SetParent(rows.transform, false);
                seat.transform.SetPositionAndRotation(hijra.Pos(m), hijra.Rot(m));
                seat.transform.localScale = Vector3.one * (0.95f + 0.02f * (i * 7 % 6)); // no two quite the same height
                var col = seat.AddComponent<CapsuleCollider>();
                col.height = 1.3f; col.radius = 0.32f; col.center = new Vector3(0f, 0.65f, 0f);
                ArtKit.Character("RadeedKneel", seat.transform);
                members.Add(seat.transform);
            }
            var chorus = rows.AddComponent<SamriChorus>();
            chorus.members = members.ToArray();
            chorus.standingTemplate = radeedT.gameObject;
            chorus.midPoint = hijra["TRIG_mid"];

            duel.chorus = chorus;

            Gate(k, hijra, "EXIT_nakhl", new Vector3(2.4f, 3f, 3.2f), nakhl, "obj.raise_drum");
            var down = Gate(k, hijra, "EXIT_dahl", new Vector3(10f, 3f, 10f), masarib, "obj.maze_echo");
            down.requiredWeaponId = "w_tar";
            down.missingKey = "self.no_drum";

            // ---------------- 3. The palms: the drum, the well, and the one who hid it
            var wind = new GameObject("Palm wind").AddComponent<PalmWind>();
            wind.transform.SetParent(k.Geometry, false);
            wind.area = new Bounds(nakhl.Pos("PUZ_well") + Vector3.back * 10f, new Vector3(52f, 40f, 104f));
            k.Trigger("palms", Up(nakhl.Pos("TRIG_nakhl"), 1.5f), new Vector3(20f, 3f, 1.2f), "", "radio.palms");
            k.Trigger("well", Up(nakhl.Pos("TRIG_well"), 1.5f), new Vector3(20f, 3f, 1.2f), "", "radio.well").unlessFlag = StoryProgress.Drum;
            k.Cassette("tape_09", nakhl.Pos("TAPE_09"));
            Paper(k, nakhl, 5);
            for (int i = 0; nakhl.Has("HIDE_" + i); i++) k.HideAt(nakhl.Pos("HIDE_" + i), 40f + i * 110f);
            k.Creature(k.Config.maskut, nakhl.Pos("PATROL_n0"), 0f, new[] { nakhl["PATROL_n0"], nakhl["PATROL_n1"], nakhl["PATROL_n2"], nakhl["PATROL_n3"] }, true, "Radeed (palms)");
            var well = Spot<WellPuzzle>(k, "Puzzle well", Up(nakhl.Pos("PUZ_well"), 1f), 0.8f);
            well.flag = StoryProgress.Drum;
            well.titleKey = "puz.drum";
            well.promptKey = "prompt.well";
            well.beginLines = new string[0];
            well.leaveDistance = 4f;
            well.throwPoints = new[] { nakhl["THROW_0"], nakhl["THROW_1"], nakhl["THROW_2"] };
            well.drum = k.Relic("w_tar", nakhl.Pos("RELIC_tar"), "NayefDrum", new Vector3(70f, 0f, 0f)).gameObject;
            // The rope runs down the near side of the pulley (HUB and GROOVE in tools/blender/well.py).
            var wheel = nakhl["NC_WHEEL"];
            var toMe = (nakhl.Pos("TRIG_well") - nakhl.Pos("PUZ_well")).normalized;
            toMe.y = 0f;
            var hang = wheel.GetComponent<Renderer>().bounds.center + toMe.normalized * well.wheelRadius;
            well.wheel = wheel;
            well.rope = new GameObject("Well rope").transform;
            well.rope.SetParent(k.Geometry, false);
            well.rope.position = hang;
            var strand = k.Cylinder("Strand", Vector3.zero, 0.0155f, 1f, ArtKit.WorldMaterial("Nakhl_WellRope"), well.rope);
            Object.DestroyImmediate(strand.GetComponent<Collider>());
            strand.isStatic = false;
            strand.transform.localPosition = Vector3.down * 0.5f;
            well.load = ArtKit.Prop("NayefBucket", k.Geometry);
            well.loadTop = hang + Vector3.down * 0.55f;
            well.loadBottom = hang + Vector3.down * 7.6f; // floating on the water
            well.load.position = well.loadBottom;
            var cargo = ArtKit.Prop("NayefDrum", well.load);
            cargo.localPosition = new Vector3(0f, -0.33f, 0f);
            cargo.localRotation = Quaternion.Euler(0f, 25f, 66f);
            well.cargo = cargo.gameObject;

            var hunter = k.Creature(k.Config.siluwa, nakhl.Pos("CREATURE_wadha"), nakhl.Yaw("CREATURE_wadha"), null, true, "Wadha (palms)");
            Sound(hunter.gameObject, WorldSound.Kind.Lullaby, 0.3f, 1f, 24f);
            var chase = new GameObject("The Chase").AddComponent<WadhaChase>();
            chase.transform.SetParent(k.Geometry, false);
            chase.transform.position = nakhl.Pos("PUZ_well");
            chase.wadha = hunter;
            chase.well = nakhl["PUZ_well"];
            chase.pen = nakhl["PEN"];
            chase.fallenPalm = nakhl["CO_FALLEN"];
            chase.exit = Gate(k, nakhl, "EXIT_hijra", new Vector3(3f, 3f, 1.4f), hijra, "obj.reach_dahl", "SPAWN_pit").gameObject;
            chase.exitGate = k.Box("Pen gate", Up(Vector3.MoveTowards(nakhl.Pos("EXIT_hijra"), nakhl.Pos("PEN"), 0.35f), 1.5f), new Vector3(2.6f, 3.1f, 0.12f), k.DarkWood);
            chase.exitGate.isStatic = false;

            // ---------------- 4. The passages: three storeys, seen by voice
            var cave = masarib.bounds;
            var sight = new GameObject("Echo sight").AddComponent<EchoSight>();
            sight.transform.SetParent(k.Geometry, false);
            sight.area = new Bounds(cave.center, cave.size + Vector3.one * 6f);
            Bounds Storey(float low, float high)
            {
                var b = new Bounds();
                float y0 = masarib.root.position.y;
                b.SetMinMax(new Vector3(cave.min.x - 3f, y0 + low, cave.min.z - 3f), new Vector3(cave.max.x + 3f, y0 + high, cave.max.z + 3f));
                return b;
            }
            for (int i = 0; masarib.Has("FORK_" + i); i++)
            {
                var fork = new GameObject("Fork " + i).AddComponent<EchoFork>();
                fork.transform.SetParent(k.Geometry, false);
                fork.transform.position = masarib.Pos("FORK_" + i);
                var ends = new List<Transform>();
                for (int e = 0; masarib.Has($"FORK_{i}_END_{e}"); e++) ends.Add(masarib[$"FORK_{i}_END_{e}"]);
                fork.deadEnds = ends.ToArray();
                fork.callsByItself = fork.transform.position.y < masarib.root.position.y - 4f;
            }
            k.Trigger("maze", Up(masarib.Pos("SPAWN_player"), 1.5f), new Vector3(5f, 3f, 5f), "obj.maze_echo", "radio.maze", false);
            k.Trigger("water", Up(masarib.Pos("LEVEL_2"), 1.2f), new Vector3(6f, 3f, 6f), "obj.maze_water", "radio.water");
            k.Trigger("breath", Up(masarib.Pos("LEVEL_3"), 1.2f), new Vector3(6f, 3f, 6f), "obj.maze_breath", "");
            var wade = new GameObject("Black water").AddComponent<WadeZone>();
            wade.transform.SetParent(k.Geometry, false);
            wade.area = Storey(-7.6f, -6.3f);
            var under = new List<CreatureBrain>();
            // In the water he keeps to the far forks: the first one is where the player learns that wading is heard.
            foreach (var walk in new[] { new[] { "10", "11", "12" }, new[] { "22", "21" }, new[] { "30", "31", "32" } })
                under.Add(k.Creature(k.Config.maskut, masarib.Pos("PATROL_" + walk[0]), 0f, System.Array.ConvertAll(walk, n => masarib["PATROL_" + n]), true, "Radeed (storey " + walk[0][0] + ")"));
            var breath = new GameObject("The breath").AddComponent<CaveBreath>();
            breath.transform.SetParent(k.Geometry, false);
            breath.area = Storey(-17f, -12.6f);
            breath.mouth = masarib["EXIT_dahl"];
            breath.listeners = new[] { under[2] };
            k.Cassette("tape_10", masarib.Pos("TAPE_10"));
            Paper(k, masarib, 6);
            Gate(k, masarib, "EXIT_dahl", new Vector3(3.5f, 3f, 3.5f), dahl, "obj.break_wall");

            // ---------------- 5. The sinkhole
            k.Cassette("tape_06", dahl.Pos("TAPE_06"));
            var wall = dahl["OC_FamAlDahl"];
            // The wall breathes, so its collider lives on a copy that does not move.
            var still = new GameObject("Mouth collider");
            still.transform.SetParent(dahl.root, false);
            still.transform.SetPositionAndRotation(wall.position, wall.rotation);
            still.transform.localScale = wall.localScale;
            still.AddComponent<MeshCollider>().sharedMesh = wall.GetComponent<MeshFilter>().sharedMesh;
            Object.DestroyImmediate(wall.GetComponent<Collider>());
            Object.DestroyImmediate(wall.GetComponent<Gameplay.Noise.Occluder>());
            wall.gameObject.isStatic = false;
            var mouth = k.Creature(k.Config.summah, dahl.Pos("CREATURE_fam"), dahl.Yaw("CREATURE_fam"), null, true, "The Mouth", 1, false, wall);
            var throat = new GameObject("Throat").AddComponent<Light>();
            throat.transform.SetParent(mouth.transform, false);
            throat.transform.localPosition = new Vector3(0f, 2.6f, 0.6f);
            throat.type = LightType.Point;
            throat.color = new Color(0.9f, 0.16f, 0.08f);
            throat.intensity = 1.6f;
            throat.range = 9f;
            mouth.GetComponent<WallBreath>().throat = throat;
            Sound(mouth.gameObject, WorldSound.Kind.Hum, 0.22f, 0.5f, 26f);
            // Silence brings it closer; a song holds it (STORY.md, scene 10).
            var samri = new GameObject("The last samri").AddComponent<WallSong>();
            samri.transform.SetParent(k.Geometry, false);
            samri.mouth = mouth;
            samri.visual = mouth.GetComponent<WallBreath>();
            samri.solid = still.transform;
            // Everything you have said tonight, back from the dark.
            Echo(k, dahl.Pos("TRIG_wall"), new Vector3(12f, 4f, 2f), mouth.transform, 6, 1.5f, true);

            // ---------------- Systems
            var sys = k.Systems(SceneMode.VerticalSlice, true, true, true);
            sys.AddComponent<Audio.VoiceEcho>();
            sys.AddComponent<FinalCall>();
            sys.AddComponent<FollowSteps>().quietPlace = station["SPAWN_player"];
            sys.GetComponent<RuntimeNavMeshBaker>().zones = new[] { NavBounds(hijra, 3.5f), NavBounds(nakhl, 3.5f), Storey(-17f, 3f), NavBounds(dahl, 3.5f) };
            var guide = sys.AddComponent<StoryGuide>();
            guide.village = hijra.root;
            guide.palms = nakhl.root;
            guide.fatherHouse = hijra["SAFE_house"];
            var flow = sys.GetComponent<GameFlow>();
            flow.opening = OpeningSet.Build(k, station, hijra);
            flow.startObjectiveKey = "obj.ask_keeper";
            flow.startRadioKey = "radio.arrive";
            flow.afterOpeningKey = "radio.outside";
            var director = sys.AddComponent<CreatureDirector>();
            director.stalkerTemplate = radeedT.gameObject;
            director.hunterTemplate = siluwaT.gameObject;
            director.allowHunterSpawns = false; // there is only one Wadha
            var points = new List<Transform>();
            foreach (var w in new[] { hijra, nakhl, masarib, dahl })
                for (int i = 0; w.Has("DIRECTOR_" + i); i++) points.Add(w["DIRECTOR_" + i]);
            director.spawnPoints = points.ToArray();

            var ui = k.UiRoot(true, false);
            ui.AddComponent<ScreenFade>();
            k.Player(Up(station.Pos("SPAWN_player"), 0.1f), station.Yaw("SPAWN_player"));
            SceneKit.Save("M4_AdDahl");
        }

        /// <summary>Walkable region of a world. Roofs and tower tops above maxHeight are left out.</summary>
        static Bounds NavBounds(ArtKit.World w, float maxHeight)
        {
            var b = w.MarkerBounds();
            return new Bounds(new Vector3(b.center.x, w.root.position.y + maxHeight / 2f - 1f, b.center.z), new Vector3(b.size.x + 12f, maxHeight + 2f, b.size.z + 12f));
        }

        // ================================================================ Character gallery

        public static void CharacterGallery(bool prompt)
        {
            var k = Begin(prompt);
            if (k == null) return;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.13f, 0.14f, 0.17f);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogColor = new Color(0.03f, 0.035f, 0.05f);
            RenderSettings.fogDensity = 0.02f;
            k.Floor("Floor", new Vector3(14, 0, 0), new Vector2(60, 24), k.Sand);
            var moon = new GameObject("Moon").AddComponent<Light>();
            moon.type = LightType.Directional;
            moon.intensity = 0.35f;
            moon.color = new Color(0.6f, 0.7f, 0.9f);
            moon.shadows = LightShadows.Soft;
            moon.transform.rotation = Quaternion.Euler(40f, -35f, 0f);
            var cam = k.StaticCamera(new Vector3(0, 2, -5), new Vector3(0, 1, 0));
            var view = new GameObject("_Gallery").AddComponent<GalleryView>();
            view.cam = cam;

            void Spot(Vector3 at, float height)
            {
                var l = new GameObject("Spot").AddComponent<Light>();
                l.type = LightType.Spot;
                l.range = height * 4f + 6f;
                l.spotAngle = 55f;
                l.intensity = 3.2f;
                l.color = new Color(1f, 0.86f, 0.68f);
                l.shadows = LightShadows.Soft;
                l.transform.position = at + new Vector3(1.5f, height + 3f, -2.5f);
                l.transform.LookAt(at + Vector3.up * height * 0.5f);
            }

            void Add(Transform target, string ar, string en, string loreAr, string loreEn, float height, float dist)
                => view.exhibits.Add(new GalleryView.Exhibit { target = target, nameAr = ar, nameEn = en, loreAr = loreAr, loreEn = loreEn, viewHeight = height, viewDistance = dist });

            void Show(Config.CreatureDefinition d, float x, bool mobile, float viewHeight, float dist)
            {
                var at = new Vector3(x, 0, 0);
                Add(k.Exhibit(d, at, 180f, mobile).transform, d.displayNameAr, d.displayNameEn, d.loreAr, d.loreEn, viewHeight, dist);
                Spot(at, d.height);
            }

            var c = k.Config;
            Show(c.maskut, 0f, true, 1.3f, 3.6f);
            Show(c.siluwa, 7f, true, 1.4f, 4.4f);
            Show(c.budaryah, 14f, false, 1.5f, 4.2f);
            if (ArtKit.HasCharacter("Jarallah"))
            {
                var at = new Vector3(21f, 0, 0);
                var go = new GameObject("Jar Allah (exhibit)");
                go.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, 180f, 0f));
                go.AddComponent<SignKeeper>().model = ArtKit.Character("Jarallah", go.transform);
                Spot(at, 1.7f);
                Add(go.transform, "جار الله", "Jar Allah",
                    "راعي البقالة على خط الهجرة. ما يتكلم من عشرين سنة، يكتب على كراتين. هو الوحيد اللي سمع النداء تلك الليلة، ورد.",
                    "He keeps the shop on the village road. He has not spoken for twenty years; he writes on cardboard. He heard the call that night, and he answered.", 1.3f, 3.4f);
            }
            SceneKit.Save("CharacterGallery");
        }

        // ================================================================ Title screen

        public static void TitleScreen(bool prompt)
        {
            if (!HasWorlds()) return;
            var k = Begin(prompt);
            if (k == null) return;
            k.StoryNight(0.34f, NightFog, 0.018f, NightAmbient);
            // The alley before the square; somebody is standing where the lantern light ends.
            var hijra = ArtKit.Place("Hijra", Vector3.zero, k.Geometry);
            Vector3 eye = hijra.Pos("PATROL_a0") + Vector3.up * 1.65f, far = hijra.Pos("PATROL_a1");
            Vector3 dir = (far - eye).normalized;
            var watcher = k.Exhibit(k.Config.maskut, Vector3.Lerp(hijra.Pos("PATROL_a0"), far, 0.62f), Quaternion.LookRotation(new Vector3(-dir.x, 0f, -dir.z)).eulerAngles.y, false);
            Object.DestroyImmediate(watcher.GetComponent<GalleryPuppet>());
            var v = watcher.AddComponent<TitleWatcher>();
            v.lookAt = eye;

            var camRig = k.StaticCamera(eye, far + Vector3.up * 1.4f);
            var atm = new GameObject("_Atmosphere").AddComponent<AtmosphereController>();
            atm.calmFog = NightFog;
            atm.calmFogDensity = 0.018f;
            var ui = new GameObject("_UI");
            var title = ui.AddComponent<TitleMenu>();
            title.cameraRig = camRig.transform;
            title.lookAt = far + Vector3.up * 1.4f;
            title.drift = 0.12f; // the alley is narrow
            ui.AddComponent<MessageView>();
            ui.AddComponent<PauseMenuView>();
            new GameObject("GameConfig").AddComponent<GameConfig>().voiceTuning = k.Config.tuning;
            SceneKit.Save("Title");
        }

    }
}
