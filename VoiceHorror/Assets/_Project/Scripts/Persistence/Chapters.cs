using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace VoiceHorror.Persistence
{
    /// <summary>
    /// The first checkpoint of every part of the night, kept apart from the running save, so any part already reached
    /// can be played again. Each file is an ordinary save: what was found on the way there is still found.
    /// </summary>
    public static class Chapters
    {
        public const int Count = 10;

        static string PathFor(int n) => Path.Combine(Storage.Root, "chapter_" + n + ".json");

        /// <summary>1..Count, or 0 on the road and wherever nothing can be told.</summary>
        public static int Of(string objective, ICollection<string> flags, ICollection<string> weapons, bool village, bool palms)
        {
            if (village)
                return flags.Contains(StoryProgress.Caller) ? 4
                    : flags.Contains(StoryProgress.Saud) && flags.Contains(StoryProgress.Muznah) && flags.Contains(StoryProgress.Fahd) ? 3
                    : weapons.Count > 1 ? 2 : 1;
            if (palms) return flags.Contains(StoryProgress.Drum) ? 6 : 5;
            switch (objective)
            {
                case "obj.maze_echo": return 7;
                case "obj.maze_water": return 8;
                case "obj.maze_breath": return 9;
                case "obj.break_wall": return 10;
                default: return 0;
            }
        }

        public static void Keep(int n, SaveGame save)
        {
            if (n < 1 || n > Count) return;
            try { Storage.WriteTextAtomic(PathFor(n), JsonUtility.ToJson(save)); }
            catch (System.Exception e) { Debug.LogWarning($"[Chapters] could not keep {n}: {e.Message}"); }
        }

        public static SaveGame Load(int n)
        {
            if (!Storage.TryReadText(PathFor(n), out var json)) return null;
            try { var s = JsonUtility.FromJson<SaveGame>(json); return s != null && !string.IsNullOrEmpty(s.scene) ? s : null; }
            catch { return null; }
        }
    }
}
