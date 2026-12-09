// Mark2Market "Isometric Dossier" palette: the iso world printed in the Halftone Dossier's inks (README.md "Inks").
// One meaning per hue for the whole channel. The iso hue NAMES are unchanged (designs use them); only the inks behind
// them moved to the Dossier set:
//   hero    -> Dossier yellow  (the subject, "this one"; reserved)
//   compute -> navy, solid       (chips, data centres, cloud, power: the darkest solid in the world)
//   model   -> navy 30 % tint    (AI models, labs, software, apps: light slate)
//   kept    -> Dossier green   (money kept or received; green stays rare: money/up only)
//   cost    -> navy 60 % tint    (money paid out: mid navy-grey, between compute and model)
//   loss    -> Dossier red     (below zero only, always hatched)
//   stone   -> pale cream      (context, other players, people, neutral structure)
// Every low-saturation colour that reaches the engine (greys, off-whites used by props) is re-inked as a navy-on-paper
// duotone by `printInk` (engine.js rgb()), so nothing cool-grey survives on the warm paper.
// The HERO hue can be changed per video in videos/<id>/iso.json {"hero": "#..."}.
import { tri, mix, hex, PAL } from './engine.js';

// Channel design overrides from the dashboard (channels/mark2market/brand/design.json -> design.gen.json, written by
// pipeline/design.py). Missing file or no overrides: the inks below stay as they are.
const DESIGN = await fetch(new URL('./design.gen.json', import.meta.url)).then(r => r.ok ? r.json() : {}).catch(() => ({}));
const OVR = (DESIGN && DESIGN.palette) || {};

// Dossier inks (dossier/engine.js C), copied so dossier/ stays untouched. NO COBALT: the owner dropped the Dossier's
// cobalt blue from the hybrid (9 Dec 2026); shadows, vignettes and compute use navy instead.
export const C = {
  paper: '#f0e6cf', card: '#f8f1de', navy: '#14213d', yellow: '#f4b626',
  red: '#d5342a', green: '#1f9467', cream: '#fbf4e2', graphite: '#2b2f40', pale: '#d9cfb4',
};
for (const k of Object.keys(C)) if (/^#[0-9a-f]{6}$/i.test(OVR[k] || '')) C[k] = OVR[k];
if (OVR.navy) PAL.ink = OVR.navy; if (OVR.paper) PAL.bg = OVR.paper; if (OVR.card) PAL.paper = OVR.card;
export const BG = C.paper, INK = C.navy, PAPER = C.card;
export const HALO = OVR.paper ? `rgba(${[1, 3, 5].map(i => parseInt(C.paper.slice(i, i + 2), 16)).join(',')},.94)` : 'rgba(240,230,207,.94)';
export const NIGHT = C.navy, NIGHT_DOT = '#33466f';
export const HUE = {
  hero: C.yellow,       // the subject of the video / "this one" (reserved: nothing else is yellow)
  kept: C.green,        // money kept or received: revenue, profit, gross margin, cash
  cost: '#5f6680',      // navy 60 % tint: money paid out: cost, burn, spend, capex
  loss: C.red,          // below zero only (losses, negative margins), always with hatching
  compute: '#1d2c52',   // navy (a touch lifted so faces still shade): chips, data centres, cloud, power
  model: '#aeb5c8',     // navy 30 % tint: AI models, labs, software, apps
  stone: '#d9cfb4',     // pale cream: context, other players, neutral structure, people
};
for (const k of ['cost', 'compute', 'model', 'stone']) if (/^#[0-9a-f]{6}$/i.test(OVR['hue_' + k] || '')) HUE[k] = OVR['hue_' + k];
const DEF_HERO = new Set(['#e5a93b', '#f4b626']);   // the old iso amber (prep.py default) maps to Dossier yellow
export function setHero(c) { if (c && /^#[0-9a-f]{6}$/i.test(c) && !DEF_HERO.has(c.toLowerCase())) HUE.hero = c; }
export const T3 = c => tri(HUE[c] || c, .22, .26);              // three tones of a hue name or #hex
export const pale = (c, f = .74) => hex(mix(HUE[c] || c, C.cream, f));
export const dark = (c, f = .35) => hex(mix(HUE[c] || c, INK, f));
// semantic hue of a label (chart bars, stat blocks): null when the words carry no meaning
export function hueOf(str) {
  const s = String(str || '').toLowerCase();
  if (/\bloss|negative|wiped|lost|deficit|−|minus/.test(s)) return 'loss';
  if (/burn|cost|spend|capex|capital spending|expense|liabilit|paid out|bill|commitment/.test(s)) return 'cost';
  if (/revenue|profit|margin|cash|kept|income|sales|earn|paid|raised|round|arr|annuali/.test(s)) return 'kept';
  if (/compute|chip|gpu|data cent|cloud|infrastructure|inference/.test(s)) return 'compute';
  if (/model|lab|\bai\b|software|app/.test(s)) return 'model';
  return null;
}
