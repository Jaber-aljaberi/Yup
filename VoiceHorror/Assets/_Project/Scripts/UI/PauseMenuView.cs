using System;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Persistence;

namespace VoiceHorror.UI
{
    /// <summary>Esc menu: resume, settings (spec §5), tapes, restart, quit.</summary>
    public sealed class PauseMenuView : MonoBehaviour
    {
        enum Page { Main, Settings, Journal, Marks, Sure }

        public Action onRecalibrate;
        public Action onRerecord;
        public Action onRestartCheckpoint;
        public Action onRestartLevel;
        /// <summary>Set where there is a title screen to go back to.</summary>
        public Action onTitle;

        bool _open;
        Page _page;
        string _toast;
        float _toastTimer;

        public bool IsOpen => _open;

        void Update()
        {
            if (_toastTimer > 0f) _toastTimer -= Time.unscaledDeltaTime;
            if (MessageView.IsOpen) return;
            if (_open && InputReader.MenuBack) Back();
            else if (InputReader.WasPressed(InputReader.Action.Pause))
            {
                if (_open) Close();
                else if (!GameState.InputBlocked) Open(Page.Main);
            }
            else if (InputReader.WasPressed(InputReader.Action.Journal) && !_open && !GameState.InputBlocked)
            {
                Open(Page.Journal);
            }
        }

        bool _settingsOnly;

        /// <summary>Title screen: open straight into settings; Back closes the menu.</summary>
        public void OpenSettingsOnly()
        {
            _settingsOnly = true;
            Open(Page.Settings);
        }

        void Open(Page p)
        {
            _open = true;
            _page = p;
            GameState.Block(this, true);
            GameState.Pause(this, true);
        }

        /// <summary>The window lost the keyboard: the night waits.</summary>
        public void OpenIfPlaying()
        {
            if (!_open && !GameState.InputBlocked) Open(Page.Main);
        }

        void Back()
        {
            InputReader.SwallowBack();
            if (_page == Page.Main || _settingsOnly) Close();
            else _page = Page.Main;
        }

        public void Close()
        {
            _open = false;
            _settingsOnly = false;
            GameState.Block(this, false);
            GameState.Pause(this, false);
        }

        void OnDisable()
        {
            GameState.Block(this, false);
            GameState.Pause(this, false);
        }

        void Toast(string s)
        {
            _toast = s;
            _toastTimer = 3f;
        }

        void OnGUI()
        {
            if (!_open) return;
            GUI.depth = -30;
            Ui.Begin();
            Ui.Dim(0.7f);
            var r = Ui.Centered(Mathf.Min(900f, Ui.W - 60f), Mathf.Min(930f, Ui.H - 40f));
            Ui.Panel(r);
            switch (_page)
            {
                case Page.Main: DrawMain(r); break;
                case Page.Settings: DrawSettings(r); break;
                case Page.Journal: DrawJournal(r); break;
                case Page.Marks: DrawMarks(r); break;
                case Page.Sure: DrawSure(r); break;
            }
            if (_toastTimer > 0f && !string.IsNullOrEmpty(_toast))
                Ui.Text(new Rect(r.x + 40, r.yMax - 40, r.width - 80, 30), _toast, 20, TextAnchor.UpperCenter, Ui.Gold);
        }

        void DrawMain(Rect r)
        {
            Ui.Text(new Rect(r.x, r.y + 40, r.width, 60), Loc.T("pause.title"), 44, TextAnchor.UpperCenter, Ui.Gold, true);
            float bw = 420f, bh = 64f, x = r.center.x - bw / 2f, y = r.y + 140f;
            bool Row(string key, int size = 26)
            {
                bool hit = Ui.Button(new Rect(x, y, bw, bh), Loc.T(key), size);
                y += bh + 14f;
                return hit;
            }
            if (Row("btn.resume", 28)) { Close(); return; }
            if (Row("set.title")) _page = Page.Settings;
            if (Row("journal.title")) _page = Page.Journal;
            if (Row("title.marks")) _page = Page.Marks;
            if (onRestartCheckpoint != null && Row("btn.restart_checkpoint", 24)) { Close(); onRestartCheckpoint(); return; }
            if (onRestartLevel != null && Row("btn.restart_level", 24)) _page = Page.Sure;
            if (Row(onTitle != null ? "btn.title" : "btn.quit", 24))
            {
                if (onTitle != null) { Close(); onTitle(); return; }
                Quit();
            }
            if (onTitle != null) Ui.Text(new Rect(r.x, y + 6f, r.width, 30f), Loc.T("pause.saved"), 18, TextAnchor.UpperCenter, Ui.InkDim);
        }

        static void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        void DrawSure(Rect r)
        {
            Ui.Text(new Rect(r.x + 60f, r.y + 220f, r.width - 120f, 120f), Loc.T("pause.restart_sure"), 28, TextAnchor.UpperCenter, Ui.Ink);
            if (Ui.Button(new Rect(r.center.x - 210f, r.y + 380f, 420f, 64f), Loc.T("btn.back"), 26)) _page = Page.Main;
            if (Ui.Button(new Rect(r.center.x - 210f, r.y + 460f, 420f, 64f), Loc.T("btn.yes_restart"), 24)) { Close(); onRestartLevel?.Invoke(); }
        }

        // ------------------------------------------------------------ Settings: four short pages, all reachable without a mouse

        enum Tab { Picture, Sound, Play, Data }
        static readonly string[] TabKeys = { "tab.picture", "tab.sound", "tab.play", "tab.data" };
        static readonly int[] Caps = { 0, 30, 60, 90, 120, 144 };
        Tab _tab;
        float _x, _w, _y;

        void DrawSettings(Rect r)
        {
            _x = r.x + 50f;
            _w = r.width - 100f;
            Ui.Text(new Rect(_x, r.y + 26f, _w, 50f), Loc.T("set.title"), 38, TextAnchor.UpperLeft, Ui.Gold, true, false);
            float tw = (_w - 30f) / 4f;
            for (int i = 0; i < 4; i++)
            {
                var t = new Rect(Ui.Rtl ? _x + _w - tw - i * (tw + 10f) : _x + i * (tw + 10f), r.y + 92f, tw, 50f);
                if (Ui.Button(t, Loc.T(TabKeys[i]), 21)) _tab = (Tab)i;
                if (i == (int)_tab) Ui.Fill(new Rect(t.x, t.yMax - 4f, t.width, 4f), Ui.Gold);
            }
            _y = r.y + 170f;
            var s = PlayerSettingsData.Current;
            switch (_tab)
            {
                case Tab.Picture: PictureTab(s); break;
                case Tab.Sound: SoundTab(s); break;
                case Tab.Play: PlayTab(s); break;
                case Tab.Data: DataTab(s); break;
            }
            if (Ui.Button(new Rect(r.center.x - 140f, r.yMax - 104f, 280f, 54f), Loc.T("btn.back"), 22)) Back();
        }

        static readonly System.Collections.Generic.List<Vector2Int> SizesNow = new System.Collections.Generic.List<Vector2Int>();

        void PictureTab(PlayerSettingsData s)
        {
            string q = Loc.T("quality." + Picture.Level);
            int d = Choice("set.quality", s.quality == Picture.Auto ? Loc.F("quality.-1", q) : q);
            if (d != 0) { s.quality = Wrap(s.quality + d, Picture.Auto, Picture.Full); Apply(); }

            var now = s.screenWidth > 0 ? new Vector2Int(s.screenWidth, s.screenHeight) : new Vector2Int(Screen.width, Screen.height);
            d = Choice("set.size", now.x + " x " + now.y);
            if (d != 0)
            {
                SizesNow.Clear();
                SizesNow.AddRange(Picture.Sizes());
                int i = SizesNow.IndexOf(now);
                if (i < 0) i = d > 0 ? -1 : SizesNow.Count;
                var to = SizesNow[Mathf.Clamp(i + d, 0, SizesNow.Count - 1)];
                s.screenWidth = to.x;
                s.screenHeight = to.y;
                Picture.ApplyWindow();
                PlayerSettingsData.Save();
            }
            if (Choice("set.window", Loc.T(s.fullscreen ? "window.full" : "window.window")) != 0)
            {
                s.fullscreen = !s.fullscreen;
                Picture.ApplyWindow();
                PlayerSettingsData.Save();
            }
            Toggle("set.vsync", ref s.vsync, Apply);
            if (!s.vsync)
            {
                d = Choice("set.fps", s.fpsCap <= 0 ? Loc.T("set.none") : s.fpsCap.ToString());
                if (d != 0) { s.fpsCap = Caps[Wrap(Mathf.Max(0, Array.IndexOf(Caps, s.fpsCap)) + d, 0, Caps.Length - 1)]; Apply(); }
            }
            Slide("set.fov", ref s.fieldOfView, 60f, 100f, 1f);
            Slide("set.brightness", ref s.brightness, 0.6f, 2f, 0.05f);
        }

        void SoundTab(PlayerSettingsData s)
        {
            if (Slide("set.volume", ref s.masterVolume, 0f, 1f, 0.05f)) AudioListener.volume = s.masterVolume;
            var devices = MicCapture.Devices;
            var mic = MicCapture.Instance;
            string using_ = mic != null && !string.IsNullOrEmpty(mic.DeviceName) ? mic.DeviceName : s.micDevice;
            if (string.IsNullOrEmpty(using_) && devices.Length > 0) using_ = devices[0];
            Ui.Text(new Rect(_x, _y, _w, 30f), Loc.T("mic.device"), 22, TextAnchor.UpperLeft, Ui.InkDim, false, false);
            _y += 36f;
            for (int i = 0; i < Mathf.Min(devices.Length, 5); i++)
            {
                if (Ui.Button(new Rect(_x, _y, _w, 40f), (devices[i] == using_ ? "● " : "") + devices[i], 18))
                {
                    s.micDevice = devices[i];
                    PlayerSettingsData.Save();
                    if (mic != null) mic.StartCapture(devices[i]);
                }
                _y += 46f;
            }
            _y += 10f;
            float most = GameConfig.Tuning.maxSensitivityDb;
            Slide("set.sensitivity", ref s.sensitivityDb, -most, most, 1f);
            Ui.Text(new Rect(_x, _y, _w, 28f), Loc.T("set.mute_hint"), 18, TextAnchor.UpperLeft, Ui.InkDim);
            _y += 44f;
            if (onRecalibrate != null && Ui.Button(new Rect(Ui.Rtl ? _x + _w - 380f : _x, _y, 380f, 52f), Loc.T("set.recalibrate"), 20)) { Close(); onRecalibrate(); }
        }

        void PlayTab(PlayerSettingsData s)
        {
            if (Choice("set.lang", Loc.T("lang.name")) != 0) { s.language = s.language == "en" ? "ar" : "en"; s.languageChosen = true; PlayerSettingsData.Save(); }
            int d = Choice("set.difficulty", Loc.T("nerve." + Nerve.Level));
            if (d != 0) { s.difficulty = Wrap(Nerve.Level + d, 0, 2); PlayerSettingsData.Save(); }
            Slide("set.text", ref s.textScale, 0.8f, 1.6f, 0.1f);
            Slide("set.mouse", ref s.mouseSensitivity, 0.2f, 3f, 0.1f);
            Slide("set.pad", ref s.padSensitivity, 0.3f, 2.5f, 0.1f);
            Slide("set.shake", ref s.screenShake, 0f, 1f, 0.1f);
            Toggle("set.invert", ref s.invertY);
            Toggle("set.crouch", ref s.crouchToggle);
        }

        void DataTab(PlayerSettingsData s)
        {
            Toggle("set.streamer", ref s.streamerMode);
            Toggle("set.keep_raw", ref s.keepRawRecordings);
            Toggle("set.debug", ref s.showDebugOverlay, () =>
            {
                PlayerSettingsData.Save();
                var overlay = FindFirstObjectByType<DebugOverlay>();
                if (overlay != null) overlay.visible = s.showDebugOverlay;
            });
            _y += 20f;
            if (onRerecord != null)
            {
                if (Ui.Button(new Rect(_x + _w / 2f - 210f, _y, 420f, 56f), Loc.T("set.rerecord"), 20)) { Close(); onRerecord(); return; }
                _y += 70f;
            }
            if (Ui.Button(new Rect(_x + _w / 2f - 210f, _y, 420f, 56f), Loc.T("set.delete_all"), 20))
            {
                Storage.DeleteAllRecordings();
                Audio.VoiceEcho.Forget();
                Toast(Loc.T("set.deleted"));
            }
        }

        static void Apply() { Picture.Apply(); PlayerSettingsData.Save(); }
        static int Wrap(int v, int lo, int hi) => v < lo ? hi : v > hi ? lo : v;

        int Choice(string key, string value)
        {
            int d = Ui.Choice(new Rect(_x, _y, _w, 48f), Loc.T(key), value);
            _y += 60f;
            return d;
        }

        void Toggle(string key, ref bool value, Action then = null)
        {
            bool to = Ui.Toggle(new Rect(_x, _y, _w, 42f), value, Loc.T(key));
            _y += 52f;
            if (to == value) return;
            value = to;
            if (then != null) then(); else PlayerSettingsData.Save();
        }

        bool Slide(string key, ref float value, float min, float max, float step)
        {
            Ui.Text(new Rect(_x, _y, _w, 30f), Loc.F(key, value), 22, TextAnchor.UpperLeft, Ui.Ink, false, false);
            _y += 32f;
            float to = Mathf.Round(Ui.Slider(new Rect(_x, _y, _w, 28f), value, min, max) / step) * step;
            _y += 42f;
            if (Mathf.Approximately(to, value)) return false;
            value = to;
            PlayerSettingsData.Save();
            return true;
        }

        // ------------------------------------------------------------ Achievements

        void DrawMarks(Rect r)
        {
            MarkList(new Rect(r.x + 50f, r.y + 26f, r.width - 100f, r.height - 140f));
            if (Ui.Button(new Rect(r.center.x - 140f, r.yMax - 84f, 280f, 54f), Loc.T("btn.back"), 22)) Back();
        }

        /// <summary>Shared with the title screen.</summary>
        public static void MarkList(Rect r)
        {
            Ui.Text(new Rect(r.x, r.y, r.width, 50f), Loc.T("title.marks") + "  " + Marks.Count + " / " + Marks.All.Length, 34, TextAnchor.UpperLeft, Ui.Gold, true, false);
            float row = (r.height - 64f) / Marks.All.Length, y = r.y + 64f;
            foreach (var id in Marks.All)
            {
                bool has = Marks.Has(id);
                Ui.Fill(new Rect(Ui.Rtl ? r.xMax - 14f : r.x, y + row * 0.28f, 14f, 14f), has ? Ui.Gold : Ui.ButtonBg);
                var name = new Rect(Ui.Rtl ? r.x : r.x + 30f, y, r.width - 30f, row);
                Ui.Text(name, Loc.T("mark." + id), 21, TextAnchor.UpperLeft, has ? Ui.Gold : Ui.Ink, true, false);
                Ui.Text(name, Loc.T("mark." + id + "_hint"), 18, TextAnchor.UpperRight, Ui.InkDim, false, false);
                y += row;
            }
        }

        void DrawJournal(Rect r)
        {
            float x = r.x + 50, w = r.width - 100, y = r.y + 30;
            Ui.Text(new Rect(x, y, w, 50), Loc.T("journal.title"), 38, TextAnchor.UpperLeft, Ui.Gold, true, false);
            y += 70;
            var items = Journal.Items;
            if (items.Count == 0) Ui.Text(new Rect(x, y, w, 40), Loc.T("journal.empty"), 24, TextAnchor.UpperLeft, Ui.InkDim);
            foreach (var id in items)
            {
                var t = Story.FindTape(id);
                if (t == null) continue;
                if (Ui.Button(new Rect(x, y, w, 56), Loc.IsArabic ? t.titleAr : t.titleEn, 22))
                {
                    Close();
                    TapeReaderView.Open(id);
                    return;
                }
                y += 66;
            }
            if (Ui.Button(new Rect(r.center.x - 140, r.yMax - 90, 280, 56), Loc.T("btn.back"), 22))
            {
                Back();
            }
        }
    }
}
