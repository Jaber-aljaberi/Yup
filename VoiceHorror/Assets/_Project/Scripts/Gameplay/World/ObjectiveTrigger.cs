using UnityEngine;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>
    /// Trigger volume that advances the objective, optionally shows a subtitle line,
    /// and stores a checkpoint.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public sealed class ObjectiveTrigger : MonoBehaviour
    {
        [Tooltip("Loc key of the new objective (empty = unchanged).")]
        public string objectiveKey = "";
        [Tooltip("Loc key of a radio message (empty = none).")]
        public string radioKey = "";
        public bool setCheckpoint = true;
        public bool once = true;
        [Tooltip("Does nothing once this story flag is set (empty = always works).")]
        public string unlessFlag = "";
        bool _done;

        void Reset() => GetComponent<BoxCollider>().isTrigger = true;

        void OnTriggerEnter(Collider other)
        {
            if (_done && once) return;
            var pc = other.GetComponentInParent<PlayerController>();
            if (pc == null) return;
            if (!string.IsNullOrEmpty(unlessFlag) && Persistence.StoryProgress.Has(unlessFlag)) return;
            _done = true;
            if (!string.IsNullOrEmpty(objectiveKey)) Objectives.Set(objectiveKey);
            if (!string.IsNullOrEmpty(radioKey)) RadioView.Say(radioKey);
            if (setCheckpoint) Checkpoint.Store(pc.transform.position, pc.transform.rotation);
        }
    }

    /// <summary>Last checkpoint position (process-wide so it survives a scene reload).</summary>
    public static class Checkpoint
    {
        public static bool Has { get; private set; }
        public static Vector3 Position { get; private set; }
        public static Quaternion Rotation { get; private set; }
        public static string ObjectiveKey { get; private set; }
        public static string SceneName { get; private set; }

        /// <summary>Deaths since the player last got any further.</summary>
        public static int Falls { get; private set; }

        /// <summary>
        /// The chosen difficulty, then less for each fall in the same place (never under 0.55 of it): how sharp their ears are and how hard they
        /// strike. Dying once is fear, dying six times on one step is only a wall.
        /// </summary>
        public static float Edge => Core.Nerve.Edge * (Core.Nerve.Mercy ? Mathf.Max(0.55f, 1f - 0.15f * Falls) : 1f);
        public static void Fell() => Falls++;

        public static void Store(Vector3 p, Quaternion r)
        {
            if (!Has || Vector3.Distance(p, Position) > 3f) Falls = 0;
            Has = true;
            Position = p;
            Rotation = r;
            ObjectiveKey = Objectives.CurrentKey;
            SceneName = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name;
            Stored?.Invoke();
        }

        /// <summary>Raised after every checkpoint; GameFlow writes the save file.</summary>
        public static event System.Action Stored;

        /// <summary>Puts back a checkpoint read from disk.</summary>
        public static void Restore(Vector3 p, Quaternion r, string objectiveKey, string scene)
        {
            Has = true;
            Falls = 0;
            Position = p;
            Rotation = r;
            ObjectiveKey = objectiveKey;
            SceneName = scene;
        }

        public static void Clear() { Has = false; SceneName = null; Falls = 0; }
    }
}
