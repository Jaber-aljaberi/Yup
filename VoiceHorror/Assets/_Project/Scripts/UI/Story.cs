using System;
using System.Collections.Generic;

namespace VoiceHorror.UI
{
    /// <summary>
    /// Narrative content for "الدحل" (docs/STORY.md): Nayef (the player), his father Manahi (tapes),
    /// Jar Allah (cardboard signs), Wadha, Saad the caller, and the mouth of the sinkhole.
    /// </summary>
    public static class Story
    {
        public sealed class Tape
        {
            public string id;
            public string titleAr, titleEn;
            public string speakerAr, speakerEn;
            public string bodyAr, bodyEn;
        }

        public static readonly List<Tape> Tapes = new List<Tape>
        {
            new Tape
            {
                id = "tape_01",
                titleAr = "الشريط الأول: الصوت الموزون", titleEn = "Tape 1: A measured voice",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "يا نايف. الإبل ما تجي للي يصيح. تجي للي صوته موزون.\nأنا كنت أحدي لها من ورا النفود، بصوت ما يوصل لآخر الشعيب، وتجي.\nاللي بيسمعك هنا مو إبل. بس القاعدة وحدة: لا ترفع صوتك. وزنه.",
                bodyEn = "Nayef. Camels do not come to the man who shouts. They come to the one whose voice is measured.\nI used to sing to mine from behind the dunes, in a voice that would not cross the valley, and they came.\nWhat hears you out here is not a camel. But the rule is the same: do not raise your voice. Weigh it.",
            },
            new Tape
            {
                id = "tape_02",
                titleAr = "الشريط الثاني: الأبواب", titleEn = "Tape 2: The doors",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "كل بيت سدّوا بابه على أهله بالطين. قالوا عشان ما يطلعون للصوت.\nما نفع. صاروا يردّون عليه من ورا الباب.\nإذا سمعوك يجون للمكان اللي سمعوك فيه، مو لمكانك الحين. تكلم، ثم تحرّك.",
                bodyEn = "They sealed every house with mud, with the families inside. So nobody would walk out to the voice, they said.\nIt did no good. They began to answer it from behind the doors.\nWhen they hear you they go to where they heard you, not to where you are now. Speak, then move.",
            },
            new Tape
            {
                id = "tape_03",
                titleAr = "الشريط الثالث: المشعاب", titleEn = "Tape 3: The camel stick",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "إذا لقيت هالشريط فأنت كبرت ورجعت. كنت أبيك ما ترجع.\nالمشعاب ورا الباب. بطّنت الجدران بالصوف، ما يدخلها صوت ولا يطلع منها.\nسجّل حداك هنا. وإن دق أحد الباب بصوت تحبه… لا ترد.",
                bodyEn = "If you have found this tape, you grew up and came back. I wanted you not to.\nThe camel stick is behind the door. I lined the walls with wool; no sound gets in or out.\nRecord your chant here. And if someone you love knocks… do not answer.",
            },
            new Tape
            {
                id = "tape_04",
                titleAr = "الشريط الرابع: السامري", titleEn = "Tape 4: The samri",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "صفّين على الركب. الأمير قال نعطيه مرة وحدة تكفيه للأبد.\nالرديدة شغلتهم يردّون على اللي يغني. هذا كل اللي بقى منهم: يردّون.\nالهمس يعدّي بينهم. الكلام لا. ولا تطالع فوق، سعد على المرقب، وإذا عرف اسمك ناداه.",
                bodyEn = "Two rows, on their knees. The emir said we would give it enough, once, for ever.\nThe answering row exists to answer the singer. That is all that is left of them: they answer.\nA whisper passes between them. Talk does not. And do not look up. Saad is on the tower, and if he learns your name he will call it.",
            },
            new Tape
            {
                id = "tape_05",
                titleAr = "الشريط الخامس: وضحى", titleEn = "Tape 5: Wadha",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "أمك أول من عطت الدحل صوتها. كنت عطشان يا نايف. عطته صوتها عشان تشرب.\nإذا لقيتها لا تضربها. غنّ لها. كانت تنوّمك على الهجيني، وهي ما تنسى اللحن.\nأنا نسيت أشياء كثيرة. هذا ما نسيته.",
                bodyEn = "Your mother was the first to give the sinkhole her voice. You were thirsty, Nayef. She gave it so you could drink.\nIf you find her, do not strike her. Sing to her. She used to put you to sleep with a hujaini, and she does not forget a tune.\nI have forgotten many things. Not this.",
            },
            new Tape
            {
                id = "tape_06",
                titleAr = "الشريط الأخير", titleEn = "Last tape",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "حطيتك على الأسفلت وقلت لك لا ترد. ورجعت أجيبها.\nالدحل ما ينكسر بكلمة ولا بلحن قصير. ينكسر إذا أحد كمّل السامري للآخر. الأغنية الطويلة، حقت الطار.\nوإذا سكتوا كلهم وبقى صوت واحد يناديك…\n(ينقطع الشريط)",
                bodyEn = "I set you down on the asphalt and told you not to answer. Then I went back for her.\nThe sinkhole will not break for a word or a short tune. It breaks when someone finishes the samri. The long song, the drum's.\nAnd when they all fall silent and one voice is left, calling you…\n(the tape ends)",
            },
        };

        public static Tape FindTape(string id) => Tapes.Find(t => t.id == id);

        /// <summary>Objectives, spoken lines and cards. The part before the dot picks the speaker (Loc "speaker.*").</summary>
        public static readonly Dictionary<string, string[]> Lines = new Dictionary<string, string[]>
        {
            { "intro.card", new[] { "شتاء ١٩٩٧. طرف الصمّان.\nقبل عشرين سنة اختفت هجرة الصمّة في ليلة وحدة، وما طلع منها إلا طفل عمره سبع سنين. أنت.\nأبوك حطّك على الخط وقال: «لو ناديتك باسمك، لا ترد عليّ». وناداك لين الفجر، وما رديت.\n\nأمس وصلك شريط. فيه حداه. مسجّل البارح.", "Winter 1997. The edge of as-Summan.\nTwenty years ago the village of as-Summah vanished in one night. Only a seven-year-old boy came out. You.\nYour father set you down on the road and said: \"If I call you by name, do not answer me.\" He called until dawn. You did not answer.\n\nYesterday a tape arrived. It is his singing. It was recorded last night." } },
            { "obj.ask_keeper", new[] { "اسأل الشايب عند البقالة", "Ask the old man at the shop" } },
            { "obj.follow_road", new[] { "امش مع الخط لين الهجرة", "Follow the road to the village" } },
            { "obj.find_house", new[] { "اوصل بيت أبوك. الباب الوحيد المفتوح", "Reach your father's house: the only open door" } },
            { "obj.take_mishaab", new[] { "خذ المشعاب من ورا الباب وسجّل حداك", "Take the camel stick from behind the door and record your chant" } },
            { "obj.cross_square", new[] { "اعبر بين الصفين. همس بس", "Cross between the two rows. Whisper only" } },
            { "obj.alley", new[] { "ادخل الزقاق الضيق. غنّ لها ولا تضربها", "Enter the narrow alley. Sing to her; do not strike" } },
            { "obj.reach_dahl", new[] { "انزل الدحل", "Go down into the sinkhole" } },
            { "obj.break_wall", new[] { "كمّل السامري بالطار للآخر", "Finish the samri with the drum, to the end" } },
            { "radio.name", new[] { "شريط أبوك", "Your father's tape" } },
            { "radio.arrive", new[] { "(حداء بعيد. يوقف. سكوت طويل)\n…يبه؟\nطفّيت المسجّل. الصوت ما وقف. جاي من برا.", "(A distant camel-chant. It stops. A long silence.)\n…Father?\nYou switch the recorder off. The voice does not stop. It is coming from outside." } },
            { "radio.gate", new[] { "كل الأبواب مسدودة بالطين من برا. وفي كل باب خط أظافر، من جوّا.", "Every door is sealed with mud from the outside. On every door there are fingernail marks, from the inside." } },
            { "radio.house", new[] { "على الجدار خطوط طولك وأنت صغير. آخرها سنة ١٩٧٧. وفوقها خطوط جديدة، لين طولك اليوم.", "On the wall are the marks of your height as a child. The last is 1977. Above it there are new ones, up to your height today." } },
            { "radio.alley", new[] { "هجيني تعرفه. اللحن اللي كانت أمك تنوّمك عليه. جاي من ورا الزاوية… وفوق راسك بمترين.", "A tune you know. The one your mother put you to sleep with. It is coming from around the corner… two metres above your head." } },
            { "radio.pit", new[] { "الدحل ما له صدى. الشيبان كانوا يقولون: ما هو أصم. هو يسمع ويسكت.", "The sinkhole has no echo. The old men used to say: it is not deaf. It listens, and keeps quiet." } },
            { "radio.threat", new[] { "أحد سمعك. اسكت.", "Something heard you. Be quiet." } },
            { "radio.win", new[] { "سكتوا كلهم.", "They have all gone silent." } },
            { "self.no_drum", new[] { "الطار عند وضحى، في الزقاق. ما أنزل من غيره.", "Wadha has the drum, back in the alley. I am not going down without it." } },
            { "sign.1", new[] { "«ارجع.»", "\"Go back.\"" } },
            { "sign.2", new[] { "«إن كنت بتنزل: لا تقول اسمك. ولا ترد عليه.»", "\"If you go down: do not say your name. And do not answer him.\"" } },
            { "sign.3", new[] { "«أنا رديت.»", "\"I answered.\"" } },
            { "caller.names", new[] { "…يا سعود. …يا مزنة. …يا فهد.\n…يا نايف.", "…Saud. …Muznah. …Fahd.\n…Nayef." } },
            { "mother.knock1", new[] { "نايف… افتح يمّه. برد.", "Nayef… open up, my dear. It's cold." } },
            { "mother.knock2", new[] { "كبرت يا نايف؟ خلني أشوفك.", "Have you grown, Nayef? Let me see you." } },
            { "mother.knock3", new[] { "أسمع نفَسك.", "I can hear you breathing." } },
            { "mother.leaves", new[] { "(شي ثقيل يمشي على أربع، ويبعد)", "(Something heavy walks away, on all fours)" } },
            { "mother.answered", new[] { "…لقيتك.", "…Found you." } },
            { "mother.grown", new[] { "…كبرت.", "…You've grown." } },
            { "father.call1", new[] { "نايف.\n…يا نايف. أنا أبوك.", "Nayef.\n…Nayef. It's your father." } },
            { "father.call2", new[] { "ناديتك ذيك الليلة. كنت أنا. وما رديت.", "I called you that night. It was me. And you did not answer." } },
            { "father.call3", new[] { "تعال يا ولدي. رد عليّ بس. كلمة وحدة.", "Come, my son. Just answer me. One word." } },
        };
    }

    /// <summary>Collected tapes this session.</summary>
    public static class Journal
    {
        static readonly List<string> Collected = new List<string>();
        public static IReadOnlyList<string> Items => Collected;
        public static event Action<string> TapeCollected;

        public static void Collect(string id)
        {
            if (string.IsNullOrEmpty(id) || Collected.Contains(id)) return;
            Collected.Add(id);
            TapeCollected?.Invoke(id);
        }

        public static void Reset() => Collected.Clear();
    }

    /// <summary>Current objective (Loc key).</summary>
    public static class Objectives
    {
        public static string CurrentKey { get; private set; } = "";
        public static float ChangedAt { get; private set; } = -100f;
        public static event Action<string> Changed;

        public static void Set(string key)
        {
            if (CurrentKey == key) return;
            CurrentKey = key;
            ChangedAt = UnityEngine.Time.time;
            Changed?.Invoke(key);
        }

        public static void Reset()
        {
            CurrentKey = "";
            ChangedAt = -100f;
        }
    }
}
