using UnityEngine;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Creatures;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>Jar Allah: he never speaks. Each time you ask, he turns over another piece of cardboard.</summary>
    public sealed class SignKeeper : MonoBehaviour, IInteractable
    {
        public string[] lineKeys = { "sign.1", "sign.2", "sign.3" };
        public Transform model;
        [Tooltip("After this many signs the player knows what he came to say.")]
        public int warning = 2;
        public event System.Action Warned;
        int _index;
        float _busy;
        ClipPlayer _clips;

        public string Prompt => Loc.T("prompt.read_sign");
        public bool CanInteract => _busy <= 0f && _index < lineKeys.Length;

        void Awake()
        {
            _clips = new ClipPlayer(model);
            ClothSway.On(model);
        }

        void Start() => _clips.Play("Idle", 0f);

        public void Interact(GameObject player)
        {
            RadioView.Say(lineKeys[_index]);
            _clips.Play(_index == 0 ? "Refuse" : "Nod", 0.2f, 1f, 0f, true);
            _index++;
            _busy = 2.4f;
            if (_index == warning) Warned?.Invoke();
        }

        void Update()
        {
            if (_busy <= 0f) return;
            _busy -= Time.deltaTime;
            if (_busy <= 0f) _clips.Play("Idle", 0.4f);
        }

        void LateUpdate()
        {
            var pc = PlayerController.Instance;
            if (pc == null || _clips.Head == null) return;
            Vector3 to = pc.transform.position - transform.position;
            to.y = 0f;
            if (to.magnitude > 9f) return;
            _clips.TurnHead(Mathf.Clamp(Vector3.SignedAngle(transform.forward, to, Vector3.up), -45f, 45f));
        }
    }
}
