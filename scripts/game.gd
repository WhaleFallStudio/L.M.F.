# Mulan Permissive Software License, Version 2
#
# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
#
# January 2020 http://license.coscl.org.cn/MulanPSL2
#
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the
# Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#          http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY
# KIND, EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
# NON-INFRINGEMENT, MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.

## 游戏主场景：关卡加载、光线模拟、相机、输入与存档。
##
## 对应原 Python 工程中的 play.py。原实现每帧用 pygame.draw 重绘整个
## 画面；这里改为节点树 + _draw()，相机交给 Camera2D，HUD 交给 CanvasLayer。
class_name LightPuzzleGame
extends Node2D

enum GameState {
    AIMING,
    RUNNING,
    WIN,
    STOP,
    PAUSED,
    PLACEMENT
}

const TILE_SIZE := 50
const MOVE_INTERVAL := 0.05
const CAMERA_SPEED := 320.0
const MAP_PATH := "res://assets/maps/part0/map0.txt"
const MUSIC_PATH := "res://assets/sounds/bgm.ogg"
const SAVE_DIR := "user://data/use_time/part0"

const COLOR_ALERT := Color(1.0, 0.196, 0.196)
const COLOR_SUCCESS := Color(0.196, 1.0, 0.196)

const ITEM_KEYS := {
    KEY_1: "/",
    KEY_2: "\\",
    KEY_3: "X",
    KEY_4: "+"
}

const PLACEABLE_TILES := ["/", "\\", "X", "x", "+"]

const DEFAULT_MAP_ROWS := [
    "##########",
    "#@   $   #",
    "# #    # #",
    "#  /   X #",
    "# #    # #",
    "##########"
]

var settings: GameSettings
var audio: AudioManager
var hud: Hud
var board: Node2D
var background: BoardBackground
var camera: Camera2D
var light: LightSprite

var levels: Array[Dictionary] = []
var current_level := 0
var map_data: Array[Array] = []
var start_cell := Vector2i(-1, -1)

var state := GameState.AIMING
var placement_mode := false
var selected_item := "/"
var available_items: Array[String] = ["/", "\\", "X", "+"]
var item_index := 0

var level_time := 0
var total_moves := 0
var level_completed := false
var level_start_msec := 0
var move_timer := 0.0

var sounds := {}

func _ready() -> void:
    settings = GameSettings.new()
    var view_size := get_viewport_rect().size
    settings.apply_view_size(int(view_size.x), int(view_size.y))
    _create_audio()
    _create_board_nodes()
    _create_hud()
    _load_sounds()
    _try_start_background_music()
    _load_levels()
    _setup_level(0)
    print("L.M.F. - Light Mirror Flag %s 已启动。" % settings.cnt_version)

func _process(delta: float) -> void:
    _update_camera(delta)
    if state == GameState.RUNNING:
        var elapsed := Time.get_ticks_msec() - level_start_msec
        level_time = int(float(elapsed) / 1000.0)
        move_timer += delta
        if move_timer >= MOVE_INTERVAL:
            move_timer = 0.0
            _step_light()
    _update_hud()

func _input(event: InputEvent) -> void:
    if not (event is InputEventKey):
        return
    var key_event := event as InputEventKey
    if not key_event.pressed or key_event.echo:
        return
    _handle_key_press(key_event.keycode)

func _unhandled_input(event: InputEvent) -> void:
    if not (event is InputEventMouseButton):
        return
    var mouse_event := event as InputEventMouseButton
    if not mouse_event.pressed:
        return
    if mouse_event.button_index != MOUSE_BUTTON_LEFT:
        return
    _handle_mouse_click()

func _create_audio() -> void:
    audio = AudioManager.new()
    audio.name = "AudioManager"
    add_child(audio)

func _create_board_nodes() -> void:
    board = Node2D.new()
    board.name = "Board"
    add_child(board)

    background = BoardBackground.new()
    background.name = "Background"
    board.add_child(background)

    camera = Camera2D.new()
    camera.name = "GameCamera"
    camera.position_smoothing_enabled = false
    add_child(camera)

func _create_hud() -> void:
    hud = Hud.new()
    hud.name = "Hud"
    hud.settings = settings
    hud.audio = audio
    hud.music_volume_changed.connect(_on_music_volume_changed)
    add_child(hud)

func _load_sounds() -> void:
    sounds["move"] = audio.make_beep(440.0, 0.10)
    sounds["mirror"] = audio.make_beep(554.0, 0.15)
    sounds["win"] = audio.make_beep(659.0, 0.30)
    sounds["lose"] = audio.make_beep(220.0, 0.30)
    sounds["wrap"] = audio.make_beep(330.0, 0.08)
    sounds["place"] = audio.make_beep(880.0, 0.05)

func _try_start_background_music() -> void:
    if FileAccess.file_exists(MUSIC_PATH):
        audio.start_background_music(MUSIC_PATH, true)

func _load_levels() -> void:
    levels = MapReader.read_map_file(MAP_PATH)
    if levels.is_empty():
        push_warning("未能加载地图文件，改用内置默认关卡。")
        levels.append(_build_default_level())

func _build_default_level() -> Dictionary:
    var rows: Array[String] = []
    for row_text in DEFAULT_MAP_ROWS:
        rows.append(row_text)
    return MapReader.parse_level_lines(rows, 1)

func _setup_level(index: int) -> bool:
    if index < 0 or index >= levels.size():
        return false
    current_level = index
    _clear_board()

    var level: Dictionary = levels[index]
    map_data = _copy_map(level["map_data"])
    start_cell = level["start_cell"]
    background.configure(
        int(level["width"]),
        int(level["height"]),
        TILE_SIZE
    )
    _build_tiles(level)
    _create_light()

    state = GameState.AIMING
    placement_mode = false
    level_completed = false
    total_moves = 0
    move_timer = 0.0
    level_time = 0
    level_start_msec = Time.get_ticks_msec()

    _center_camera()
    _update_hud()
    return true

func _clear_board() -> void:
    light = null
    for child in board.get_children():
        if child != background:
            child.free()

func _copy_map(source: Array) -> Array[Array]:
    var copied: Array[Array] = []
    for row in source:
        var new_row: Array = []
        for cell in row:
            new_row.append(str(cell))
        copied.append(new_row)
    return copied

func _build_tiles(level: Dictionary) -> void:
    var walls: Array = level["walls"]
    for entry in walls:
        var data: Dictionary = entry
        var wall := WallTile.new()
        wall.name = "Wall"
        wall.configure(data["cell"], TILE_SIZE, str(data["type"]))
        board.add_child(wall)

    var mirrors: Array = level["mirrors"]
    for entry in mirrors:
        var data: Dictionary = entry
        var mirror_type := str(data["type"])
        if mirror_type == "X" or mirror_type == "x":
            var double_mirror := DoubleMirrorTile.new()
            double_mirror.name = "DoubleMirror"
            double_mirror.configure(data["cell"], TILE_SIZE, mirror_type)
            board.add_child(double_mirror)
        else:
            var mirror := MirrorTile.new()
            mirror.name = "Mirror"
            mirror.configure(data["cell"], TILE_SIZE, mirror_type)
            board.add_child(mirror)

    var goals: Array = level["goals"]
    for entry in goals:
        var data: Dictionary = entry
        var goal := GoalTile.new()
        goal.name = "Goal"
        goal.configure(data["cell"], TILE_SIZE, str(data["type"]))
        board.add_child(goal)

    for row in map_data.size():
        var cells: Array = map_data[row]
        for col in cells.size():
            if str(cells[col]) != "+":
                continue
            var placeholder := PlaceholderTile.new()
            placeholder.name = "Placeholder"
            placeholder.configure(Vector2i(col, row), TILE_SIZE)
            board.add_child(placeholder)

func _create_light() -> void:
    light = LightSprite.new()
    light.name = "Light"
    light.setup(start_cell, TILE_SIZE)
    board.add_child(light)

func _center_camera() -> void:
    var center := Vector2(start_cell) + Vector2(0.5, 0.5)
    camera.position = center * float(TILE_SIZE)

func _update_camera(delta: float) -> void:
    if hud != null and hud.is_settings_open():
        return
    var direction := Vector2.ZERO
    if Input.is_action_pressed("ui_left"):
        direction.x -= 1.0
    if Input.is_action_pressed("ui_right"):
        direction.x += 1.0
    if Input.is_action_pressed("ui_up"):
        direction.y -= 1.0
    if Input.is_action_pressed("ui_down"):
        direction.y += 1.0
    if Input.is_physical_key_pressed(KEY_A):
        direction.x -= 1.0
    if Input.is_physical_key_pressed(KEY_D):
        direction.x += 1.0
    if Input.is_physical_key_pressed(KEY_W):
        direction.y -= 1.0
    if Input.is_physical_key_pressed(KEY_S):
        direction.y += 1.0
    if direction == Vector2.ZERO:
        return
    camera.position += direction.normalized() * CAMERA_SPEED * delta

func _step_light() -> void:
    if light == null or not light.is_moving():
        return
    var cell := light.get_cell()
    var direction_name := light.get_direction()
    var offset: Vector2i = LightSprite.DIRECTIONS[direction_name]
    var next := cell + offset
    var height := map_data.size()
    var width := 0
    if height > 0:
        width = map_data[0].size()
    if width == 0:
        return

    if next.x < 0:
        next.x = width - 1
        _play_sound("wrap")
    elif next.x >= width:
        next.x = 0
        _play_sound("wrap")
    if next.y < 0:
        next.y = height - 1
        _play_sound("wrap")
    elif next.y >= height:
        next.y = 0
        _play_sound("wrap")

    var tile := MapReader.get_tile(map_data, next)
    if tile in ["/", "\\", "X", "x"]:
        var new_direction := LightSprite.reflect_direction(
            tile,
            direction_name
        )
        light.set_direction(new_direction)
        light.set_cell(next)
        _play_sound("mirror")
    elif tile == "#":
        _stop_light("撞上了不透光的墙")
    elif tile == "$" or tile == "¥":
        light.set_cell(next)
        _complete_level(true)
    else:
        light.set_cell(next)

func _start_light_movement(direction_name: String) -> void:
    if state != GameState.AIMING or light == null:
        return
    light.set_direction(direction_name)
    state = GameState.RUNNING
    total_moves += 1
    level_start_msec = Time.get_ticks_msec()
    level_time = 0
    move_timer = 0.0
    _play_sound("move")

func _stop_light(reason: String) -> void:
    if light != null:
        light.stop()
    state = GameState.STOP
    _play_sound("lose")
    print("光线停止：%s" % reason)

func _complete_level(success: bool) -> void:
    if light != null:
        light.stop()
    level_completed = success
    if success:
        state = GameState.WIN
        _save_level_time()
        _play_sound("win")
        print(
            "关卡完成！用时 %d 秒，步数 %d。" % [level_time, total_moves]
        )
    else:
        state = GameState.STOP
        _play_sound("lose")

func _save_level_time() -> void:
    if current_level < 0 or current_level >= levels.size():
        return
    DirAccess.make_dir_recursive_absolute(SAVE_DIR)
    var level: Dictionary = levels[current_level]
    var file_path := "%s/level_%d.json" % [
        SAVE_DIR,
        int(level["level_number"])
    ]
    var payload := {
        "level": level["level_number"],
        "time_seconds": level_time,
        "moves": total_moves,
        "completed": level_completed
    }
    var file := FileAccess.open(file_path, FileAccess.WRITE)
    if file == null:
        push_warning("无法写入通关时间：%s" % file_path)
        return
    file.store_string(JSON.stringify(payload, "    "))
    file.close()

func _reset_level() -> void:
    _setup_level(current_level)

func _next_level() -> void:
    if current_level < levels.size() - 1:
        _setup_level(current_level + 1)

func _previous_level() -> void:
    if current_level > 0:
        _setup_level(current_level - 1)

func _toggle_pause() -> void:
    if state == GameState.PAUSED:
        if light != null and light.is_moving():
            state = GameState.RUNNING
        else:
            state = GameState.AIMING
    elif state == GameState.RUNNING or state == GameState.AIMING:
        state = GameState.PAUSED

func _toggle_placement_mode() -> void:
    if state == GameState.AIMING and not placement_mode:
        placement_mode = true
        state = GameState.PLACEMENT
    elif state == GameState.PLACEMENT:
        placement_mode = false
        state = GameState.AIMING

func _select_next_item() -> void:
    if not placement_mode:
        return
    item_index = (item_index + 1) % available_items.size()
    selected_item = available_items[item_index]

func _select_item_by_key(keycode: int) -> void:
    if not placement_mode or not ITEM_KEYS.has(keycode):
        return
    selected_item = str(ITEM_KEYS[keycode])
    item_index = available_items.find(selected_item)

func _handle_key_press(keycode: int) -> void:
    if keycode == KEY_ESCAPE:
        _quit_game()
        return
    if hud != null and hud.is_settings_open():
        return
    match keycode:
        KEY_R:
            _reset_level()
            _play_sound("move")
        KEY_P:
            _toggle_pause()
        KEY_ENTER, KEY_KP_ENTER:
            if state == GameState.WIN:
                _next_level()
        KEY_TAB:
            _toggle_placement_mode()
        KEY_DELETE, KEY_BACKSPACE:
            if placement_mode and light != null:
                _remove_item_at(light.get_cell())
        KEY_N:
            _next_level()
        KEY_B:
            _previous_level()
        KEY_Q:
            if state == GameState.PLACEMENT:
                _select_next_item()
        KEY_1, KEY_2, KEY_3, KEY_4:
            if state == GameState.PLACEMENT:
                _select_item_by_key(keycode)
        KEY_LEFT:
            if state == GameState.AIMING:
                _start_light_movement("left")
        KEY_RIGHT:
            if state == GameState.AIMING:
                _start_light_movement("right")
        KEY_UP:
            if state == GameState.AIMING:
                _start_light_movement("up")
        KEY_DOWN:
            if state == GameState.AIMING:
                _start_light_movement("down")

func _handle_mouse_click() -> void:
    if state != GameState.PLACEMENT or not placement_mode:
        return
    var world_position := get_global_mouse_position()
    var cell := Vector2i(
        int(floor(world_position.x / float(TILE_SIZE))),
        int(floor(world_position.y / float(TILE_SIZE)))
    )
    _place_item_at(cell)

func _place_item_at(cell: Vector2i) -> void:
    if not placement_mode:
        return
    if not _is_inside_map(cell):
        return
    var current := MapReader.get_tile(map_data, cell)
    if current != " " and current != "+":
        return
    var existing := _find_tile_node(cell)
    if existing != null:
        existing.free()
    MapReader.set_tile(map_data, cell, selected_item)
    _spawn_tile(selected_item, cell)
    _play_sound("place")

func _remove_item_at(cell: Vector2i) -> void:
    if not placement_mode:
        return
    var current := MapReader.get_tile(map_data, cell)
    if not (current in PLACEABLE_TILES):
        return
    MapReader.set_tile(map_data, cell, " ")
    var node := _find_tile_node(cell)
    if node != null:
        node.free()
    _play_sound("place")

func _spawn_tile(item: String, cell: Vector2i) -> void:
    if item == "/" or item == "\\":
        var mirror := MirrorTile.new()
        mirror.name = "Mirror"
        mirror.configure(cell, TILE_SIZE, item)
        board.add_child(mirror)
    elif item == "X" or item == "x":
        var double_mirror := DoubleMirrorTile.new()
        double_mirror.name = "DoubleMirror"
        double_mirror.configure(cell, TILE_SIZE, item)
        board.add_child(double_mirror)
    elif item == "+":
        var placeholder := PlaceholderTile.new()
        placeholder.name = "Placeholder"
        placeholder.configure(cell, TILE_SIZE)
        board.add_child(placeholder)

func _find_tile_node(cell: Vector2i) -> BoardTile:
    for child in board.get_children():
        if child is BoardTile:
            var tile := child as BoardTile
            if tile.grid_cell == cell:
                return tile
    return null

func _is_inside_map(cell: Vector2i) -> bool:
    if cell.x < 0 or cell.y < 0:
        return false
    if cell.y >= map_data.size():
        return false
    return cell.x < map_data[cell.y].size()

func _play_sound(sound_name: String) -> void:
    if sounds.has(sound_name):
        audio.play_stream(sounds[sound_name] as AudioStream)

func _camera_world_rect() -> Rect2:
    var view_size := get_viewport_rect().size / camera.zoom
    var top_left := camera.global_position - view_size * 0.5
    return Rect2(top_left, view_size)

func _get_state_text() -> String:
    match state:
        GameState.AIMING:
            return "Aiming: Press arrow keys to set direction"
        GameState.RUNNING:
            return "Running: Light moving"
        GameState.WIN:
            return "Victory! Light reached goal"
        GameState.STOP:
            return "Stopped: Light cannot continue"
        GameState.PAUSED:
            return "Paused: Press P to resume"
        GameState.PLACEMENT:
            return "Placement: Click to place items"
    return "Unknown"

func _update_hud() -> void:
    if hud == null:
        return
    hud.set_state_text(_get_state_text())
    hud.set_level_text(
        "Level: %d/%d" % [current_level + 1, levels.size()]
    )
    hud.set_stats_text(
        "Time: %ds | Moves: %d" % [level_time, total_moves]
    )
    hud.set_placement(placement_mode, selected_item)

    var light_cell := Vector2i(-1, -1)
    if light != null:
        light_cell = light.get_cell()
        hud.set_debug_text(
            "Light: (%d,%d) | Dir: %s" % [
                light_cell.y,
                light_cell.x,
                light.get_direction()
            ]
        )
    else:
        hud.set_debug_text("")
    hud.refresh_minimap(map_data, light_cell, _camera_world_rect())

    if state == GameState.PAUSED:
        hud.set_overlay("GAME PAUSED", "", COLOR_ALERT)
    elif state == GameState.WIN:
        hud.set_overlay("LEVEL COMPLETE!", "", COLOR_SUCCESS)
    elif state == GameState.STOP and not level_completed:
        hud.set_overlay(
            "LIGHT STOPPED",
            "Press R to reset",
            COLOR_ALERT
        )
    else:
        hud.clear_overlay()

func _on_music_volume_changed(value: float) -> void:
    audio.set_music_volume(value)

func _quit_game() -> void:
    audio.stop_background_music()
    get_tree().quit()
