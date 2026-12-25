using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using VoiceHorror.Gameplay.Feel;
using VoiceHorror.Persistence;

namespace VoiceHorror.Core
{
    /// <summary>
    /// What a player can be proud of (achievements). Kept on this machine; a store's own list follows <see cref="Earned"/>
    /// and <see cref="All"/>, so nothing here knows which store that is.
    /// </summary>
    public static class Marks
    {
        public const string Houses = "HOUSES", Lamps = "LAMPS", Tapes = "TAPES", Truth = "TRUTH", Saad = "SAAD", Wadha = "WADHA", Escapes = "ESCAPES",
            Tarab = "TARAB", Row = "ROW", Knock = "KNOCK", Answered = "END_ANSWERED", Silent = "END_SILENT", Sang = "END_SANG", NoMercy = "NO_MERCY", NoFall = "NO_FALL";

        public static readonly string[] All = { Houses, Saad, Wadha, Lamps, Tapes, Truth, Tarab, Row, Escapes, Knock, Answered, Silent, Sang, NoFall, NoMercy };

        [Serializable]
        sealed class Data { public List<string> earned = new List<string>(); }

        static Data _data;
        static string PathFor => Path.Combine(Storage.Root, "marks.json");

        /// <summary>Raised once for each mark, when it is earned.</summary>
        public static event Action<string> Earned;

        static Data Mine
        {
            get
            {
                if (_data != null) return _data;
                if (Storage.TryReadText(PathFor, out var json)) try { _data = JsonUtility.FromJson<Data>(json); } catch { _data = null; }
                return _data ?? (_data = new Data());
            }
        }

        public static bool Has(string id) => Mine.earned.Contains(id);
        public static int Count => Mine.earned.Count;

        public static void Earn(string id)
        {
            if (Has(id)) return;
            Mine.earned.Add(id);
            try { Storage.WriteTextAtomic(PathFor, JsonUtility.ToJson(Mine)); }
            catch (Exception e) { Debug.LogWarning($"[Marks] could not save: {e.Message}"); }
            Moments.Toast("toast.mark", UI.Loc.T("mark." + id));
            Earned?.Invoke(id);
        }

        /// <summary>Follows the story; called on every flag, tape and escape.</summary>
        public static void Look()
        {
            if (StoryProgress.HousesAtRest == 3) Earn(Houses);
            if (StoryProgress.Has(StoryProgress.Caller)) Earn(Saad);
            if (StoryProgress.Has(StoryProgress.WadhaCalm)) Earn(Wadha);
            if (StoryProgress.SquareIsLit) Earn(Lamps);
            if (StoryProgress.KnowsTheEmir) Earn(Truth);
            if (UI.Journal.Items.Count >= UI.Story.Tapes.Count) Earn(Tapes);
            if (Relief.Escapes >= 5) Earn(Escapes);
        }
    }
}
