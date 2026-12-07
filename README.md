# Flowith Agents Film

An 84-second launch film for [Flowith](https://flowith.io), made entirely in code: no editing timeline, no After Effects,
no `.blend` file. Every shot is a Python script for Blender or an HTML page, and the whole thing was written and
iterated with Claude Code, one conversation with a director.

The film introduces the full Claude Code, Codex and Gemini agents running on a Flowith canvas, each on its own cloud Mac
with an NVIDIA RTX PRO 6000. It shipped in English and Chinese.

Watch it, or make your own copy on a canvas, in the [Flowith community](https://flowith.io/community/the-claude-code-codex-and-gemini-launch-film).

## How it is built

```
blender/cc.py ──► Blender Cycles ──► 3D plates (JPEG frames, 60 fps)
                                          │
src/cc.html + cc.js ──► headless Chrome ──┴─► 2D layer over the plates, sampled 4× per frame ──► ffmpeg ──► film.mp4
(Liquid Glass UI, supers, timeline)                                                   (motion blur)
```

- **3D (`blender/cc.py`).** One file builds every 3D shot from nothing: a rotunda of Mac minis, server walls, glass
  cards, a lighthouse, the lights, the cameras, the look. `blender -b -P blender/cc.py -- <shot> <out-dir>` renders a
  shot (`hook`, `cards`, `dive`, `site`, `light`, `plug`, `out`, `pond`, `calm`).
- **2D (`src/`).** `cc.js` is the edit: a list of scenes on a beat grid (`B(bar)`), each a function of time that places
  glass cards, agent icons and supers over a plate. `cc-glass.js` draws Apple-style Liquid Glass with an SVG displacement
  lens; `cc-cards.js` draws the product UI; `engine.js` is the small runtime (plates, placement, easing, grain).
- **Render (`scripts/`).** `render.mjs` opens the page in headless Chrome and asks it for frame after frame;
  `queue2.sh` splits the film into six chunks rendered in parallel; `export.sh` adds the music and makes a master
  (CRF 14) and a web copy (two-pass 16 Mbps).

## Quick start

Requirements: Node 20+, Google Chrome, ffmpeg, zsh. Blender 5.3 only if you render the 3D plates yourself.

```bash
npm install
npm run plates                         # the rendered 3D plates: 10 videos, ~190 MB, unpacked into assets/frames
npm run stills -- 9.5 45 74.6          # a few frames as PNG → out/stills
zsh scripts/export.sh my-film          # the whole film → out/my-film.mp4 (silent: bring your own music, see music/)
zsh scripts/export.sh my-film-zh "" lang=zh   # the Chinese version
```

On Linux or Windows, set `CHROME_PATH` to your Chrome binary.

## Rendering the 3D plates

Locally (a GPU helps; Metal on Apple silicon, OptiX on NVIDIA):

```bash
cd blender
zsh still.sh /tmp/stills cards 200            # one full-quality frame (160 samples, 1080p)
FRAMES=1-430 SAMPLES=160 blender -b -P cc.py -- hook ../assets/frames/n-xhook   # a whole shot
```

Each shot is rendered at 60 fps by sampling every scene frame twice (frame and frame + ½), with the camera keyed on
every half frame, so nothing steps. A frame that already exists is skipped, so a render can be stopped and resumed.

On cloud GPUs, `cloud/` holds the scripts used for the release (on [Nebius](https://nebius.com), 4 × RTX PRO 6000;
a full set of plates, about 2,950 frames at 160 samples, takes about 75 minutes and $9):

```bash
export NEBIUS_PROJECT_ID=… NEBIUS_SUBNET_ID=…
zsh cloud/up.sh 4                    # four machines → cloud/hosts
zsh cloud/jobs.sh 20 hook cards dive site light plug out pond:30 calm:30
zsh cloud/push.sh                    # scene + textures to each machine, install Blender, start rendering
zsh cloud/fetch.sh                   # finished frames → JPEG on the machines → assets/frames
zsh cloud/down.sh                    # delete the machines and their disks
```

## Things worth stealing

- **Glass that reads as glass.** A frosted card looked like grey plastic because every face was rough, so the room's
  reflections were blurred away. The card is now built the way frosted glass is made: a glossy front (roughness 0.05)
  that reflects the room and lets reflections slide as the camera moves, a frosted back (0.15) so what is behind stays
  soft, a polished bevel (0.008) that breaks into real light and dark, and a faint cyan-green absorption only the long
  paths through the edge pick up (`glass()` in `cc.py`).
- **Light linking as a lighting tool.** A band of light that only the Macs see keeps them silver in a dimmed room
  (`silver()`); the sweep light that crosses the cards is excluded from the glass so it never leaves a hard bar in it
  (`unlit()`).
- **No ghost text in thick glass.** The picture on a card is visible from the front only (`Backfacing` in `face()`),
  so the glass behind it has nothing to mirror.
- **Crossing a pane.** When the camera dives through a card, the card is hidden from the moment the near clip reaches
  it until the lens is through, instead of showing three frames of a bent, wide room from inside the slab.
- **Long lens, same framing.** `tele()` draws a lens out while backing the camera off along its line of sight, so a
  subject keeps its size while the perspective flattens: the dolly zoom used across the film.
- **60 fps everywhere.** Half-frame rendering for the 3D, the slow background loop motion-interpolated from 30 to 60,
  and film grain redrawn on every frame (grain at 24 Hz lands on a 2-3 cadence at 60 fps and shimmers).
- **A self-check before anyone watches.** `scripts/selfcheck.sh film.mp4 out/check` measures how much each frame
  changes, scene by scene: repeated frames (stutter), a frame far above its neighbours (a jump), change that zigzags
  high/low (a flicker). It caught a focus bug where a shot alternated sharp and soft at 60 fps, because focus had been
  keyed on whole frames only while the camera was keyed on halves.

## Layout

```
blender/   cc.py (the 3D scenes), look-dev tweaks (lookdev_*.py), still and variant helpers, camcheck.py
src/       cc.html (the page), cc.js (the edit), cc-cards.js, cc-glass.js/.css, cc-marks.js, engine.js, zh.js, fonts/inter
cc-film/   tex/: the textures the 3D cards wear (made from the page itself with scripts/cctex.mjs)
assets/    the images the 2D layer shows, the Flowith logo; frames/ holds the plates as JPEG frames
plates/    the plates as video (downloaded by npm run plates; scripts/unpack-plates.sh turns them into frames)
scripts/   render, export, self-check, covers, review boards
cloud/     render the plates on rented GPUs
music/     bring your own track (see music/README.md)
```

## Licence and trademarks

The code and the original assets in this repository are released under the [MIT licence](LICENSE). Inter is under the
SIL Open Font License (`src/fonts/inter/LICENSE.txt`). The released film's soundtrack is not included.

Claude and Claude Code are trademarks of Anthropic, PBC. OpenAI and Codex are trademarks of OpenAI. Google, Gemini and
Antigravity are trademarks of Google LLC. Apple and Mac are trademarks of Apple Inc. NVIDIA and RTX are trademarks of
NVIDIA Corporation. They appear here only to name the products the film is about; the licence grants no right to use
them, and nothing here implies endorsement by their owners. See [NOTICE](NOTICE).

Directed by Derek Nee. Made with Claude Code on [Flowith](https://flowith.io).
