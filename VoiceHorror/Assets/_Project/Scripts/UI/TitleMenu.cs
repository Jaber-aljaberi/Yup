using UnityEngine;
using UnityEngine.SceneManagement;
using VoiceHorror.Core;
using VoiceHorror.Persistence;

namespace VoiceHorror.UI
{
    /// <summary>Title screen: the first run asks for a language and says what the game holds; after that the story, its chapters and the extras.</summary>
    public sealed class TitleMenu : MonoBehaviour
    {
        enum Page { Main, Nerve, Chapters, Marks, Credits }

        const string Story = "M4_AdDahl", Training = "M2_WeaponRange", Gallery = "CharacterGallery";

        public Transform cameraRig;
        public Vector3 lookAt = new Vector3(40f, 8f, 140f);
        [Tooltip("How far the camera drifts sideways (1 = open ground).")]
        public float drift = 1f;
        float _fade = 1f;
        Vector3 _camStart;
        SaveGame _save;
        Page _page;
        PauseMenuView _pause;
        readonly SaveGame[] _chapters = new SaveGame[Chapters.Count + 1];
        int _chosen;

        void Start()
        {
            GameState.Reset();
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
            AudioListener.volume = PlayerSettingsData.Current.masterVolume;
            _pause = FindFirstObjectByType<PauseMenuView>();
            _save = SaveGame.Load();
            if (_save != null && !Application.CanStreamedLevelBeLoaded(_save.scene)) _save = null;
            for (int i = 1; i <= Chapters.Count; i++) _chapters[i] = Chapters.Load(i);
            if (cameraRig != null) _camStart = cameraRig.position;
        }

        void Update()
        {
            _fade = Mathf.MoveTowards(_fade, 0f, Time.deltaTime * 0.5f);
            if (_page != Page.Main && (_pause == null || !_pause.IsOpen) && InputReader.MenuBack) Leave();
            if (cameraRig != null)
            {
                float t = Time.time;
                cameraRig.position = _camStart + new Vector3(Mathf.Sin(t * 0.05f) * 3f, Mathf.Sin(t * 0.2f) * 0.15f, Mathf.Sin(t * 0.03f) * 2f) * drift;
                cameraRig.rotation = Quaternion.Slerp(cameraRig.rotation, Quaternion.LookRotation(lookAt - cameraRig.position) * Quaternion.Euler(Mathf.Sin(t * 0.3f) * 0.6f, 0f, Mathf.Sin(t * 0.25f) * 0.8f), Time.deltaTime);
            }
        }

        void Leave() { _page = Page.Main; _chosen = 0; }

        void OnGUI()
        {
            if (_pause != null && _pause.IsOpen) return;
            Ui.Begin();
            var s = PlayerSettingsData.Current;
            if (!s.languageChosen) PickLanguage(s);
            else if (!s.contentNoticeSeen) Notice(s);
            else
                switch (_page)
                {
                    case Page.Nerve: PickNerve(s); break;
                    case Page.Chapters: PickChapter(); break;
                    case Page.Marks: Sheet(); PauseMenuView.MarkList(Inside()); BackButton(); break;
                    case Page.Credits: Sheet(); Ui.Text(Inside(), Loc.T("credits.body"), 24, TextAnchor.UpperCenter); BackButton(); break;
                    default: Main(); break;
                }
            if (_fade > 0f) Ui.Fill(new Rect(0, 0, Ui.W, Ui.H), new Color(0, 0, 0, _fade));
        }

        // ------------------------------------------------------------ First run

        void PickLanguage(PlayerSettingsData s)
        {
            Ui.Dim(0.82f);
            float x = Ui.W / 2f - 210f, y = Ui.H / 2f - 150f;
            Ui.Text(new Rect(0f, y - 130f, Ui.W, 90f), "الدحل   ·   AD-DAHL", 56, TextAnchor.UpperCenter, Ui.Gold, true, false, false);
            if (Ui.Button(new Rect(x, y, 420f, 74f), "العربية", 32)) Speak(s, "ar");
            if (Ui.Button(new Rect(x, y + 94f, 420f, 74f), "English", 32)) Speak(s, "en");
        }

        static void Speak(PlayerSettingsData s, string language)
        {
            s.language = language;
            s.languageChosen = true;
            PlayerSettingsData.Save();
        }

        void Notice(PlayerSettingsData s)
        {
            Sheet();
            var r = Inside();
            Ui.Text(new Rect(r.x, r.y, r.width, 60f), Loc.T("notice.title"), 40, TextAnchor.UpperLeft, Ui.Gold, true, false);
            Ui.Text(new Rect(r.x, r.y + 90f, r.width, r.height - 90f), Loc.T("notice.body"), 28);
            if (!Ui.Button(new Rect(Ui.W / 2f - 170f, r.yMax + 20f, 340f, 60f), Loc.T("btn.continue"), 26)) return;
            s.contentNoticeSeen = true;
            PlayerSettingsData.Save();
        }

        // ------------------------------------------------------------ Pages

        static Rect Board => Ui.Centered(Mathf.Min(1100f, Ui.W - 60f), Mathf.Min(960f, Ui.H - 40f));
        static Rect Inside() { var b = Board; return new Rect(b.x + 60f, b.y + 40f, b.width - 120f, b.height - 160f); }
        static void Sheet() { Ui.Dim(0.6f); Ui.Panel(Board); }

        void BackButton()
        {
            var b = Board;
            if (Ui.Button(new Rect(b.center.x - 140f, b.yMax - 86f, 280f, 56f), Loc.T("btn.back"), 22)) Leave();
        }

        void Main()
        {
            const float w = 420f, h = 56f, step = 66f;
            float x = Ui.Rtl ? Ui.W - 620f : 90f, y = 345f;
            Ui.Text(new Rect(x, 130f, 540f, 140f), Loc.T("game.title"), 120, TextAnchor.UpperLeft, new Color(0.95f, 0.9f, 0.8f), true, false);
            Ui.Text(new Rect(x, 280f, 540f, 40f), Loc.T("game.tagline"), 24, TextAnchor.UpperLeft, Ui.InkDim);
            bool Row(string key, int size = 25)
            {
                bool hit = Ui.Button(new Rect(x, y, w, h), Loc.T(key), size);
                y += step;
                return hit;
            }
            if (_save != null && Row("btn.resume_story", 28)) { GameFlow.ResumeSave(_save); return; }
            if (Row("title.new", _save != null ? 25 : 28)) _page = Page.Nerve;
            if (System.Array.Exists(_chapters, c => c != null) && Row("title.chapters")) _page = Page.Chapters;
            if (Row("title.training")) { Go(Training); return; }
            if (Row("title.gallery")) { Go(Gallery); return; }
            if (Row("title.marks")) _page = Page.Marks;
            if (Row("set.title") && _pause != null) _pause.OpenSettingsOnly();
            if (Row("title.credits")) _page = Page.Credits;
            if (Row("btn.quit"))
            {
#if UNITY_EDITOR
                UnityEditor.EditorApplication.isPlaying = false;
#else
                Application.Quit();
#endif
            }
            Ui.Text(new Rect(30, Ui.H - 44, Ui.W - 60, 30), Loc.T("title.headphones"), 18, TextAnchor.UpperCenter, Ui.InkDim);
        }

        void PickNerve(PlayerSettingsData s)
        {
            Sheet();
            var r = Inside();
            Ui.Text(new Rect(r.x, r.y, r.width, 60f), Loc.T("title.pick"), 40, TextAnchor.UpperCenter, Ui.Gold, true, false);
            float y = r.y + 110f;
            for (int i = 0; i <= 2; i++)
            {
                if (Ui.Button(new Rect(r.center.x - 240f, y, 480f, 66f), Loc.T("nerve." + i), 28))
                {
                    s.difficulty = i;
                    PlayerSettingsData.Save();
                    Go(Story);
                    return;
                }
                Ui.Text(new Rect(r.x, y + 74f, r.width, 60f), Loc.T("nerve." + i + "_hint"), 21, TextAnchor.UpperCenter, Ui.InkDim);
                y += 160f;
            }
            if (_save != null) Ui.Text(new Rect(r.x, y + 20f, r.width, 60f), Loc.T("title.replace"), 22, TextAnchor.UpperCenter, Ui.Threat);
            BackButton();
        }

        void PickChapter()
        {
            Sheet();
            var r = Inside();
            Ui.Text(new Rect(r.x, r.y, r.width, 50f), Loc.T("title.chapters"), 38, TextAnchor.UpperLeft, Ui.Gold, true, false);
            Ui.Text(new Rect(r.x, r.y + 56f, r.width, 34f), Loc.T("chapter.hint"), 20, TextAnchor.UpperLeft, Ui.InkDim);
            float w = (r.width - 20f) / 2f, h = 74f;
            for (int i = 1; i <= Chapters.Count; i++)
            {
                int col = (i - 1) % 2;
                var b = new Rect(Ui.Rtl ? r.xMax - w - col * (w + 20f) : r.x + col * (w + 20f), r.y + 110f + (i - 1) / 2 * (h + 14f), w, h);
                bool open = _chapters[i] != null;
                if (Ui.Button(b, i + ". " + Loc.T(open ? "chapter." + i : "chapter.locked"), 24, open)) _chosen = i;
                if (_chosen == i) Ui.Fill(new Rect(b.x, b.y, b.width, 3f), Ui.Gold);
            }
            if (_chosen > 0)
            {
                float y = r.y + 110f + 5f * (h + 14f) + 16f;
                if (_save != null) Ui.Text(new Rect(r.x, y, r.width, 30f), Loc.T("chapter.replace"), 20, TextAnchor.UpperCenter, Ui.Threat);
                if (Ui.Button(new Rect(r.center.x - 170f, y + 40f, 340f, 60f), Loc.T("btn.go"), 26))
                {
                    _chapters[_chosen].Write();
                    GameFlow.ResumeSave(_chapters[_chosen]);
                    return;
                }
            }
            BackButton();
        }

        static void Go(string scene)
        {
            if (Application.CanStreamedLevelBeLoaded(scene)) SceneManager.LoadScene(scene);
            else Debug.LogWarning($"[Title] Scene '{scene}' is not in Build Settings: run Tools > VoiceHorror > Build All Scenes.");
        }
    }
}
