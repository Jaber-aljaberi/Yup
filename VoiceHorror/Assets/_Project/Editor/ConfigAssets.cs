using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using VoiceHorror.Config;
using VoiceHorror.Dsp;

namespace VoiceHorror.EditorTools
{
    /// <summary>
    /// Creates (or tops up) the ScriptableObject config assets and generated materials.
    /// Existing assets are never overwritten, so designer tweaks survive a rebuild.
    /// </summary>
    public static class ConfigAssets
    {
        public const string ConfigDir = "Assets/_Project/Config";
        public const string MaterialDir = "Assets/_Project/Generated/Materials";

        public sealed class Bundle
        {
            public VoiceTuning tuning;
            public GameBalance balance;
            public WeaponDefinition sadafa, tar, nafas;
            public CreatureDefinition maskut, siluwa, budaryah, summah;
        }

        public static Bundle EnsureAll()
        {
            Directory.CreateDirectory(ConfigDir);
            var b = new Bundle
            {
                tuning = Ensure<VoiceTuning>("VoiceTuning", _ => { }),
                balance = Ensure<GameBalance>("GameBalance", _ => { }),
                sadafa = Ensure<WeaponDefinition>("Weapon_Mishaab", SetupSadafa),
                tar = Ensure<WeaponDefinition>("Weapon_SamriTar", SetupTar),
                nafas = Ensure<WeaponDefinition>("Weapon_Kalima", SetupNafas),
                maskut = Ensure<CreatureDefinition>("Creature_Radeed", SetupMaskut),
                siluwa = Ensure<CreatureDefinition>("Creature_Wadha", SetupSiluwa),
                budaryah = Ensure<CreatureDefinition>("Creature_Munadi", SetupBuDaryah),
                summah = Ensure<CreatureDefinition>("Creature_FamAlDahl", SetupSummah),
            };
            AssetDatabase.SaveAssets();
            return b;
        }

        static T Ensure<T>(string name, System.Action<T> setup) where T : ScriptableObject
        {
            string path = $"{ConfigDir}/{name}.asset";
            var existing = AssetDatabase.LoadAssetAtPath<T>(path);
            if (existing != null) return existing;
            var asset = ScriptableObject.CreateInstance<T>();
            setup(asset);
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }

        // ------------------------------------------------------------ Weapons (ids are kept from the first draft so saved recordings still match)

        static void SetupSadafa(WeaponDefinition w)
        {
            w.id = "w_sadafa";
            w.displayNameAr = "المشعاب";
            w.displayNameEn = "The Camel Stick";
            w.loreAr = "مشعاب أبوك. كان يحدي للإبل وهو على كتفه. حداء قصير موزون يطلع منه، والرديدة ما تقدر تردّ عليه.";
            w.loreEn = "Your father's camel stick. He sang to the herd with it across his shoulders. A short, measured chant goes out from it, and the Answerers cannot answer.";
            w.recordingHintAr = "لحن قصير أو دندنة من ٢ إلى ٤ ثواني. مقطع تعرفه زين.";
            w.recordingHintEn = "A short tune or hum, 2 to 4 seconds. Something you know well.";
            w.referenceType = ReferenceType.Melody;
            w.minDurationSec = 1.5f;
            w.maxDurationSec = 4.5f;
            w.baseDamage = 45f;
            w.minScoreToFire = 35f;
            w.damageCurve = WeaponDefinition.DefaultCurve(35f);
            w.cooldownSec = 5f;
            w.staggerSec = 1.2f;
            w.delivery = WeaponDelivery.Beam;
            w.range = 22f;
            w.spread = 0.9f;
            w.color = new Color(0.45f, 0.9f, 1f);
            w.unlockedAtStart = false;
            w.tier = 2;
        }

        static void SetupTar(WeaponDefinition w)
        {
            w.id = "w_tar";
            w.displayNameAr = "الطار";
            w.displayNameEn = "The Drum";
            w.loreAr = "طار السامري اللي كان في الساحة ذيك الليلة. أمك شالته معها. أغنية طويلة تطلع منه موجة تكسر كل اللي حولك، ويسمعها الدحل كله.";
            w.loreEn = "The samri drum that was in the square that night. Your mother carried it away. A long song on it breaks everything around you, and the whole sinkhole hears it.";
            w.recordingHintAr = "أغنية أو مقطع طويل من ٥ إلى ٩ ثواني. هذا أقوى سلاح، وأخطرها.";
            w.recordingHintEn = "A song or long passage, 5 to 9 seconds. The strongest weapon, and the most dangerous.";
            w.referenceType = ReferenceType.Melody;
            w.minDurationSec = 4f;
            w.maxDurationSec = 9f;
            w.baseDamage = 110f;
            w.minScoreToFire = 35f;
            w.damageCurve = WeaponDefinition.DefaultCurve(35f);
            w.cooldownSec = 14f;
            w.staggerSec = 2.5f;
            w.delivery = WeaponDelivery.Shockwave;
            w.range = 12f;
            w.spread = 0f;
            w.color = new Color(1f, 0.72f, 0.3f);
            w.unlockedAtStart = false;
            w.tier = 3;
        }

        static void SetupNafas(WeaponDefinition w)
        {
            w.id = "w_nafas";
            w.displayNameAr = "الكلمة";
            w.displayNameEn = "The Word";
            w.loreAr = "مو أداة. كلمة وحدة تقولها وأنت واقف مكانك، فيوقفون. اخترها من عندك، بس لا تكون اسمك.";
            w.loreEn = "Not an object. One word said standing still, and they stop. Choose your own, as long as it is not your name.";
            w.recordingHintAr = "كلمة أو عبارة قصيرة (أقل من ثانيتين ونص). اسم، دعاء، أي شي ما تنساه وأنت خايف.";
            w.recordingHintEn = "A short word or phrase (under 2.5 s). A name, a prayer, anything you won't forget when afraid.";
            w.referenceType = ReferenceType.Phrase;
            w.minDurationSec = 0.5f;
            w.maxDurationSec = 2.5f;
            w.baseDamage = 20f;
            w.minScoreToFire = 40f;
            w.damageCurve = WeaponDefinition.DefaultCurve(40f);
            w.cooldownSec = 3f;
            w.staggerSec = 1.8f;
            w.delivery = WeaponDelivery.Cone;
            w.range = 7f;
            w.spread = 40f;
            w.color = new Color(0.85f, 0.95f, 0.85f);
            w.unlockedAtStart = true;
            w.tier = 1;
        }

        // ------------------------------------------------------------ Creatures

        static void SetupMaskut(CreatureDefinition c)
        {
            c.id = "c_maskut";
            c.displayNameAr = "الرديدة";
            c.displayNameEn = "The Answerers";
            c.loreAr = "صفّ السامري اللي يردّ على المغني. ما بقى منهم إلا الرد: يسمعون كلمتك ويرجّعونها لك بصوتك، ثم يجون لمكانها.";
            c.loreEn = "The answering row of the samri. The answer is all that is left of them: they hear your words, give them back in your voice, then come to where you said them.";
            c.archetype = CreatureArchetype.Stalker;
            c.maxHealth = 100f; c.height = 1.85f; c.radius = 0.4f;
            c.skinColor = new Color(0.6f, 0.56f, 0.5f); c.glowColor = new Color(0.9f, 0.85f, 0.6f);
            c.hearingMultiplier = 1f; c.huntConfirmSec = 0.8f; c.closeSenseRadius = 1.4f;
            c.wanderSpeed = 1.1f; c.investigateSpeed = 2.0f; c.huntSpeed = 3.4f;
            c.searchTimeout = 8f; c.attackRange = 1.6f; c.attackDamage = 34f; c.attackCooldown = 1.6f;
            c.tierDamageMultiplier = new Vector3(1f, 1f, 1f); c.staggerFactor = 1f;
        }

        static void SetupSiluwa(CreatureDefinition c)
        {
            c.id = "c_siluwa";
            c.displayNameAr = "وضحى";
            c.displayNameEn = "Wadha";
            c.loreAr = "أول من عطت الدحل صوتها، عشان ولدها يشرب. طالت، وصارت تمشي على أربع. تهمهم هجيني تعرفه. لا تضربها، غنّ لها.";
            c.loreEn = "The first to give the sinkhole her voice, so her son could drink. She has grown long and runs on all fours, humming a tune you know. Do not strike her. Sing.";
            c.archetype = CreatureArchetype.Hunter;
            c.maxHealth = 140f; c.height = 2.1f; c.radius = 0.45f;
            c.skinColor = new Color(0.32f, 0.26f, 0.22f); c.glowColor = new Color(0.85f, 0.95f, 1f);
            c.hearingMultiplier = 1.3f; c.huntConfirmSec = 0.5f; c.closeSenseRadius = 1.8f;
            c.wanderSpeed = 1.6f; c.investigateSpeed = 3.0f; c.huntSpeed = 4.6f;
            c.lungeRange = 6f; c.lungeSpeedMultiplier = 2.2f; c.lungeDuration = 0.6f; c.lungeCooldown = 4f;
            c.fleeHealthFraction = 0.35f; c.fleeDuration = 4f;
            c.searchTimeout = 10f; c.attackRange = 1.7f; c.attackDamage = 30f; c.attackCooldown = 1.2f;
            c.tierDamageMultiplier = new Vector3(1f, 1f, 1.2f); c.staggerFactor = 0.7f;
        }

        static void SetupBuDaryah(CreatureDefinition c)
        {
            c.id = "c_budaryah";
            c.displayNameAr = "سعد المنادي";
            c.displayNameEn = "Saad the Caller";
            c.loreAr = "كان ينادي على الضايعين من فوق المرقب. الحين ينادي الأسماء كلها، اسم ورا اسم. إذا سمعك صاح، ويجونك كلهم.";
            c.loreEn = "He used to call to the lost from the watchtower. Now he calls every name, one after another. If he hears you he cries out, and they all come.";
            c.archetype = CreatureArchetype.Sentinel;
            c.maxHealth = 160f; c.height = 2.4f; c.radius = 0.6f;
            c.skinColor = new Color(0.2f, 0.3f, 0.27f); c.glowColor = new Color(0.4f, 1f, 0.8f);
            c.hearingMultiplier = 2f; c.huntConfirmSec = 0.6f; c.closeSenseRadius = 0f;
            c.alertRadius = 45f; c.wailDuration = 1.8f; c.alertCooldown = 10f;
            c.attackRange = 2.6f; c.attackDamage = 50f; c.attackCooldown = 2f;
            c.tierDamageMultiplier = new Vector3(0.8f, 1f, 1.2f); c.staggerFactor = 0.5f;
        }

        static void SetupSummah(CreatureDefinition c)
        {
            c.id = "c_summah";
            c.displayNameAr = "فم الدحل";
            c.displayNameEn = "The Mouth of the Sinkhole";
            c.loreAr = "الجدار اللي في آخر الدحل. كل وجه فيه واحد من الهجرة، وكل فم مفتوح على صوت مو صوته. ما يسكت إلا إذا أحد كمّل السامري للآخر.";
            c.loreEn = "The wall at the bottom. Every face in it is someone from the village, every mouth open on a voice that is not its own. It falls silent only when someone finishes the samri.";
            c.archetype = CreatureArchetype.Heart;
            c.maxHealth = 450f; c.height = 4f; c.radius = 1.6f;
            c.skinColor = new Color(0.5f, 0.42f, 0.4f); c.glowColor = new Color(0.95f, 0.95f, 1f);
            c.hearingMultiplier = 1.5f; c.huntConfirmSec = 0.6f; c.closeSenseRadius = 0f;
            c.alertRadius = 35f; c.wailDuration = 2f; c.alertCooldown = 12f;
            c.summonInterval = 14f; c.maxSummons = 3;
            c.attackRange = 3.4f; c.attackDamage = 40f; c.attackCooldown = 2f;
            c.tierDamageMultiplier = new Vector3(0.2f, 0.5f, 1.5f); c.staggerFactor = 0.3f;
        }

        // ------------------------------------------------------------ Materials

        static bool UsingSrp => GraphicsSettings.currentRenderPipeline != null;

        static Shader LitShader()
        {
            Shader s = UsingSrp ? Shader.Find("Universal Render Pipeline/Lit") : Shader.Find("Standard");
            return s != null ? s : Shader.Find("Standard");
        }

        public static Material Lit(string name, Color color, float smoothness = 0.1f, Color? emission = null)
        {
            Directory.CreateDirectory(MaterialDir);
            string path = $"{MaterialDir}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(LitShader());
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.color = color;
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", smoothness);
            if (mat.HasProperty("_Glossiness")) mat.SetFloat("_Glossiness", smoothness);
            if (emission.HasValue)
            {
                mat.EnableKeyword("_EMISSION");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                mat.SetColor("_EmissionColor", emission.Value);
            }
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// <summary>Alpha-blended unlit material (ghosts).</summary>
        public static Material Transparent(string name, Color color)
        {
            Directory.CreateDirectory(MaterialDir);
            string path = $"{MaterialDir}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(Shader.Find("Sprites/Default"));
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.color = color;
            EditorUtility.SetDirty(mat);
            return mat;
        }

        /// <summary>Alpha-blended unlit material for effects (Sprites/Default exists in built-in and URP).</summary>
        public static Material Effect()
        {
            Directory.CreateDirectory(MaterialDir);
            string path = $"{MaterialDir}/FX_Song.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat != null) return mat;
            mat = new Material(Shader.Find("Sprites/Default")) { color = new Color(1f, 1f, 1f, 0.6f) };
            AssetDatabase.CreateAsset(mat, path);
            return mat;
        }
    }
}
