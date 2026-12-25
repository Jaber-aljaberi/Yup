using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace VoiceHorror.Core
{
    /// <summary>
    /// Thin input facade. Uses the new Input System (spec §6.3) when it is the active handler,
    /// and falls back to the legacy Input manager otherwise, so the project compiles either way.
    /// </summary>
    public static class InputReader
    {
        public enum Action
        {
            Interact,
            Sprint,
            Crouch,
            PushToMute,
            Pause,
            DebugOverlay,
            Weapon1,
            Weapon2,
            Weapon3,
            Fire,
            Cancel,
            Journal,
            Skip,
        }

        public static Vector2 Move
        {
            get
            {
                float x = 0f, y = 0f;
                if (Held(KeyW()) || Held(KeyUp())) y += 1f;
                if (Held(KeyS()) || Held(KeyDown())) y -= 1f;
                if (Held(KeyD()) || Held(KeyRight())) x += 1f;
                if (Held(KeyA()) || Held(KeyLeft())) x -= 1f;
                var v = new Vector2(x, y);
                if (v == Vector2.zero) v = PadStick(true);
                return v.sqrMagnitude > 1f ? v.normalized : v;
            }
        }

        public static Vector2 Look
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                var m = Mouse.current;
                return m != null ? m.delta.ReadValue() : Vector2.zero;
#else
                return new Vector2(Input.GetAxisRaw("Mouse X"), Input.GetAxisRaw("Mouse Y")) * 10f;
#endif
            }
        }

        public static bool IsHeld(Action a) => a == Action.Crouch ? CrouchHeld : Query(a, 0) || PadQuery(a, 0);
        public static bool WasPressed(Action a) => Query(a, 1) || PadQuery(a, 1);
        public static bool WasReleased(Action a) => Query(a, 2) || PadQuery(a, 2);

        // ---------------- Crouch: held, or pressed once if the player prefers. A controller always toggles.
        static bool _low;
        static int _lowFrame = -1;
        static bool CrouchHeld
        {
            get
            {
                if (_lowFrame != Time.frameCount)
                {
                    _lowFrame = Time.frameCount;
                    bool toggles = Persistence.PlayerSettingsData.Current.crouchToggle;
                    if (PadQuery(Action.Crouch, 1) || toggles && Query(Action.Crouch, 1)) _low = !_low;
                    else if (IsHeld(Action.Sprint)) _low = false;
                    else if (!toggles && Query(Action.Crouch, 2)) _low = false;
                }
                return _low || !Persistence.PlayerSettingsData.Current.crouchToggle && Query(Action.Crouch, 0);
            }
        }

        /// <summary>The back button has just closed a menu; it must not also make the player crouch.</summary>
        public static void SwallowBack() => _lowFrame = Time.frameCount;

        /// <summary>The last thing touched was a controller: prompts name its buttons and menus show where it points.</summary>
        public static bool UsingPad { get; private set; }

        /// <summary>Right stick, -1..1, gentle near the middle.</summary>
        public static Vector2 PadLook
        {
            get { var v = PadStick(false); return v * v.magnitude; }
        }

        // mode: 0 held, 1 pressed this frame, 2 released this frame
        static bool Query(Action a, int mode)
        {
            switch (a)
            {
                case Action.Fire: return MouseButton(0, mode);
                case Action.Cancel: return MouseButton(1, mode);
                default: return KeyQuery(a, mode);
            }
        }

        // ---------------- Controller
#if ENABLE_INPUT_SYSTEM
        [RuntimeInitializeOnLoadMethod]
        static void WatchDevices()
        {
            InputSystem.onAfterUpdate -= NoteDevice;
            InputSystem.onAfterUpdate += NoteDevice;
        }

        static void NoteDevice()
        {
            var g = Gamepad.current;
            if (g != null && (g.leftStick.ReadValue().sqrMagnitude > 0.16f || g.rightStick.ReadValue().sqrMagnitude > 0.16f || AnyPadButton(g))) UsingPad = true;
            else if (UsingPad)
            {
                var m = Mouse.current;
                var k = Keyboard.current;
                if (m != null && (m.delta.ReadValue().sqrMagnitude > 9f || m.leftButton.isPressed) || k != null && k.anyKey.isPressed) UsingPad = false;
            }
        }

        static bool AnyPadButton(Gamepad g) =>
            g.buttonSouth.isPressed || g.buttonEast.isPressed || g.buttonWest.isPressed || g.buttonNorth.isPressed || g.startButton.isPressed || g.selectButton.isPressed ||
            g.leftShoulder.isPressed || g.rightShoulder.isPressed || g.leftTrigger.isPressed || g.rightTrigger.isPressed || g.dpad.ReadValue() != Vector2.zero;

        static Vector2 PadStick(bool left)
        {
            var g = Gamepad.current;
            return g == null ? Vector2.zero : (left ? g.leftStick : g.rightStick).ReadValue(); // dead zone already taken out
        }

        static UnityEngine.InputSystem.Controls.ButtonControl PadButton(Gamepad g, Action a)
        {
            switch (a)
            {
                case Action.Interact: case Action.Skip: return g.buttonSouth;
                case Action.Crouch: return g.buttonEast;
                case Action.Cancel: return g.buttonWest;
                case Action.Journal: return g.buttonNorth;
                case Action.Pause: return g.startButton;
                case Action.Fire: return g.rightTrigger;
                case Action.PushToMute: return g.leftTrigger;
                case Action.Sprint: return g.leftShoulder;
                case Action.Weapon1: return g.dpad.left;
                case Action.Weapon2: return g.dpad.up;
                case Action.Weapon3: return g.dpad.right;
                default: return null;
            }
        }

        static bool PadQuery(Action a, int mode)
        {
            var g = Gamepad.current;
            var b = g != null ? PadButton(g, a) : null;
            if (b == null) return false;
            return mode == 0 ? b.isPressed : mode == 1 ? b.wasPressedThisFrame : b.wasReleasedThisFrame;
        }

        /// <summary>Menus: which way the controller asks to go (stick or cross), and its confirm and back buttons.</summary>
        public static Vector2 MenuDirection
        {
            get
            {
                var g = Gamepad.current;
                if (g == null) return Vector2.zero;
                var v = g.dpad.ReadValue();
                if (v == Vector2.zero) v = g.leftStick.ReadValue();
                if (v.magnitude < 0.5f) return Vector2.zero;
                return Mathf.Abs(v.x) > Mathf.Abs(v.y) ? new Vector2(Mathf.Sign(v.x), 0f) : new Vector2(0f, Mathf.Sign(v.y));
            }
        }
        public static bool MenuConfirm => Gamepad.current != null && Gamepad.current.buttonSouth.wasPressedThisFrame;
        public static bool MenuBack => Gamepad.current != null && Gamepad.current.buttonEast.wasPressedThisFrame;

        static float _rumble;
        /// <summary>The hands feel what the view feels (0..1). Off when the shake setting is off, because it is scaled by it.</summary>
        public static void Rumble(float amount)
        {
            var g = Gamepad.current;
            if (g == null || !UsingPad && amount > 0f || Mathf.Approximately(amount, _rumble)) return;
            _rumble = amount;
            g.SetMotorSpeeds(Mathf.Clamp01(amount * 0.8f), Mathf.Clamp01(amount * 0.5f));
        }

        static bool MouseButton(int button, int mode)
        {
            var m = Mouse.current;
            if (m == null) return false;
            var b = button == 0 ? m.leftButton : m.rightButton;
            return mode == 0 ? b.isPressed : mode == 1 ? b.wasPressedThisFrame : b.wasReleasedThisFrame;
        }

        static bool KeyQuery(Action a, int mode)
        {
            var k = Keyboard.current;
            if (k == null) return false;
            Key key = KeyFor(a);
            Key alt = AltKeyFor(a);
            return Check(k, key, mode) || (alt != Key.None && Check(k, alt, mode));
        }

        static bool Check(Keyboard k, Key key, int mode)
        {
            var c = k[key];
            return mode == 0 ? c.isPressed : mode == 1 ? c.wasPressedThisFrame : c.wasReleasedThisFrame;
        }

        static Key KeyFor(Action a)
        {
            switch (a)
            {
                case Action.Interact: return Key.E;
                case Action.Sprint: return Key.LeftShift;
                case Action.Crouch: return Key.LeftCtrl;
                case Action.PushToMute: return Key.V;
                case Action.Pause: return Key.Escape;
                case Action.DebugOverlay: return Key.F3;
                case Action.Weapon1: return Key.Digit1;
                case Action.Weapon2: return Key.Digit2;
                case Action.Weapon3: return Key.Digit3;
                case Action.Journal: return Key.Tab;
                case Action.Skip: return Key.Space;
                default: return Key.None;
            }
        }

        static Key AltKeyFor(Action a)
        {
            switch (a)
            {
                case Action.Crouch: return Key.C;
                case Action.Pause: return Key.P;
                default: return Key.None;
            }
        }

        static bool Held(Key key) { var k = Keyboard.current; return k != null && k[key].isPressed; }
        static Key KeyW() => Key.W;
        static Key KeyA() => Key.A;
        static Key KeyS() => Key.S;
        static Key KeyD() => Key.D;
        static Key KeyUp() => Key.UpArrow;
        static Key KeyDown() => Key.DownArrow;
        static Key KeyLeft() => Key.LeftArrow;
        static Key KeyRight() => Key.RightArrow;
#else
        static Vector2 PadStick(bool left) => Vector2.zero;
        static bool PadQuery(Action a, int mode) => false;
        public static Vector2 MenuDirection => Vector2.zero;
        public static bool MenuConfirm => false;
        public static bool MenuBack => false;
        public static void Rumble(float amount) { }

        static bool MouseButton(int button, int mode)
            => mode == 0 ? Input.GetMouseButton(button) : mode == 1 ? Input.GetMouseButtonDown(button) : Input.GetMouseButtonUp(button);

        static bool KeyQuery(Action a, int mode)
        {
            KeyCode key = KeyFor(a), alt = AltKeyFor(a);
            return Check(key, mode) || (alt != KeyCode.None && Check(alt, mode));
        }

        static bool Check(KeyCode key, int mode)
            => mode == 0 ? Input.GetKey(key) : mode == 1 ? Input.GetKeyDown(key) : Input.GetKeyUp(key);

        static KeyCode KeyFor(Action a)
        {
            switch (a)
            {
                case Action.Interact: return KeyCode.E;
                case Action.Sprint: return KeyCode.LeftShift;
                case Action.Crouch: return KeyCode.LeftControl;
                case Action.PushToMute: return KeyCode.V;
                case Action.Pause: return KeyCode.Escape;
                case Action.DebugOverlay: return KeyCode.F3;
                case Action.Weapon1: return KeyCode.Alpha1;
                case Action.Weapon2: return KeyCode.Alpha2;
                case Action.Weapon3: return KeyCode.Alpha3;
                case Action.Journal: return KeyCode.Tab;
                case Action.Skip: return KeyCode.Space;
                default: return KeyCode.None;
            }
        }

        static KeyCode AltKeyFor(Action a)
        {
            switch (a)
            {
                case Action.Crouch: return KeyCode.C;
                case Action.Pause: return KeyCode.P;
                default: return KeyCode.None;
            }
        }

        static bool Held(KeyCode key) => Input.GetKey(key);
        static KeyCode KeyW() => KeyCode.W;
        static KeyCode KeyA() => KeyCode.A;
        static KeyCode KeyS() => KeyCode.S;
        static KeyCode KeyD() => KeyCode.D;
        static KeyCode KeyUp() => KeyCode.UpArrow;
        static KeyCode KeyDown() => KeyCode.DownArrow;
        static KeyCode KeyLeft() => KeyCode.LeftArrow;
        static KeyCode KeyRight() => KeyCode.RightArrow;
#endif
    }
}
