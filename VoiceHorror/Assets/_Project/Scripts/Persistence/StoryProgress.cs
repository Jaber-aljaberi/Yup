using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace VoiceHorror.Persistence
{
    /// <summary>What has happened tonight: houses at rest, keys found, cardboards read. Survives a scene reload.</summary>
    public static class StoryProgress
    {
        public const string Saud = "house_saud", Muznah = "house_muznah", Fahd = "house_fahd", Emir = "house_emir";
        public const string Caller = "caller_silent", EmirKey = "key_emir", AlleyKey = "key_alley";
        public const string Drum = "drum_raised", WadhaCalm = "wadha_calm", FallenPalm = "palm_fell";
        /// <summary>Things carried from one house to another: "item_x" once picked up, "placed_x" once it is home.</summary>
        public const string ItemPrefix = "item_", PlacedPrefix = "placed_";
        public const string Pestle = "pestle", Swaddle = "swaddle", Camel = "camel", AskedPestle = "asked_pestle";
        public static readonly string[] Items = { Pestle, Swaddle, Camel };
        public const string EvidencePrefix = "ev_";
        public const int EvidenceTotal = 6;
        /// <summary>The lamps of the square, each lit once and for the night.</summary>
        public const string LampPrefix = "lamp_", SawLamp = "saw_lamp";
        public const int LampsTotal = 6;

        static readonly HashSet<string> Flags = new HashSet<string>();
        public static event Action<string> Changed;
        public static IReadOnlyCollection<string> All => Flags;

        public static bool Has(string flag) => Flags.Contains(flag);

        /// <summary>In Nayef's bag right now.</summary>
        public static bool Carries(string item) => Has(ItemPrefix + item) && !Has(PlacedPrefix + item);
        public static bool Placed(string item) => Has(PlacedPrefix + item);

        public static void Set(string flag)
        {
            if (string.IsNullOrEmpty(flag) || !Flags.Add(flag)) return;
            Changed?.Invoke(flag);
        }

        public static void Clear() => Flags.Clear();

        public static void Restore(IEnumerable<string> flags)
        {
            Flags.Clear();
            if (flags != null) foreach (var f in flags) if (!string.IsNullOrEmpty(f)) Flags.Add(f);
        }

        /// <summary>Families laid to rest (Saud, Muznah, Fahd): the names the caller has left to call.</summary>
        public static int HousesAtRest => (Has(Saud) ? 1 : 0) + (Has(Muznah) ? 1 : 0) + (Has(Fahd) ? 1 : 0);

        public static int Evidence => Count(EvidencePrefix);
        public static int Lamps => Count(LampPrefix);
        public static bool SquareIsLit => Lamps >= LampsTotal;

        static int Count(string prefix)
        {
            int n = 0;
            foreach (var f in Flags) if (f.StartsWith(prefix, StringComparison.Ordinal)) n++;
            return n;
        }

        /// <summary>The player knows who the shopkeeper was. It changes every ending.</summary>
        public static bool KnowsTheEmir => Has(Emir) && Evidence >= 4;
    }

    /// <summary>
    /// The last checkpoint on disk, so a long night can be put down and picked up again. Plain JSON next to the
    /// settings (Application.persistentDataPath); it holds no audio.
    /// </summary>
    [Serializable]
    public sealed class SaveGame
    {
        public int version = 1;
        public string scene = "";
        public Vector3 position;
        public Quaternion rotation = Quaternion.identity;
        public string objective = "";
        /// <summary>Times the player fell tonight, and the easiest setting the night was played on.</summary>
        public int falls;
        public int easiest = 2;
        public int chapter;
        public List<string> flags = new List<string>();
        public List<string> tapes = new List<string>();
        public List<string> weapons = new List<string>();

        static string PathFor => Path.Combine(Storage.Root, "save.json");

        public static bool Exists => Load() != null;

        public static SaveGame Load()
        {
            if (!Storage.TryReadText(PathFor, out var json)) return null;
            try
            {
                var s = JsonUtility.FromJson<SaveGame>(json);
                return s != null && !string.IsNullOrEmpty(s.scene) ? s : null;
            }
            catch (Exception e)
            {
                Debug.LogWarning($"[SaveGame] unreadable save ignored: {e.Message}");
                return null;
            }
        }

        public void Write()
        {
            // A full disk must not stop the game: the checkpoint in memory still works.
            try { Storage.WriteTextAtomic(PathFor, JsonUtility.ToJson(this, true)); }
            catch (Exception e) { Debug.LogWarning($"[SaveGame] could not save: {e.Message}"); }
        }

        public static void Delete()
        {
            try { if (File.Exists(PathFor)) File.Delete(PathFor); }
            catch (Exception e) { Debug.LogWarning($"[SaveGame] could not delete: {e.Message}"); }
        }
    }
}
