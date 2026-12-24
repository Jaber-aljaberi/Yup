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
                bodyAr = "إذا لقيت هالشريط فأنت كبرت ورجعت. كنت أبيك ما ترجع.\nالمشعاب ورا الباب. بطّنت الجدران بالصوف، ما يدخلها صوت ولا يطلع منها.\nوإن لحقك واحد منهم: الخوف له صوت، وصوته يجمعهم عليك. وقّف، ولف عليه، وهمهم له بشويش لين يهدى.\nسجّل حداك هنا. وإن دق أحد الباب بصوت تحبه… لا ترد.",
                bodyEn = "If you have found this tape, you grew up and came back. I wanted you not to.\nThe camel stick is behind the door. I lined the walls with wool; no sound gets in or out.\nAnd if one of them comes after you: fear has a sound, and it gathers them. Stop, turn to him, and hum, low, until he is quiet.\nRecord your chant here. And if someone you love knocks… do not answer.",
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
                bodyAr = "أمك أول من عطت الدحل صوتها. كنت عطشان يا نايف. عطته صوتها عشان تشرب.\nإذا لقيتها لا تضربها. غنّ لها. كانت تنوّمك على «يا ذا الحمام»، وهي ما تنسى اللحن.\nأنا نسيت أشياء كثيرة. هذا ما نسيته.",
                bodyEn = "Your mother was the first to give the sinkhole her voice. You were thirsty, Nayef. She gave it so you could drink.\nIf you find her, do not strike her. Sing to her. She used to put you to sleep with \"O dove\", and she does not forget a tune.\nI have forgotten many things. Not this.",
            },
            new Tape
            {
                id = "tape_06",
                titleAr = "الشريط الأخير", titleEn = "Last tape",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "حطيتك على الأسفلت وقلت لك لا ترد. ورجعت أجيبها.\nالدحل ما ينكسر بكلمة ولا بلحن قصير. ينكسر إذا أحد كمّل السامري للآخر. الأغنية الطويلة، حقت الطار.\nوإذا سكتوا كلهم وبقى صوت واحد يناديك…\n(ينقطع الشريط)",
                bodyEn = "I set you down on the asphalt and told you not to answer. Then I went back for her.\nThe sinkhole will not break for a word or a short tune. It breaks when someone finishes the samri. The long song, the drum's.\nAnd when they all fall silent and one voice is left, calling you…\n(the tape ends)",
            },
            new Tape
            {
                id = "tape_07",
                titleAr = "شريط: من ورا الباب", titleEn = "Tape: Behind the doors",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "اللي في البيوت مو وحوش يا نايف. ناس علقوا في آخر شي كانوا يسوونه.\nسعود يدق النجر وينتظر أحد يرد. مزنة تنوّم ولدها. وفهد… فهد كان خويّك، يلعب غمّيمة.\nلا تهرب منهم. كمّل معهم اللي بدوه، وينامون.",
                bodyEn = "The ones in the houses are not monsters, Nayef. They are people caught in the last thing they were doing.\nSaud beats the mortar and waits for an answer. Muznah puts her son to sleep. And Fahd… Fahd was your friend. He was playing hide and seek.\nDo not run from them. Finish what they began, and they will sleep.",
            },
            new Tape
            {
                id = "tape_08",
                titleAr = "شريط: سعد", titleEn = "Tape: Saad",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "سعد ما ينادي عشان يأذي. هذا شغله. كان ينادي على الضايعين لين يرجعون.\nإذا غنّيت فوق نداه يضيع منه الاسم. وإذا ضاعت منه الأسماء كلها… ناده باسمه. ما أحد جرّب.",
                bodyEn = "Saad does not call to do harm. It was his work: he called to the lost until they came home.\nSing across his call and he loses the name. And when he has lost them all… call him by his. Nobody has ever tried.",
            },
            new Tape
            {
                id = "tape_09",
                titleAr = "شريط: القليب", titleEn = "Tape: The well",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "كنا نغنّي للمحّالة عشان السحب يكون موزون. إذا سكت المغني طاح الدلو.\nوضحى أخذت الطار من الساحة ذيك الليلة وركضت للنخل. رمته في القليب عشان ما يكمّلون.\nإذا طلّعته بتجيك. لا تلومها. وتبعد عنها لين الحوش، ثم غنّ لها.",
                bodyEn = "We sang to the pulley so the pull stayed even. When the singer stopped, the bucket fell.\nWadha took the drum from the square that night and ran to the palms. She threw it down the well so they could not finish.\nRaise it and she will come. Do not blame her. Keep ahead of her as far as the pen. Then sing to her.",
            },
            new Tape
            {
                id = "tape_10",
                titleAr = "شريط: المسارب", titleEn = "Tape: The passages",
                speakerAr = "مناحي الحادي", speakerEn = "Manahi the camel-singer",
                bodyAr = "الشيبان يقولون الدحل ما له صدى. نص الكلام.\nالمسارب المسدودة ترجّع لك صوتك. الطريق اللي ينزل له ياخذ صوتك وما يرد. اتبع اللي ما يرد.\nوتحت، إذا شهق، لا تتنفس معه.",
                bodyEn = "The old men say the sinkhole has no echo. That is half of it.\nThe blind passages give your voice back. The one that goes down to it takes your voice and says nothing. Follow the one that says nothing.\nAnd at the bottom, when it draws breath, do not breathe with it.",
            },
        };

        public static Tape FindTape(string id) => Tapes.Find(t => t.id == id);

        /// <summary>Objectives, spoken lines and cards. The part before the dot picks the speaker (Loc "speaker.*").</summary>
        public static readonly Dictionary<string, string[]> Lines = new Dictionary<string, string[]>
        {
            { "open.1977", new[] { "١٩٧٧. آخر ليلة في هجرة الصمّة.", "1977. The last night of as-Summah." } },
            { "open.dont_look", new[] { "لا تلتفت.", "Don't look back." } },
            { "open.close_eyes", new[] { "غمّض عيونك يا نايف.", "Close your eyes, Nayef." } },
            { "open.road1", new[] { "يا نايف. بتسمعني أناديك.", "Nayef. You are going to hear me calling you." } },
            { "open.road2", new[] { "لو ناديتك باسمك، لو بكيت، لو قلت لك تعال… لا ترد عليّ.", "If I call you by name, if I cry, if I tell you to come… do not answer me." } },
            { "open.road3", new[] { "مهما صار لا ترد. أنا ما أناديك.", "Whatever happens, do not answer. It will not be me." } },
            { "open.call1", new[] { "يا نايف…", "Nayef…" } },
            { "open.call2", new[] { "تعال يا ولدي. بردان.", "Come here, son. I'm cold." } },
            { "open.call3", new[] { "نايف.", "Nayef." } },
            { "open.heard_you", new[] { "سمعتك.", "I heard you." } },
            { "open.until_dawn", new[] { "ناداك لين الفجر.", "He called until dawn." } },
            { "open.no_answer", new[] { "وما رديت.", "You did not answer." } },
            { "open.twenty", new[] { "بعد عشرين سنة", "Twenty years later" } },
            { "open.tape1", new[] { "أمس وصلك شريط. فيه صوت أبوك.", "Yesterday a tape arrived. It is your father's voice." } },
            { "open.tape2", new[] { "مسجّل البارح.", "It was recorded last night." } },
            { "open.child", new[] { "…يبه؟", "…Father?" } },
            { "open.skip", new[] { "اضغط Space مطوّلاً للتخطي", "Hold Space to skip" } },
            { "radio.outside", new[] { "طفّيت المسجّل. الصوت ما وقف. جاي من برا.", "You switched the recorder off. The voice did not stop. It is coming from outside." } },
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
            { "radio.alley", new[] { "«يا ذا الحمام اللي سجع بلحون…»\nاللحن اللي كانت أمك تنوّمك عليه. جاي من ورا الزاوية… وفوق راسك بمترين.", "\"O dove, singing your songs…\"\nThe tune your mother put you to sleep with. It is coming from around the corner… two metres above your head." } },
            { "radio.pit", new[] { "الدحل ما له صدى. الشيبان كانوا يقولون: ما هو أصم. هو يسمع ويسكت.", "The sinkhole has no echo. The old men used to say: it is not deaf. It listens, and keeps quiet." } },
            { "radio.threat", new[] { "أحد سمعك. اسكت.", "Something heard you. Be quiet." } },
            { "radio.win", new[] { "سكتوا كلهم.", "They have all gone silent." } },
            { "self.wall", new[] { "إذا سكتّ يقرّب. أغني وما أوقف: الطار، وإذا برد المشعاب.", "It comes when I go quiet. I sing and I do not stop: the drum, and while it rests, the stick." } },
            { "self.wall_half", new[] { "نصهم سكت. كمّل، كمّل.", "Half of them are quiet. Go on. Go on." } },
            { "self.no_drum", new[] { "أثر الطار رايح للنخل، من الجدار المكسور. ما أنزل من غيره.", "The marks of the drum go to the palms, through the broken wall. I am not going down without it." } },
            { "sign.1", new[] { "«ارجع.»", "\"Go back.\"" } },
            { "sign.2", new[] { "«إن كنت بتنزل: لا تقول اسمك. ولا ترد عليه.»", "\"If you go down: do not say your name. And do not answer him.\"" } },
            { "sign.3", new[] { "«أنا رديت.»", "\"I answered.\"" } },
            { "obj.houses_0", new[] { "ثلاث بيوت لسا فيها أحد. غنّ بالمشعاب على ختم الطين (٠ من ٣)", "Three houses still have someone inside. Sing the camel stick at the mud seals (0 of 3)" } },
            { "obj.houses_1", new[] { "سكّن بيوت الهجرة: سعود ومزنة وفهد (١ من ٣)", "Lay the houses to rest: Saud, Muznah, Fahd (1 of 3)" } },
            { "obj.houses_2", new[] { "باقي بيت واحد (٢ من ٣)", "One house left (2 of 3)" } },
            { "obj.find_pestle", new[] { "نجر سعود ناقصه يده. دوّرها في بيت فهد، غرب الساحة", "Saud's mortar has no pestle. Look in Fahd's house, west of the square" } },
            { "obj.return_pestle", new[] { "رجّع يد النجر لبيت سعود", "Take the pestle back to Saud's house" } },
            { "obj.climb_tower", new[] { "ما بقى عند سعد إلا اسمك. اطلع المرقب", "Your name is the only one Saad has left. Climb the watchtower" } },
            { "obj.take_emir_key", new[] { "خذ المفتاح اللي تركه سعد", "Take the key Saad left behind" } },
            { "obj.emir_house", new[] { "ادخل بيت الأمير، شرق الساحة", "Enter the emir's house, east of the square" } },
            { "obj.take_alley_key", new[] { "مفتاح الزقاق فوق الصندوق", "The key to the alley is on the chest" } },
            { "obj.follow_drag", new[] { "افتح باب الزقاق واتبع أثر الطار", "Unlock the alley and follow the marks of the drum" } },
            { "obj.raise_drum", new[] { "الطار في قاع القليب. غنّ وأنت فوقه لين يطلع", "The drum is at the bottom of the well. Stand over it and sing until it rises" } },
            { "obj.take_drum", new[] { "خذ الطار", "Take the drum" } },
            { "obj.run_lanterns", new[] { "اركض! اتبع الفوانيس لين الحوش", "Run! Follow the lanterns to the pen" } },
            { "obj.leave_palms", new[] { "اطلع من باب الحوش وارجع للدحل", "Leave through the pen's gate and go back to the sinkhole" } },
            { "obj.maze_echo", new[] { "صوتك هو نورك. اللي يرجّع صوتك طريق مسدود", "Your voice is your light. A passage that gives it back is a dead end" } },
            { "obj.maze_water", new[] { "امش بالراحة في الماء، وانزل من الطريق الساكت", "Go softly through the water; take the way that stays silent" } },
            { "obj.maze_breath", new[] { "إذا زفر الدحل امش. إذا شهق وقّف واسكت", "When it breathes out, move. When it draws in, stand still and be silent" } },
            { "self.square_whisper", new[] { "همس. بس همس، وأنت تعدّي بينهم.", "A whisper. Only a whisper, while you walk between them." } },
            { "self.word_too_light", new[] { "الكلمة خفيفة على الطين. يبي له حدا… يبي المشعاب.", "A word is too light for this mud. It wants a chant. It wants the camel stick." } },
            { "self.seal_cracks", new[] { "الطين تشقق. مرة ثانية.", "The mud is cracking. Again." } },
            { "self.tower_closed", new[] { "درج المرقب مسدود بالطين، والطين ما يسمع لي. سعد فوق ينادي… وللحين عنده أسماء.", "The tower stair is packed with mud, and it does not listen to me. Saad is up there calling. He still has names to call." } },
            { "self.fear", new[] { "قالها بصوتي… والباقين سمعوه. جايين.", "He said it back in my voice… and the others heard him. They are coming." } },
            { "self.calmed", new[] { "هدى. رجع مكانه مثل اللي تذكّر شي. ما يبون يأذوني، يبون أحد يغني لهم.", "He's quiet. He went back like a man who remembered something. They don't want to hurt me. They want someone to sing to them." } },
            { "self.locked", new[] { "مقفل.", "Locked." } },
            { "self.alley_locked", new[] { "باب الزقاق مقفل. مفتاحه ما يكون إلا عند الأمير.", "The alley is locked. Only the emir would have kept that key." } },
            { "self.emir_locked", new[] { "بيت الأمير. الباب الوحيد اللي ما سدّوه بالطين… بس مقفل.", "The emir's house. The only door they did not seal with mud. It is locked, though." } },
            { "self.got_emir_key", new[] { "مفتاح خشب ثقيل، محفور عليه وسم الأمير.", "A heavy wooden key, carved with the emir's mark." } },
            { "self.got_alley_key", new[] { "مفتاح الزقاق. كان عند الأمير طول الوقت.", "The key to the alley. The emir had it all along." } },
            { "self.call_him", new[] { "عشرين سنة وهو ينادي، وما أحد ناداه. ناده أنت، بصوتك العادي.", "Twenty years of calling, and nobody has called him. Call him, in your ordinary voice." } },
            { "self.called", new[] { "أحد ناداني. من وراي، قريب. …ما أرد.", "Someone called me. From behind, close. …I do not answer." } },
            { "self.answered", new[] { "رديت. وش سوّيت.", "I answered. What have I done." } },
            { "self.run", new[] { "…اركض.", "…Run." } },
            { "self.sing_to_her", new[] { "ما فيه باب. لف عليها، وغنّ لها.", "There is no way out. Turn round. Sing to her." } },
            { "self.understood", new[] { "نفس الخط. الكراتين، والدفتر، والأمر… كلها نفس اليد. الشايب اللي في المحطة.", "The same handwriting. The cardboards, the register, the order: one hand. The old man at the station." } },
            { "self.tower_opens", new[] { "صوت طين يطيح… من جهة المرقب.", "The sound of mud falling. From the watchtower." } },
            { "saud.begin", new[] { "(النجر يدق لحاله) اقلط… اقلط. القهوة على النار. دق لي مثل ما أدق لك.", "(The mortar beats by itself) Come in… come in. The coffee is on. Beat it back to me as I beat it." } },
            { "saud.no_pestle", new[] { "(صوت شايب عند النار) اقلط… القهوة جاهزة، بس النجر ما له يد. أخذها فهد يلعب فيها وما رجّعها.", "(An old man's voice by the fire) Come in… the coffee is ready, but the mortar has no pestle. Fahd took it to play with and never brought it back." } },
            { "saud.off", new[] { "لا… مو كذا. اسمع زين.", "No… not like that. Listen well." } },
            { "saud.count", new[] { "ضيف مستعجل. عدّ الدقات.", "A guest in a hurry. Count the beats." } },
            { "saud.done", new[] { "…هلا بولد مناحي. من عشرين سنة وأنا أدق، وما رد أحد. برّدت القهوة. بنام.", "…Welcome, son of Manahi. Twenty years I have beaten it and nobody answered. The coffee has gone cold. I will sleep now." } },
            { "muznah.begin", new[] { "(ثلاث خيوط معلقة، والمهد يهتز لحاله) ما ينام… ما ينام. كنت أهمهم له، خيط فوق خيط.", "(Three threads hang still; the cradle rocks by itself) He won't sleep… he won't sleep. I used to hum to him, one thread above another." } },
            { "muznah.no_quilt", new[] { "(المهد فاضي من فراشه) بردان. مهاده عند أم نايف، أخذته تخيّط طرفه.", "(The cradle has no quilt in it) He's cold. Nayef's mother has it. She took it to mend the edge." } },
            { "muznah.quilt", new[] { "(المهد هدى شوي) …دفي. الله يدفّيك.", "(The cradle slows a little) …He's warm. May you be warm too." } },
            { "self.lamp", new[] { "سراج الساحة مطفي. كانوا يولّعونها ستّتها كل مغرب. معي كبريت… بس أي نفَس يطفيه.", "One of the square's lamps, gone out. They used to light all six at every sunset. I have matches… but any breath will put it out." } },
            { "self.wool", new[] { "كبّة صوف تدحرجت لين رجلي. لفّيتها على نعالي… خطوتي صارت أخف.", "A ball of wool rolled up to my foot. I wrapped it round my sandals… my steps are softer now." } },
            { "self.got_swaddle", new[] { "مهاد ولد مزنة، وطرفه نصّه مخيّط. أمي كانت تخيّطه ذيك الليلة، والإبرة لسا فيه.", "Muznah's baby's quilt, the edge half sewn. My mother was mending it that night. The needle is still in it." } },
            { "muznah.done", new[] { "(المهد وقف) …نام. لا تصحّيه.", "(The cradle has stopped) …He's asleep. Don't wake him." } },
            { "fahd.begin", new[] { "(صوت ولد من تحت البطانية) اششش. نلعب غمّيمة. لا تتكلم لين أخلّص العد.", "(A boy's voice under the blanket) Shhh. We're playing hide and seek. Don't talk until I finish counting." } },
            { "fahd.no_camel", new[] { "هنا كان ينام جمله. باقي أثره على التراب… أذكره. كان عند مزنة ترقّع أذنه.", "His camel used to sleep here; its mark is still in the dust… I remember it. Muznah had it, to patch the ear." } },
            { "fahd.camel", new[] { "(صوت ولد، يضحك بشويش) جملي! …خذ من التمر. أمي تقول اللي ياكل تمر ما يطيح.", "(A boy, laughing under his breath) My camel! …Have some dates. Mother says whoever eats dates won't fall." } },
            { "self.dates", new[] { "أكلت معه ثلاث تمرات. أحس إني أقوى.", "I ate three dates with him. I feel stronger." } },
            { "self.got_camel", new[] { "جمل من خرق، أذنه مرقّعة من جديد. هذا جمل فهد.", "A camel made of rags, one ear newly patched. This is Fahd's." } },
            { "self.got_pestle", new[] { "يد نجر نحاس، ثقيلة. أكيد حقت سعود راعي القهوة. وش جابها عند فهد؟", "A brass pestle, heavy. It must belong to Saud, who kept the coffee. How did Fahd end up with it?" } },
            { "fahd.count1", new[] { "…واحد… اثنين… ثلاثة…", "…One… two… three…" } },
            { "fahd.count2", new[] { "…سبعة… ثمانية… أنت هنا؟", "…Seven… eight… are you there?" } },
            { "fahd.count3", new[] { "…اثنا عشر… أبوي يقول الباب بينفتح الصبح… أنت هنا؟", "…Twelve… Father says they'll open the door in the morning… are you there?" } },
            { "fahd.count4", new[] { "…ثمانطعش… تسعطعش…", "…Eighteen… nineteen…" } },
            { "fahd.done", new[] { "…عشرين. (سكوت) لقيتني؟ …قلها بشويش.", "…Twenty. (Silence) Did you find me? …Say it softly." } },
            { "fahd.heard", new[] { "سمعتك! غش. من أول.", "I heard you! That's cheating. From the start." } },
            { "fahd.scared", new[] { "لا تصارخ! يسمعوننا!", "Don't shout! They'll hear us!" } },
            { "fahd.found", new[] { "…لقيتني. الحين أقدر أطلع.", "…You found me. I can come out now." } },
            { "emir.begin", new[] { "(صوت رجّال كبير، يعيد نفس الجملة) سدّوا الأبواب… سدّوا الأبواب… اهمس لي. ما أبيهم يسمعون.", "(An old man's voice, one sentence over and over) Seal the doors… seal the doors… Whisper to me. I don't want them to hear." } },
            { "emir.order", new[] { "سدّوا الأبواب! كلها! على أهلها!", "SEAL THE DOORS! ALL OF THEM! WITH THEM INSIDE!" } },
            { "emir.w1", new[] { "…قلت لهم ليلة وحدة. ليلة وحدة ويشبع.", "…I told them one night. One night and it would have enough." } },
            { "emir.w2", new[] { "…ناداني بصوت ولدي. رديت. أخذ صوتي وتركني.", "…It called me in my son's voice. I answered. It took my voice and left me." } },
            { "emir.w3", new[] { "…جالس على الخط من يومها. أرد الناس. ما أقدر أقول لهم ليش.", "…I have sat by the road ever since. I turn people back. I cannot tell them why." } },
            { "emir.done", new[] { "…قل له إني كتبت أسماءهم كلهم. كل ليلة.", "…Tell him I wrote down all their names. Every night." } },
            { "caller.top", new[] { "يا سعود… لا. نام. يا مزنة… لا. يا فهد… لا.\nمين باقي؟ …مين باقي؟", "Saud… no. Asleep. Muznah… no. Fahd… no.\nWho is left? …Who is left?" } },
            { "caller.n1", new[] { "…يا نـ…", "…Na—" } },
            { "caller.n2", new[] { "…يا نايـ…", "…Naye—" } },
            { "caller.n3", new[] { "يا نـــايـــف!", "NAAAYEEEF!" } },
            { "caller.lost", new[] { "…وش كنت أقول؟ …وين وصلت؟", "…What was I saying? …Where had I got to?" } },
            { "caller.who", new[] { "…ما بقى أسماء. …أنا مين؟", "…There are no names left. …Who am I?" } },
            { "caller.labbeh", new[] { "…لبّيه.", "…I'm here." } },
            { "caller.thanks", new[] { "ما ناداني أحد من عشرين سنة. خذ. مفتاح الأمير، ما نزلت به من يومها.", "Nobody has called me for twenty years. Here. The emir's key. I never came down with it." } },
            { "wadha.drum", new[] { "…الطار. رجّع الطار.", "…The drum. Give back the drum." } },
            { "wadha.almost", new[] { "…وش بك على عيني تبكيها… …أعرف هذا. لا توقف.", "…Why do you make my eyes weep… …I know that. Don't stop." } },
            { "wadha.grown", new[] { "…كبرت.", "…You've grown." } },
            { "wadha.goodnight", new[] { "نام يا نايف. أنا هنا.", "Sleep, Nayef. I'm here." } },
            { "radio.drag", new[] { "خطين في الرمل، وبينهم أثر يدين. أحد سحب شي مدوّر من هنا… وطلع به من الجدار المكسور للنخل.", "Two furrows in the sand, with handprints between them. Something round was dragged through here, and out by the broken wall to the palms." } },
            { "radio.palms", new[] { "النخل مات من سنة الدهر، وللحين واقف. القليب في النص. الطار هناك.", "The palms died in the year of the drought and are still standing. The well is in the middle. The drum is there." } },
            { "radio.well", new[] { "القليب يرمي صوتك. تكلم فوقه وبيسمعونك من مكان ثاني.", "The well throws your voice. Speak over it and they will hear you somewhere else." } },
            { "radio.maze", new[] { "الفانوس ما ينوّر هنا. قلت «يبه؟»… وشفت الجدار.", "The lantern does nothing down here. You said \"Father?\"… and saw the wall." } },
            { "radio.water", new[] { "ماء لين الكعب. كل خطوة تنسمع… وفيه صوت يناديك. صوتك أنت.", "Water to the ankle. Every step can be heard. And someone is calling you, in your own voice." } },
            { "radio.breath", new[] { "الهوا يطلع من تحت. يوقف. ثم يرجع يدخل. الدحل يتنفس.", "Air comes up from below. It stops. Then it goes back in. The sinkhole is breathing." } },
            { "cave.heard", new[] { "(الشهيق أخذ صوتك)", "(The breath took your voice)" } },
            { "ev.1.title", new[] { "ورقة: دفتر القهوة", "Paper: the coffee book" } },
            { "ev.1.body", new[] { "«الليلة العشاء عند سعود. حضر الأمير، وقال: ليلة وحدة ونرتاح.\nسعود سأله: والبزران؟\nقال: البزران في البيوت، والبيوت تنسد. ما يطلع أحد للصوت.»", "\"Supper at Saud's tonight. The emir came. He said: one night, and then we rest.\nSaud asked him: and the children?\nHe said: the children stay in the houses, and the houses are sealed. Nobody goes out to the voice.\"" } },
            { "ev.2.title", new[] { "ورقة: الأمر", "Paper: the order" } },
            { "ev.2.body", new[] { "«تُسد الأبواب على أهلها بالطين قبل العشاء. الرجال للساحة، والحريم والبزران جوّا. ومن فتح باب فهو ينادى قبل غيره.»\n\nالختم مكسور. بس الخط واضح: كبير، ومايل لليسار.", "\"The doors are to be sealed with mud, families inside, before nightfall. The men to the square; women and children indoors. Whoever opens a door will be called before the rest.\"\n\nThe seal is broken, but the hand is clear: large, leaning to the left." } },
            { "ev.3.title", new[] { "رسمة فهد", "Fahd's drawing" } },
            { "ev.3.body", new[] { "رسمة بالفحم: باب، وقدامه رجّال بشماغ وفروة، في يده مسحاة طين. وجهه مشخوط عليه.\nتحتها بخط ولد يتعلم الكتابة:\n«عمي الأمير يصيح وهو يسد الباب».", "A charcoal drawing: a door, and in front of it a man in a headcloth and a sheepskin coat with a trowel of mud. His face is scratched out.\nUnderneath, in the writing of a boy still learning:\n\"Uncle Emir was crying when he closed the door.\"" } },
            { "ev.4.title", new[] { "دفتر الهجرة", "The village register" } },
            { "ev.4.body", new[] { "أسماء أهل الهجرة كلهم، وكل اسم مكتوب مرة ومرتين ومية. آخر صفحة:\n«أمير الهجرة: جار الله».\n\nالخط كبير ومايل لليسار. شفته قبل. على كرتونة.", "The name of everyone in the village, each written once, twice, a hundred times. On the last page:\n\"Emir of the village: Jar Allah.\"\n\nThe hand is large and leans to the left. You have seen it before. On a piece of cardboard." } },
            { "ev.5.title", new[] { "كرتونة في العشّة", "Cardboard in the hut" } },
            { "ev.5.body", new[] { "«كل جمعة أجي أسقي النخل. ميّت وأدري إنه ميّت.\nأحط لهم قهوة عند القليب. الصبح ألقاها مكانها.»", "\"Every Friday I come and water the palms. They are dead. I know they are dead.\nI leave them coffee by the well. In the morning it is still there.\"" } },
            { "ev.6.title", new[] { "كرتونة تحت الأرض", "Cardboard under the ground" } },
            { "ev.6.body", new[] { "«أنا اللي أرسلت الشريط.\nنزلت لأبوك وسجّلته وهو يحدي. كل ليلة يحدي ويوقف عند نفس المكان، ينتظرك ترد عليه.\nأنا سديت الأبواب، وما أقدر أفتحها. صوتي عنده. اللي يفتحها صوت ما خاف منه.\nسامحني يا ولد مناحي.»", "\"I sent the tape.\nI went down to your father and recorded him singing. Every night he sings, and stops at the same place, waiting for you to answer.\nI sealed the doors and I cannot open them. It has my voice. It takes a voice that is not afraid of it.\nForgive me, son of Manahi.\"" } },
            // Two old samri verses, both long out of copyright. "Saqa": Muhammad ibn La'bun, d. 1247 AH (1831). "Hamam": traditional.
            { "samri.rows", new[] { "(صوتهم واطي، كلهم مع بعض)\n«سقى صوب الحيا مزنٍ تهامى… على قبرٍ بتلعات الحجازي»", "(Very low, all of them together)\n\"May the rain of Tihama's clouds water… a grave on the slopes of the Hijaz.\"" } },
            { "samri.1", new[] { "«سقى صوب الحيا مزنٍ تهامى\nعلى قبرٍ بتلعات الحجازي»", "\"May the rain of Tihama's clouds water\na grave on the slopes of the Hijaz,\"" } },
            { "samri.2", new[] { "«يعطّ به البختري والخزامى\nوترتع فيه طفلات الجوازي»", "\"and wild clover and lavender scent it,\nand the young gazelles graze there,\"" } },
            { "samri.3", new[] { "«وغنّت راعبيات الحماما\nعلى ذيك المشاريف النوازي»", "\"and the ring-doves sing\nupon those high places.\"" } },
            { "shopradio.1", new[] { "«…وما زالت الفرحة بتأهل المنتخب لنهائيات كأس العالم في فرنسا، بعد هدف الدوحة…»", "\"…and the country is still celebrating: the national team is going to the World Cup in France, after that goal in Doha…\"" } },
            { "shopradio.2", new[] { "«…وعلى طرف الصمّان الليلة برد وغبار. نوصي المسافرين يهدّون السرعة…»", "\"…cold and blowing dust tonight on the edge of as-Summan. Travellers are advised to slow down…\"" } },
            { "shopradio.3", new[] { "«…ولا يوقفون على الخط لأي سبب.» (تشويش)", "\"…and not to stop on the road for any reason.\" (Static)" } },
            { "self.radio_home", new[] { "راديو أبوي. بطارياته سايلة من عشرين سنة… ويلقط.", "Father's radio. The batteries leaked away twenty years ago… and it's picking something up." } },
            { "homeradio.1", new[] { "«…ونختم حصاد الرياضة لعام سبعة وسبعين: الهلال بطل أول دوري ممتاز، والنصر وصيفه…»", "\"…and that was the sporting year of seventy-seven: al-Hilal, champions of the first Premier League, with an-Nasr second…\"" } },
            { "homeradio.2", new[] { "«…وتواصل المركبتان رحلتهما بعيد عن الأرض، وعلى كل وحدة أسطوانة فيها أصوات الناس بخمس وخمسين لغة. تنادي في الظلام… وتنتظر أحد يرد.»", "\"…and the two spacecraft travel on, away from the Earth. Each carries a record of human voices in fifty-five languages. It calls into the dark… and waits for someone to answer.\"" } },
            { "homeradio.3", new[] { "«ومن طلبات المستمعين، هالسامري:\nيا ذا الحمام اللي سجع بلحون… وش بك على عيني تبكيها»", "\"And by request, this samri:\nO dove, singing your songs… why do you make my eyes weep?\"" } },
            { "self.radio_song", new[] { "أمي كانت تنوّمني على هذي.", "My mother used to put me to sleep with that one." } },
            { "oldradio.1", new[] { "«…ومن المفقودات: بعير أوضح ضاع شرق الصمّان من أسبوع. من لقاه يبلّغ راعيه وله البشارة…»", "\"…lost: a white camel, strayed east of as-Summan a week ago. A reward to whoever finds it…\"" } },
            { "oldradio.2", new[] { "«…ومفقود: ولد عمره سبع سنين، عليه ثوب أبيض. آخر علمهم به على الخط…»", "\"…also lost: a boy, seven years old, in a white thobe. Last seen on the road…\"" } },
            { "oldradio.3", new[] { "«…اسمه نايف. ومن لقاه… (تشويش) …لا يخلّيه يرد.»", "\"…his name is Nayef. Whoever finds him… (static) …must not let him answer.\"" } },
            { "news.1.title", new[] { "جريدة «بريد البادية»، شوال ١٣٩٧", "Newspaper: Desert Post, October 1977" } },
            { "news.1.body", new[] { "«أصوات أهل الأرض في طريقها إلى النجوم»\nمركبتين طلعوا قبل أسابيع، على كل وحدة أسطوانة فيها سلام بخمس وخمسين لغة، والعربية منها.\n\n«الهلال بطل أول دوري ممتاز»\n\n«ضاع بعير أوضح شرق الصمّان. من لقاه فله البشارة.»\n\nوعلى الهامش بقلم رصاص، خط سعود:\n«حتى هم ينادون وينتظرون أحد يرد. عسى ما يرد عليهم اللي رد علينا.»", "\"VOICES OF THE EARTH ON THEIR WAY TO THE STARS\"\nTwo spacecraft left some weeks ago. Each carries a record with greetings in fifty-five languages, Arabic among them.\n\n\"AL-HILAL ARE CHAMPIONS OF THE FIRST PREMIER LEAGUE\"\n\n\"Lost: a white camel, east of as-Summan. A reward to the finder.\"\n\nIn the margin, in pencil, Saud's hand:\n\"They too are calling out and waiting for an answer. May what answered us never answer them.\"" } },
            { "news.2.title", new[] { "قصاصة جريدة، صفر ١٣٩٨", "Newspaper cutting, January 1978" } },
            { "news.2.body", new[] { "«هجرة لا ترد»\nوصل سوّاق سيارة الماء إلى هجرة الصمّة، طرف الصمّان، ولقى الأبواب مسدودة بالطين، ونادى وما رد عليه أحد. ولقوا على الخط ولد في السابعة، ما يتكلم.\n\n«لا ترد» تحتها خط أحمر.\nوالورقة مصفرّة من كثر ما انمسكت. ما فيه قصاصة ثانية: ما كتبوا عنها بعدها، وما دخلها أحد.", "\"THE VILLAGE THAT DOES NOT ANSWER\"\nThe driver of a water truck reached as-Summah, on the edge of as-Summan, and found the doors sealed with mud. He called, and nobody answered. A boy of seven was found on the road. He does not speak.\n\n\"Does not answer\" is underlined in red.\nThe paper has been handled until it is soft. There is no second cutting. Nothing more was ever printed, and nobody went in." } },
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

        public static void Restore(IEnumerable<string> ids)
        {
            Collected.Clear();
            if (ids != null) foreach (var id in ids) if (!string.IsNullOrEmpty(id) && !Collected.Contains(id)) Collected.Add(id);
        }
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
