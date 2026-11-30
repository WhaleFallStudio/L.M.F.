extends SceneTree

## 截图脚本：以真实渲染模式启动主场景并保存四种界面状态。
##
## 运行方式：
##   godot --path <工程目录> --script res://tests/capture.gd

const OUTPUT_DIR := "res://screenshots"

func _initialize() -> void:
    DirAccess.make_dir_recursive_absolute(OUTPUT_DIR)
    AudioServer.set_bus_mute(0, true)
    var scene := load("res://scenes/main.tscn") as PackedScene
    var game := scene.instantiate() as LightPuzzleGame
    root.add_child(game)
    await process_frame
    await process_frame
    await _capture("01_aiming.png")

    game._toggle_placement_mode()
    await _capture("02_placement.png")
    game._toggle_placement_mode()

    game.hud.toggle_settings()
    await _capture("03_settings.png")
    game.hud.toggle_settings()

    game._start_light_movement("right")
    for _step in 40:
        if game.state == LightPuzzleGame.GameState.WIN:
            break
        game._step_light()
    await _capture("04_win.png")

    game.audio.stop_all_sfx()
    root.remove_child(game)
    game.free()
    quit(0)

func _capture(file_name: String) -> void:
    await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    var path := "%s/%s" % [OUTPUT_DIR, file_name]
    var error := image.save_png(path)
    print("saved %s -> %s" % [path, error_string(error)])
