# picogame helper library

Python helpers for [**picogame**](https://github.com/MakerClassCZ/circuitpython/tree/picogame) -
a 2D game engine built into CircuitPython for the PicoPad and similar MCU consoles. The C engine
provides the fast primitives (`Scene`, `Sprite`, `Tilemap`, `Canvas`, `StripDraw`, `Particles`, `Display`); these
modules are the everyday Python layer on top: input, a frame clock, text and HUD, collision, sprite
pools, animation, audio, save files, and the game-feel bits you'd otherwise rewrite for every game.

Pick what you need - the modules are small with a shallow dependency graph (`ui` uses `font`,
`audio` uses `audioout`, ...); circup resolves those automatically, by hand just copy what an import
error asks for. They need a CircuitPython firmware with the `picogame` C module built in.

## Deploy
Copy the modules a game needs into **`CIRCUITPY/lib/`** - either the `.py` sources or the
precompiled `.mpy` from [`mpy/`](mpy/) (smaller, faster imports; keep only ONE file per module
in `/lib`). `ExtraFont`'s BDF subsets ship in [`fonts/`](fonts/) - copy them to `/lib/fonts/`.
The game's own `code.py` and its assets go in the CIRCUITPY root.
The unit suite runs on desktop CPython: `python3 tests/run_tests.py`.

A board whose CIRCUITPY drive is too small for the library can freeze a core set into its
firmware instead: [`frozen/core/`](frozen/core/).

> The `stage`/`ugame` compatibility shim (run unmodified python-ugame games on picogame) lives in its
> own repo, [**picogame-stage**](https://github.com/MakerClassCZ/picogame-stage).

### …or with circup
[`circup`](https://github.com/adafruit/circup) installs the right `.mpy` for your board's
CircuitPython version straight onto `CIRCUITPY`, and tracks updates:

```sh
circup bundle-add MakerClassCZ/picogame-libs     # register this bundle (one time)
circup install picogame_shapes                   # pulls its deps too (e.g. ui -> font)
circup update                                     # later: refresh installed modules
```

### Editor autocomplete (VS Code / Pylance, Pyright, mypy)
Point `python.analysis.extraPaths` at a checkout of this repo (the `.py` sources - not the board's
`/lib` of `.mpy`), and `pip install "circuitpython-stubs>=11"` for `board`, `displayio` and the native `picogame` and
`picogame3d` modules. To have only the two native modules, install the **`picogame-stubs`** wheel attached
to every release instead (source in [`stubs/`](stubs/)); both packages use the same folders. Walkthrough: https://picogame.makerclass.cz/editor-setup/

---

## Scaffolding - stand a game up fast
| Module | Provides |
|---|---|
| `picogame_game` | `setup(...)` - one call: take over the display, build a retained `Scene` + its double strip buffers. `fast=` toggles the DMA vs portable renderer. Returns `(scene, bufA, bufB)`; on framebuffer targets (Fruit Jam DVI, the web playground) there are no strip buffers - `(scene, None, None)`. |
| `picogame_input` | `Buttons` - masks UP/DOWN/LEFT/RIGHT/A/B/X/Y (+L1/L2/R1/R2/START/SELECT); `poll() / is_pressed / just_pressed / just_released / repeat / has / clear`, and `axis(LX)` for how far an analogue stick is pushed (-127..127; the D-pad stands in when none is). Auto keypad-or-digitalio backend, per-board profiles + `settings.toml` override (`PICOGAME_BUTTONS`, `PICOGAME_PULL`); a scanned key MATRIX works too (`matrix=` or `PICOGAME_MATRIX_ROWS/COLS/MAP`). On a USB-host board a plugged-in gamepad/keyboard auto-attaches as an extra OR'd source (below). `Timer` - small frame countdown (coyote-time / jump-buffer). |
| `picogame_usbpad` | USB HID **gamepad** as a `Buttons` source (auto-attached; no game code changes). Default = the ubiquitous DragonRise SNES-style pad; another pad needs its VID/PID in `PICOGAME_USBPAD_ID` plus a `PICOGAME_USBPAD` bit map (discover both with `usbpad_probe.py` from the [picogame repo](https://github.com/MakerClassCZ/picogame)'s `tools/`; poll timeout: `PICOGAME_USBPAD_TIMEOUT`). Holds state on quiet polls, releases + re-attaches on unplug. |
| `picogame_usbkbd` | USB HID **keyboard** as a `Buttons` source (wired or 2.4 GHz dongle; auto-attached, disable with `PICOGAME_KBD = 0`). Arrows/WASD = D-pad, Z/Space = A, X = B, C = X, V = Y, Q/E = L1/R1, Enter = START, Esc = SELECT; remap via `PICOGAME_USBKBD`. Combo dongles with a dead boot interface: pin the live channel with `PICOGAME_USBKBD_EP = "iface:endpoint"` (`usbkbd_probe.py` from the [picogame repo](https://github.com/MakerClassCZ/picogame)'s `tools/` prints the exact line). |
| `picogame_i2cpad` | GENERIC I2C gamepads / button boards as a `Buttons` source - recipes + presets (e.g. Pimoroni QwSTPad), so an add-on pad needs config, not code. |
| `picogame_shiftpad` | Buttons wired to a parallel-in SHIFT REGISTER (74HC165) as a `Buttons` source - the way an Adafruit PyBadge/PyGamer wires its eight to save pins. Recipe or preset in `settings.toml` (`PICOGAME_SHIFTPAD = "pybadge"`), so a new board needs config, not code. |
| `picogame_tiltpad` | The board's ACCELEROMETER as a D-pad, OR'ed in like any other source (`PICOGAME_TILTPAD = "pybadge"`). Zeroes the resting position at attach, and engages/releases on two thresholds so a hand resting near the edge does not chatter. No `adafruit_lis3dh` needed. |
| `picogame_stickpad` | ANALOGUE STICKS and triggers on the board's ADC pins (a PyGamer's thumbstick, a game controller in the CP Desktop Lab) as the D-pad and L2/R2, on by itself when the board names `JOYSTICK_X`/`JOYSTICK_Y`; `Buttons.axis()` reads how far a stick is pushed. |
| `picogame_clock` | `Clock(fps)` - frame-rate cap + `dt`. `FixedStep` - fixed-timestep accumulator for deterministic physics. |
| `picogame_scene` | Declarative scene loader: `Game(pg, "game.json")` streams a whole project's levels (or imports a baked bank + `level_<name>` modules) and `load(name)` builds each `View`; `load()` / `load_bank()` for baked SCENE dicts; `.pal8` sidecar art read straight into bitmaps. |
| `picogame_scenebake` | Bake `game.json` (bank + levels, streamed one level at a time) or a standalone scene JSON **on the device**, so a level can be edited and re-run with no host pass; also the `.pal8` sidecar codec and the streaming walker launchers use. PNG art comes from `<name>.pal8` sidecars written by the editor or `scene_build.py art`. |

## Text & UI
| Module | Provides |
|---|---|
| `picogame_font` | `render_text()` / `render_text_pal()` - rasterise a string (any `fontio` font, e.g. bundled `terminalio.FONT`) into a `picogame.Bitmap`. `Label` - single-line text sprite. `ExtraFont` - `terminalio.FONT` plus fallback glyphs from small BDF subsets (bundled `fonts/`: Czech accents + game symbols like arrows/hearts/notes), multiple BDF paths merge (Python render paths only - the C `Canvas.text` behind `picogame_ui` accepts just the builtin font). |
| `picogame_bitfont` | `render_text(pg, text, fg=...)` - a tiny 8x8, 4-shade **outlined** bitmap font baked to a PAL8 Bitmap; the dark outline keeps text readable over gameplay with no HUD box. |
| `picogame_ui` | Scene-layer widgets (`SceneLabel`, `SceneBox`, `SceneMenu`) + immediate (`HudBar`, `TextBox`, `Menu`) + `GridCursor`. Text is composited in C via `Canvas.text` (no glyph cache); the panels are buffer-less `StripDraw` (`HudBar`/`SceneBox`/`SceneMenu` = ~0 retained RAM). Update text with `handle.set(text)`, repaint with `draw()`. `SceneLabel.reserve(chars)` reserves a label's text buffer up front, so a long line shown only later doesn't hit a fragmentation `MemoryError`. |
| `picogame_options` | `OptionsMenu` - settings/value rows (choice / stepper / toggle / action) built on `ui.SceneBox`. (Provisional, kept separate from the core `ui` widgets so it can keep evolving.) |
| `picogame_launcher` | Engine-native list+preview launcher (320x240 baseline) - the shell that picks and starts a game on a device that holds several. |

## Art in code
| Module | Provides |
|---|---|
| `picogame_shapes` | Generators that bake single-colour PAL8 Bitmaps: `rect / circle / ring / from_mask / atlas / color_frames / tileset_colors / poly_frames`. Placeholder sprite/tile art straight from code. |
| `picogame_palette` | Cheap colour effects by mutating the PALETTE, not the pixels (the Game Boy trick): `cycle` (animated water/lava), `swap` (recolour a shared bitmap), `fade`, `snapshot` / `restore`. |

## Pseudo-3D
| Module | Provides |
|---|---|
| `picogame_mode7` | `Camera` - drive the C `Canvas.mode7` perspective floor (the SNES Mode-7 look) from a world position + heading. Racers, overworld maps. |
| `picogame_road` | `Road` - drive the C `pg.road_edges` + `Canvas.road` pair (the OutRun scanline road) from human units: curve periods/swing in px, hills as a moving horizon, safe phase wrap, and `curve_at()`/`row_of()` for physics + sprites. |
| `picogame_ray` | A first-person raycaster - Wolfenstein-style corridors and dungeons from a tile grid. |
| `picogame_iso` | Isometric projection: the cheapest pseudo-3D there is, no perspective maths. |

## Juice & effects
| Module | Provides |
|---|---|
| `picogame_fx` | Built on the engine, compose with your camera: `Shake` (trauma-model screen shake), `Fade`, `Tween`, `Camera`, `Sky`, `Scanlines`, `InvertFlash`. |

## Gameplay helpers
| Module | Provides |
|---|---|
| `Sprite.overlaps` / `Sprite.near` | Zero-alloc collision built into Sprite: `a.overlaps(b)` (AABB box; `b` = sprite/point/rect), `a.near(b, r)` (circular). |
| `picogame_pool` | `Pool` - reusable fixed-size sprite pool (`spawn / free / free_all`, `.items`, `count`) for bullets/enemies/pipes. |
| `picogame_anim` | `FrameAnim` / `AnimatedSprite` - drive a Sprite's frame from a time-based sequence (no more `(frame//4)%n`). |
| `picogame_tiles` | `TileFlags` - per-tile metadata bitfield keyed by tile index (solid / hazard / ladder ...); turns tilemap collision into a flag lookup. |
| `picogame_seq` | `Seq` - write timed/sequenced logic as generators (cutscenes, "do X over N frames", staged AI). `wait`, `over`, `move_over`. |
| `picogame_script` | `Director` - story scripts as generators on top of `Seq`: `text`/`ask` dialog (a zero-RAM `SceneBox`), `fade_in`/`fade_out`, `wait`, a script registry your zones can name (`{"script": "intro"}`), and event flags for "already happened". One `tick()` per frame; nothing blocks. |
| `picogame_story` | `Story` - runs a `game.json`'s story DATA (zone `say`/`ask`/`goto`, per-level `effects`) and your `story.py` scripts through the `Director`: zones start on entry (edge-latched), flags replay the level's effects, `goto` travels between `Game` levels. Nothing generated, nothing compiled. |

## Numbers
| Module | Provides |
|---|---|
| `picogame_math` | Scalars (`clamp / mid / lerp / inv_lerp / remap / sgn / approach / wrap`), turn-based trig (angles as 0..1 turns: `sin_t / cos_t / atan2_t`), 2D vectors (`length / distance / normalize / angle_rad / from_angle_rad`). |
| `picogame_rand` | `Rand` - tiny **seedable** deterministic RNG (reproducible replays). `Bag` - shuffle-bag (Tetris-style even draws). |

## Audio
| Module | Provides |
|---|---|
| `picogame_audio` | `Audio` - convenience layer over `audiocore` + `audiomixer`: load/play WAVs, overlapping sfx + music. `tone()` builds a test-beep sample (feed it to `play`). Output comes from `picogame_audioout`, so the same game code plays everywhere. |
| `picogame_synth` | `Synth` - on-device sound via `synthio`, no WAV files / sample RAM: `sine / saw / triangle / square / noise / note / pitch_bend`, `load_midi`. `Drone` - a held note with live `frequency`/`amplitude` for engine / siren sounds. |
| `picogame_sfx` | `Kit` - the **signature picogame sound**: 10 ready-made SFX (`blip / coin / powerup / zap / pew / jump / hit / hurt / boom / explosion`) locked by hardware listening, one call each + `tick()` per frame. Self-contained theme over `picogame_synth`; a different palette is a peer file (`picogame_sfx_<name>`). |
| `picogame_audioout` | Shared output picker used by `picogame_audio` + `picogame_synth`: PWM speaker by default, the I2S DAC on boards that have one (e.g. Fruit Jam's TLV320, incl. its volume setup) - so no board-specific audio code in games. Route/volume via `settings.toml` (`PICOGAME_AUDIO_OUT`, `PICOGAME_HP_VOLUME`, ...). |
| `picogame_music` | Play PICO-8 tracker music through `synthio` - the import path for chiptune written in PICO-8's tracker. Four channels cost roughly 3 ms/frame on RP2040. |

## Persistence & streaming
| Module | Provides |
|---|---|
| `picogame_save` | `Save(key, schema)` - structured store backed by `microcontroller.nvm` (reserved flash; highscores / settings). |
| `picogame_stream` | `StreamSheet` - play a big sprite sheet straight from a flash file, holding only ONE frame in RAM. |
| `picogame_cutscene` | `show()` / `play()` - display a fullscreen image strip-streamed from a flash file (~0 RAM). |

## Memory & debugging
| Module | Provides |
|---|---|
| `picogame_arena` | `Arena` - pre-allocated buffer arena to dodge heap fragmentation on long-running games. |
| `picogame_debug` | `ram(tag)` - free/alloc watermarks at big transitions (the MemoryError hunt probe); `note()` - crash-proof serial diagnostics from subsystem boundaries; `Watch` - tiny on-screen FPS + free-RAM overlay (explicit - you build it, it shows). `ram()`/`note()` stay silent until `PICOGAME_DEBUG = 1` (or `enabled = True`). |

---

## License
MIT - see [`LICENSE`](LICENSE).
