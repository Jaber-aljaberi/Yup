using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using VoiceHorror.Audio;
using VoiceHorror.Config;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Core
{
    public enum SceneMode
    {
        MicTest = 0,
        ScoreLab = 1,
        WeaponRange = 2,
        CreatureGreybox = 3,
        VerticalSlice = 4,
    }

    /// <summary>
    /// Scene controller: privacy notice → microphone → calibration → opening → weapon recording → play,
    /// then death / victory. Each test scene uses the same flow with a different <see cref="mode"/>.
    /// In the story the first word is recorded only after Jar Allah's warning, so that nothing stands between the opening and the station.
    /// </summary>
    [DefaultExecutionOrder(-50)] // restores the night before anything else asks what has happened
    public sealed class GameFlow : MonoBehaviour
    {
        public SceneMode mode = SceneMode.VerticalSlice;
        public string startObjectiveKey = "";
        public string startRadioKey = "";
        [Tooltip("Said instead of startRadioKey when the opening has just been watched.")]
        public string afterOpeningKey = "";
        public Opening opening;
        public bool requireRecording = true;

        public static bool RestartFromCheckpoint;
        /// <summary>Set when a night is begun again from inside it: the opening is not shown twice.</summary>
        public static bool SkipOpening;
        static int _falls, _chapter, _easiest = Nerve.NoMercy;
        static readonly HashSet<string> SessionUnlocked = new HashSet<string>();

        /// <summary>Loads the saved night (title screen: "continue").</summary>
        public static void ResumeSave(SaveGame save)
        {
            Adopt(save);
            RestartFromCheckpoint = true;
            SceneManager.LoadScene(save.scene);
        }

        public const string StartFromSaveKey = "VoiceHorror.StartFromSave";

        static void Adopt(SaveGame save)
        {
            StoryProgress.Restore(save.flags);
            Journal.Restore(save.tapes);
            SessionUnlocked.Clear();
            foreach (var w in save.weapons) SessionUnlocked.Add(w);
            _falls = save.falls;
            _easiest = Mathf.Min(save.easiest, Nerve.Level);
            _chapter = save.chapter;
            Checkpoint.Restore(save.position, save.rotation, save.objective, save.scene);
        }

        void WriteSave()
        {
            if (mode != SceneMode.VerticalSlice || _ended) return;
            _easiest = Mathf.Min(_easiest, Nerve.Level);
            var zone = ZoneMood.At(Checkpoint.Position);
            int chapter = Chapters.Of(Checkpoint.ObjectiveKey, new List<string>(StoryProgress.All), SessionUnlocked,
                zone != null && zone.place == ZoneMood.Place.Village, zone != null && zone.place == ZoneMood.Place.Palms);
            bool entered = chapter > 0 && chapter != _chapter;
            if (entered) _chapter = chapter;
            var save = new SaveGame
            {
                falls = _falls, easiest = _easiest, chapter = _chapter,
                scene = Checkpoint.SceneName, position = Checkpoint.Position, rotation = Checkpoint.Rotation, objective = Checkpoint.ObjectiveKey,
                flags = new List<string>(StoryProgress.All), tapes = new List<string>(Journal.Items), weapons = new List<string>(SessionUnlocked),
            };
            save.Write();
            if (entered) Chapters.Keep(chapter, save);
        }

        public bool Playing { get; private set; }
        public float BestScore { get; private set; }
        public float PeakThreat { get; private set; }

        CalibrationView _calibration;
        RecordingView _recording;
        PauseMenuView _pause;
        WeaponController _weapons;
        PlayerHealth _health;
        bool _ended, _restoring, _wordDue;
        Gameplay.Feel.SamriRow _row;

        void Awake()
        {
            GameState.Reset();
#if UNITY_EDITOR
            // Tools/VoiceHorror/Start Story From: the chapter was written as a save file just before Play.
            if (UnityEditor.SessionState.GetBool(StartFromSaveKey, false))
            {
                UnityEditor.SessionState.EraseBool(StartFromSaveKey);
                var save = SaveGame.Load();
                if (save != null) { Adopt(save); RestartFromCheckpoint = true; }
            }
#endif
            _calibration = FindFirstObjectByType<CalibrationView>();
            _recording = FindFirstObjectByType<RecordingView>();
            _pause = FindFirstObjectByType<PauseMenuView>();
            _weapons = FindFirstObjectByType<WeaponController>();
            _health = FindFirstObjectByType<PlayerHealth>();
            AudioListener.volume = PlayerSettingsData.Current.masterVolume;
        }

        void OnEnable()
        {
            CreatureBrain.AnyDied += OnCreatureDied;
            Checkpoint.Stored += WriteSave;
            StoryProgress.Changed += OnStory;
            Journal.TapeCollected += OnTape;
        }

        void OnDisable()
        {
            CreatureBrain.AnyDied -= OnCreatureDied;
            Checkpoint.Stored -= WriteSave;
            StoryProgress.Changed -= OnStory;
            Journal.TapeCollected -= OnTape;
        }

        void OnTape(string id) => Marks.Look();

        void OnStory(string flag)
        {
            if (mode != SceneMode.VerticalSlice) return;
            Marks.Look();
            if (Edition.Demo && !_ended && StoryProgress.HousesAtRest == 3) StartCoroutine(DemoEnds());
        }

        /// <summary>The free part stops where the watchtower begins to call.</summary>
        IEnumerator DemoEnds()
        {
            _ended = true;
            yield return new WaitForSeconds(7f);
            while (GameState.InputBlocked || RadioView.IsSpeaking) yield return null;
            Playing = false;
            GameState.Block(this, true);
            yield return ScreenFade.To(1f, 3f);
            MessageView.Show(Loc.T("demo.title"), Loc.T("demo.body"), Loc.T("btn.title"), ToTitle, pause: true);
        }

        static bool HasTitle => Application.CanStreamedLevelBeLoaded("Title");

        /// <summary>Back to the first screen. The last checkpoint is already on disk.</summary>
        public static void ToTitle()
        {
            GameState.Reset();
            if (HasTitle) SceneManager.LoadScene("Title"); else Quit();
        }

#if !UNITY_EDITOR
        void OnApplicationFocus(bool focused)
        {
            if (!focused && Playing && mode == SceneMode.VerticalSlice && _pause != null) _pause.OpenIfPlaying();
        }
#endif

        void Start()
        {
            if (_pause != null)
            {
                if (HasTitle) _pause.onTitle = ToTitle;
                _pause.onRecalibrate = () => StartCoroutine(Recalibrate());
                _pause.onRerecord = () => OpenRecording(AllUnlockedWeapons(), null, true);
                if (mode == SceneMode.VerticalSlice || mode == SceneMode.CreatureGreybox)
                {
                    _pause.onRestartCheckpoint = () => Reload(true);
                    _pause.onRestartLevel = () => Reload(false);

                }
            }
            if (_health != null) _health.Died += OnPlayerDied;
            _row = FindFirstObjectByType<Gameplay.Feel.SamriRow>();
            if (_weapons != null)
            {
                _weapons.NeedsRecording += OnNeedsRecording;
                _weapons.Unlocked += OnWeaponUnlocked;
                _weapons.Fired += (def, score, dmg) =>
                {
                    BestScore = Mathf.Max(BestScore, score.Final);
                    if (mode != SceneMode.VerticalSlice) return;
                    if (score.Final >= Gameplay.Feel.SamriRow.Tarab) Marks.Earn(Marks.Tarab);
                    if (_row != null && _row.Clapping >= 5) Marks.Earn(Marks.Row);
                    Marks.Look();
                };
            }

            bool fromCheckpoint = RestartFromCheckpoint && Checkpoint.Has && Checkpoint.SceneName == SceneManager.GetActiveScene().name;
            RestartFromCheckpoint = false;
            if (!fromCheckpoint)
            {
                Journal.Reset();
                StoryProgress.Clear();
                Objectives.Reset();
                Checkpoint.Clear();
                SessionUnlocked.Clear();
                Gameplay.Feel.Relief.Escapes = 0;
                _falls = _chapter = 0;
                _easiest = Nerve.NoMercy;
            }
            RestoreSession(fromCheckpoint);
            StartCoroutine(Sequence(fromCheckpoint));
        }

        void RestoreSession(bool fromCheckpoint)
        {
            _restoring = true;
            if (_weapons != null) foreach (var id in new List<string>(SessionUnlocked)) _weapons.Unlock(id);
            _restoring = false;
            foreach (var tape in FindObjectsByType<TapeLog>(FindObjectsSortMode.None))
            {
                bool collected = false;
                foreach (var id in Journal.Items) if (id == tape.tapeId) collected = true;
                if (collected) tape.gameObject.SetActive(false);
            }
            foreach (var p in FindObjectsByType<WeaponPickup>(FindObjectsSortMode.None))
                if (SessionUnlocked.Contains(p.weaponId)) p.gameObject.SetActive(false);

            if (fromCheckpoint)
            {
                var pc = FindFirstObjectByType<PlayerController>();
                if (pc != null) pc.TeleportTo(Checkpoint.Position, Checkpoint.Rotation);
                if (!string.IsNullOrEmpty(Checkpoint.ObjectiveKey)) Objectives.Set(Checkpoint.ObjectiveKey);
            }
        }

        IEnumerator Sequence(bool fromCheckpoint)
        {
            // The world (creatures, threat, ambience) is frozen until setup is finished.
            GameState.Block(this, true);
            GameState.Pause(this, true);

            if (!PlayerSettingsData.Current.privacyNoticeAccepted)
            {
                bool accepted = false;
                MessageView.Show(Loc.T("privacy.title"), Loc.T("privacy.body"), Loc.T("btn.accept"), () =>
                {
                    PlayerSettingsData.Current.privacyNoticeAccepted = true;
                    PlayerSettingsData.Save();
                    accepted = true;
                }, pause: false, accent: Ui.Voice);
                while (!accepted) yield return null;
            }

            // Wait for the microphone (MicStatusView handles failures).
            var mic = MicCapture.Instance;
            while (mic != null && mic.State != MicCapture.Status.Running) yield return null;

            if (_calibration != null && (!CalibrationProfile.Exists || mode == SceneMode.MicTest && !fromCheckpoint && !VoiceLevelMeter.Instance.HasCalibration))
            {
                bool done = false;
                _calibration.Show(() => done = true);
                while (!done) yield return null;
            }

            bool begin = !fromCheckpoint && opening != null && !SkipOpening, watched = false;
            SkipOpening = false;
            if (begin)
            {
                yield return opening.Run();
                watched = !opening.Skipped;
            }

            var keeper = fromCheckpoint || mode != SceneMode.VerticalSlice ? null : FindFirstObjectByType<SignKeeper>();
            if (keeper != null)
            {
                _wordDue = requireRecording && _weapons != null && !_weapons.AllUnlockedHaveReferences();
                keeper.Warned += () => StartCoroutine(RecordAfterWarning());
            }
            else if (requireRecording && _weapons != null && _recording != null && !_weapons.AllUnlockedHaveReferences())
            {
                bool done = false;
                var missing = new List<WeaponDefinition>();
                foreach (var s in _weapons.Slots) if (s.unlocked && !s.HasReference) missing.Add(s.def);
                OpenRecording(missing, () => done = true, false);
                while (!done) yield return null;
            }

            GameState.Block(this, false);
            GameState.Pause(this, false);
            Playing = true;
            if (begin) StartCoroutine(ScreenFade.To(0f, 2.2f));
            if (!fromCheckpoint)
            {
                if (!string.IsNullOrEmpty(startObjectiveKey)) Objectives.Set(startObjectiveKey);
                string first = watched ? afterOpeningKey : startRadioKey;
                if (!string.IsNullOrEmpty(first)) RadioView.Say(first);
            }
        }

        /// <summary>He has said what there is to say; now the word that will be needed.</summary>
        IEnumerator RecordAfterWarning()
        {
            yield return null; // the sign is queued this frame and shown the next
            yield return null;
            while (RadioView.IsSpeaking || GameState.InputBlocked) yield return null;
            RecordFirstWord();
        }

        void RecordFirstWord()
        {
            if (!_wordDue || _ended) return;
            _wordDue = false;
            var missing = new List<WeaponDefinition>();
            foreach (var s in _weapons.Slots) if (s.unlocked && !s.HasReference) missing.Add(s.def);
            OpenRecording(missing, null, false);
        }

        IEnumerator Recalibrate()
        {
            if (_calibration == null) yield break;
            bool done = false;
            _calibration.Show(() => done = true);
            while (!done) yield return null;
        }

        void OpenRecording(List<WeaponDefinition> weapons, System.Action onDone, bool allowSkip)
        {
            if (_recording == null || weapons.Count == 0) { onDone?.Invoke(); return; }
            _recording.Show(weapons, onDone, allowSkip);
        }

        List<WeaponDefinition> AllUnlockedWeapons()
        {
            var l = new List<WeaponDefinition>();
            if (_weapons != null) foreach (var s in _weapons.Slots) if (s.unlocked) l.Add(s.def);
            return l;
        }

        bool CanRecordHere => mode != SceneMode.VerticalSlice || SafeRoom.PlayerInside;

        void OnNeedsRecording(WeaponDefinition def)
        {
            if (_wordDue) RecordFirstWord();
            else if (CanRecordHere) OpenRecording(new List<WeaponDefinition> { def }, null, false);
            else RadioView.Say("rec.need_safe");
        }

        void OnWeaponUnlocked(WeaponDefinition def)
        {
            if (_restoring) return; // Sequence asks for every missing recording at once
            SessionUnlocked.Add(def.id);
            // A new relic is recorded where it is found: the world is paused while the recorder is open.
            if (!ReferenceStore.Has(def.id)) OpenRecording(new List<WeaponDefinition> { def }, null, false);
        }

        void Update()
        {
            // Whoever walks past the old man without a word is asked on the way in.
            if (_wordDue && Playing && !GameState.InputBlocked && PlayerController.Instance != null)
            {
                var zone = ZoneMood.At(PlayerController.Instance.transform.position);
                if (zone != null && zone.place != ZoneMood.Place.Station) RecordFirstWord();
            }
            if (ThreatMeter.Instance != null) PeakThreat = Mathf.Max(PeakThreat, ThreatMeter.Instance.threat);
        }

        /// <summary>A fall counts even if the game is closed on the death card.</summary>
        static void WriteFalls()
        {
            _falls++;
            var save = SaveGame.Load();
            if (save == null) return;
            save.falls = _falls;
            save.Write();
        }

        void OnPlayerDied()
        {
            if (_ended) return;
            _ended = true;
            Playing = false;
            string tip = Tip();
            Checkpoint.Fell();
            if (mode == SceneMode.VerticalSlice) WriteFalls();
            StartCoroutine(DeathScreenAfterFall(tip));
        }

        /// <summary>What most likely gave the player away, said as advice.</summary>
        string Tip()
        {
            var pc = PlayerController.Instance;
            if (WallSong.Here != null) return "tip.wall";
            if (pc != null && pc.Wading) return "tip.water";
            if (ThreatMeter.Instance != null && ThreatMeter.Instance.threat >= 50f) return "tip.loud";
            return Checkpoint.Falls % 2 == 0 ? "tip.hum" : "tip.hide";
        }

        IEnumerator DeathScreenAfterFall(string tip)
        {
            // Let the camera collapse to the ground before the card appears.
            GameState.Block(this, true);
            yield return new WaitForSecondsRealtime(1.8f);
            bool checkpoint = Checkpoint.Has && (mode == SceneMode.VerticalSlice || mode == SceneMode.CreatureGreybox);
            MessageView.Show(Loc.T("end.dead_title"), Loc.T("end.dead_body") + "\n\n" + Loc.T(tip) + (checkpoint && Nerve.Mercy ? "\n" + Loc.T("tip.mercy") : "") + "\n\n" + Stats(),
                checkpoint ? Loc.T("btn.restart_checkpoint") : Loc.T("btn.restart_level"), () => Reload(checkpoint),
                checkpoint ? Loc.T("btn.title") : null, checkpoint ? (System.Action)ToTitle : null,
                pause: true, accent: Ui.Threat);
        }

        void OnCreatureDied(CreatureBrain c)
        {
            if (_ended || mode != SceneMode.VerticalSlice || c.definition == null || c.definition.archetype != CreatureArchetype.Heart) return;
            _ended = true;
            var call = FindFirstObjectByType<FinalCall>();
            StartCoroutine(call != null ? TheCall(call) : Victory());
        }

        IEnumerator Victory()
        {
            // Every remaining creature crumbles when the Hush breaks.
            foreach (var cr in FindObjectsByType<CreatureBrain>(FindObjectsSortMode.None))
                if (cr.IsAlive) cr.TakeDamage(99999f, cr.transform.position, 3, 0f);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.threat = 0f;
            RadioView.Say("radio.win");
            yield return new WaitForSecondsRealtime(9f);
            Playing = false;
            MessageView.Show(Loc.T("end.win_title"), Loc.T("end.win_body") + "\n\n" + Stats(), Loc.T("btn.restart_level"), () => Reload(false), Loc.T("btn.title"), ToTitle, pause: true, accent: Ui.Gold);
        }

        /// <summary>The wall is silent; now the father calls, and the microphone decides (docs/STORY.md §6).</summary>
        IEnumerator TheCall(FinalCall call)
        {
            foreach (var cr in FindObjectsByType<CreatureBrain>(FindObjectsSortMode.None))
                if (cr.IsAlive) cr.TakeDamage(99999f, cr.transform.position, 3, 0f);
            if (ThreatMeter.Instance != null) ThreatMeter.Instance.threat = 0f;
            Playing = false;
            GameState.Block(this, true);
            var ending = FinalCall.Ending.Silent;
            yield return call.Run(e => ending = e);
            SaveGame.Delete(); // the night is over
            Marks.Earn(ending == FinalCall.Ending.Answered ? Marks.Answered : ending == FinalCall.Ending.Sang ? Marks.Sang : Marks.Silent);
            if (_chapter > 0 && _falls == 0) Marks.Earn(Marks.NoFall);
            if (Mathf.Min(_easiest, Nerve.Level) == Nerve.NoMercy) Marks.Earn(Marks.NoMercy);
            string key = ending == FinalCall.Ending.Answered ? "end.answered" : ending == FinalCall.Ending.Sang ? "end.sang" : "end.silent";
            if (ending == FinalCall.Ending.Answered)
            {
                // The last mouth opens, and it has your voice.
                yield return new WaitForSecondsRealtime(1.5f);
                var ears = Camera.main != null ? Camera.main.transform.position : Vector3.zero;
                yield return new WaitForSecondsRealtime(VoiceEcho.SayAt(ears + Vector3.forward * 2f, 0, 1f, 0.9f, 30f, true) + 1.5f);
            }
            else yield return new WaitForSecondsRealtime(2.5f);
            MessageView.Show(Loc.T(key + "_title"), Loc.T(key + (StoryProgress.KnowsTheEmir ? "_body_truth" : "_body")) + "\n\n" + Stats(), Loc.T("btn.restart_level"), () => Reload(false), Loc.T("btn.title"), ToTitle, pause: true, accent: ending == FinalCall.Ending.Answered ? Ui.Threat : Ui.Gold);
        }

        string Stats() => Loc.F("end.stats", BestScore, PeakThreat, Journal.Items.Count, Story.Tapes.Count, StoryProgress.Evidence, StoryProgress.EvidenceTotal)
                       + "\n" + Loc.F("end.stats2", Gameplay.Feel.Relief.Escapes, _row != null ? _row.Best : 0, Gameplay.Feel.SamriRow.Places);

        void Reload(bool fromCheckpoint)
        {
            RestartFromCheckpoint = fromCheckpoint;
            SkipOpening = !fromCheckpoint;
            GameState.Reset();
            SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex >= 0 ? SceneManager.GetActiveScene().name : SceneManager.GetActiveScene().path);
        }

        static void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
