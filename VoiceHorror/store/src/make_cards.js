// node store/src/make_cards.js OUTDIR  -> the trailer's words, one 1920x1080 picture each
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const out = process.argv[2] || 'cards', fonts = path.join(__dirname, '../../Assets/_Project/Resources/Fonts');
const b64 = f => fs.readFileSync(f).toString('base64');
const cards = [
  ['شتاء 1977. هجرة كاملة اختفت في ليلة.', 'Winter, 1977. A whole village vanished in one night.'],
  ['هذي اللعبة تسمع صوتك الحقيقي.', 'This game hears your real voice.'],
  ['اهمس… وتعدّي.', 'Whisper, and you pass.'],
  ['غنّ لهم… ويهدون.', 'Sing, and they rest.'],
  ['وإذا ناداك باسمك…', 'And when it calls your name…'],
  ['لا ترد.', 'DO NOT ANSWER.'],
];
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const css = `<style>@font-face{font-family:V;font-weight:700;src:url(data:font/ttf;base64,${b64(path.join(fonts, 'Vazirmatn-Bold.ttf'))})}
   @font-face{font-family:V;font-weight:400;src:url(data:font/ttf;base64,${b64(path.join(fonts, 'Vazirmatn-Regular.ttf'))})}
   *{margin:0}body{width:1920px;height:1080px;background:#050302;font-family:V;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#f6ead2;overflow:hidden}
   .a{font-size:92px;font-weight:700;line-height:1.5}.e{font-size:46px;color:#d99a4e;margin-top:14px}
   .end{box-sizing:border-box;padding-right:640px;background:linear-gradient(#0006,#000a),url(data:image/jpeg;base64,${b64(path.join(__dirname, 'main.jpg'))}) center/cover}
   .n{font-size:300px;font-weight:700;line-height:1.1;filter:drop-shadow(0 0 34px rgba(255,60,20,.8))}.x{font-size:78px;letter-spacing:.3em;margin-right:-.3em;color:#f2b35e;font-weight:700}.m{font-size:36px;margin-top:60px;color:#e9dcc3;text-shadow:0 0 12px #000}</style>`;
  const shot = async (html, name) => { await p.setContent(css + html); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: path.join(out, name) }); };
  for (let i = 0; i < cards.length; i++) await shot(`<div class=a dir=rtl>${cards[i][0]}</div><div class=e>${cards[i][1]}</div>`, `c${i + 1}.png`);
  await shot(`<body class=end><div class=n dir=rtl>الدحل</div><div class=x>AD-DAHL</div><div class=m dir=rtl>الميكروفون إلزامي &nbsp;·&nbsp; <span dir=ltr>Microphone required</span></div></body>`, 'end.png');
  await b.close();
})();
