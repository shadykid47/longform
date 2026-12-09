// Hand-designed scenes for the iso renderer, keyed by scene id (channels/mark2market/videos/<id>/scenes/chNN.json "id").
// See ../DESIGN-API.md. A design returns the same act spec as a generic renderer; {span: n} covers n consecutive scenes.
// Scene ids (ch01_s000 ...) repeat across videos, so every video's designs are wrapped with only(video, ...): a design
// for another video returns null and the generic renderer takes the scene.
const only = (video, mod) => {
  const out = {};
  for (const [id, f] of Object.entries(mod)) out[id] = (K, i, s) => (K.meta.video === video ? f(K, i, s) : null);
  return out;
};
const add = (video, mod) => {
  for (const [id, f] of Object.entries(only(video, mod))) {
    const prev = DESIGNS[id];
    DESIGNS[id] = prev ? (K, i, s) => f(K, i, s) ?? prev(K, i, s) : f;   // same id in two videos: each answers for its own
  }
};
export const DESIGNS = {};

import example from './example.js';
import openAiStartups from './open.js';        // ai-startups ch01 cold open (also gated inside the file)
import m2mStack from './stack.js';             // ai-startups ch04 tower world + $20 app
import m2mStories from './stories.js';         // ai-startups ch05/ch06/ch09 company stories
import m2mNumbers from './numbers.js';         // ai-startups scale reveals and bespoke charts
import m2mCh10 from './ai-startups-ch10.js';   // ai-startups ch10 who pays + scenarios (sync rework, 9 Dec 2026)
for (const m of [example, openAiStartups, m2mStack, m2mStories, m2mNumbers, m2mCh10]) add('ai-startups', m);

// nvidia-doc (re-render in the Isometric Dossier look, 9 Dec 2026)
import nvOpen from './nvidia-open.js';         // ch01 cold open
import nvA from './nvidia-a.js';               // ch02-ch03
import nvB from './nvidia-b.js';               // ch04-ch05
import nvC from './nvidia-c.js';               // ch06-ch07
import nvD from './nvidia-d.js';               // ch08-ch09
for (const m of [nvOpen, nvA, nvB, nvC, nvD]) add('nvidia-doc', m);
