extends SceneTree

## 无头冒烟测试：加载主场景并验证关卡、反射、通关与放置逻辑。
##
## 运行方式：
##   godot --headless --path <工程目录> --script res://tests/smoke_test.gd

var _failures: Array[String] = []

func _initialize() -> void:
    var scene := load("res://scenes/main.tscn") as PackedScene
    if scene == null:
        _failures.append("无法加载 main.tscn")
        _finish()
        return
    var game := scene.instantiate() as LightPuzzleGame
    root.add_child(game)
    await process_frame
    await process_frame

    _test_level(game)
    _test_all_levels(game)
    _test_reflections()
    _test_light_path(game)
    _test_placement(game)
    await _test_input(game)
    _test_settings(game)
    game.audio.stop_all_sfx()
    await process_frame
    await process_frame
    root.remove_child(game)
    game.free()
    await process_frame
    _finish()

func _test_level(game: LightPuzzleGame) -> void:
    _expect(game.levels.size() > 0, "应至少加载一个关卡")
    _expect(game.map_data.size() > 0, "地图数据应已加载")
    _expect(game.light != null, "光线节点应已创建")
    _expect(
        game.state == LightPuzzleGame.GameState.AIMING,
        "初始状态应为 AIMING"
    )
    _expect(game.hud != null, "HUD 应已创建")
    _expect(game.audio != null, "音频管理器应已创建")
    _expect(game.sounds.size() == 6, "应生成 6 个提示音")

func _test_all_levels(game: LightPuzzleGame) -> void:
    for index in game.levels.size():
        _expect(
            game._setup_level(index),
            "第 %d 关应能正常载入" % (index + 1)
        )
    game._setup_level(0)

func _test_reflections() -> void:
    _expect(
        LightSprite.reflect_direction("/", "right") == "up",
        "斜杠镜：向右应反射向上"
    )
    _expect(
        LightSprite.reflect_direction("\\", "right") == "down",
        "反斜杠镜：向右应反射向下"
    )
    _expect(
        LightSprite.reflect_direction("X", "up") == "right",
        "双面镜：向上应反射向右"
    )
    _expect(
        LightSprite.reflect_direction(" ", "right") == "right",
        "非镜面应保持原方向"
    )

func _test_light_path(game: LightPuzzleGame) -> void:
    game._start_light_movement("right")
    _expect(
        game.state == LightPuzzleGame.GameState.RUNNING,
        "按下方向后应进入 RUNNING"
    )
    for _step in 40:
        if game.state != LightPuzzleGame.GameState.RUNNING:
            break
        game._step_light()
    _expect(
        game.state == LightPuzzleGame.GameState.WIN,
        "光线应沿直线到达终点"
    )
    _expect(game.level_completed, "通关标志应为 true")

func _test_placement(game: LightPuzzleGame) -> void:
    game._setup_level(0)
    game._toggle_placement_mode()
    _expect(
        game.state == LightPuzzleGame.GameState.PLACEMENT,
        "按 Tab 应进入放置模式"
    )
    game._select_item_by_key(KEY_2)
    _expect(game.selected_item == "\\", "按 2 应选中反斜杠镜")
    var cell := Vector2i(5, 1)
    game._place_item_at(cell)
    _expect(
        MapReader.get_tile(game.map_data, cell) == "\\",
        "放置后地图数据应更新"
    )
    _expect(game._find_tile_node(cell) != null, "放置后应生成节点")
    game._remove_item_at(cell)
    _expect(
        MapReader.get_tile(game.map_data, cell) == " ",
        "删除后地图数据应恢复空地"
    )
    _expect(game._find_tile_node(cell) == null, "删除后节点应移除")

func _test_input(game: LightPuzzleGame) -> void:
    game._setup_level(0)
    await _press_key(KEY_RIGHT)
    _expect(
        game.state == LightPuzzleGame.GameState.RUNNING,
        "方向键事件应触发光线"
    )
    await _press_key(KEY_R)
    _expect(
        game.state == LightPuzzleGame.GameState.AIMING,
        "R 键应重置关卡"
    )
    await _press_key(KEY_TAB)
    _expect(
        game.state == LightPuzzleGame.GameState.PLACEMENT,
        "Tab 键应切换放置模式"
    )
    await _press_key(KEY_TAB)
    _expect(
        game.state == LightPuzzleGame.GameState.AIMING,
        "再次按 Tab 应退出放置模式"
    )
    game.hud.toggle_settings()
    await _press_key(KEY_TAB)
    _expect(
        game.state == LightPuzzleGame.GameState.AIMING,
        "设置面板打开时 Tab 不应切换模式"
    )
    game.hud.toggle_settings()
    await _press_key(KEY_P)
    _expect(
        game.state == LightPuzzleGame.GameState.PAUSED,
        "P 键应暂停游戏"
    )
    await _press_key(KEY_P)
    _expect(
        game.state == LightPuzzleGame.GameState.AIMING,
        "再次按 P 应恢复游戏"
    )

func _test_settings(game: LightPuzzleGame) -> void:
    game.hud.toggle_settings()
    _expect(game.hud.is_settings_open(), "齿轮按钮应打开设置面板")
    game.hud._panel._slider.value = 0.25
    _expect(
        is_equal_approx(game.audio.volume, 0.25),
        "音量滑条应联动音频管理器"
    )
    game.hud._panel.close_panel()
    _expect(not game.hud.is_settings_open(), "关闭按钮应隐藏设置面板")

func _press_key(keycode: int) -> void:
    var event := InputEventKey.new()
    event.keycode = keycode
    event.physical_keycode = keycode
    event.pressed = true
    Input.parse_input_event(event)
    await process_frame

func _expect(condition: bool, message: String) -> void:
    if not condition:
        _failures.append(message)

func _finish() -> void:
    if _failures.is_empty():
        print("SMOKE TEST PASSED")
        quit(0)
        return
    for message in _failures:
        print("FAIL: %s" % message)
    quit(1)
