// Direction for the Fallen Crowns style test: "The Mongol Empire" cold open (~80 s).
// Every beat is keyed to a narration word (cue times come from scenes/sample.json, built by sample/build.py).
// Boundaries and routes are schematic and approximate; the film says so on screen.
import * as fc from './fc.js';
const { C, F, W, H, clamp, seg, eo, LL, lerp } = fc;

// ---- geography of the story (lon, lat) ----
const ONON = [109, 48.9], ZHONGDU = [116.4, 39.9], LEGNICA = [16.16, 51.21], MOHI = [20.9, 47.95];
const CITIES = [['Otrar', 68.3, 42.85, 1], ['Bukhara', 64.42, 39.77, -1], ['Samarkand', 66.96, 39.65, 1], ['Urgench', 59.15, 42.33, -1]];
const RANGES = [
  [[84, 51], [90, 49], [96, 47.5]], [[70, 41.5], [78, 42], [86, 43], [92, 43]], [[73, 35], [80, 31.5], [86, 28.5], [92, 28.2], [96, 29]],
  [[68, 35], [72, 37], [75, 38]], [[59, 66], [59.5, 60], [59, 55], [58, 51.5]], [[40, 43.5], [44, 42.7], [48, 41.5]],
  [[19, 49.5], [23, 48.8], [25, 47.5], [25.5, 46], [23, 45.4]], [[6.5, 45.8], [10, 46.6], [13.5, 47.1]], [[97, 47.6], [101, 47.1]],
  [[46, 35], [50, 31], [54, 28.2]], [[120, 50], [121, 46], [119, 43]], [[106, 48.3], [110, 49.2]],
];
const TAIGA = [60, 55.5, 135, 64], GOBI = [[95, 44], [105, 45], [112, 44.2], [112, 41.2], [104, 40.6], [96, 41.6]];
const T1206 = [[88, 50], [96, 52], [106, 52.5], [116, 51], [120, 48], [117, 45], [111, 43], [103, 42.5], [96, 43.5], [90, 46]];
const T1215 = [[86, 50], [96, 52.5], [106, 53], [118, 52], [124, 49], [123, 44], [121, 40.5], [117, 38.5], [112, 38.5], [106, 39.5], [100, 41], [94, 42.5], [88, 45]];
const T1221 = [[51, 46], [56, 51], [68, 54.5], [84, 54.5], [100, 54], [118, 53], [127, 50], [126, 44], [122, 40], [118, 37.5], [112, 37.5], [106, 38], [100, 37.5], [90, 38], [80, 37], [72, 36], [66, 35], [60, 35.5], [54, 37.5], [51.5, 40.5]];
const T1260 = [[22, 48], [26, 52], [32, 56], [42, 59.5], [56, 60], [70, 57], [90, 56], [110, 55], [128, 54], [135, 48], [130, 42], [125, 39], [121, 34], [115, 32.5], [108, 32.5], [104, 30], [102, 26], [99, 24], [97, 28], [90, 29.5], [80, 32], [74, 34], [70, 30], [62, 27], [56, 26.5], [50, 29], [44, 31], [40, 35], [36, 37], [38, 40], [42, 42], [36, 45], [30, 45.6], [26, 46]];
const SPLITS = [
  [[42, 42.2], [48, 41.8], [53, 42.3], [56, 44], [62, 45], [70, 47], [80, 48.5], [88, 50]],
  [[56, 44], [60, 40.5], [63, 37.5], [66, 35.2], [70, 31.5]],
  [[88, 50], [90, 45], [92, 40], [90, 35], [88, 30]],
];
const KHANATES = [['Golden Horde', 48, 51.5], ['Chagatai Khanate', 75, 43.6], ['Ilkhanate', 52.5, 34], ['Yuan', 108, 40.5]];
const ROUTE_CHINA = [[109, 47.5], [111.5, 44], [113.8, 41.6], [ZHONGDU[0], ZHONGDU[1]]];
const ROUTE_WEST = [[101, 46.8], [92, 46.5], [82, 45], [72, 43.5], [68.3, 42.85], [65.5, 40.4], [61, 41.5], [55.5, 41.2]];
const ROUTE_RUS = [[49, 52.5], [42, 52], [36, 51], [30.5, 50.45]];
const ROUTE_POL = [[30.5, 50.45], [26, 51.3], [21.5, 51.4], [LEGNICA[0] + .6, LEGNICA[1]]];
const ROUTE_HUN = [[30.5, 50.45], [27, 49.2], [23.8, 48.5], [MOHI[0] + .5, MOHI[1] + .15]];
const ROUTE_BACK = [[20.5, 46.8], [22.5, 44.5], [26.5, 43.6], [30.5, 45], [36, 46.3], [44, 47.6], [48, 49]];

// ink plates (generated, then made transparent by plates/ink_alpha.py); a {dir, n} entry is a moving plate
// set=mix (default, decided 8 Dec): Antigravity stills everywhere, a Kling clip only on key moments (khan reveal, Legnica charge).
// set=agy: stills only. set=kling: the Kling test set.
const SET = new URLSearchParams(location.search).get('set') || 'mix';
const AGY = { kurultai: 'plates/agy/kurultai.png', khan: 'plates/agy/khan.png', archer: 'plates/agy/archer.png', city: 'plates/agy/city.png', legnica: 'plates/agy/legnica.png' };
const KLING = { kurultai: { dir: 'plates/kurultai', n: 121 }, khan: { dir: 'plates/khan', n: 121 }, archer: { dir: 'plates/archer', n: 121 }, city: 'plates/city.png', legnica: { dir: 'plates/legnica', n: 121 } };
export const PLATES = SET === 'kling' ? KLING : SET === 'agy' ? AGY : { ...AGY, khan: KLING.khan, legnica: KLING.legnica };

export function makeFilm(cues, dur, caps = []) {
  const T = k => { if (!(k in cues)) throw new Error('missing cue ' + k); return cues[k]; };
  const end = dur;
  const camKeys = [
    [0, ONON[0], ONON[1] - .5, 3.4], [T('kurultai'), ONON[0] - .6, ONON[1] - .3, 2.9],
    [T('ruled') - .2, 104, 49.2, 2.2], [T('siberia'), 102, 50.5, 1.55], [T('gobi') + 1.2, 104, 47.5, 1.5],
    [T('broken') - .4, 110, 44, 1.65], [T('china') + 1.6, 108, 44.5, 1.5],
    [T('west'), 96, 45, 1.25], [T('caspian') + .8, 72, 44.5, 1.05],
    [T('grandsons') - .6, 45, 49, 1.15], [T('poland') + .3, 30, 50, 1.6], [T('knights') - .2, 22, 49.6, 2.5], [T('lost') + 1.2, 21.5, 49.4, 2.65],
    [T('turned2') - .3, 30, 48, 1.55], [T('argue') + 1.2, 33, 48.5, 1.45],
    [T('largest') - .6, 72, 46, .47], [T('khanates') + 1.5, 72, 46, .48], [end, 72, 46, .5],
  ];
  const years = [[.6, '1206'], [T('broken'), '1215'], [T('cities'), '1221'], [T('grandsons'), '1241'], [T('turned2'), '1242'], [T('largest'), 'c. 1260'], [T('khanates'), '1260s']];
  const tTitle = T('story') - .4;

  // sound events for the mix: [t, kind]
  const EV = [[0, 'paper'], [T('genghis'), 'hit'], [T('broken'), 'march'], [T('west'), 'march'], [T('legnica'), 'hit'], [T('mohi'), 'hit'], [T('khanates'), 'crack'], [tTitle, 'paper']];

  function draw(g, t) {
    fc.camAt(camKeys, t);
    const open = eo(seg(t, 0, 2.6));
    fc.drawBase(g);
    // terrain symbols ink in during the opening
    fc.trees(g, TAIGA, 420, open * .9);
    fc.stipple(g, GOBI, 2600, open);
    fc.mountains(g, RANGES, open);

    // territories (each grows from its source, then the previous fades under the next)
    const fade = (a, b) => 1 - seg(t, a, b);
    fc.territory(g, T1206, eo(seg(t, T('genghis') - .2, T('genghis') + 2.2)), ONON, { alpha: fade(T('china'), T('china') + 1.2) });
    fc.territory(g, T1215, eo(seg(t, T('broken'), T('china') + 1.5)), ONON, { alpha: fade(T('caspian'), T('caspian') + 1.2), hatch: false });
    fc.territory(g, T1221, eo(seg(t, T('cities') - .3, T('caspian') + 1.2)), ONON, { alpha: fade(T('largest') + 1.5, T('largest') + 2.7), hatch: false });
    fc.territory(g, T1260, eo(seg(t, T('largest') - .3, T('largest') + 3)), ONON, {});

    // campaign arrows + the standards riding at their heads
    const ride = (route, a, b, fadeAt) => {
      const p = eo(seg(t, a, b)), al = 1 - seg(t, fadeAt, fadeAt + 1) * .6, head = fc.arrow(g, route, p, { alpha: al });
      if (head) fc.riders(g, route, p, t, { alpha: al * (1 - seg(t, b + .4, b + 2.2)) });
    };
    ride(ROUTE_CHINA, T('broken') - .1, T('china') + .6, T('west'));
    ride(ROUTE_WEST, T('west') - .2, T('caspian') + .4, T('grandsons'));
    ride(ROUTE_RUS, T('grandsons') - .3, T('poland') - .2, T('largest'));
    ride(ROUTE_POL, T('poland') - .3, T('hungary') + .1, T('largest'));
    ride(ROUTE_HUN, T('hungary') - .3, T('knights') + .4, T('largest'));
    fc.dashed(g, ROUTE_BACK, eo(seg(t, T('turned2') - .1, T('historians'))), { head: true, color: C.inkA(.85 * (1 - seg(t, T('largest'), T('largest') + 1) * .7)) });

    // khanate frontiers crack the empire apart
    SPLITS.forEach((s, i) => fc.dashed(g, s, eo(seg(t, T('khanates') - .3 + i * .35, T('khanates') + 1.4 + i * .35)), { color: C.ox, width: 3.2, dash: [3, 7], smooth: false }));
    KHANATES.forEach(([n, lo, la], i) => fc.placeLabel(g, n.toUpperCase(), lo, la, eo(seg(t, T('khanates') + .5 + i * .35, T('khanates') + 1.3 + i * .35)) * (1 - seg(t, tTitle, tTitle + .6)), { size: 25, ls: 4, fill: C.ox, weight: 700 }));

    // marks + labels
    fc.ring(g, ...ONON, seg(t, T('onon') - .2, T('onon') + 1), 30);
    const lab = (s, lo, la, a, b, o = {}) => fc.placeLabel(g, s, lo, la, eo(seg(t, a, a + .7)) * (1 - seg(t, b, b + .6)), o);
    lab('MONGOLIA', ONON[0] - 3.5, ONON[1] + 2.6, .8, T('ruled'), { size: 34, ls: 14, fill: C.inkA(.7) });
    lab('Onon River', ONON[0] + 2.4, ONON[1] + 1.6, T('onon'), T('ruled'), { family: F.fell, italic: true, size: 30 });
    lab('THE KURULTAI', ONON[0], ONON[1] - 2.3, T('kurultai'), T('ruled'), { size: 24, ls: 6, fill: C.ox, weight: 700 });
    lab('THE MONGOLIAN STEPPE', 101.5, 47.3, T('ruled'), T('west'), { size: 28, ls: 9 });
    lab('forests of Siberia', 100, 58.6, T('siberia') - .2, T('west'), { family: F.fell, italic: true, size: 32 });
    lab('Gobi Desert', 104, 42.6, T('gobi') - .2, T('west'), { family: F.fell, italic: true, size: 32 });
    lab('JIN EMPIRE', 114.5, 37, T('china'), T('west'), { size: 26, ls: 6 });
    lab('northern China', 114.5, 36, T('china') + .2, T('west'), { family: F.fell, italic: true, size: 24 });
    fc.city(g, ...ZHONGDU, 'Zhongdu · 1215', eo(seg(t, T('china') + .2, T('china') + .9)) * (1 - seg(t, T('west'), T('west') + .6)), { size: 28 });
    CITIES.forEach(([n, lo, la, side], i) => fc.city(g, lo, la, n, eo(seg(t, T('cities') + i * .3, T('cities') + .6 + i * .3)) * (1 - seg(t, T('grandsons'), T('grandsons') + .6)), { side, size: 28 }));
    lab('CENTRAL ASIA', 69, 46.5, T('cities') - .3, T('grandsons'), { size: 26, ls: 8 });
    lab('Caspian Sea', 50.8, 42.2, T('caspian') - .2, T('largest'), { family: F.fell, italic: true, size: 30, fill: C.inkA(.85) });
    lab('POLAND', 19.5, 53.3, T('poland'), T('largest'), { size: 30, ls: 8 });
    lab('HUNGARY', 19.6, 46.6, T('hungary'), T('largest'), { size: 30, ls: 8 });
    lab('Kiev, 1240', 30.5, 49.2, T('poland') - .2, T('knights'), { family: F.fell, italic: true, size: 28 });
    fc.swords(g, ...LEGNICA, seg(t, T('legnica') - .1, T('legnica') + 1.2) * (1 - seg(t, T('largest'), T('largest') + .6)), 'Legnica · 9 April 1241');
    fc.swords(g, ...MOHI, seg(t, T('mohi') - .1, T('mohi') + 1.2) * (1 - seg(t, T('largest'), T('largest') + .6)), 'Mohi · 11 April 1241');
    lab('withdrawal, 1242', 31, 43.6, T('turned2') + .8, T('largest'), { family: F.fell, italic: true, size: 26 });
    lab('THE GREATEST CONNECTED LAND EMPIRE IN HISTORY', 76, 63.2, T('largest') + .5, tTitle, { size: 26, ls: 5, weight: 700 });
  }

  // character plates over a parchment wash; captions sit in the plate's empty side
  // character plates. full: over a parchment wash, map steps back; otherwise the figure rides over the live map
  const BEATS = [
    { name: 'kurultai', a: T('kurultai') - .5, b: T('temujin') - .7, full: true, fps: 15, y: H / 2 + 90, from: [.5, .25], push: .06 },
    { name: 'khan', a: T('temujin') - .7, b: T('ruled') + .5, full: true, fps: 18, x: W / 2 + 60, from: [.72, .3], push: .05 },
    { name: 'archer', a: T('broken') - .6, b: T('west') + 1.4, full: false, w: 760, glide: [W * .15, W * .62], y: H * .7, from: [.55, .45], push: 0, loop: true, bob: 1 },
    { name: 'city', a: T('cities') + .9, b: T('caspian') + 1.2, full: true, from: [.65, .5], push: .06 },
    { name: 'legnica', a: T('knights') - .3, b: T('lost') + 1.4, full: true, fps: 18, from: [.35, .6], push: .05 },
  ];
  const upOf = (k, t) => eo(seg(t, k.a, k.a + 1.1)) * (1 - seg(t, k.b, k.b + .9));
  const plateUp = t => Math.max(0, ...BEATS.filter(k => k.full).map(k => upOf(k, t)));
  function plates(g, t) {
    fc.wash(g, plateUp(t));
    for (const k of BEATS) {
      const up = upOf(k, t); if (up <= 0) continue;
      const x = k.glide ? lerp(k.glide[0], k.glide[1], seg(t, k.a, k.b + .9)) : (k.x ?? W / 2);
      fc.plate(g, k.name, t, { x, y: (k.y ?? H / 2) - (k.bob ? Math.abs(Math.sin(t * 7.5)) * 14 : 0), w: k.w ?? W, p: eo(seg(t, k.a, k.a + 1.6)), alpha: 1 - seg(t, k.b, k.b + .9), t0: k.a, life: k.b - k.a + 1, push: k.push, from: k.from, fps: k.fps ?? 24, loop: !!k.loop });
    }
    // captions in each full plate's empty space
    const kh = BEATS[1], cap = (s, x, y, k, end, o) => fc.label(g, s, x, y, { align: 'center', alpha: eo(seg(t, k, k + .7)) * (1 - seg(t, end, end + .6)), ...o });
    cap('THE KURULTAI · 1206', 470, 150, T('kurultai'), BEATS[0].b, { size: 44, weight: 700, ls: 10 });
    cap('a great council of the steppe clans, on the Onon River', 470, 200, T('kurultai') + .6, BEATS[0].b, { size: 26, family: F.fell, italic: true });
    cap('TEMÜJIN', 470, 470, T('temujin'), kh.b, { size: 64, weight: 700, ls: 10 });
    g.save(); g.globalAlpha = eo(seg(t, T('genghis') - .2, T('genghis') + .6)) * (1 - seg(t, kh.b, kh.b + .6)); g.fillStyle = C.ox; g.fillRect(300, 500, 340 * eo(seg(t, T('genghis') - .2, T('genghis') + .8)), 2.5); g.restore();
    cap('GENGHIS KHAN', 470, 560, T('genghis'), kh.b, { size: 46, weight: 700, ls: 7, fill: C.ox });
    cap('proclaimed at the kurultai, 1206', 470, 612, T('genghis') + .6, kh.b, { size: 30, family: F.fell, italic: true });
    const ci = BEATS[3]; cap('THE CITIES OF THE SILK ROAD', 520, 220, ci.a + .4, ci.b, { size: 40, weight: 700, ls: 8 });
    cap('Otrar · Bukhara · Samarkand · Urgench, 1219 – 1221', 520, 272, ci.a + 1, ci.b, { size: 30, family: F.fell, italic: true });
    const le = BEATS[4]; cap('LEGNICA · 9 APRIL 1241', W / 2, 150, T('legnica') - .2, le.b, { size: 44, weight: 700, ls: 8 });
    cap('MOHI · 11 APRIL 1241', W / 2, 212, T('mohi') - .2, le.b, { size: 36, weight: 700, ls: 7, fill: C.ox });
    cap('two battles, two days apart', W / 2, 262, T('lost'), le.b, { size: 30, family: F.fell, italic: true });
  }

  // opening veil: bare parchment that the map inks through
  function veil(g, t) { const a = 1 - eo(seg(t, .1, 2.2)); if (a > 0) { g.fillStyle = `rgba(232,217,181,${a.toFixed(3)})`; g.fillRect(0, 0, W, H); } }

  // ---- end card: "This is the story of how." The map sinks under a parchment veil; the title is engraved.
  function title(g, t) {
    const p = seg(t, tTitle, tTitle + 1.6); if (p <= 0) return;
    g.fillStyle = `rgba(232,217,181,${(.82 * eo(p)).toFixed(3)})`; g.fillRect(0, 0, W, H);
    const a = eo(seg(t, tTitle + .5, tTitle + 1.8));
    fc.crown(g, W / 2, 330, 1.25 * (0.94 + .06 * a), a, seg(t, tTitle + 1.6, tTitle + 2.6));
    fc.label(g, 'THE MONGOL EMPIRE', W / 2, 540, { size: 104, align: 'center', weight: 700, ls: 14 * a + 4, alpha: a });
    g.save(); g.globalAlpha = a; g.strokeStyle = C.ox; g.lineWidth = 2.5; const rw = 520 * eo(seg(t, tTitle + 1, tTitle + 2.2)); g.beginPath(); g.moveTo(W / 2 - rw, 590); g.lineTo(W / 2 + rw, 590); g.stroke(); g.restore();
    fc.label(g, 'the rise and fracture of the steppe empire, 1206 – 1368', W / 2, 650, { size: 36, family: F.fell, italic: true, align: 'center', alpha: eo(seg(t, tTitle + 1.3, tTitle + 2.3)) });
    fc.label(g, 'FALLEN CROWNS', W / 2, 860, { size: 26, align: 'center', ls: 12, fill: C.ox, weight: 700, alpha: eo(seg(t, tTitle + 1.8, tTitle + 2.8)) });
  }

  function hud(g, t) {
    const a = eo(seg(t, 1.2, 2.6)) * (1 - seg(t, tTitle, tTitle + .8));
    fc.cartouche(g, years, t, a * (1 - plateUp(t)));
    fc.compass(g, t, a * .9 * (1 - plateUp(t)));
    fc.label(g, 'Boundaries and routes approximate · coastlines: Natural Earth', W - 70, H - 30, { size: 17, family: F.fell, italic: true, align: 'right', alpha: a * .7 * (1 - plateUp(t)) });
  }
  // burned-in captions: IM Fell English on a soft parchment band, bottom centre between the cartouche and the compass
  function captions(g, t) {
    const c = caps.find(([a, b]) => t >= a - .05 && t < b); if (!c || t > tTitle + .4) return;
    const [a, b, s] = c, al = Math.min(seg(t, a - .05, a + .12), 1 - seg(t, b - .12, b));
    g.save(); g.font = 'italic 400 42px "IM Fell English"'; const w = g.measureText(s).width; g.restore();
    const y = 1000, x0 = W / 2 - w / 2 - 34, bw = w + 68;
    const band = g.createLinearGradient(x0, 0, x0 + bw, 0);
    band.addColorStop(0, 'rgba(234,219,184,0)'); band.addColorStop(.12, 'rgba(234,219,184,.9)'); band.addColorStop(.88, 'rgba(234,219,184,.9)'); band.addColorStop(1, 'rgba(234,219,184,0)');
    g.save(); g.globalAlpha = al; g.fillStyle = band; g.fillRect(x0, y - 44, bw, 62); g.restore();
    fc.label(g, s, W / 2, y, { size: 42, family: F.fell, italic: true, align: 'center', alpha: al, fill: C.ink });
  }
  return { draw: (g, t) => { draw(g, t); plates(g, t); veil(g, t); }, title, hud, captions, EV };
}
