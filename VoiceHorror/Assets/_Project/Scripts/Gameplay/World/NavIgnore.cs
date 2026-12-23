using System;
using System.Collections;
using UnityEngine;
using VoiceHorror.Audio;
using VoiceHorror.Core;
using VoiceHorror.Gameplay.Player;
using VoiceHorror.Persistence;
using VoiceHorror.UI;

namespace VoiceHorror.Gameplay.World
{
    /// <summary>Things the NavMesh must not treat as a wall (a gate that will open later).</summary>
    public sealed class NavIgnore : MonoBehaviour { }
}
