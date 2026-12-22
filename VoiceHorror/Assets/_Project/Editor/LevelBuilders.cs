using System.Collections.Generic;
using UnityEditor.SceneManagement;
using UnityEngine;
using VoiceHorror.Art;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;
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

            k.Relic("w_sadafa", new Vector3(-3f, 0.4f, 2f), Blueprints.PropStick, new Vector3(0f, 0f, 14f));
            k.Relic("w_tar", new Vector3(-4.5f, 0.4f, 2f), Blueprints.PropDrum, new Vector3(70f, 0f, 0f));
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

        static readonly Vector3 StationAt = Vector3.zero, HijraAt = new Vector3(400f, 0f, 0f), DahlAt = new Vector3(800f, 0f, 0f);
        static readonly Color NightFog = new Color(0.020f, 0.026f, 0.040f), NightAmbient = new Color(0.075f, 0.088f, 0.125f);

        static bool HasWorlds()
        {
            if (ArtKit.HasWorld("Station") && ArtKit.HasWorld("Hijra") && ArtKit.HasWorld("Dahl")) return true;
            Debug.LogError("[VoiceHorror] Assets/_Project/Art/Worlds is incomplete. Pull the repository again (the FBX, JSON and Textures are committed), or export them with tools/blender/export_worlds.py.");
            return false;
        }

        static void Mood(Vector3 at, Color fog, float density, Color ambient, float moon)
        {
            var z = new GameObject("Zone Mood").AddComponent<ZoneMood>();
            z.transform.position = at;
            z.fogColor = fog;
            z.fogDensity = density;
            z.ambient = ambient;
            z.moon = moon;
        }

        static ZoneGate Gate(SceneKit k, ArtKit.World from, string exit, Vector3 size, ArtKit.World to, string objective)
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
            spawn.SetPositionAndRotation(to.Pos("SPAWN_player") + Vector3.up * 0.1f, to.Rot("SPAWN_player"));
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

        static WorldSound Sound(GameObject on, WorldSound.Kind kind, float volume, float pitch, float distance)
        {
            var w = on.AddComponent<WorldSound>();
            w.kind = kind;
            w.volume = volume;
            w.pitch = pitch;
            w.maxDistance = distance;
            return w;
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
            Mood(StationAt, NightFog, 0.012f, NightAmbient, 0.32f);
            Mood(HijraAt, NightFog, 0.017f, NightAmbient, 0.34f);
            Mood(DahlAt, new Color(0.012f, 0.010f, 0.012f), 0.030f, new Color(0.030f, 0.028f, 0.034f), 0f);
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
            Gate(k, station, "EXIT_hijra", new Vector3(3f, 3f, 10f), hijra, "obj.find_house");

            // ---------------- 2. The village
            k.Cassette("tape_02", hijra.Pos("TAPE_02"));
            k.Cassette("tape_03", hijra.Pos("TAPE_03"));
            k.Cassette("tape_04", hijra.Pos("TAPE_04"));
            k.Cassette("tape_05", hijra.Pos("TAPE_05"));
            k.Trigger("gate", Up(hijra.Pos("TRIG_gate"), 1.5f), new Vector3(7f, 3f, 1.2f), "", "radio.gate");
            k.Trigger("house", Up(hijra.Pos("TRIG_house"), 1.5f), new Vector3(2.4f, 3f, 2.4f), "obj.take_mishaab", "radio.house");
            k.Trigger("square", Up(hijra.Pos("TRIG_square"), 1.5f), new Vector3(20f, 3f, 1.2f), "obj.cross_square", "caller.names");
            k.Trigger("alley", Up(hijra.Pos("TRIG_alley"), 1.5f), new Vector3(5f, 3f, 1.2f), "obj.alley", "radio.alley");
            k.Trigger("pit", Up(hijra.Pos("TRIG_pit"), 1.5f), new Vector3(18f, 3f, 1.2f), "obj.reach_dahl", "radio.pit");
            k.Relic("w_sadafa", hijra.Pos("RELIC_mishaab"), Blueprints.PropStick, new Vector3(0f, 0f, 14f));
            k.SafeRoomVolume(hijra.Pos("SAFE_house"), new Vector3(7.8f, 3f, 9.6f));
            for (int i = 0; hijra.Has("HIDE_" + i); i++) k.HideAt(hijra.Pos("HIDE_" + i), i * 90f);

            k.Creature(k.Config.maskut, hijra.Pos("PATROL_b0"), 90f, new[] { hijra["PATROL_b0"], hijra["PATROL_b1"], hijra["PATROL_b2"], hijra["PATROL_b3"] }, true, "Radeed (square)");
            k.Creature(k.Config.budaryah, hijra.Pos("CREATURE_munadi"), hijra.Yaw("CREATURE_munadi"), null, true, "Saad the Caller (watchtower)");
            var wadha = k.Creature(k.Config.siluwa, hijra.Pos("CREATURE_siluwa"), hijra.Yaw("CREATURE_siluwa"), new[] { hijra["PATROL_c0"], hijra["PATROL_c1"] }, true, "Wadha (alley)");
            Sound(wadha.gameObject, WorldSound.Kind.Hum, 0.3f, 1.5f, 20f); // the hujaini, high above your head
            wadha.gameObject.AddComponent<SiluwaMercy>().gift = k.Relic("w_tar", hijra.Pos("RELIC_tar"), Blueprints.PropDrum, new Vector3(70f, 0f, 0f)).gameObject;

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

            var down = Gate(k, hijra, "EXIT_dahl", new Vector3(10f, 3f, 10f), dahl, "obj.break_wall");
            down.requiredWeaponId = "w_tar";
            down.missingKey = "self.no_drum";

            // ---------------- 3. The sinkhole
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
            // Everything you have said tonight, back from the dark.
            Echo(k, dahl.Pos("TRIG_wall"), new Vector3(12f, 4f, 2f), mouth.transform, 6, 1.5f, true);

            // ---------------- Systems
            var sys = k.Systems(SceneMode.VerticalSlice, true, true, true);
            sys.AddComponent<Audio.VoiceEcho>();
            sys.AddComponent<FinalCall>();
            sys.GetComponent<RuntimeNavMeshBaker>().zones = new[] { NavBounds(hijra, 3.5f), NavBounds(dahl, 3.5f) };
            var flow = sys.GetComponent<GameFlow>();
            flow.introKey = "intro.card";
            flow.startObjectiveKey = "obj.ask_keeper";
            flow.startRadioKey = "radio.arrive";
            var director = sys.AddComponent<CreatureDirector>();
            director.stalkerTemplate = radeedT.gameObject;
            director.hunterTemplate = siluwaT.gameObject;
            director.allowHunterSpawns = false; // there is only one Wadha
            var points = new List<Transform>();
            foreach (var w in new[] { hijra, dahl })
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
