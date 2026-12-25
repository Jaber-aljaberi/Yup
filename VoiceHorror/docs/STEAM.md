# رفع اللعبة على Steam

## البناء
1. `Tools > VoiceHorror > Build All Scenes`
2. `Tools > VoiceHorror > Build for Steam > Full game (Windows)` ثم `Demo (Windows)`
3. الناتج في `Builds/steam/full` و`Builds/steam/demo`. الديمو له اسم وحفظ مستقل، ويوقف بعد ما ترتاح البيوت الثلاث.

نفس الشي بدون فتح المحرر: `Unity -batchmode -nographics -quit -projectPath . -buildTarget Win64 -executeMethod VoiceHorror.EditorTools.SteamBuild.Full` (أو `Demo`).

## الرفع
1. ثبّت `steamcmd`، وحط AppID وDepotID حقك في `tools/steam/app_build_full.vdf` و`app_build_demo.vdf`.
2. `tools\steam\upload.bat full اسم_حسابك`. كلمة السر يسألك عنها Steam نفسه، لا تكتبها في ملف.
3. الرفع ما ينشر شي: تختار النسخة من Steamworks بنفسك، وجربها على فرع خاص أول.

## باقي ما انربط (يحتاج AppID)
- **إنجازات Steam:** الـ15 إنجاز شغّالة داخل اللعبة وتنحفظ محليًا. `Marks.Earned` ينطلق مع كل إنجاز، وفيه ينربط Steamworks. المعرّفات في `Marks.All`.
- **الحفظ السحابي:** Auto-Cloud في Steamworks على مجلد `Al-Dahl/Al-Dahl/VoiceHorror` داخل `LocalLow`، للملفات `save.json` و`chapter_*.json` و`marks.json`. **لا ترفع** `calibration.json` ولا `references` (بصمة الصوت: وعدنا اللاعب إنها ما تطلع من جهازه).

## مواد المتجر (`store/`)
- `capsules/` كل المقاسات، وتنعاد بـ`node store/src/make_capsules.js`
- `screenshots/` و`trailer.mp4` من اللعبة نفسها وهي تنلعب (لعبها لاعب آلي، والواجهة إنجليزية)
- `store_page_ar.md` و`store_page_en.md` و`ai_and_content_survey.md` و`launch_plan.md`
