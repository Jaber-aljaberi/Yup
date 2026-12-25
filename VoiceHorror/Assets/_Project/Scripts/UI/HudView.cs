using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Dsp;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Feel;
using VoiceHorror.Gameplay.Noise;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Gameplay.Puzzles;
using VoiceHorror.Gameplay.Weapons;
using VoiceHorror.Gameplay.World;

namespace VoiceHorror.UI
{
    /// <summary>
    /// In-game HUD. The voice meter is mandatory (spec §2.4): it shows the live level, the five level
    /// bands from the player's calibration, and how far they are heard, so danger never feels unfair.
    /// </summary>
    public sealed class HudView : MonoBehaviour
    {
        public bool showWeapons = true;
        public bool showThreat = true;
        public bool showObjective = true;
        public bool showHealth = true;

        WeaponController _weapons;
        PlayerHealth _health;
        PlayerInteractor _interactor;
        PlayerNoiseEmitter _emitter;
        float _scoreFlash;
        float _lastSeenResult = -1f;
        SamriRow _row;
        LiveSong _song;
        float _shownHealth = 1f, _readyAt = -100f, _selectedAt = -100f, _scoreAt;
        int _selected = -1;
        bool _wasReady = true;

        void Start()
        {
            _weapons = FindFirstObjectByType<WeaponController>();
            _health = FindFirstObjectByType<PlayerHealth>();
            _interactor = FindFirstObjectByType<PlayerInteractor>();
            _emitter = FindFirstObjectByType<PlayerNoiseEmitter>();
            _row = FindFirstObjectByType<SamriRow>();
            _song = FindFirstObjectByType<LiveSong>();
        }

        void Update()
        {
            if (_health != null) _shownHealth = Mathf.Lerp(_shownHealth, _health.Health01, 1f - Mathf.Exp(-Time.unscaledDeltaTime * 7f));
            if (_scoreFlash > 0f) _scoreFlash -= Time.unscaledDeltaTime;
            if (_weapons == null || _weapons.Selected == null) return;
            bool ready = _weapons.Selected.cooldownLeft <= 0f;
            if (_selected != _weapons.SelectedIndex) { _selected = _weapons.SelectedIndex; _selectedAt = Time.time; }
            else if (ready && !_wasReady) _readyAt = Time.time;
            _wasReady = ready;
        }

        void OnGUI()
        {
            if (Opening.Playing) return;
            GUI.depth = 20;
            Ui.Begin();
            var meter = VoiceLevelMeter.Instance;
            if (meter != null) DrawVoiceMeter(meter);
            if (showThreat) DrawThreat();
            if (showHealth && _health != null) DrawHealth();
            if (showWeapons && _weapons != null) DrawWeapons();
            if (showObjective) DrawObjective();
            DrawPuzzle();
            DrawCenter();
            DrawMoments();
        }

        // ------------------------------------------------------------ Voice meter (bottom-start corner)

        void DrawVoiceMeter(VoiceLevelMeter meter)
        {
            var model = meter.Model;
            const float w = 460f, h = 150f;
            var r = new Rect(Ui.Rtl ? Ui.W - w - 30f : 30f, Ui.H - h - 30f, w, h);
            Ui.Panel(r, null, false);

            float lo = model.Calibration.NoiseFloorDb - 6f;
            float hi = model.LoudMaxDb + 8f;
            var bar = new Rect(r.x + 20, r.y + 50, r.width - 40, 26);

            // Level bands from calibration.
            DrawBand(bar, lo, hi, lo, model.SilentMaxDb, Ui.LevelColor(VoiceLevel.Silent));
            DrawBand(bar, lo, hi, model.SilentMaxDb, model.WhisperMaxDb, Ui.LevelColor(VoiceLevel.Whisper));
            DrawBand(bar, lo, hi, model.WhisperMaxDb, model.TalkMaxDb, Ui.LevelColor(VoiceLevel.Talk));
            DrawBand(bar, lo, hi, model.TalkMaxDb, model.LoudMaxDb, Ui.LevelColor(VoiceLevel.Loud));
            DrawBand(bar, lo, hi, model.LoudMaxDb, hi, Ui.LevelColor(VoiceLevel.Scream));

            // Live level.
            float v = Mathf.InverseLerp(lo, hi, meter.SmoothedDb);
            float x = Ui.Rtl ? bar.xMax - v * bar.width : bar.x + v * bar.width;
            Ui.Fill(Ui.Rtl ? new Rect(x, bar.y, bar.xMax - x, bar.height) : new Rect(bar.x, bar.y, x - bar.x, bar.height), new Color(1, 1, 1, 0.55f));
            Ui.Fill(new Rect(x - 2, bar.y - 6, 4, bar.height + 12), Color.white);

            // "Danger line": where the creatures start hearing you across a room (Talk boundary).
            float danger = Mathf.InverseLerp(lo, hi, model.WhisperMaxDb);
            float dx = Ui.Rtl ? bar.xMax - danger * bar.width : bar.x + danger * bar.width;
            Ui.Fill(new Rect(dx - 1, bar.y - 10, 3, bar.height + 20), Ui.Threat);

            // Sparkline of the last ~3 s.
            var spark = new Rect(bar.x, bar.yMax + 10, bar.width, 22);
            int n = meter.History.Length;
            float step = spark.width / n;
            for (int i = 0; i < n; i++)
            {
                float db = meter.History[(meter.HistoryHead + i) % n];
                float hh = Mathf.InverseLerp(lo, hi, db) * spark.height;
                float px = Ui.Rtl ? spark.xMax - (i + 1) * step : spark.x + i * step;
                Ui.Fill(new Rect(px, spark.yMax - hh, Mathf.Max(1f, step), hh), Ui.LevelColor(model.LevelFor(db)) * new Color(1, 1, 1, 0.6f));
            }

            string label = meter.Muted ? Loc.T("hud.muted") : Ui.LevelName(meter.Level);
            Color lc = meter.Muted ? Ui.InkDim : Ui.LevelColor(meter.Level);
            Ui.Text(new Rect(r.x + 20, r.y + 6, r.width - 40, 36), label, 28, TextAnchor.UpperLeft, lc, true, false);
            float radius = _emitter != null ? _emitter.CurrentRadius : meter.Radius;
            string heard = radius >= GameConfig.Tuning.screamRadius * 0.9f ? Loc.T("hud.level.Scream") + "!" : Loc.F("hud.heard", radius);
            Ui.Text(new Rect(r.x + 20, r.y + 14, r.width - 40, 30), heard, 20, TextAnchor.UpperRight, Ui.InkDim, false, false);

            string state = null;
            if (SafeRoom.PlayerInside) state = Loc.T("hud.safe");
            else if (PlayerController.Instance != null && PlayerController.Instance.IsHidden) state = Loc.T("hud.hidden");
            if (state != null) Ui.Text(new Rect(r.x + 20, r.yMax - 32, r.width - 40, 26), state, 18, TextAnchor.UpperLeft, Ui.Voice, false, false);
        }

        static void DrawBand(Rect bar, float lo, float hi, float a, float b, Color c)
        {
            float t0 = Mathf.InverseLerp(lo, hi, a), t1 = Mathf.InverseLerp(lo, hi, b);
            if (t1 <= t0) return;
            float x0 = Ui.Rtl ? bar.xMax - t1 * bar.width : bar.x + t0 * bar.width;
            Ui.Fill(new Rect(x0, bar.y, (t1 - t0) * bar.width, bar.height), c * new Color(1, 1, 1, 0.35f));
        }

        // ------------------------------------------------------------ Threat (top centre)

        void DrawThreat()
        {
            var th = ThreatMeter.Instance;
            if (th == null) return;
            var r = new Rect((Ui.W - 520f) / 2f, 26f, 520f, 16f);
            float pulse = th.threat > 75f ? 0.6f + 0.4f * Mathf.Sin(Time.unscaledTime * 8f) : 1f;
            Ui.Bar(r, th.Threat01, Color.Lerp(new Color(0.5f, 0.35f, 0.2f), Ui.Threat, th.Threat01) * new Color(1, 1, 1, pulse), new Color(1, 1, 1, 0.08f), false);
            Ui.Text(new Rect(r.x, r.yMax + 4, r.width, 24), Loc.T("hud.threat"), 18, TextAnchor.UpperCenter, Ui.InkDim);
        }

        // ------------------------------------------------------------ Health (vignette + thin bar)

        void DrawHealth()
        {
            float hurt = Mathf.Max(_health.HurtFlash, (1f - _health.Health01) * 0.6f);
            if (hurt > 0.01f)
            {
                var c = new Color(0.5f, 0f, 0f, hurt * 0.45f);
                float edge = 190f;
                // Heaviest on the side the blow came from.
                var pc = PlayerController.Instance;
                Vector3 from = pc != null ? pc.transform.InverseTransformPoint(_health.HitFrom).normalized : Vector3.zero;
                float flash = _health.HurtFlash;
                Color Side(float toward) => c * new Color(1, 1, 1, Mathf.Lerp(1f, Mathf.Clamp(0.55f + 1.3f * toward, 0.35f, 1.8f), flash));
                Glow(new Rect(0, 0, Ui.W, edge), 0, Side(from.z));
                Glow(new Rect(0, Ui.H - edge, Ui.W, edge), 1, Side(-from.z));
                Glow(new Rect(0, 0, edge, Ui.H), 2, Side(-from.x));
                Glow(new Rect(Ui.W - edge, 0, edge, Ui.H), 3, Side(from.x));
            }
            var r = new Rect((Ui.W - 300f) / 2f, Ui.H - 22f, 300f, 6f);
            Ui.Bar(r, _shownHealth, Color.Lerp(new Color(0.75f, 0.2f, 0.18f, 0.9f), Ui.Gold, _health.HealFlash), new Color(1, 1, 1, 0.06f), false);
        }

        static readonly Texture2D[] Fades = new Texture2D[4];

        /// <summary>A strip along one side of the screen that dies away inward (0 top, 1 bottom, 2 left, 3 right).</summary>
        static void Glow(Rect r, int side, Color c)
        {
            if (Fades[side] == null)
            {
                const int n = 32;
                bool tall = side < 2;
                var t = new Texture2D(tall ? 1 : n, tall ? n : 1, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
                for (int i = 0; i < n; i++)
                {
                    float k = i / (n - 1f), a = side == 0 || side == 3 ? k : 1f - k; // row 0 of a texture is its bottom
                    t.SetPixel(tall ? 0 : i, tall ? i : 0, new Color(1f, 1f, 1f, a * a));
                }
                t.Apply();
                Fades[side] = t;
            }
            var was = GUI.color;
            GUI.color = c;
            GUI.DrawTexture(r, Fades[side]);
            GUI.color = was;
        }

        // ------------------------------------------------------------ Weapons (bottom-end corner)

        void DrawWeapons()
        {
            const float slotW = 190f, slotH = 92f, gap = 12f;
            int count = _weapons.Slots.Count;
            float total = count * slotW + (count - 1) * gap;
            float startX = Ui.Rtl ? 30f : Ui.W - total - 30f;
            float y = Ui.H - slotH - 30f;
            for (int i = 0; i < count; i++)
            {
                var s = _weapons.Slots[i];
                // In RTL the first slot sits rightmost of the group.
                int visual = Ui.Rtl ? count - 1 - i : i;
                var r = new Rect(startX + visual * (slotW + gap), y, slotW, slotH);
                bool selected = i == _weapons.SelectedIndex;
                float ready = selected ? Mathf.Clamp01(1f - (Time.time - _readyAt) / 0.6f) : 0f;
                if (selected) r.y -= 8f * Ui.OutBack((Time.time - _selectedAt) / 0.25f);
                Ui.Panel(r, selected ? new Color(0.1f, 0.09f, 0.07f, 0.92f) : new Color(0.03f, 0.03f, 0.04f, 0.7f), selected);
                if (ready > 0f) Ui.Fill(r, s.def.color * new Color(1, 1, 1, 0.35f * ready));
                Ui.Text(new Rect(r.x + 10, r.y + 6, 30, 26), (i + 1).ToString(), 18, TextAnchor.UpperLeft, Ui.InkDim, false, false);
                string name = s.unlocked ? s.def.DisplayName : "؟";
                Ui.Text(new Rect(r.x + 10, r.y + 6, r.width - 20, 30), name, 22, Ui.Rtl ? TextAnchor.UpperLeft : TextAnchor.UpperRight, s.unlocked ? s.def.color : Ui.InkDim, true, false);

                string status;
                Color sc = Ui.InkDim;
                if (!s.unlocked) status = Loc.T("hud.locked");
                else if (!s.HasReference) { status = Loc.T("hud.needs_rec"); sc = Ui.Gold; }
                else if (s.cooldownLeft > 0f) status = Loc.T("hud.cooldown") + " " + s.cooldownLeft.ToString("0.0");
                else status = s.def.referenceType == ReferenceType.Phrase ? Loc.T("btn.phrase") : Loc.T("btn.melody");
                if (s.unlocked && s.HasReference)
                {
                    var stored = Persistence.ReferenceStore.Get(s.def.id);
                    if (stored != null && s.cooldownLeft <= 0f) status = stored.Type == ReferenceType.Phrase ? Loc.T("btn.phrase") : Loc.T("btn.melody");
                }
                Ui.Text(new Rect(r.x + 10, r.y + 42, r.width - 20, 24), status, 17, TextAnchor.UpperLeft, sc, false, false);
                if (s.cooldownLeft > 0f)
                    Ui.Bar(new Rect(r.x + 10, r.yMax - 14, r.width - 20, 5), 1f - s.cooldownLeft / Mathf.Max(0.01f, s.cooldownTotal), s.def.color * 0.8f);
            }
            Ui.Text(new Rect(30, y - 34, Ui.W - 60, 26), Loc.T("hud.hint_fire"), 16, TextAnchor.UpperRight, new Color(1, 1, 1, 0.35f), false, false);
            if (_row != null) DrawRow(new Rect(startX, y - 82f, total, 40f));
        }

        /// <summary>One place for each who can stand behind you; the ones clapping are lit.</summary>
        void DrawRow(Rect r)
        {
            int places = SamriRow.Places, on = _row.Clapping;
            if (places < 2 && on == 0) return;
            float pop = Mathf.Clamp01(1f - (Time.time - _row.ChangedAt) / 0.5f);
            const float w = 16f, h = 26f, gap = 9f;
            Ui.Shade(new Rect(r.x - 50f, r.y - 8f, r.width + 100f, r.height + 16f), 0.5f);
            float x = Ui.Rtl ? r.x : r.xMax - places * (w + gap) + gap;
            for (int i = 0; i < places; i++)
            {
                bool lit = i < on;
                float up = lit && i == on - 1 ? 8f * pop : lit ? 1.5f * Mathf.Sin(Time.time * 5f + i * 0.4f) : 0f; // the row sways
                var p = new Rect(x + i * (w + gap), r.y + 8f - up, w, h);
                Color c = lit ? Color.Lerp(Ui.Gold, Color.white, pop * 0.6f) : new Color(1, 1, 1, 0.16f);
                Ui.Fill(new Rect(p.x + 4f, p.y, w - 8f, 7f), c);          // a head
                Ui.Fill(new Rect(p.x, p.y + 9f, w, h - 9f), c);            // and shoulders
            }
            float tx = Ui.Rtl ? r.x + places * (w + gap) + 6f : r.x;
            float tw = r.width - places * (w + gap) - 6f;
            Ui.Text(new Rect(tx, r.y + 8f, tw, 28f), Loc.T("hud.row") + (on > 0 ? "  " + Loc.F("hud.row_power", Mathf.RoundToInt((_row.Power - 1f) * 100f)) : ""), 18, TextAnchor.UpperRight, on > 0 ? Ui.Gold : Ui.InkDim, on > 0, false);
        }

        // ------------------------------------------------------------ Objective (top start corner)

        void DrawObjective()
        {
            if (string.IsNullOrEmpty(Objectives.CurrentKey)) return;
            float fresh = Mathf.Clamp01(1f - (Time.time - Objectives.ChangedAt) / 4f);
            var r = new Rect(Ui.Rtl ? Ui.W - 560f : 30f, 70f, 530f, 80f);
            r.x += (Ui.Rtl ? 1f : -1f) * 60f * (1f - Ui.OutCubic((Time.time - Objectives.ChangedAt) / 0.45f));
            Ui.Shade(new Rect(r.x - 60f, r.y - 26f, r.width + 160f, 132f), 0.5f);
            Ui.Text(new Rect(r.x, r.y, r.width, 24), Loc.T("hud.objective"), 18, TextAnchor.UpperLeft, Color.Lerp(Ui.InkDim, Ui.Gold, fresh));
            float tall = Ui.Text(new Rect(r.x, r.y + 26, r.width, 110), Loc.T(Objectives.CurrentKey), Ui.Sub(24), TextAnchor.UpperLeft, Ui.Ink);
            string bag = "";
            foreach (var i in Persistence.StoryProgress.Items)
                if (Persistence.StoryProgress.Carries(i)) bag += (bag.Length > 0 ? Loc.T("hud.bag_and") : "") + Loc.T("item." + i);
            if (bag.Length > 0) Ui.Text(new Rect(r.x, r.y + 26 + tall + 4, r.width, 26), Loc.F("hud.bag", bag), 18, TextAnchor.UpperLeft, Ui.InkDim);
        }

        // ------------------------------------------------------------ Voice puzzle / the cave's breath / the last samri (top centre, under the threat bar)

        void DrawPuzzle()
        {
            var p = VoicePuzzle.Active;
            var cave = CaveBreath.Here;
            var wall = WallSong.Here;
            var calm = p == null && wall == null ? RadeedCalm.Here : null;
            // Once the player knows how, it only shows while he is being sung to.
            if (calm != null && calm.Progress01 <= 0f && !calm.Listening && (cave != null || Persistence.StoryProgress.Has(RadeedCalm.KnownFlag))) calm = null;
            if (p == null && cave == null && wall == null && calm == null) return;
            var r = new Rect((Ui.W - 640f) / 2f, 84f, 640f, 112f);
            Ui.Panel(r, new Color(0.03f, 0.03f, 0.04f, 0.7f), false);
            var bar = new Rect(r.x + 20, r.yMax - 22, r.width - 40, 8);
            if (calm != null)
            {
                string key = calm.TooLoud ? "calm.loud" : calm.Listening ? "calm.listen" : "calm.turn";
                Ui.Text(new Rect(r.x + 20, r.y + 10, r.width - 40, 34), Loc.T(key), 28, TextAnchor.UpperCenter, calm.Listening ? Ui.Voice : Ui.Threat, true);
                Ui.Text(new Rect(r.x + 20, r.y + 48, r.width - 40, 30), Loc.T(key + "_hint"), 20, TextAnchor.UpperCenter, Ui.InkDim);
                Ui.Bar(bar, calm.Progress01, Ui.Voice, null, false);
                return;
            }
            if (p == null && wall != null)
            {
                Color c = wall.Listening ? Ui.Voice : Ui.Threat;
                Ui.Text(new Rect(r.x + 20, r.y + 10, r.width - 40, 34), Loc.T(wall.Listening ? "wall.listen" : "wall.near"), 28, TextAnchor.UpperCenter, c, true);
                Ui.Text(new Rect(r.x + 20, r.y + 48, r.width - 40, 30), Loc.T(wall.Listening ? "wall.listen_hint" : "wall.near_hint"), 20, TextAnchor.UpperCenter, Ui.InkDim);
                Ui.Bar(bar, wall.Done01, Ui.Voice, null, false);
                return;
            }
            if (p == null)
            {
                bool draws = cave.Now != CaveBreath.Phase.Out;
                Color c = cave.Now == CaveBreath.Phase.In ? Ui.Threat : cave.Now == CaveBreath.Phase.Warn ? Ui.Gold : Ui.Voice;
                Ui.Text(new Rect(r.x + 20, r.y + 10, r.width - 40, 34), Loc.T(draws ? "breath.in" : "breath.out"), 28, TextAnchor.UpperCenter, c, true);
                Ui.Text(new Rect(r.x + 20, r.y + 48, r.width - 40, 30), Loc.T(draws ? "breath.in_hint" : "breath.out_hint"), 20, TextAnchor.UpperCenter, Ui.InkDim);
                Ui.Bar(bar, cave.Left01, c, null, false);
                return;
            }
            Ui.Text(new Rect(r.x + 20, r.y + 8, r.width - 40, 26), Loc.T(p.titleKey), 18, TextAnchor.UpperCenter, Ui.InkDim);
            Ui.Text(new Rect(r.x + 20, r.y + 34, r.width - 40, 48), Loc.T(p.HintKey), Ui.Sub(24), TextAnchor.UpperCenter, Ui.Ink);
            float stepped = Mathf.Clamp01(1f - (Time.time - p.SteppedAt) / 0.7f), slipped = Mathf.Clamp01(1f - (Time.time - p.SlippedAt) / 0.7f);
            if (stepped > 0f) Ui.Fill(r, Ui.Gold * new Color(1, 1, 1, 0.22f * stepped));
            if (slipped > 0f) Ui.Fill(r, Ui.Bad * new Color(1, 1, 1, 0.22f * slipped));
            Ui.Bar(bar, p.Progress01, Color.Lerp(Ui.Voice, Ui.Bad, slipped));
            for (int i = 0; i < p.StepsTotal; i++)
            {
                float x = (Ui.Rtl ? r.xMax - 32f - i * 18f : r.x + 20f + i * 18f);
                float grow = i == p.StepsDone - 1 ? 6f * stepped : 0f;
                Ui.Fill(new Rect(x - grow / 2f, r.y + 14 - grow / 2f, 12 + grow, 12 + grow), i < p.StepsDone ? Color.Lerp(Ui.Voice, Ui.Gold, grow / 6f) : new Color(1, 1, 1, 0.15f));
            }
        }

        // ------------------------------------------------------------ Centre: crosshair, prompt, performance, score

        void DrawCenter()
        {
            float cx = Ui.W / 2f, cy = Ui.H / 2f;
            Ui.Fill(new Rect(cx - 2, cy - 2, 4, 4), new Color(1, 1, 1, 0.5f));
            float hit = Mathf.Clamp01(1f - (Time.unscaledTime - Moments.HitAt) / (Moments.HitEnded ? 0.7f : 0.4f));
            if (hit > 0f)
            {
                Color hc = Moments.HitEnded ? Ui.Gold : Ui.Ink;
                hc.a = hit;
                float d = 12f + 14f * (1f - hit), l = Moments.HitEnded ? 16f : 10f;
                Ui.Fill(new Rect(cx - d - l, cy - 1.5f, l, 3f), hc);
                Ui.Fill(new Rect(cx + d, cy - 1.5f, l, 3f), hc);
                Ui.Fill(new Rect(cx - 1.5f, cy - d - l, 3f, l), hc);
                Ui.Fill(new Rect(cx - 1.5f, cy + d, 3f, l), hc);
            }

            var lamp = Gameplay.World.Siraj.Catching;
            if (lamp != null)
            {
                Ui.Shade(new Rect(cx - 260, cy + 30, 520, 80), 0.5f);
                Ui.Text(new Rect(cx - 400, cy + 40, 800, 36), Loc.T("hud.lamp_hold"), 26, TextAnchor.UpperCenter, Ui.Gold);
                Ui.Bar(new Rect(cx - 130, cy + 82, 260, 6), lamp.Progress01, Ui.Gold);
            }
            else if (_interactor != null && _interactor.Focus != null)
            {
                Ui.Shade(new Rect(cx - 220, cy + 32, 440, 52), 0.45f);
                Ui.Text(new Rect(cx - 400, cy + 40, 800, 36), _interactor.Focus.Prompt, Ui.Sub(24), TextAnchor.UpperCenter, Ui.Ink);
            }

            if (_weapons == null) return;
            if (_weapons.Current == WeaponController.Phase.Performing)
            {
                var def = _weapons.Selected?.def;
                bool phrase = def != null && Persistence.ReferenceStore.Get(def.id)?.Type == ReferenceType.Phrase;
                Ui.Text(new Rect(cx - 400, cy + 62, 800, 40), Loc.T(phrase ? "hud.perform_phrase" : "hud.perform"), 30, TextAnchor.UpperCenter, def != null ? def.color : Ui.Voice, true);
                DrawSong(new Rect(cx - 330, cy + 108, 660, 104), def != null ? def.color : Ui.Voice);
                Ui.Text(new Rect(cx - 400, cy + 218, 800, 30), Loc.T("hud.perform_cancel"), 18, TextAnchor.UpperCenter, Ui.InkDim);
            }
            else if (_weapons.Current == WeaponController.Phase.Scoring)
            {
                Ui.Text(new Rect(cx - 200, cy + 100, 400, 40), Loc.T("hud.scoring"), 34, TextAnchor.UpperCenter, Ui.InkDim);
            }

            if (_weapons.LastResultTime != _lastSeenResult)
            {
                _lastSeenResult = _weapons.LastResultTime;
                _scoreFlash = 2.2f;
                _scoreAt = Time.unscaledTime;
            }
            if (_scoreFlash > 0f)
            {
                float a = Mathf.Clamp01(_scoreFlash);
                if (_weapons.LastWasNoVoice)
                {
                    Ui.Text(new Rect(cx - 300, cy - 140, 600, 40), Loc.T("hud.no_voice"), 28, TextAnchor.UpperCenter, new Color(1, 1, 1, a * 0.8f));
                }
                else
                {
                    var s = _weapons.LastScore;
                    bool ok = _weapons.LastDamage > 0f;
                    Color c = ok ? Color.Lerp(Ui.Ink, Ui.Gold, s.Final / 100f) : Ui.Bad;
                    c.a = a;
                    float age = Time.unscaledTime - _scoreAt;
                    Ui.Shade(new Rect(cx - 230f, cy - 210f, 460f, 180f), 0.45f * a);
                    // Counts up and lands; the better the song, the harder it lands.
                    float shown = s.Final * Ui.OutCubic(age / 0.35f);
                    Ui.ScaleAbout(new Vector2(cx, cy - 150f), Mathf.LerpUnclamped(0.4f, 1f + 0.25f * (ok ? s.Final / 100f : 0f), Ui.OutBack(age / 0.3f)));
                    Ui.Text(new Rect(cx - 200, cy - 190, 400, 80), Loc.F("hud.score", shown), 72, TextAnchor.UpperCenter, c, true, false, false);
                    Ui.Unscale();
                    if (ok) Ui.Text(new Rect(cx - 300, cy - 96, 600, 40), Loc.T("grade." + (s.Final < 50f ? 0 : s.Final < 65f ? 1 : s.Final < 80f ? 2 : s.Final < SamriRow.Tarab ? 3 : 4)), 30, TextAnchor.UpperCenter, c, true);
                    float best = _weapons.Selected != null ? Persistence.SongRecords.Best(_weapons.Selected.def.id) : 0f;
                    if (best > s.Final + 1f) Ui.Text(new Rect(cx - 300, cy - 58, 600, 28), Loc.F("hud.best", Mathf.RoundToInt(best)), 18, TextAnchor.UpperCenter, Ui.InkDim * new Color(1, 1, 1, a));
                    if (!ok) Ui.Text(new Rect(cx - 300, cy - 110, 600, 34), Loc.T("hud.failed"), 22, TextAnchor.UpperCenter, new Color(Ui.Bad.r, Ui.Bad.g, Ui.Bad.b, a));
                }
            }
        }

        /// <summary>The recorded melody, and the voice drawn over it as it is sung. A phrase shows its beats and how loud each was.</summary>
        void DrawSong(Rect r, Color color)
        {
            Ui.Panel(r, new Color(0.03f, 0.03f, 0.04f, 0.8f), false);
            var line = new Rect(r.x + 14, r.y + 10, r.width - 28, r.height - 26);
            float limit = _weapons.PerformElapsed / Mathf.Max(0.1f, _weapons.PerformMax);
            Ui.Bar(new Rect(r.x, r.yMax - 5, r.width, 5), limit, color * new Color(1, 1, 1, 0.7f));
            if (_song == null || _song.Length <= 0f) return;
            float span = Mathf.Max(_song.Length, _song.Elapsed) * 1.03f;
            float X(float time) => Ui.Rtl ? line.xMax - time / span * line.width : line.x + time / span * line.width;

            var guide = _song.Guide;
            if (guide.HasMelody)
            {
                float lo = guide.Lowest - 2.5f, hi = guide.Highest + 2.5f;
                float Y(float semis) => line.yMax - Mathf.InverseLerp(lo, hi, semis) * line.height;
                for (float px = 0f; px < line.width; px += 4f)
                {
                    float at = px / line.width * span, m = guide.MelodyAt(at);
                    if (float.IsNaN(m)) continue;
                    Ui.Fill(new Rect(X(at) - 2.5f, Y(m) - 5f, 5f, 10f), new Color(1f, 1f, 1f, at < _song.Elapsed ? 0.16f : 0.34f));
                }
                foreach (var p in guide.Points)
                {
                    float fresh = Mathf.Clamp01(1f - (_song.Elapsed - p.Time) / 0.35f), size = 9f + 6f * fresh;
                    Ui.Fill(new Rect(X(p.Time) - size / 2f, Y(p.Semitones) - size / 2f, size, size), p.Near ? Color.Lerp(Ui.Gold, Color.white, fresh * 0.7f) : Ui.Bad);
                }
            }
            else
            {
                foreach (float b in _song.Beats)
                    Ui.Fill(new Rect(X(b) - 3f, line.y, 6f, line.height), new Color(1f, 1f, 1f, b < _song.Elapsed ? 0.16f : 0.34f));
                float w = Mathf.Max(3f, line.width * 0.055f / span);
                foreach (var l in _song.Loudness)
                {
                    float h = Mathf.Clamp01(l.y * 1.4f) * line.height;
                    Ui.Fill(new Rect(X(l.x) - w / 2f, line.yMax - h, w, h), Ui.Gold * new Color(1, 1, 1, 0.75f));
                }
            }
            if (_song.Elapsed > 0f) Ui.Fill(new Rect(X(_song.Elapsed) - 1f, r.y + 4f, 2f, r.height - 12f), new Color(1, 1, 1, 0.6f));
        }

        // ------------------------------------------------------------ What just happened: small lines at the side, one big one, closing eyes

        void DrawMoments()
        {
            float now = Time.time;
            float y = 200f;
            foreach (var l in Moments.Toasts)
            {
                float age = l.at < 0f ? 0f : now - l.at;
                float a = Ui.OutCubic(age / 0.3f) * Mathf.Clamp01((Moments.ToastSec - age) / 0.6f);
                float slide = 50f * (1f - Ui.OutCubic(age / 0.35f));
                var r = new Rect(Ui.Rtl ? Ui.W - 390f + slide : 30f - slide, y, 360f, 40f);
                Ui.Fill(r, new Color(0.03f, 0.03f, 0.04f, 0.6f * a));
                Ui.Fill(new Rect(Ui.Rtl ? r.xMax - 4f : r.x, r.y, 4f, r.height), Ui.Gold * new Color(1, 1, 1, a));
                Ui.Text(new Rect(r.x + 16f, r.y, r.width - 32f, r.height), Loc.F(l.key, l.args), 21, TextAnchor.MiddleLeft, Ui.Ink * new Color(1, 1, 1, a), false, false);
                y += 48f;
            }

            var b = Moments.Banner;
            if (b != null)
            {
                float age = now - b.at, a = Mathf.Clamp01(age / 0.15f) * Mathf.Clamp01((Moments.BannerSec - age) / 0.7f);
                var c = new Vector2(Ui.W / 2f, 300f);
                Ui.Shade(new Rect(c.x - 560f, c.y - 110f, 1120f, b.hint.Length > 0 ? 250f : 190f), 0.62f * a);
                float half = 330f * Ui.OutCubic(age / 0.5f);
                Ui.Fill(new Rect(c.x - half, c.y + 46f, half * 2f, 2f), Ui.PanelEdge * new Color(1, 1, 1, a));
                Ui.Text(new Rect(c.x - 600f, c.y - 72f, 1200f, 34f), Loc.F(b.key, b.args), 24, TextAnchor.UpperCenter, Ui.InkDim * new Color(1, 1, 1, a));
                Ui.ScaleAbout(c, Mathf.LerpUnclamped(0.6f, 1f, Ui.OutBack(age / 0.35f)));
                Ui.Text(new Rect(c.x - 700f, c.y - 36f, 1400f, 76f), Loc.F(b.key + "_name", b.args), 52, TextAnchor.UpperCenter, Ui.Gold * new Color(1, 1, 1, a), true, false);
                Ui.Unscale();
                if (b.hint.Length > 0) Ui.Text(new Rect(c.x - 500f, c.y + 60f, 1000f, 60f), Loc.F(b.hint, b.args), 22, TextAnchor.UpperCenter, Ui.Ink * new Color(1, 1, 1, a * Mathf.Clamp01((age - 0.5f) / 0.4f)));
            }

            float saved = now - Moments.SavedAt;
            if (saved < 1.8f)
            {
                float a = Mathf.Clamp01((1.8f - saved) / 0.6f);
                Ui.Text(new Rect(30f, 26f, Ui.W - 60f, 26f), Loc.T("hud.saved"), 17, TextAnchor.UpperRight, Ui.InkDim * new Color(1, 1, 1, a), false, false);
            }

            float blink = now - Moments.BlinkAt;
            if (blink < 0.45f) Ui.Fill(new Rect(0, 0, Ui.W, Ui.H), new Color(0f, 0f, 0f, Mathf.Clamp01(1.25f * (1f - blink / 0.45f))));
        }
    }
}
