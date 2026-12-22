using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using VoiceHorror.Core;
using VoiceHorror.Persistence;

namespace VoiceHorror.EditorTools
{
    /// <summary>
    /// Tools/VoiceHorror/Start Story From: opens the story scene, writes a save for that chapter and presses Play,
    /// so one part can be tested without walking to it. It replaces the save file on this computer.
    /// </summary>
    public static class StoryChapters
    {
        const string Root = "Tools/VoiceHorror/Start Story From/";
        const string M = "w_nafas", Stick = "w_sadafa", Drum = "w_tar";
        const string OpenHouses = "open_saud,open_muznah,open_fahd";
        const string Rest = OpenHouses + ",house_saud,house_muznah,house_fahd";
        const string AfterDuel = Rest + ",caller_silent,key_emir";
        const string AfterEmir = AfterDuel + ",open_emir,house_emir,key_alley";
        const string AfterPalms = AfterEmir + ",gate_alley,drum_raised,wadha_calm";

        [MenuItem(Root + "1 Village gate", priority = 80)] static void C1() => Go("Hijra", "SPAWN_player", "", M);
        [MenuItem(Root + "2 The three houses", priority = 81)] static void C2() => Go("Hijra", "TRIG_house", "", M, Stick);
        [MenuItem(Root + "3 The watchtower", priority = 82)] static void C3() => Go("Hijra", "TRIG_square", Rest, M, Stick);
        [MenuItem(Root + "4 The emir's house", priority = 83)] static void C4() => Go("Hijra", "TRIG_square", AfterDuel, M, Stick);
        [MenuItem(Root + "5 The palms and the well", priority = 84)] static void C5() => Go("Nakhl", "SPAWN_player", AfterEmir + ",gate_alley", M, Stick);
        [MenuItem(Root + "6 The chase", priority = 85)] static void C6() => Go("Nakhl", "PUZ_well", AfterEmir + ",gate_alley,drum_raised", M, Stick, Drum);
        [MenuItem(Root + "7 The passages", priority = 86)] static void C7() => Go("Masarib", "SPAWN_player", AfterPalms, M, Stick, Drum);
        [MenuItem(Root + "8 The black water", priority = 87)] static void C8() => Go("Masarib", "LEVEL_2", AfterPalms, M, Stick, Drum);
        [MenuItem(Root + "9 The breathing storey", priority = 88)] static void C9() => Go("Masarib", "LEVEL_3", AfterPalms, M, Stick, Drum);
        [MenuItem(Root + "10 The wall", priority = 89)] static void C10() => Go("Dahl", "SPAWN_player", AfterPalms, M, Stick, Drum);
        [MenuItem(Root + "11 The wall, knowing the emir", priority = 90)] static void C11() => Go("Dahl", "SPAWN_player", AfterPalms + ",ev_1,ev_2,ev_3,ev_4,ev_5,ev_6,ev-understood", M, Stick, Drum);

        static void Go(string world, string marker, string flags, params string[] weapons)
        {
            if (Application.isPlaying) { EditorUtility.DisplayDialog("VoiceHorror", "Stop Play mode first.", "OK"); return; }
            string path = SceneKit.SceneDir + "/M4_AdDahl.unity";
            if (!File.Exists(path)) { EditorUtility.DisplayDialog("VoiceHorror", "Build the story first: Tools > VoiceHorror > Build All Scenes.", "OK"); return; }
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);

            Transform at = null, ahead = null;
            foreach (var root in scene.GetRootGameObjects())
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    if (t.name == world && t.Find(marker) != null) { at = t.Find(marker); ahead = t.Find(marker + "__F"); }
            if (at == null) { Debug.LogError($"[VoiceHorror] {world}/{marker} is not in the scene. Build the story scene again."); return; }
            Vector3 f = ahead != null ? ahead.position - at.position : Vector3.forward;
            f.y = 0f;

            new SaveGame
            {
                scene = "M4_AdDahl",
                position = at.position + Vector3.up * 0.1f,
                rotation = f.sqrMagnitude > 0.01f ? Quaternion.LookRotation(f) : Quaternion.identity,
                objective = world == "Masarib" ? (marker == "LEVEL_2" ? "obj.maze_water" : marker == "LEVEL_3" ? "obj.maze_breath" : "obj.maze_echo") : world == "Dahl" ? "obj.break_wall" : "",
                flags = new List<string>(flags.Split(new[] { ',' }, System.StringSplitOptions.RemoveEmptyEntries)),
                weapons = new List<string>(weapons),
            }.Write();
            SessionState.SetBool(GameFlow.StartFromSaveKey, true);
            EditorApplication.isPlaying = true;
        }
    }
}
