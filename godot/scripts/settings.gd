extends Node

## Persistent player settings, stored in user://settings.cfg.

signal changed

const SETTINGS_PATH := "user://settings.cfg"

var music_volume: float = 0.55
var sfx_volume: float = 0.8
var music_enabled: bool = true
var sfx_enabled: bool = true
var fullscreen: bool = false
var show_fps: bool = false
var last_user: String = ""


func _ready() -> void:
    load_settings()
    apply_display()


func load_settings() -> void:
    var config := ConfigFile.new()
    if config.load(SETTINGS_PATH) != OK:
        return
    music_volume = clampf(
        float(config.get_value("audio", "music_volume", 0.55)),
        0.0,
        1.0
    )
    sfx_volume = clampf(
        float(config.get_value("audio", "sfx_volume", 0.8)),
        0.0,
        1.0
    )
    music_enabled = bool(
        config.get_value("audio", "music_enabled", true)
    )
    sfx_enabled = bool(
        config.get_value("audio", "sfx_enabled", true)
    )
    fullscreen = bool(
        config.get_value("display", "fullscreen", false)
    )
    show_fps = bool(
        config.get_value("display", "show_fps", false)
    )
    last_user = str(
        config.get_value("account", "last_user", "")
    )


func save_settings() -> void:
    var config := ConfigFile.new()
    config.set_value("audio", "music_volume", music_volume)
    config.set_value("audio", "sfx_volume", sfx_volume)
    config.set_value("audio", "music_enabled", music_enabled)
    config.set_value("audio", "sfx_enabled", sfx_enabled)
    config.set_value("display", "fullscreen", fullscreen)
    config.set_value("display", "show_fps", show_fps)
    config.set_value("account", "last_user", last_user)
    config.save(SETTINGS_PATH)


func apply_display() -> void:
    if fullscreen:
        DisplayServer.window_set_mode(
            DisplayServer.WINDOW_MODE_FULLSCREEN
        )
    else:
        DisplayServer.window_set_mode(
            DisplayServer.WINDOW_MODE_WINDOWED
        )


func set_fullscreen(value: bool) -> void:
    fullscreen = value
    apply_display()
    save_settings()
    changed.emit()


func set_music_volume(value: float) -> void:
    music_volume = clampf(value, 0.0, 1.0)
    save_settings()
    changed.emit()


func set_sfx_volume(value: float) -> void:
    sfx_volume = clampf(value, 0.0, 1.0)
    save_settings()
    changed.emit()


func set_music_enabled(value: bool) -> void:
    music_enabled = value
    save_settings()
    changed.emit()


func set_sfx_enabled(value: bool) -> void:
    sfx_enabled = value
    save_settings()
    changed.emit()


func set_show_fps(value: bool) -> void:
    show_fps = value
    save_settings()
    changed.emit()


func music_gain() -> float:
    if not music_enabled:
        return 0.0
    return clampf(music_volume, 0.0, 1.0)


func sfx_gain() -> float:
    if not sfx_enabled:
        return 0.0
    return clampf(sfx_volume, 0.0, 1.0)
