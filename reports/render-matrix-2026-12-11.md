# Render matrix, 2026-12-11 15:30

Time per style per node (latest run of each). Stages from the build trace; total = job wall time on the node (sync excluded). Cost: RunPod rate x run time; GCP trial credit and the server count as 0.

| node | ok / run | total render time | cost |
|---|---|---|---|
| lf-render-1 | 27 / 37 | 345.4m | $0.00 |
| runpod | 70 / 71 | 666.1m | $3.11 |

| style | lf-render-1 total | lf-render-1 render (fps) | lf-render-1 tts+asr | lf-render-1 sync | runpod total | runpod render (fps) | runpod tts+asr | runpod sync | faster | status |
|---|---|---|---|---|---|---|---|---|---|---|
| archive-lighttable |  |  |  |  | 10.5m | – (4.4) | 0s | 87s | runpod | ok |
| art-deco | 4.4m ✗ | – | 0s | 63s | 7.5m | – (37.9) | 0s | 50s | runpod | FAIL: lf-render-1 |
| ascii-crt |  |  |  |  | 8.9m | – (6.9) | 0s | 45s | runpod | ok |
| assembly-line-diagram | 11.7m | – (2.7) | 0s | 89s |  |  |  |  | lf-render-1 | ok |
| backrooms |  |  |  |  | 10.3m | – (5.0) | 0s | 56s | runpod | ok |
| bauhaus-shapes | 3.6m | – (36.3) | 0s | 68s |  |  |  |  | lf-render-1 | ok |
| blueprint |  |  |  |  | 10.6m | – (6.4) | 0s | 48s | runpod | ok |
| brick-toy |  |  |  |  | 4.5m | – (34.1) | 0s | 56s | runpod | ok |
| briefing-board | 230.4m ✗ | – | 0s | 60s | 11.2m | – (12.8) | 0s | 5.4m | runpod | FAIL: lf-render-1 |
| caption-news | 1.7m ✗ | – | 0s | 66s | 10.9m | – (9.5) | 0s | 3.3m | runpod | FAIL: lf-render-1 |
| cel-anime-80s |  |  |  |  | 8.8m | – (5.5) | 0s | 44s | runpod | ok |
| chalkboard |  |  |  |  | 8.6m | – (8.6) | 0s | 42s | runpod | ok |
| circuit-board | 17.5m ✗ | – | 0s | 62s | 8.1m | – (16.2) | 0s | 43s | runpod | FAIL: lf-render-1 |
| city-symphony | 14.6m | – | 0s | 82s |  |  |  |  | lf-render-1 | ok |
| colored-pencil |  |  |  |  | 11.3m | – (4.4) | 0s | 60s | runpod | ok |
| comic-history | 80s ✗ | – | 0s | 62s |  |  |  |  | – | FAIL: lf-render-1 |
| countdown | 6.9m | – (18.8) | 0s | 66s |  |  |  |  | lf-render-1 | ok |
| crayon-book |  |  |  |  | 6.7m | – (13.3) | 0s | 68s | runpod | ok |
| crayon-world |  |  |  |  | 30.5m | – (2.7) | 0s | 2.9m | runpod | ok |
| dark-documentary |  |  |  |  | 7.6m | – (8.2) | 0s | 90s | runpod | ok |
| dark-keynote | 21.3m | – (1.0) | 0s | 2.6m |  |  |  |  | lf-render-1 | ok |
| data-physical |  |  |  |  | 6.4m | – (7.5) | 0s | 43s | runpod | ok |
| dataviz | 7.4m | – (4.1) | 0s | 78s |  |  |  |  | lf-render-1 | ok |
| desktop-flythrough |  |  |  |  | 8.2m | – (9.1) | 0s | 43s | runpod | ok |
| double-exposure | 13.3m | – (2.9) | 0s | 88s |  |  |  |  | lf-render-1 | ok |
| engraving | 50.1m | – (0.4) | 0s | 83s |  |  |  |  | lf-render-1 | ok |
| firefly-pointillism | 7.0m | – | 0s | 76s |  |  |  |  | lf-render-1 | ok |
| flat-space-explainer | 3.0m | – (26.6) | 0s | 67s |  |  |  |  | lf-render-1 | ok |
| flow-field |  |  |  |  | 34.5m | – (1.7) | 0s | 87s | runpod | ok |
| game-show | 8.2m | – | 0s | 78s |  |  |  |  | lf-render-1 | ok |
| gilded-illumination | 72.0m | – (1.4) | 0s | 73s |  |  |  |  | lf-render-1 | ok |
| glass-product |  |  |  |  | 2.9m | – (15.1) | 0s | 40s | runpod | ok |
| halftone-dossier | 11.2m | – | 0s | 83s |  |  |  |  | lf-render-1 | ok |
| hardcore-info |  |  |  |  | 4.1m | – (14.2) | 0s | 40s | runpod | ok |
| hd-2d |  |  |  |  | 10.4m | – (36.7) | 0s | 44s | runpod | ok |
| hologram-hud | 9.3m | – (2.3) | 0s | 80s |  |  |  |  | lf-render-1 | ok |
| impasto |  |  |  |  | 7.4m | – (5.1) | 0s | 50s | runpod | ok |
| ink-wash |  |  |  |  | 5.0m | – (15.6) | 0s | 61s | runpod | ok |
| instruction-manual | 12.2m | – (5.0) | 0s | 73s |  |  |  |  | lf-render-1 | ok |
| ipad-sketch | 10.5m | – (6.2) | 0s | 72s |  |  |  |  | lf-render-1 | ok |
| iso-infographic | 9.3m | – (3.4) | 0s | 74s |  |  |  |  | lf-render-1 | ok |
| isometric-picture-book | 7.5m | – (14.0) | 0s | 75s |  |  |  |  | lf-render-1 | ok |
| kino-montage | 2.6m ✗ | – | 0s | 1.6m | 14.7m | – (7.2) | 0s | 87s | runpod | FAIL: lf-render-1 |
| lidar-survey |  |  |  |  | 14.6m | – (5.1) | 0s | 66s | runpod | ok |
| living-screencast | 6.2m | – (11.5) | 0s | 72s |  |  |  |  | lf-render-1 | ok |
| lowpoly-island |  |  |  |  | 6.3m | – (9.3) | 0s | 71s | runpod | ok |
| manga-panels | 86s ✗ | – | 0s | 61s | 8.2m | – (14.4) | 0s | 2.3m | runpod | FAIL: lf-render-1 |
| map-explainer |  |  |  |  | 15.2m | – (13.7) | 0s | 1.6m | runpod | ok |
| marker-paper | 3.4m | – (15.8) | 0s | 68s |  |  |  |  | lf-render-1 | ok |
| memphis-diorama |  |  |  |  | 7.7m | – (10.1) | 0s | 72s | runpod | ok |
| microgame |  |  |  |  | 7.0m | – (20.5) | 0s | 2.7m | runpod | ok |
| microscope | 7.8m | – (7.1) | 0s | 2.1m |  |  |  |  | lf-render-1 | ok |
| midcentury-toon | 6.9m | – (4.0) | 0s | 84s |  |  |  |  | lf-render-1 | ok |
| neon-tubes |  |  |  |  | 9.2m | – (6.4) | 0s | 1.8m | runpod | ok |
| news-package | 5.2m | – (12.9) | 0s | 72s |  |  |  |  | lf-render-1 | ok |
| newsreel | 11.0m | – (9.9) | 0s | 3.8m |  |  |  |  | lf-render-1 | ok |
| one-bit-dither |  |  |  |  | 8.5m | – (12.8) | 0s | 59s | runpod | ok |
| one-line | 11.1m | – (2.3) | 0s | 66s |  |  |  |  | lf-render-1 | ok |
| oscilloscope-math |  |  |  |  | 22.0m | – | 0s | 40s | runpod | ok |
| paper-lantern |  |  |  |  | 6.7m | – (8.5) | 0s | 40s | runpod | ok |
| paper-popup |  |  |  |  | 8.3m ✗ | – | 0s | 36s | – | FAIL: runpod |
| papercut-red |  |  |  |  | 7.3m | – (7.8) | 0s | 89s | runpod | ok |
| pen-plotter |  |  |  |  | 11.5m | – (5.5) | 0s | 46s | runpod | ok |
| pictogram-motion |  |  |  |  | 4.7m | – (11.3) | 0s | 39s | runpod | ok |
| pip-simulation |  |  |  |  | 5.3m | – (10.5) | 0s | 43s | runpod | ok |
| pixel-rpg |  |  |  |  | 2.0m | – (62.3) | 0s | 39s | runpod | ok |
| pop-art |  |  |  |  | 8.1m | – (6.2) | 0s | 45s | runpod | ok |
| precise-mechanism |  |  |  |  | 5.2m | – (10.2) | 0s | 43s | runpod | ok |
| printed-long-take |  |  |  |  | 14.8m | – (5.9) | 0s | 64s | runpod | ok |
| risograph |  |  |  |  | 9.1m | – (6.2) | 0s | 77s | runpod | ok |
| rubber-hose |  |  |  |  | 8.2m | – (8.5) | 0s | 41s | runpod | ok |
| satellite-briefing |  |  |  |  | 48.3m | – (6.1) | 0s | 1.9m | runpod | ok |
| scifi-toon |  |  |  |  | 5.4m | – (16.2) | 0s | 50s | runpod | ok |
| scratch-film |  |  |  |  | 14.5m | – (4.7) | 0s | 52s | runpod | ok |
| security-xray |  |  |  |  | 8.8m | – (7.3) | 0s | 51s | runpod | ok |
| shadow-puppet |  |  |  |  | 6.9m | – (8.0) | 0s | 40s | runpod | ok |
| silent-film |  |  |  |  | 12.7m | – (10.7) | 0s | 46s | runpod | ok |
| silhouette-rhythm |  |  |  |  | 10.2m | – (5.5) | 0s | 44s | runpod | ok |
| silkscreen-poster |  |  |  |  | 7.0m | – (7.6) | 0s | 46s | runpod | ok |
| sketchnote |  |  |  |  | 6.6m | – (8.1) | 0s | 41s | runpod | ok |
| spreadsheet |  |  |  |  | 3.5m | – (36.7) | 0s | 39s | runpod | ok |
| spy-titles | 22s ✗ | – | 0s | 0s | 4.8m | – (42.3) | 0s | 79s | runpod | FAIL: lf-render-1 |
| stained-glass |  |  |  |  | 7.8m | – (11.2) | 0s | 42s | runpod | ok |
| stick-explainer |  |  |  |  | 7.4m | – (15.1) | 0s | 40s | runpod | ok |
| swiss-motion |  |  |  |  | 1.6m | – (70.4) | 0s | 37s | runpod | ok |
| teardown |  |  |  |  | 5.0m | – (9.9) | 0s | 49s | runpod | ok |
| telestrator |  |  |  |  | 9.8m | – (7.7) | 0s | 65s | runpod | ok |
| text-flash-cuts | 1.5m ✗ | – | 0s | 59s | 4.3m | – (14.7) | 0s | 72s | runpod | FAIL: lf-render-1 |
| thermal-camera |  |  |  |  | – | – (2.9) | 0s | 52s | – | ok |
| tilt-shift |  |  |  |  | 6.6m | – (5.9) | 0s | 44s | runpod | ok |
| transit-map |  |  |  |  | 7.4m | – (8.9) | 0s | 1.5m | runpod | ok |
| ukiyoe |  |  |  |  | 4.2m | – (13.5) | 0s | 44s | runpod | ok |
| urban-sketch |  |  |  |  | 8.5m | – (4.6) | 0s | 50s | runpod | ok |
| vintage-collage | 7.6m | – (6.7) | 0s | 79s |  |  |  |  | lf-render-1 | ok |
| visual-investigation | 5.5m ✗ | – | 0s | 4.2m | 7.0m | – (12.9) | 0s | 1.5m | runpod | FAIL: lf-render-1 |
| watercolor | 6.9m | – | 0s | 86s |  |  |  |  | lf-render-1 | ok |
| white-model |  |  |  |  | 7.2m | – (6.9) | 0s | 42s | runpod | ok |
| whiteboard |  |  |  |  | 14.1m | – (10.2) | 0s | 44s | runpod | ok |
| woodcut |  |  |  |  | 15.9m | – (14.9) | 0s | 50s | runpod | ok |

## Failures

- **visual-investigation** on lf-render-1 (job q-1211-002618-3e03): [aist#0:1/mp2 @ 0x2ba41580] [dec:mp2 @ 0x2ba3f440] Error submitting packet to decoder: Invalid data found when processing input / visual-investigation: failed rc=127 / [aist#0:1/mp2 @ 0x382ad780] [dec:mp2 @ 0x383e0100] Error submitting packet to decoder: Invalid data found when processing input
- **kino-montage** on lf-render-1 (job q-1211-002618-aeb6): kino-montage: failed rc=1 /     raise ImportError("No module named brotli") / ImportError: No module named brotli
- **comic-history** on lf-render-1 (job q-1211-002618-0cfc): comic-history: failed rc=1
- **spy-titles** on lf-render-1 (job q-1211-002618-43fd): see the job log
- **caption-news** on lf-render-1 (job q-1211-002618-0476): caption-news: failed rc=1
- **text-flash-cuts** on lf-render-1 (job q-1211-002618-8f61): text-flash-cuts: failed rc=1
- **art-deco** on lf-render-1 (job q-1211-002618-be2f): art-deco: failed rc=1
- **briefing-board** on lf-render-1 (job q-1211-002618-b4c8): briefing-board: failed rc=1
- **circuit-board** on lf-render-1 (job q-1211-002618-bec0): circuit-board: failed rc=1 / circuit-board: failed rc=1
- **manga-panels** on lf-render-1 (job q-1211-002618-107e): manga-panels: failed rc=1
- **paper-popup** on runpod (job q-1211-140150-08ff):   name: 'TimeoutError' / paper-popup: failed rc=1
