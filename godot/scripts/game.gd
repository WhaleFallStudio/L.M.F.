extends Node2D
class_name GameScene

## Puzzle scene: board, beam, HUD, build mode and result overlays.

const SETTINGS_SCENE := preload("res://scenes/settings.tscn")
const STEP_INTERVAL := 0.085
const CAMERA_SPEED := 520.0
const BOARD_PADDING := 6.0
const ITEM_ORDER := ["/", "\\", "X", "+"]

enum State {AIMING, PLACEMENT, RUNNING, PAUSED, WIN, STOP}

@onready var board: Board = $Board

var state: int = State.AIMING
var resume_state: int = State.AIMING
var level: Dictionary = {}
var level_index: int = 0
var placements: Dictionary = {}
var history: Array = []
var selected_tile: String = "/"
var sim: LightSim = null
var trail_index: int = 0
var step_timer: float = 0.0
var elapsed: float = 0.0
var moves: int = 0
var aim_direction: int = LightSim.Dir.RIGHT
var camera := Vector2.ZERO
var zoom: float = 1.0
var hover_cell := Vector2i(-1, -1)
var cursor_cell := Vector2i(-1, -1)
var reason: String = ""
var new_best: bool = false
var best_record: Dictionary = {}

var _ui: Control
var _hud_layer: CanvasLayer
var _level_label: Label
var _state_label: Label
var _stats_label: Label
var _hints_label: Label
var _fps_label: Label
var _palette_panel: ColorRect
var _palette_box: HBoxContainer
var _palette_buttons: Dictionary = {}
var _palette_visible: bool = false
var _overlay: Control
var _minimap: Minimap
var _dialog_open: bool = false


func _ready() -> void:
    Audio.play_music()
    _build_hud()
    _load_level(GameData.selected_level)
    GameData.records_changed.connect(_refresh_hud)
    get_viewport().size_changed.connect(_on_viewport_resized)
    set_process(true)


# ---------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------

func _build_hud() -> void:
    _hud_layer = CanvasLayer.new()
    _hud_layer.name = "HUD"
    add_child(_hud_layer)
    _ui = Control.new()
    _ui.name = "UI"
    _ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _hud_layer.add_child(_ui)
    _ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

    var bar := ColorRect.new()
    bar.position = Vector2.ZERO
    bar.size = Vector2(960, 56)
    bar.color = Color(0.04, 0.055, 0.10, 0.96)
    bar.mouse_filter = Control.MOUSE_FILTER_STOP
    _ui.add_child(bar)

    _level_label = UITheme.make_label("", 18, UITheme.TEXT)
    _level_label.position = Vector2(16, 8)
    _ui.add_child(_level_label)
    _state_label = UITheme.make_label("", 13, UITheme.ACCENT)
    _state_label.position = Vector2(16, 31)
    _ui.add_child(_state_label)
    _stats_label = UITheme.make_label("", 13, UITheme.MUTED)
    _stats_label.position = Vector2(380, 20)
    _stats_label.size = Vector2(310, 22)
    _stats_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    _ui.add_child(_stats_label)
    _fps_label = UITheme.make_label("", 12, UITheme.DIM)
    _fps_label.position = Vector2(16, 62)
    _ui.add_child(_fps_label)

    _add_icon("P", 712.0, "Pause / resume", _toggle_pause)
    _add_icon("R", 760.0, "Restart level", _reset_level)
    _add_icon("M", 808.0, "Main menu", _go_menu)
    _add_icon("S", 856.0, "Settings", _open_settings)

    var hints_panel := ColorRect.new()
    hints_panel.position = Vector2(16, 500)
    hints_panel.size = Vector2(324, 84)
    hints_panel.color = Color(0.04, 0.055, 0.10, 0.82)
    hints_panel.mouse_filter = Control.MOUSE_FILTER_STOP
    _ui.add_child(hints_panel)
    _hints_label = UITheme.make_label("", 13, UITheme.MUTED)
    _hints_label.position = Vector2(28, 506)
    _hints_label.size = Vector2(300, 72)
    _hints_label.vertical_alignment = VERTICAL_ALIGNMENT_TOP
    _ui.add_child(_hints_label)

    _palette_panel = ColorRect.new()
    _palette_panel.position = Vector2(336, 500)
    _palette_panel.size = Vector2(288, 76)
    _palette_panel.color = Color(0.04, 0.055, 0.10, 0.82)
    _palette_panel.mouse_filter = Control.MOUSE_FILTER_STOP
    _ui.add_child(_palette_panel)
    _palette_box = HBoxContainer.new()
    _palette_box.position = Vector2(348, 512)
    _palette_box.add_theme_constant_override("separation", 8)
    _ui.add_child(_palette_box)
    for tile in ITEM_ORDER:
        var button := Button.new()
        button.text = tile
        button.custom_minimum_size = Vector2(56, 56)
        button.size = Vector2(56, 56)
        button.add_theme_font_size_override("font_size", 22)
        button.pressed.connect(_select_tile.bind(tile))
        _palette_box.add_child(button)
        _palette_buttons[tile] = button

    _minimap = Minimap.new()
    _minimap.position = Vector2(748, 424)
    _minimap.size = Vector2(196, 160)
    _minimap.cell_clicked.connect(_on_minimap_cell)
    _ui.add_child(_minimap)

    _overlay = Control.new()
    _overlay.name = "Overlay"
    _overlay.mouse_filter = Control.MOUSE_FILTER_STOP
    _overlay.visible = false
    _ui.add_child(_overlay)
    _overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _add_icon(
    label_text: String,
    x: float,
    tooltip: String,
    callback: Callable
) -> Button:
    var button := Button.new()
    button.text = label_text
    button.tooltip_text = tooltip
    button.position = Vector2(x, 8)
    button.custom_minimum_size = Vector2(40, 40)
    button.size = Vector2(40, 40)
    button.add_theme_font_size_override("font_size", 15)
    button.pressed.connect(callback)
    _ui.add_child(button)
    return button


func _show_overlay() -> void:
    _overlay.visible = false
    for child in _overlay.get_children():
        child.queue_free()
    _overlay.visible = true
    var dim := ColorRect.new()
    dim.color = Color(0.02, 0.03, 0.06, 0.72)
    dim.mouse_filter = Control.MOUSE_FILTER_STOP
    _overlay.add_child(dim)
    dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

    var panel := UITheme.make_panel()
    panel.custom_minimum_size = Vector2(460, 400)
    panel.size = Vector2(460, 400)
    panel.position = (get_viewport_rect().size - panel.size) * 0.5
    _overlay.add_child(panel)

    var margin := MarginContainer.new()
    margin.add_theme_constant_override("margin_left", 30)
    margin.add_theme_constant_override("margin_right", 30)
    margin.add_theme_constant_override("margin_top", 24)
    margin.add_theme_constant_override("margin_bottom", 24)
    panel.add_child(margin)
    var box := VBoxContainer.new()
    box.add_theme_constant_override("separation", 10)
    margin.add_child(box)

    var title := ""
    var body := ""
    if state == State.PAUSED:
        title = "PAUSED"
        body = "The light waits for you."
    elif state == State.WIN:
        title = "LEVEL COMPLETE"
        body = "Time %s    Moves %d" % [
            _format_time(elapsed),
            moves,
        ]
    else:
        title = "LIGHT STOPPED"
        body = reason
    box.add_child(UITheme.make_label(title, 30, UITheme.GOLD))
    var body_label := UITheme.make_label(body, 16, UITheme.TEXT)
    body_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    box.add_child(body_label)
    if state == State.WIN:
        var best := _best_text()
        box.add_child(UITheme.make_label(
            "Best " + best, 14, UITheme.MUTED
        ))
        if new_best:
            box.add_child(UITheme.make_label(
                "NEW BEST!", 16, UITheme.GOLD
            ))
    box.add_child(HSeparator.new())

    var entries: Array = []
    if state == State.PAUSED:
        entries = [
            ["Resume", _toggle_pause, true],
            ["Restart", _reset_level, false],
            ["Settings", _open_settings, false],
            ["Main Menu", _go_menu, false],
        ]
    elif state == State.WIN:
        entries = [
            ["Next Level", _next_level, true],
            ["Replay", _reset_level, false],
            ["Main Menu", _go_menu, false],
        ]
    else:
        entries = [
            ["Retry", _reset_level, true],
            ["Main Menu", _go_menu, false],
        ]
    for entry in entries:
        var button := UITheme.make_button(entry[0], bool(entry[2]))
        button.custom_minimum_size = Vector2(220, 42)
        button.size = Vector2(220, 42)
        button.pressed.connect(entry[1])
        box.add_child(button)


# ---------------------------------------------------------------------
# Level lifecycle
# ---------------------------------------------------------------------

func _load_level(index: int) -> void:
    level_index = clampi(index, 0, maxi(0, GameData.level_count() - 1))
    GameData.selected_level = level_index
    level = GameData.get_level(level_index)
    if level.is_empty():
        _go_menu()
        return
    placements = {}
    history = []
    sim = null
    trail_index = 0
    step_timer = 0.0
    elapsed = 0.0
    moves = 0
    reason = ""
    new_best = false
    selected_tile = "/"
    zoom = 1.0
    hover_cell = Vector2i(-1, -1)
    aim_direction = LightSim.Dir.RIGHT
    board.configure(level, placements)
    zoom = 1.0
    board.set_camera(camera, zoom)
    _fit_zoom()
    _center_camera()
    cursor_cell = _first_placeable()
    best_record = GameData.best_for(int(level.get("number", 1)))
    _set_state(State.AIMING)
    GameData.log_message(
        "game",
        "level %d started" % int(level.get("number", 1))
    )


func _reset_level() -> void:
    placements = {}
    history = []
    sim = null
    trail_index = 0
    step_timer = 0.0
    elapsed = 0.0
    moves = 0
    reason = ""
    new_best = false
    _fit_zoom()
    _center_camera()
    _set_state(State.AIMING)
    Audio.play_sfx("res://assets/sounds/hit_mirror.wav", 0.4)


func _next_level() -> void:
    if level_index + 1 < GameData.level_count():
        _load_level(level_index + 1)
    else:
        _go_menu()


func _previous_level() -> void:
    if level_index > 0:
        _load_level(level_index - 1)


func _go_menu() -> void:
    GameData.selected_level = level_index
    get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


func _set_state(new_state: int) -> void:
    state = new_state
    _overlay.visible = false
    if state in [State.PAUSED, State.WIN, State.STOP]:
        _show_overlay()
    _refresh_hud()


# ---------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------

func _start_run(direction: int) -> void:
    if state != State.AIMING:
        return
    aim_direction = direction
    sim = LightSim.simulate(level, direction, placements)
    trail_index = 0
    step_timer = 0.0
    elapsed = 0.0
    moves += 1
    _set_state(State.RUNNING)
    Audio.play_sfx("res://assets/sounds/dance.ogg", 0.45)


func _finish_run() -> void:
    if sim == null:
        return
    if sim.outcome == LightSim.Outcome.WIN:
        elapsed = maxf(elapsed, 0.1)
        var response := GameData.submit_record(
            int(level.get("number", 1)),
            elapsed,
            maxi(1, moves)
        )
        new_best = bool(response.get("new_best", false))
        best_record = GameData.best_for(int(level.get("number", 1)))
        Audio.play_sfx("res://assets/sounds/Complished.ogg", 0.8)
        _set_state(State.WIN)
        GameData.log_message(
            "game",
            "level %d completed in %.1fs" % [
                int(level.get("number", 1)),
                elapsed,
            ]
        )
        return
    if sim.outcome == LightSim.Outcome.LOOP:
        reason = "The beam is trapped in a loop."
    elif sim.outcome == LightSim.Outcome.BLOCKED:
        reason = "The beam hit an opaque wall."
    else:
        reason = "The beam ran for too long."
    Audio.play_sfx("res://assets/sounds/Failed.ogg", 0.7)
    _set_state(State.STOP)


func _toggle_pause() -> void:
    if state == State.PAUSED:
        _set_state(resume_state)
        step_timer = 0.0
        return
    if state in [State.AIMING, State.PLACEMENT, State.RUNNING]:
        resume_state = state
        _set_state(State.PAUSED)


func _toggle_placement() -> void:
    if state == State.AIMING:
        if _first_placeable().x < 0:
            return
        cursor_cell = _first_placeable()
        state = State.PLACEMENT
        _refresh_hud()
    elif state == State.PLACEMENT:
        state = State.AIMING
        _refresh_hud()


func _select_tile(tile: String) -> void:
    if not ITEM_ORDER.has(tile):
        return
    if state != State.PLACEMENT:
        return
    selected_tile = tile
    _refresh_palette()
    Audio.play_click()


func _cycle_tile() -> void:
    if state != State.PLACEMENT:
        return
    var index := ITEM_ORDER.find(selected_tile)
    _select_tile(ITEM_ORDER[(index + 1) % ITEM_ORDER.size()])


func _place(cell: Vector2i) -> void:
    if state != State.PLACEMENT or not _can_place(cell, selected_tile):
        return
    placements[cell] = selected_tile
    history.append({
        "kind": "place",
        "cell": cell,
        "tile": selected_tile,
    })
    cursor_cell = cell
    Audio.play_sfx("res://assets/sounds/drum.ogg", 0.45)
    _refresh_hud()


func _remove(cell: Vector2i) -> void:
    if state != State.PLACEMENT:
        return
    if not placements.has(cell):
        return
    var tile := str(placements[cell])
    placements.erase(cell)
    history.append({"kind": "remove", "cell": cell, "tile": tile})
    Audio.play_sfx("res://assets/sounds/drum.ogg", 0.35)
    _refresh_hud()


func _undo() -> void:
    if state != State.PLACEMENT or history.is_empty():
        return
    var action: Dictionary = history.pop_back()
    var cell: Vector2i = action.get("cell", Vector2i(-1, -1))
    if str(action.get("kind", "")) == "place":
        placements.erase(cell)
    else:
        placements[cell] = str(action.get("tile", "/"))
    Audio.play_sfx("res://assets/sounds/hit_mirror.wav", 0.3)
    _refresh_hud()


func _clear_placements() -> void:
    if state != State.PLACEMENT:
        return
    placements = {}
    history = []
    _refresh_hud()


# ---------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------

func _input(event: InputEvent) -> void:
    if _dialog_open:
        return
    if event is InputEventKey and event.pressed and not event.echo:
        _handle_key(event.keycode)
        get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventMouseMotion:
        if state == State.PLACEMENT or state == State.AIMING:
            var cell := board.cell_at(event.position)
            hover_cell = cell
            if state == State.PLACEMENT and cell.x >= 0:
                cursor_cell = cell
            board.hover_cell = hover_cell
            board.ghost_valid = _can_place(
                hover_cell if hover_cell.x >= 0 else cursor_cell,
                selected_tile
            )
            board.queue_redraw()
        return
    if not (event is InputEventMouseButton):
        return
    if not event.pressed:
        return
    if event.button_index == MOUSE_BUTTON_WHEEL_UP:
        _zoom(1.1, event.position)
    elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
        _zoom(1.0 / 1.1, event.position)
    elif event.button_index == MOUSE_BUTTON_LEFT:
        if event.position.y < 56.0:
            return
        var cell := board.cell_at(event.position)
        if cell.x < 0:
            return
        if state == State.PLACEMENT:
            _place(cell)
        elif state == State.AIMING:
            _aim_at(cell)
    elif event.button_index == MOUSE_BUTTON_RIGHT:
        if state == State.PLACEMENT:
            _remove(board.cell_at(event.position))


func _handle_key(keycode: int) -> void:
    if keycode == KEY_ESCAPE:
        _handle_escape()
        return
    if keycode == KEY_R:
        _reset_level()
        return
    if keycode == KEY_P:
        _toggle_pause()
        return
    if keycode == KEY_TAB:
        _toggle_placement()
        return
    if keycode == KEY_N:
        _next_level()
        return
    if keycode == KEY_B:
        _previous_level()
        return
    if keycode == KEY_Z:
        _undo()
        return
    if keycode == KEY_C:
        _clear_placements()
        return
    if keycode == KEY_Q:
        _cycle_tile()
        return
    if keycode in [KEY_1, KEY_2, KEY_3, KEY_4]:
        if state == State.PLACEMENT:
            _select_tile(ITEM_ORDER[keycode - KEY_1])
        return
    if keycode in [KEY_DELETE, KEY_BACKSPACE]:
        if state == State.PLACEMENT:
            var cell := hover_cell if hover_cell.x >= 0 else cursor_cell
            _remove(cell)
        return
    if keycode == KEY_ENTER or keycode == KEY_KP_ENTER:
        if state == State.PLACEMENT:
            _place(cursor_cell)
        elif state == State.WIN:
            _next_level()
        elif state == State.STOP:
            _reset_level()
        return
    if keycode == KEY_F11:
        Settings.set_fullscreen(not Settings.fullscreen)
        return
    if keycode in [KEY_EQUAL, KEY_PLUS, KEY_KP_ADD]:
        _zoom(1.1, get_viewport_rect().size * 0.5)
        return
    if keycode in [KEY_MINUS, KEY_KP_SUBTRACT]:
        _zoom(1.0 / 1.1, get_viewport_rect().size * 0.5)
        return
    var direction := -1
    if keycode == KEY_LEFT:
        direction = LightSim.Dir.LEFT
    elif keycode == KEY_RIGHT:
        direction = LightSim.Dir.RIGHT
    elif keycode == KEY_UP:
        direction = LightSim.Dir.UP
    elif keycode == KEY_DOWN:
        direction = LightSim.Dir.DOWN
    if direction < 0:
        return
    if state == State.AIMING:
        _start_run(direction)
    elif state == State.PLACEMENT:
        if direction == LightSim.Dir.LEFT:
            _move_cursor(0, -1)
        elif direction == LightSim.Dir.RIGHT:
            _move_cursor(0, 1)
        elif direction == LightSim.Dir.UP:
            _move_cursor(-1, 0)
        else:
            _move_cursor(1, 0)


func _handle_escape() -> void:
    if state == State.PLACEMENT:
        state = State.AIMING
        _refresh_hud()
    elif state == State.RUNNING:
        _toggle_pause()
    elif state == State.PAUSED:
        _toggle_pause()
    else:
        _go_menu()


func _aim_at(cell: Vector2i) -> void:
    var start_row := int(level.get("start_row", 0))
    var start_col := int(level.get("start_col", 0))
    var delta_row := cell.y - start_row
    var delta_col := cell.x - start_col
    if absi(delta_row) > absi(delta_col):
        _start_run(
            LightSim.Dir.DOWN if delta_row > 0 else LightSim.Dir.UP
        )
    else:
        _start_run(
            LightSim.Dir.RIGHT if delta_col > 0 else LightSim.Dir.LEFT
        )


func _move_cursor(delta_row: int, delta_col: int) -> void:
    var row := clampi(
        cursor_cell.y + delta_row,
        0,
        int(level.get("height", 1)) - 1
    )
    var col := clampi(
        cursor_cell.x + delta_col,
        0,
        int(level.get("width", 1)) - 1
    )
    cursor_cell = Vector2i(col, row)
    hover_cell = cursor_cell
    board.cursor_cell = cursor_cell
    board.hover_cell = hover_cell
    board.ghost_valid = _can_place(cursor_cell, selected_tile)
    board.queue_redraw()


func _on_minimap_cell(cell: Vector2i) -> void:
    var tile := board.tile_size()
    var view := get_viewport_rect().size
    camera = Vector2(cell.x + 0.5, cell.y + 0.5) * tile
    camera += Vector2.ONE * BOARD_PADDING - view * 0.5
    _clamp_camera()
    board.set_camera(camera, zoom)
    board.queue_redraw()
    _update_minimap()


func _on_viewport_resized() -> void:
    _clamp_camera()
    board.set_camera(camera, zoom)
    board.queue_redraw()


# ---------------------------------------------------------------------
# Update loop
# ---------------------------------------------------------------------

func _process(delta: float) -> void:
    _handle_camera(delta)
    if state == State.RUNNING:
        _advance_run(delta)
    board.set_camera(camera, zoom)
    board.trail_index = trail_index
    board.queue_redraw()
    _update_minimap()
    _stats_label.text = _stats_text()
    _fps_label.visible = Settings.show_fps
    if Settings.show_fps:
        _fps_label.text = "%d FPS" % Engine.get_frames_per_second()


func _handle_camera(delta: float) -> void:
    if _dialog_open:
        return
    if state in [State.PAUSED, State.WIN, State.STOP]:
        return
    var direction := Vector2.ZERO
    if Input.is_key_pressed(KEY_A):
        direction.x -= 1.0
    if Input.is_key_pressed(KEY_D):
        direction.x += 1.0
    if Input.is_key_pressed(KEY_W):
        direction.y -= 1.0
    if Input.is_key_pressed(KEY_S):
        direction.y += 1.0
    if direction == Vector2.ZERO:
        return
    camera += direction.normalized() * CAMERA_SPEED * delta
    _clamp_camera()


func _advance_run(delta: float) -> void:
    if sim == null:
        return
    elapsed += delta
    step_timer += delta
    var last_index := sim.trail.size() - 1
    while step_timer >= STEP_INTERVAL and trail_index < last_index:
        step_timer -= STEP_INTERVAL
        trail_index += 1
        var result: Dictionary = sim.results[trail_index - 1]
        if bool(result.get("reflected", false)):
            Audio.play_sfx(
                "res://assets/sounds/hit_mirror.wav", 0.35
            )
        elif bool(result.get("wrapped", false)):
            Audio.play_sfx(
                "res://assets/sounds/hit_mirror.wav", 0.22
            )
    if trail_index >= last_index:
        _finish_run()


# ---------------------------------------------------------------------
# Camera helpers
# ---------------------------------------------------------------------

func _center_camera() -> void:
    var tile := board.tile_size()
    var start_row := int(level.get("start_row", 0))
    var start_col := int(level.get("start_col", 0))
    var view := get_viewport_rect().size
    camera = Vector2(
        BOARD_PADDING + (start_col + 0.5) * tile,
        BOARD_PADDING + (start_row + 0.5) * tile
    ) - view * 0.5
    _clamp_camera()


func _fit_zoom() -> void:
    var view := get_viewport_rect().size - Vector2(40, 40)
    var width := float(int(level.get("width", 1)))
    var height := float(int(level.get("height", 1)))
    var world := Vector2(
        width * Board.BASE_TILE + BOARD_PADDING * 2.0,
        height * Board.BASE_TILE + BOARD_PADDING * 2.0
    )
    var fit := minf(view.x / world.x, view.y / world.y)
    zoom = clampf(fit, 0.65, 1.0)
    board.set_camera(camera, zoom)


func _clamp_camera() -> void:
    var view := get_viewport_rect().size
    var world := board.world_size()
    if world.x <= view.x:
        camera.x = (world.x - view.x) * 0.5
    else:
        camera.x = clampf(camera.x, 0.0, world.x - view.x)
    if world.y <= view.y:
        camera.y = (world.y - view.y) * 0.5
    else:
        camera.y = clampf(camera.y, 0.0, world.y - view.y)


func _zoom(factor: float, anchor: Vector2) -> void:
    var old_tile := board.tile_size()
    var new_zoom := clampf(zoom * factor, 0.6, 1.65)
    if absf(new_zoom - zoom) < 0.001:
        return
    var world_point := (
        anchor + camera - Vector2.ONE * BOARD_PADDING
    ) / old_tile
    zoom = new_zoom
    var new_tile := Board.BASE_TILE * zoom
    camera = world_point * new_tile - anchor
    camera += Vector2.ONE * BOARD_PADDING
    _clamp_camera()
    board.set_camera(camera, zoom)
    board.queue_redraw()


# ---------------------------------------------------------------------
# Board and HUD refresh
# ---------------------------------------------------------------------

func _refresh_hud() -> void:
    _level_label.text = "%d  ·  %s" % [
        int(level.get("number", level_index + 1)),
        str(level.get("name", "Level")),
    ]
    _state_label.text = _state_text()
    _stats_label.text = _stats_text()
    _hints_label.text = _hints_text()
    _hints_label.visible = true
    _palette_visible = state == State.PLACEMENT
    _palette_panel.visible = _palette_visible
    _palette_box.visible = _palette_visible
    _refresh_palette()
    _update_board_state()
    _minimap.configure(
        level,
        placements,
        _light_cell(),
        camera,
        board.tile_size()
    )
    _update_minimap()


func _refresh_palette() -> void:
    for tile in _palette_buttons:
        var button: Button = _palette_buttons[tile]
        var selected: bool = str(tile) == selected_tile
        var fill := (
            UITheme.ACCENT_DARK if selected else UITheme.PANEL_LIGHT
        )
        var border := UITheme.GOLD if selected else UITheme.BORDER
        button.add_theme_stylebox_override(
            "normal", UITheme.make_style(fill, border, 8, 2)
        )


func _update_board_state() -> void:
    board.configure(level, placements)
    if sim != null:
        board.trail = sim.trail
    else:
        board.trail = [Vector2i(
            int(level.get("start_col", 0)),
            int(level.get("start_row", 0))
        )]
    board.trail_index = trail_index
    board.aim_direction = aim_direction
    board.selected_tile = selected_tile
    board.hover_cell = hover_cell
    board.cursor_cell = cursor_cell
    board.show_ghost = state == State.PLACEMENT
    board.show_arrow = state in [
        State.AIMING, State.PLACEMENT, State.RUNNING, State.WIN
    ]
    var cell := hover_cell if hover_cell.x >= 0 else cursor_cell
    board.ghost_valid = _can_place(cell, selected_tile)
    board.set_camera(camera, zoom)
    board.queue_redraw()


func _update_minimap() -> void:
    if _minimap == null or level.is_empty():
        return
    _minimap.update_state(
        _light_cell(),
        camera,
        board.tile_size(),
        get_viewport_rect().size
    )


func _light_cell() -> Vector2i:
    if sim != null and not sim.trail.is_empty():
        return sim.trail[mini(trail_index, sim.trail.size() - 1)]
    return Vector2i(
        int(level.get("start_col", 0)),
        int(level.get("start_row", 0))
    )


func _state_text() -> String:
    match state:
        State.AIMING:
            return "AIMING  -  choose a direction"
        State.PLACEMENT:
            return "BUILDING  -  place mirrors, then Tab"
        State.RUNNING:
            return "LIGHT RUNNING"
        State.PAUSED:
            return "PAUSED"
        State.WIN:
            return "LEVEL COMPLETE"
        State.STOP:
            return "LIGHT STOPPED"
    return ""


func _hints_text() -> String:
    if state == State.PLACEMENT:
        return (
            "1-4 select  ·  click place  ·  RMB remove\n"
            + "Z undo  ·  C clear  ·  Tab back\n"
            + "Arrows move cursor  ·  Enter place"
        )
    if state == State.RUNNING:
        return "The beam is moving...\nP pause  ·  R restart"
    return (
        "Arrows aim and fire  ·  Tab build\n"
        + "WASD camera  ·  wheel zoom\n"
        + "R reset  ·  N/B level  ·  P pause"
    )


func _stats_text() -> String:
    return "TIME %s   MOVES %d   BEST %s" % [
        _format_time(elapsed),
        moves,
        _best_text(),
    ]


func _best_text() -> String:
    if best_record.is_empty():
        return "—"
    var value := float(best_record.get("best_time", 0.0))
    if value <= 0.0:
        return "—"
    return _format_time(value)


func _format_time(seconds: float) -> String:
    var value := maxf(0.0, seconds)
    if value < 60.0:
        return "%.1fs" % value
    var minutes := int(value / 60.0)
    var remainder := value - minutes * 60.0
    return "%d:%02d.%d" % [
        minutes,
        int(remainder),
        int((remainder - int(remainder)) * 10.0),
    ]


func _can_place(cell: Vector2i, tile: String) -> bool:
    if cell.x < 0 or cell.y < 0:
        return false
    if placements.has(cell):
        return false
    var current := LevelParser.tile_at(level, cell.y, cell.x)
    if not LevelParser.is_placeable(current):
        return false
    return LevelParser.is_mirror(tile) or tile == "+"


func _first_placeable() -> Vector2i:
    var width := int(level.get("width", 0))
    var height := int(level.get("height", 0))
    for row in range(height):
        for col in range(width):
            if LevelParser.is_placeable(
                LevelParser.tile_at(level, row, col)
            ):
                return Vector2i(col, row)
    return Vector2i(-1, -1)


func _open_settings() -> void:
    if state in [State.AIMING, State.PLACEMENT, State.RUNNING]:
        resume_state = state
        _set_state(State.PAUSED)
    _dialog_open = true
    var dialog := SETTINGS_SCENE.instantiate()
    add_child(dialog)
    dialog.tree_exited.connect(_on_dialog_closed)


func _on_dialog_closed() -> void:
    _dialog_open = false
