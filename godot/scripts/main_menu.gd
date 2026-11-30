extends Control

## Title screen for the Godot build.

const LOGIN_SCENE := preload("res://scenes/login.tscn")
const SETTINGS_SCENE := preload("res://scenes/settings.tscn")

var _continue_button: Button
var _login_button: Button
var _user_label: Label
var _play_button: Button


func _ready() -> void:
    UITheme.add_background(self)
    _build()
    Audio.play_music()
    _refresh_account()
    _refresh_continue()
    GameData.records_changed.connect(_refresh_continue)
    GameData.user_changed.connect(_refresh_account)
    if _play_button != null:
        _play_button.grab_focus()


func _build() -> void:
    var icon := TextureRect.new()
    icon.texture = load("res://icon.png")
    icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    icon.position = Vector2(64, 56)
    icon.size = Vector2(72, 72)
    icon.custom_minimum_size = Vector2(72, 72)
    icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(icon)

    var title := UITheme.make_label("LIGHT MIRROR FLAG", 30, UITheme.TEXT)
    title.position = Vector2(152, 60)
    add_child(title)
    var subtitle := UITheme.make_label(
        "Whale Fall Studio  ·  v2.2", 16, UITheme.MUTED
    )
    subtitle.position = Vector2(154, 100)
    add_child(subtitle)

    var hero := UITheme.make_label(
        "GUIDE THE LIGHT", 34, UITheme.ACCENT
    )
    hero.position = Vector2(62, 172)
    add_child(hero)
    var tagline := UITheme.make_label(
        "Bend the light. Reach the star.",
        16,
        UITheme.MUTED
    )
    tagline.position = Vector2(64, 218)
    add_child(tagline)

    _user_label = UITheme.make_label("", 15, UITheme.DIM)
    _user_label.position = Vector2(64, 252)
    add_child(_user_label)

    var box := VBoxContainer.new()
    box.position = Vector2(64, 286)
    box.custom_minimum_size = Vector2(268, 0)
    box.add_theme_constant_override("separation", 6)
    add_child(box)

    _play_button = UITheme.make_button("Play", true)
    _play_button.custom_minimum_size = Vector2(268, 42)
    _play_button.pressed.connect(_on_play)
    box.add_child(_play_button)

    _continue_button = UITheme.make_button("Continue")
    _continue_button.custom_minimum_size = Vector2(268, 42)
    _continue_button.pressed.connect(_on_continue)
    box.add_child(_continue_button)

    var help := UITheme.make_button("Help")
    help.custom_minimum_size = Vector2(268, 42)
    help.pressed.connect(_on_help)
    box.add_child(help)

    var about := UITheme.make_button("About")
    about.custom_minimum_size = Vector2(268, 42)
    about.pressed.connect(_on_about)
    box.add_child(about)

    _login_button = UITheme.make_button("Login / Register")
    _login_button.custom_minimum_size = Vector2(268, 42)
    _login_button.pressed.connect(_on_login)
    box.add_child(_login_button)

    var quit := UITheme.make_button("Quit")
    quit.custom_minimum_size = Vector2(268, 42)
    quit.pressed.connect(_on_quit)
    box.add_child(quit)

    var settings := UITheme.make_button("Settings")
    settings.position = Vector2(780, 18)
    settings.pressed.connect(_on_settings)
    add_child(settings)
    settings.custom_minimum_size = Vector2(128, 40)
    settings.size = Vector2(128, 40)

    var showcase := preload(
        "res://scenes/menu_showcase.tscn"
    ).instantiate()
    showcase.position = Vector2(392, 148)
    showcase.size = Vector2(504, 330)
    add_child(showcase)

    var footer := UITheme.make_label(
        "(c) 2026 Whale Fall Studio  ·  Mulan PSL v2",
        13,
        UITheme.DIM
    )
    footer.position = Vector2(64, 576)
    add_child(footer)
    var hint := UITheme.make_label(
        "Arrows aim  ·  Tab builds  ·  WASD moves the camera",
        13,
        UITheme.DIM
    )
    hint.position = Vector2(560, 576)
    add_child(hint)


func _refresh_account() -> void:
    if _user_label == null or _login_button == null:
        return
    if GameData.current_user.is_empty():
        _user_label.text = "Playing as guest"
        _login_button.text = "Login / Register"
    else:
        _user_label.text = "Signed in as " + GameData.current_user
        _login_button.text = "Logout"


func _refresh_continue() -> void:
    if _continue_button == null:
        return
    var completed := false
    for index in range(GameData.level_count()):
        var number := int(GameData.levels[index].get("number", index + 1))
        if GameData.is_completed(number):
            completed = true
            break
    _continue_button.visible = completed


func _on_play() -> void:
    _start_level(0)


func _on_continue() -> void:
    _start_level(GameData.first_incomplete_level())


func _start_level(index: int) -> void:
    GameData.selected_level = clampi(index, 0, GameData.level_count() - 1)
    get_tree().change_scene_to_file("res://scenes/game.tscn")


func _on_help() -> void:
    get_tree().change_scene_to_file("res://scenes/help.tscn")


func _on_about() -> void:
    get_tree().change_scene_to_file("res://scenes/about.tscn")


func _on_settings() -> void:
    var dialog := SETTINGS_SCENE.instantiate()
    add_child(dialog)


func _on_login() -> void:
    if not GameData.current_user.is_empty():
        GameData.logout()
        Audio.play_click()
        _refresh_account()
        return
    var dialog := LOGIN_SCENE.instantiate()
    add_child(dialog)
    dialog.logged_in.connect(_on_logged_in)


func _on_logged_in(_username: String) -> void:
    _refresh_account()
    _refresh_continue()


func _on_quit() -> void:
    get_tree().quit()
