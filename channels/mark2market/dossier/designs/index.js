// Hand-designed key scenes, keyed by scene id (channels/mark2market/videos/<id>/scenes/chNN.json "id"). See DESIGN-API.md.
import origins from './origins.js';
import machine from './machine.js';
import crisis from './crisis.js';
import plots from './plots.js';
export const DESIGNS = { ...plots, ...origins, ...machine, ...crisis };
export { loadMedia, mediaDesigns } from './media.js';   // photo / clipping / post scenes from media/*.json
