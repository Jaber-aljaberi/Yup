using System.Collections.Generic;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace VoiceHorror.EditorTools
{
    /// <summary>
    /// Import settings for everything under Assets/_Project/Art (exported by tools/blender). Nothing has to be
    /// set by hand: characters become legacy-animated models, worlds become readable static meshes.
    /// </summary>
    public sealed class ArtImport : AssetPostprocessor
    {
        public const string Root = "Assets/_Project/Art/";
        static readonly HashSet<string> Looping = new HashSet<string> { "Idle", "Listen", "Walk", "Run", "Wail", "Clap" };

        bool Mine => assetPath.StartsWith(Root);
        bool IsCharacter => assetPath.StartsWith(Root + "Characters/");

        public override uint GetVersion() => 2;

        void OnPreprocessModel()
        {
            if (!Mine) return;
            var mi = (ModelImporter)assetImporter;
            mi.importCameras = false;
            mi.importLights = false;
            mi.importBlendShapes = false;
            mi.addCollider = false;
            mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; // only the names are used
            mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
            mi.materialName = ModelImporterMaterialName.BasedOnMaterialName;
            mi.importTangents = ModelImporterTangents.CalculateMikk;
            if (IsCharacter)
            {
                mi.animationType = ModelImporterAnimationType.Legacy;
                mi.generateAnimations = ModelImporterGenerateAnimations.GenerateAnimations;
                mi.importAnimation = true;
                // The clips have a key on every frame; the default reduction is coarse enough to make planted feet swim.
                mi.animationCompression = ModelImporterAnimationCompression.KeyframeReduction;
                mi.animationRotationError = 0.03f;
                mi.animationPositionError = 0.03f;
                mi.animationScaleError = 0.5f;
            }
            else
            {
                mi.animationType = ModelImporterAnimationType.None;
                mi.importAnimation = false;
                mi.isReadable = true;            // mesh colliders and the runtime NavMesh need the vertices
                mi.preserveHierarchy = true;     // the empties are the level's markers
            }
        }

        void OnPreprocessAnimation()
        {
            if (!Mine || !IsCharacter) return;
            var mi = (ModelImporter)assetImporter;
            var clips = mi.defaultClipAnimations;
            foreach (var c in clips)
            {
                c.name = ShortName(c.name);
                bool loop = Looping.Contains(c.name) && !(c.name == "Listen" && assetPath.Contains("Kneel")); // kneelers freeze once
                c.loop = loop;
                c.wrapMode = loop ? WrapMode.Loop : WrapMode.ClampForever;
            }
            mi.clipAnimations = clips;
        }

        void OnPreprocessTexture()
        {
            if (!Mine) return;
            var ti = (TextureImporter)assetImporter;
            string file = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            ti.maxTextureSize = 2048;
            ti.mipmapEnabled = true;
            ti.anisoLevel = 8;
            if (file.EndsWith("_N")) ti.textureType = TextureImporterType.NormalMap;
            else if (file.EndsWith("_S") || file.EndsWith("_Grit")) { ti.sRGBTexture = false; ti.alphaIsTransparency = false; }
            else if (assetPath.EndsWith(".png")) { ti.alphaIsTransparency = true; ti.mipMapsPreserveCoverage = true; ti.alphaTestReferenceValue = 0.4f; }
            if (file.StartsWith("Dahl_MouthWall")) ti.maxTextureSize = 4096; // one picture for the whole wall
            if (file.StartsWith("Sky_")) { ti.mipmapEnabled = false; ti.maxTextureSize = 4096; ti.wrapModeV = TextureWrapMode.Clamp; }
        }

        /// <summary>"Radeed|Idle" → "Idle".</summary>
        public static string ShortName(string clip)
        {
            int bar = clip.LastIndexOf('|');
            return bar >= 0 ? clip.Substring(bar + 1) : clip;
        }

        /// <summary>Blender and Unity both add ".001" / " 1" when a name is taken.</summary>
        public static string BaseName(string n) => Regex.Replace(n, @"([ .]\d+)$", "");
    }
}
