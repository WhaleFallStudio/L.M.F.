# v2.1 → v2.2 bug fixes

This is the audit list behind the rewrite. Each item was reproduced from
the v2.1 sources in `legacy/v2.1/` and is addressed in the new Python
implementation and/or the Godot port.

## Startup and entry points

- `Main.py` called `mods.global_settings.main()` at import time. Simply
  starting the game launched the interactive settings editor and could
  rewrite `settings.py`; the new build never imports the config tool.
- `Main.py` started `play.py`/`help.py` with `subprocess.run(["python", ...])`.
  This used whatever `python` happened to be first on `PATH`, failed in a
  frozen build, and blocked the menu loop. The new build uses one process
  and a scene stack; `play.py`/`help.py` are thin launchers.
- `settings.py` imported pygame and initialized the mixer as a side effect
  of construction. The mixer now lives only in `lmf/audio_process.py`.
- Module-level `Settings()` instances in `easyprint.py`, `play_sound.py`
  and `new_window.py` could open the mixer/display before the app was
  ready; removed with the dead modules.
- `global_settings.py` printed “screen_width and screen_height are half of
  main_screen values”, which was false; the tool is not part of the game
  anymore.
- `l_and_r` in `Main.py` was never set to `True`, so the “about” pages
  behind Enter were unreachable. The menu now exposes About directly.
- The old `REFRESH_EVENT`/`_just_closed` dance between `user_ui.py` and
  `Main.py` could redraw the menu over a still-open dialog. The new
  `Scene`/`App` stack draws overlays in order and blocks input below them.
- Running from another directory broke every relative path
  (`maps/...`, `sounds/...`, `data/...`). All paths now resolve from
  `lmf/paths.py`.
- `record.record()` was called at import time and captured
  `datetime.now()` once; every log line used the import timestamp. The new
  `RunLog` timestamps each write and creates its directory.
- `play.py`/`help.py` had no `if __name__ == "__main__"` protection in the
  old audio design, so a spawned child could rebuild the game. New
  launchers are guarded and call `multiprocessing.freeze_support()`.

## Audio and music

- v2.1’s `AudioManager` opened a mixer in the parent and another mixer in
  the music child. On Windows the two devices could fight or the music
  simply stayed silent. The new design has exactly one mixer, owned by the
  audio child process.
- The child busy-waited in a `while True` loop without a timeout and
  `stop_background_music()` terminated it immediately after queueing
  `stop`, frequently cutting off the track. The new worker uses
  `Queue.get(timeout=0.1)`, handles a `quit` command, and joins before
  terminating.
- The music child was a daemon without `spawn`/`freeze_support`, which
  breaks on Windows and PyInstaller. It now uses the `spawn` context and is
  started from guarded entry points.
- `set_music_volume` only reached the music process, while sound effects
  used a separate parent mixer. Music and SFX now share one volume model
  (separate music/SFX gains) inside the worker.
- `play_sound_effect` loaded the file on every call. Sounds are cached.
- `create_beep_sound` generated a constant value for every sample (a DC
  click) and used a sample rate that did not match the mixer. The rewrite
  uses the real `sounds/*.ogg` assets instead of fake beeps.
- The old game only used generated beeps and never played `Complished.ogg`,
  `Failed.ogg`, `drum.ogg` or `hit_mirror.wav`. All of them are wired up.
- Pausing the menu music before `subprocess.run` and resuming afterwards
  did not pause anything inside the child game, because the child had its
  own process. One scene stack now owns the audio lifecycle.

## Game logic

- The beam could loop forever between mirrors; there was no cycle check.
  `LightPath` stores `(row, col, direction)` and reports `LOOP`.
- Pausing froze drawing but not the elapsed-time source, so the timer
  jumped after unpausing and after the pause overlay. Time now accumulates
  only while the run state is active.
- `CAMERA_KEYS` included the arrow keys, so aiming with arrows also panned
  the camera. Camera movement is WASD only; arrows are reserved for aiming
  and the build cursor.
- Hints advertised `N`/`B` for next/previous level, but no handler existed.
  Both are implemented.
- Clicking the settings gear also placed a mirror behind the panel because
  mouse handling continued into the game board. UI hits are consumed by
  widgets before the board sees them.
- `remove_item_at` removed any sprite with matching grid coordinates,
  including the light sprite itself. Removal is restricted to placed
  mirrors/placeholders and the light is never a placement target.
- Placement under the light was possible after it moved, because
  `map_data` never changed the start cell. The start cell is not placeable.
- `K_n`/`K_b` and `previous_level()` were dead code; the level navigation
  is now reachable from the keyboard and the HUD.
- Completing the last level left the game in a silent WIN state. It now
  reports campaign completion and returns to the menu.
- Level reset cleared sprites but left `level_start_time` in the previous
  state; reset now rebuilds the board, placements, timer and moves.
- The double mirror was documented as “has a bug”. Its reflection table is
  now defined explicitly (horizontal beams behave like `\`, vertical
  beams behave like `/`) and is shared by Python and Godot.
- The beam animation could show a line across the whole map when it wrapped
  from one edge to the other. Wrapped steps start a new trail segment.
- All 9 shipped levels are now authored with a known solution and a par
  value; the old level 3/4 files had inconsistent row lengths and level 3
  could not be solved as intended.

## Rendering and pygame compatibility

- v2.1 called `pygame.draw.rect(..., border_radius=...)` and
  `rect.size`; both are pygame 2 only. The rewrite has its own rounded
  rectangle helpers and never reads `Rect.size`, so pygame 1.9.6 works.
- `pygame.init()` initializes the mixer. The UI now calls
  `pygame.display.init()` + `pygame.font.init()` only.
- Every text draw called `pygame.display.update()`, causing extra flushes;
  drawing is now a single `flip()` per frame.
- The light trail allocated a full-screen `SRCALPHA` surface every frame;
  it is reused.
- The minimap drew its border and then covered it with a filled rectangle;
  the border and camera rectangle are now drawn in the correct order.
- Default pygame fonts cannot display Chinese. The UI looks for Microsoft
  YaHei / SimHei / Noto CJK / Segoe UI before falling back, so the Chinese
  about text and help section render.
- Missing images produce a visible placeholder instead of a silent hole.
- The old fixed 800×500 layout broke on high-DPI screens. The UI renders to
  a logical 960×600 canvas and letterboxes it into any window size.
- The settings panel and login panel could both be open, and clicks passed
  through the dim layer. Modal scenes now consume input above the game.

## Map parser and levels

- Windows CRLF, UTF-8 BOM and GBK legacy map files are handled explicitly.
- Rows are padded to a rectangle and unknown tiles skip the level with a
  warning instead of producing a half-broken board.
- Multiple `@` starts keep the first and warn; missing starts/goals skip
  the level.
- The old parser numbered levels by block order even when a block was
  discarded. The new parser numbers only valid, appended levels.
- The campaign is loaded from one shared `maps/Part0/map0.txt`; both
  implementations parse it with the same tile rules.

## Accounts, records and settings

- `if self.username in content` was a substring check, so `ann` could
  collide with `anna`; the new store uses exact keys.
- Usernames could contain `/`, `;` or `..`, which could escape the data
  directory. A strict 3–20 character `[A-Za-z0-9_-]` rule is enforced.
- `.acc` files were read with the platform default encoding; the new
  loader uses UTF-8 and imports legacy SHA-256 hashes, upgrading them to
  salted PBKDF2 on the next successful login.
- Account and settings writes were non-atomic; a crash could truncate the
  file. Both use a temporary file + `os.replace`.
- The login screen blocked for 800–1200 ms with `pygame.time.wait`, freezing
  the whole UI. Messages and transitions are now time-based.
- The confirm field was clickable in login mode even though it was not
  drawn. It is hidden and disabled outside registration.
- `RecordBook` had no notion of a new best and could downgrade a record.
  Best time/moves are compared separately, and legacy `use_time/*.json`
  files are imported once.
- `running_record.py` opened files with a stale timestamp and crashed when
  `data/running_records` did not exist. The new logger creates the folder
  and writes one file per day.
- `Settings` clamped nothing; bad JSON or out-of-range values could set a
  0×0 window. Values are clamped and a missing file falls back to defaults.

## Help document

- The v2.1 parser looked for `<!tag ...>` but the help file used
  `<!size=18 ...>` and `</!size>`; closing tags were rendered as literal
  text and every size/color tag was ignored. The new parser accepts
  `<h1>`, `<size=18>`, `<color=#rrggbb>`, `<b>`, `<i>`, `<u>`, `<br>`,
  `<img>` and `<link>`, with `</...>` closing tags.
- The parser never popped nested styles and reused the same `Paragraph`
  object, clearing text that had just been appended. The new parser uses a
  fresh paragraph per block and a style stack.
- There was no word wrapping for long paragraphs. `MarkupView` wraps
  words and CJK characters to the panel width.
- Unknown tags now produce warnings instead of being silently dropped or
  crashing; malformed size/colour values are reported.
- The help screen is scrollable with the wheel, arrows, Page Up/Down,
  Home and End, and has a visible scrollbar.

## Dead code and structure

- `mods/user.py` and `mods/user_ui.py` both defined `LoginRegisterUI`;
  the duplicate was removed and the remaining implementation moved to
  `lmf/scenes/login_scene.py`.
- `mods/new_window.py` contained an infinite loop with no display update
  and was never called.
- `mods/preparation.py` imported `_open_personal_data`, `_login`,
  `_register` and `login_and_register` from `user.py`; those functions did
  not exist, so the checker always reported a broken module.
- `easyprint.Button.init` was not a constructor (`__init__` typo), so that
  class could not be instantiated. It is replaced by `lmf/ui/widgets.py`.
- `lmf_parser` imported `os`, `re`, `pygame` and had an unused regex
  pattern; the new parser is pure Python and testable without pygame.
- `assets` and `sounds` were shuffled between v2.1 modules; the two builds
  now share one `maps/`, `sounds/`, `images/` and `data/` source of truth.

## Godot port specifics

The Godot project is not a mechanical translation: it reproduces the
same rules, map parser, account format and help content while using
Godot’s scene tree, Control layout, `AudioServer`, `ConfigFile`,
`FileAccess` and `JSON`.

- The beam, parser and solution logic were re-run in Godot itself:
  `godot/tests/smoke.tscn` checks all 9 authored solutions, level 1/2/7
  gameplay, build/undo, pause, settings, help and about pages.
- Godot 4.7 treats “inference from Variant” as a warning; the scripts use
  explicit types so the project imports without script errors.
- Image files that were actually WebP with a `.jpeg` extension were
  converted to real PNG; Godot cannot import a mislabelled image.
- The Godot `SystemFont` resource falls back through Microsoft YaHei,
  Noto Sans CJK, SimHei and Segoe UI so Chinese text renders on both
  Windows and Linux.

## Known limitations

- The Python build is validated with a pygame stub (the repository’s
  offline pygame is compiled for CPython 3.8/x64, which is not installed on
  the validation machine). The stub validates every pygame call and the
  game logic; run `pip install pygame` for a real display run.
- Godot’s audio uses the engine’s dedicated audio thread rather than an OS
  process. This is the idiomatic, lower-latency equivalent of the Python
  build’s multiprocessing design; see `godot/README.md`.
- `data/accounts.acc` is a legacy SHA-256 store; it is imported, but
  passwords are only upgraded to salted PBKDF2 after the first successful
  login.
