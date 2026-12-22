using UnityEngine;

namespace VoiceHorror.Gameplay.Creatures
{
    /// <summary>The figure on the title screen: stands still, and now and then turns its head toward you.</summary>
    public sealed class TitleWatcher : MonoBehaviour
    {
        public Vector3 lookAt;

        void Start()
        {
            var v = GetComponent<ICreatureVisual>();
            if (v == null) return;
            v.ExternalControl = true;
            v.ExternalPose = CreatureBody.Pose.Listen;
            v.ExternalLookTarget = transform.position + transform.right * 4f;
        }

        void Update()
        {
            var v = GetComponent<ICreatureVisual>();
            if (v == null) return;
            bool facing = Time.time % 14f > 8f;
            v.ExternalLookTarget = facing ? lookAt : transform.position + transform.right * 4f + transform.forward;
        }
    }
}
