using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.World;
using Object = UnityEngine.Object;

namespace VoiceHorror.EditorTools
{
    /// <summary>Places the sculpted characters and worlds and builds their materials from the baked textures.</summary>
    public static class ArtKit
    {
        const string CharDir = ArtImport.Root + "Characters";
        const string WorldDir = ArtImport.Root + "Worlds";
        const string MatDir = "Assets/_Project/Generated/ArtMaterials";

        static bool Srp => GraphicsSettings.currentRenderPipeline != null;

        // ------------------------------------------------------------ Characters

        public static bool HasCharacter(string name) => File.Exists($"{CharDir}/{name}.fbx");

        /// <summary>Instantiates a character model under a parent, feet at the parent's origin, facing +Z.</summary>
        public static Transform Character(string name, Transform parent)
        {
            string path = $"{CharDir}/{name}.fbx";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) return null;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.name = name;
            go.transform.SetParent(parent, false);
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++) if (mats[i] != null) mats[i] = CharacterMaterial(ArtImport.BaseName(mats[i].name));
                r.sharedMaterials = mats;
                if (r is SkinnedMeshRenderer s) s.updateWhenOffscreen = false;
            }
            var anim = go.GetComponentInChildren<Animation>(true);
            if (anim == null)
            {
                anim = go.AddComponent<Animation>();
                foreach (var a in AssetDatabase.LoadAllAssetsAtPath(path))
                    if (a is AnimationClip c && !c.name.StartsWith("__")) anim.AddClip(c, ArtImport.ShortName(c.name));
            }
            anim.playAutomatically = false;
            anim.cullingType = AnimationCullingType.BasedOnRenderers;
            return go.transform;
        }

        /// <summary>A material that Place() made for a world, to use on something the script moves.</summary>
        public static Material WorldMaterial(string name) => AssetDatabase.LoadAssetAtPath<Material>($"{MatDir}/{name}.mat");

        static Exception Missing(string name) => new InvalidOperationException($"{name}.fbx is missing from {CharDir}.");

        /// <summary>A model that is one mesh. Such an FBX keeps its axis conversion on its own root, so it goes under a pivot that is free to turn.</summary>
        public static Transform Prop(string name, Transform parent)
        {
            var pivot = new GameObject(name).transform;
            pivot.SetParent(parent, false);
            if (Character(name, pivot) == null) throw Missing(name);
            return pivot;
        }

        /// <summary>The kerosene lantern as a thing in the world, hanging by its handle from a free pivot.</summary>
        public static Transform HangingLantern(Transform parent, float scale, Material glass, Material flame, out Renderer flameModel)
        {
            var root = Character("NayefLantern", parent) ?? throw Missing("NayefLantern");
            root.localScale *= scale;
            flameModel = null;
            var b = new Bounds();
            bool any = false;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                if (r.name == "Glass") { r.sharedMaterial = glass; r.shadowCastingMode = ShadowCastingMode.Off; }
                if (r.name == "Flame") { r.sharedMaterial = flame; r.shadowCastingMode = ShadowCastingMode.Off; flameModel = r; }
                if (any) b.Encapsulate(r.bounds); else { b = r.bounds; any = true; }
            }
            root.position += parent.position - new Vector3(b.center.x, b.max.y, b.center.z);
            return root;
        }

        /// <summary>The player's arms and what they carry, under the camera. None of it casts shadows.</summary>
        public static void Arms(FirstPersonRig rig, Transform camera, Material glass, Material flame)
        {
            Transform Part(string name) => Character(name, camera) ?? throw Missing(name);
            rig.arms = Part("NayefArms");
            rig.lantern = Part("NayefLantern");
            rig.stick = Prop("NayefStick", camera);
            rig.drum = Prop("NayefDrum", camera);
            foreach (var root in new[] { rig.arms, rig.lantern, rig.stick, rig.drum })
                foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                {
                    r.shadowCastingMode = ShadowCastingMode.Off;
                    if (r is SkinnedMeshRenderer s) s.updateWhenOffscreen = true; // always in view; its bounds follow the pose
                    if (r.name == "Glass") r.sharedMaterial = glass;
                    if (r.name == "Flame") r.sharedMaterial = flame;
                }
        }

        /// <summary>Hooks a model into the creature: the brain talks to ModelBody through ICreatureVisual.</summary>
        public static ModelBody Body(GameObject creature, string model, string kneel, bool mobile, float walk, float run)
        {
            var b = creature.AddComponent<ModelBody>();
            b.model = Character(model, creature.transform);
            if (!string.IsNullOrEmpty(kneel) && HasCharacter(kneel))
            {
                b.kneelModel = Character(kneel, creature.transform);
                b.kneelModel.gameObject.SetActive(false);
            }
            b.mobile = mobile;
            b.walkClipSpeed = walk;
            b.runClipSpeed = run;
            b.mixGaits = model != "Siluwa"; // her run is on all fours: there is nothing half-way
            return b;
        }

        /// <summary>The parts of a person that tools/blender/skins.py treats as cloth.</summary>
        static readonly string[] Cloths = { "Thobe", "Dress", "Farwa", "Bisht", "Abaya", "Shemagh", "Sleeve" };

        static Material CharacterMaterial(string name)
        {
            string t = $"{CharDir}/Textures/{name}";
            bool cutout = File.Exists(t + "_A.png");
            var m = Make(name, Tex(t + (cutout ? "_A.png" : "_A.jpg")), Tex(t + "_N.jpg"), Tex(t + "_S.png"),
                         Color.white, Color.black, 0f, 0.15f, cutout ? Blend.Cutout : Blend.Opaque);
            string part = name.Substring(name.LastIndexOf('_') + 1);
            bool skin = part == "Body" || part == "Hands", cloth = Array.IndexOf(Cloths, part) >= 0;
            var sh = Srp || !(skin || cloth) ? null : Shader.Find("VoiceHorror/Figure");
            if (sh == null) return m;
            m.shader = sh;
            m.SetFloat("_Skin", skin ? 1f : 0f);
            m.SetTexture("_Grit", Tex($"{CharDir}/Textures/{(skin ? "Pores" : "Yarn")}_Grit.png"));
            m.SetFloat("_GritSize", skin ? 34f : part == "Sleeve" ? 26f : part == "Shemagh" ? 40f : 48f);
            m.SetFloat("_GritDeep", skin ? 0.9f : 1.3f);
            m.renderQueue = -1;
            EditorUtility.SetDirty(m);
            return m;
        }

        // ------------------------------------------------------------ Worlds

        [Serializable] sealed class WorldFile { public MatSpec[] materials; public LightSpec[] lights; }
        [Serializable] sealed class MatSpec
        {
            public string name, albedo, normal, smooth;
            public bool alpha;
            public float[] color, emission;
            public float metallic, smoothness, opacity = 1f, depth, side;
            public bool upright;
        }
        [Serializable] sealed class LightSpec { public string name, kind, type; public float[] color; public float energy, angle; }

        /// <summary>One placed world: its root and its named markers.</summary>
        public sealed class World
        {
            public Transform root;
            public Bounds bounds;
            readonly Dictionary<string, Transform> _markers = new Dictionary<string, Transform>();

            internal void Add(Transform t) => _markers[t.name] = t;
            public bool Has(string n) => _markers.ContainsKey(n);

            public Transform this[string n] => _markers.TryGetValue(n, out var t) ? t
                : throw new InvalidOperationException($"Marker '{n}' is missing from {root.name}. Re-export it with tools/blender/export_worlds.py.");

            public Vector3 Pos(string n) => this[n].position;

            /// <summary>Every marker has a "__F" partner one metre ahead, so no axis conversion can get this wrong.</summary>
            public Quaternion Rot(string n)
            {
                Vector3 f = this[n + "__F"].position - Pos(n);
                f.y = 0f;
                return f.sqrMagnitude > 0.01f ? Quaternion.LookRotation(f) : Quaternion.identity;
            }

            /// <summary>Box around every gameplay marker: where creatures can need to walk.</summary>
            public Bounds MarkerBounds()
            {
                var b = new Bounds(Pos("SPAWN_player"), Vector3.one);
                foreach (var p in _markers)
                    if (!p.Key.EndsWith("__F") && (p.Key.StartsWith("PATROL") || p.Key.StartsWith("DIRECTOR") || p.Key.StartsWith("CREATURE") || p.Key.StartsWith("EXIT")))
                        b.Encapsulate(p.Value.position);
                return b;
            }

            public float Yaw(string n) => Rot(n).eulerAngles.y;
        }

        /// <summary>Doors, seals and house things that story scripts move (exported on their own, see KEEP_ in export_worlds.py).</summary>
        static readonly string[] Moving = { "LEAF", "SEAL", "THREAD", "CRADLE", "BLANKET", "PESTLE", "FALLEN", "WHEEL" };

        public static bool HasWorld(string name) => File.Exists($"{WorldDir}/{name}.fbx") && File.Exists($"{WorldDir}/{name}.json");

        /// <summary>
        /// Object name prefixes: OC_ solid and muffles sound, CO_ solid, NC_ visual only, BD_ invisible blocker.
        /// </summary>
        public static World Place(string name, Vector3 at, Transform parent)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{WorldDir}/{name}.fbx");
            var file = JsonUtility.FromJson<WorldFile>(File.ReadAllText($"{WorldDir}/{name}.json"));
            var mats = new Dictionary<string, Material>();
            foreach (var m in file.materials)
            {
                string t = $"{WorldDir}/Textures/";
                var blend = m.opacity < 0.99f ? Blend.Fade : m.alpha ? Blend.Cutout : Blend.Opaque;
                var c = Rgb(m.color).gamma; // Blender's numbers are linear, a material's colour is not
                c.a = m.opacity;
                var e = Rgb(m.emission);
                float peak = Mathf.Max(e.r, e.g, e.b);
                if (peak > 3f) e *= 3f / peak;
                mats[m.name] = Make(m.name, Tex(t + m.albedo), Tex(t + m.normal), Tex(t + m.smooth), c, e, m.metallic, m.smoothness, blend);
                if (m.side > 0f && blend != Blend.Fade && !m.name.EndsWith("Water")) Surface(mats[m.name], m, blend == Blend.Cutout);
            }

            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.position = at;
            var w = new World { root = go.transform, bounds = new Bounds(at, Vector3.one) };
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) if (t != go.transform) w.Add(t);

            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                string n = r.name;
                var mesh = r.GetComponent<MeshFilter>().sharedMesh;
                w.bounds.Encapsulate(r.bounds);
                if (!n.StartsWith("NC_")) r.gameObject.AddComponent<MeshCollider>().sharedMesh = mesh;
                if (n.StartsWith("BD_")) { r.enabled = false; continue; }
                if (n.StartsWith("OC_")) r.gameObject.AddComponent<Occluder>();
                var ms = r.sharedMaterials;
                for (int i = 0; i < ms.Length; i++)
                    if (ms[i] != null && (mats.TryGetValue(ms[i].name, out var m) || mats.TryGetValue(ArtImport.BaseName(ms[i].name), out m))) ms[i] = m;
                r.sharedMaterials = ms;
                bool lit = n.Contains("Flame") || n.Contains("Glass") || n.Contains("Water");
                r.shadowCastingMode = lit ? ShadowCastingMode.Off : ShadowCastingMode.TwoSided; // walls keep the moon out from both sides
                bool moves = Array.Exists(Moving, n.Contains);
                r.gameObject.isStatic = !moves;
                if (moves) r.gameObject.AddComponent<NavIgnore>(); // doors open later: the NavMesh goes through them
            }
            foreach (var l in file.lights) if (w.Has(l.name)) AddLight(w, l);
            return w;
        }

        /// <summary>Gives a world material the Surface shader. Under URP it stays a plain Lit one.</summary>
        static void Surface(Material m, MatSpec s, bool cut)
        {
            var sh = Srp ? null : Shader.Find("VoiceHorror/Surface");
            if (sh == null || m.shader.name != "Standard") return;
            m.shader = sh;
            m.SetFloat("_Depth", Mathf.Min(s.depth / s.side * 0.8f, 0.03f));
            Key(m, "_DEEP", !cut && s.depth > 0.004f);
            // A picture that repeats every few metres is laid twice; walls only slide sideways, for their foot is at the ground.
            Key(m, "_TWICE", !cut && s.side >= 1.9f);
            m.SetVector("_Shift", new Vector4(0.43f, s.upright ? 0f : 0.31f));
            m.SetFloat("_Tone", s.side >= 1.9f ? 0.42f : 0.18f);
            m.SetTexture("_Grit", Tex($"{WorldDir}/Textures/Common_Grit.png"));
            m.SetFloat("_GritSize", s.side >= 1.9f ? Mathf.Round(s.side / 0.42f) : 0f);
            m.renderQueue = cut ? (int)RenderQueue.AlphaTest : -1;
            EditorUtility.SetDirty(m);
        }

        static void AddLight(World w, LightSpec s)
        {
            var go = new GameObject(s.kind);
            go.transform.SetParent(w.root, true);
            go.transform.position = w.Pos(s.name);
            var l = go.AddComponent<Light>();
            l.color = Rgb(s.color).gamma; // Blender's numbers are linear, a light's colour is not
            // Blender watts to Unity intensity: a 38 W lantern reads as a small warm pool, a 230 W one lights a chamber.
            float k = Mathf.Sqrt(Mathf.Max(1f, s.energy));
            l.intensity = Mathf.Clamp(0.32f + k * 0.092f, 0.42f, 2.4f);
            l.range = Mathf.Clamp(4f + k * 0.75f, 6f, 20f);
            if (s.type == "SPOT")
            {
                l.type = LightType.Spot;
                l.spotAngle = Mathf.Clamp(s.angle * 1.15f, 10f, 120f);
                l.range = 30f;
                l.shadows = LightShadows.Soft;
                go.transform.rotation = Quaternion.LookRotation(w.Pos(s.name + "__F") - w.Pos(s.name));
            }
            else
            {
                l.type = LightType.Point;
                bool flicker = s.kind.StartsWith("Lantern") || s.kind.StartsWith("Hearth") || s.kind.StartsWith("Neon");
                if (flicker) go.AddComponent<FlickerLight>().baseIntensity = l.intensity;
            }
        }

        static Color Rgb(float[] c) => c != null && c.Length >= 3 ? new Color(c[0], c[1], c[2], 1f) : Color.white;

        /// <summary>The night sky panorama as a skybox (null when it is missing: the camera then clears to black).</summary>
        public static Material Sky()
        {
            var tex = Tex(WorldDir + "/Textures/Sky_Night.jpg");
            var sh = Shader.Find("Skybox/Panoramic");
            if (tex == null || sh == null) return null;
            var m = Asset("Sky_Night", sh);
            m.SetTexture("_MainTex", tex);
            if (m.HasProperty("_Exposure")) m.SetFloat("_Exposure", 1f);
            if (m.HasProperty("_Tint")) m.SetColor("_Tint", new Color(0.5f, 0.5f, 0.5f, 0.5f));
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>Under the ground, wet rock and water must not mirror the night sky.</summary>
        public static void DarkReflections(World w, Transform parent)
        {
            Directory.CreateDirectory(MatDir);
            string path = MatDir + "/CaveDark.cubemap";
            var cube = AssetDatabase.LoadAssetAtPath<Cubemap>(path);
            if (cube == null)
            {
                cube = new Cubemap(16, TextureFormat.RGBA32, false);
                var px = new Color[16 * 16];
                for (int i = 0; i < px.Length; i++) px[i] = new Color(0.022f, 0.022f, 0.026f);
                for (int f = 0; f < 6; f++) cube.SetPixels(px, (CubemapFace)f);
                cube.Apply();
                AssetDatabase.CreateAsset(cube, path);
            }
            var p = new GameObject("Dark reflections").AddComponent<ReflectionProbe>();
            p.transform.SetParent(parent, false);
            p.transform.position = w.bounds.center;
            p.mode = ReflectionProbeMode.Custom;
            p.customBakedTexture = cube;
            p.size = w.bounds.size + Vector3.one * 4f;
            p.importance = 10;
        }

        // ------------------------------------------------------------ Materials (built-in and URP)

        enum Blend { Opaque, Cutout, Fade }

        static Texture2D Tex(string path) => path.EndsWith("/") ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(path);

        static Material Asset(string name, Shader shader)
        {
            Directory.CreateDirectory(MatDir);
            string path = $"{MatDir}/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, path);
            }
            else if (m.shader != shader) m.shader = shader;
            return m;
        }

        static void Key(Material m, string keyword, bool on)
        {
            if (on) m.EnableKeyword(keyword); else m.DisableKeyword(keyword);
        }

        static Material Make(string name, Texture2D albedo, Texture2D normal, Texture2D smooth, Color color, Color emission, float metallic, float smoothness, Blend blend)
        {
            Shader lit = Srp ? Shader.Find("Universal Render Pipeline/Lit") : null;
            bool urp = lit != null;
            // Leaves that bend in the wind. Under URP they keep the plain Lit shader and stand still.
            Shader windy = !urp && name.EndsWith("_PalmLeaf") ? Shader.Find("VoiceHorror/Palm Leaf") : null;
            Shader water = !urp && name.EndsWith("_BlackWater") ? Shader.Find("VoiceHorror/Black Water") : null;
            if (water != null) return Asset(name, water);
            var m = Asset(name, urp ? lit : windy != null ? windy : Shader.Find("Standard"));

            m.SetTexture(urp ? "_BaseMap" : "_MainTex", albedo);
            m.SetColor(urp ? "_BaseColor" : "_Color", color);
            m.SetTexture("_BumpMap", normal);
            m.SetFloat("_BumpScale", 1f);
            Key(m, "_NORMALMAP", normal != null);
            m.SetTexture("_MetallicGlossMap", smooth);
            m.SetFloat("_Metallic", metallic);
            Key(m, urp ? "_METALLICSPECGLOSSMAP" : "_METALLICGLOSSMAP", smooth != null);
            m.SetFloat(urp ? "_Smoothness" : "_Glossiness", smooth != null ? 1f : smoothness);
            if (!urp) m.SetFloat("_GlossMapScale", 1f);

            bool glow = emission.maxColorComponent > 0.01f;
            Key(m, "_EMISSION", glow);
            m.SetColor("_EmissionColor", glow ? emission : Color.black);
            m.globalIlluminationFlags = glow ? MaterialGlobalIlluminationFlags.RealtimeEmissive : MaterialGlobalIlluminationFlags.EmissiveIsBlack;

            bool cut = blend == Blend.Cutout, fade = blend == Blend.Fade;
            // Strands are thinner than a texel at any distance; at 0.4 most of the hair disappears.
            bool strands = name.Contains("Hair") || name.Contains("Beard") || name.Contains("Moustache");
            m.SetFloat("_Cutoff", strands ? 0.25f : 0.4f);
            Key(m, "_ALPHATEST_ON", cut);
            if (urp)
            {
                m.SetFloat("_Surface", fade ? 1f : 0f);
                m.SetFloat("_AlphaClip", cut ? 1f : 0f);
                Key(m, "_SURFACE_TYPE_TRANSPARENT", fade);
            }
            else
            {
                m.SetFloat("_Mode", cut ? 1f : fade ? 2f : 0f);
                Key(m, "_ALPHABLEND_ON", fade);
            }
            m.SetOverrideTag("RenderType", cut ? "TransparentCutout" : fade ? "Transparent" : "Opaque");
            m.SetFloat("_SrcBlend", (float)(fade ? BlendMode.SrcAlpha : BlendMode.One));
            m.SetFloat("_DstBlend", (float)(fade ? BlendMode.OneMinusSrcAlpha : BlendMode.Zero));
            m.SetFloat("_ZWrite", fade ? 0f : 1f);
            m.renderQueue = cut ? (int)RenderQueue.AlphaTest : fade ? (int)RenderQueue.Transparent : -1;
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
            return m;
        }
    }
}
