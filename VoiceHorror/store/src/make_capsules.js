// node store/src/make_capsules.js  -> store/capsules/*.png  (needs playwright; key pictures are renders of the game's last room)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const here = __dirname, out = path.join(here, '..', 'capsules'), fonts = path.join(here, '../../Assets/_Project/Resources/Fonts');
const b64 = f => fs.readFileSync(f).toString('base64');
// name, width, height, picture, logo size as share of height, logo box [left%, top%, width%, height%]
const all = [
  ['header_capsule', 920, 430, 'header', .43, [3, 0, 52, 100]],
  ['small_capsule', 462, 174, 'small', .56, [2, 0, 54, 100]],
  ['main_capsule', 1232, 706, 'main', .38, [3, 4, 52, 90]],
  ['vertical_capsule', 748, 896, 'vert', .27, [0, 4, 100, 36]],
  ['library_capsule', 600, 900, 'lib', .24, [0, 4, 100, 36]],
  ['library_header', 920, 430, 'header', .43, [3, 0, 52, 100]],
  ['library_hero', 3840, 1240, 'hero', 0, null],          // no words allowed on this one
  ['library_logo', 1280, 720, null, .52, [0, 0, 100, 100]], // see-through
  ['community_icon', 184, 184, 'icon', 0, null],
  ['shortcut_icon_256', 256, 256, 'icon', 0, null],
];
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  for (const [name, w, h, pic, size, box] of all) {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    const px = h * size;
    await p.setContent(`<style>
      @font-face{font-family:V;font-weight:700;src:url(data:font/ttf;base64,${b64(path.join(fonts, 'Vazirmatn-Bold.ttf'))})}
      *{margin:0}body{width:${w}px;height:${h}px;overflow:hidden;position:relative;font-family:V;font-weight:700}
      .p{position:absolute;inset:0;${pic ? `background:url(data:image/jpeg;base64,${b64(path.join(here, pic + '.jpg'))}) center ${pic === 'icon' ? '70%/135%' : '/cover'};` : ''}filter:contrast(1.08) brightness(1.12)}
      .l{position:absolute;display:flex;flex-direction:column;align-items:center;justify-content:center;${box ? `left:${box[0]}%;top:${box[1]}%;width:${box[2]}%;height:${box[3]}%` : ''}}
      .a{font-size:${px}px;line-height:1.12;color:#f6ead2;filter:drop-shadow(0 0 ${px * .10}px rgba(255,60,20,.75)) drop-shadow(0 ${px * .02}px ${px * .03}px #000)}
      .e{font-size:${px * .27}px;letter-spacing:.30em;margin-right:-.30em;line-height:1.3;color:#f2b35e;text-shadow:0 0 ${px * .06}px #000,0 ${px * .012}px ${px * .02}px #000}
    </style>${pic ? '<div class=p></div>' : ''}${box ? '<div class=l><div class=a dir=rtl>الدحل</div><div class=e>AD-DAHL</div></div>' : ''}`);
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(out, name + '.png'), omitBackground: !pic });
    await p.close();
  }
  await b.close();
})();
