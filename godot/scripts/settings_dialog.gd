extends Control

## Volume, display and account-neutral settings dialog.

var _panel: PanelContainer
var _music_slider: HSlider
var _sfx_slider: HSlider
var _music_value: Label
var _sfx_value: Label
var _music_check: CheckBox
var _sfx_check: CheckBox
var _fullscreen_check: CheckBox
var _fps_check: CheckBox
var _close: Button


func _ready() -> void:
    UITheme.full_rect(self)
    _build()
    _music_slider.grab_focus()


func _build() -> void:
    var dim := ColorRect.new()
    dim.color = Color(0, 0, 0, 0.72)
    dim.mouse_filter = Control.MOUSE_FILTER_STOP
    add_child(dim)
    UITheme.full_rect(dim)

    _panel = UITheme.make_panel()
    _panel.custom_minimum_size = Vector2(520, 500)
    _panel.size = Vector2(520, 500)
    add_child(_panel)
    _panel.position = (
        (get_viewport_rect().size - _panel.size) * 0.5
    )

    var margin := MarginContainer.new()
    margin.add_theme_constant_override("margin_left", 32)
    margin.add_theme_constant_override("margin_right", 32)
    margin.add_theme_constant_override("margin_top", 26)
    margin.add_theme_constant_override("margin_bottom", 26)
    _panel.add_child(margin)

    var box := VBoxContainer.new()
    box.add_theme_constant_override("separation", 12)
    margin.add_child(box)

    box.add_child(UITheme.make_label("Settings", 30, UITheme.GOLD))
    box.add_child(UITheme.make_label(
        "Changes apply immediately", 14, UITheme.MUTED
    ))
    box.add_child(HSeparator.new())

    var music_row := HBoxContainer.new()
    music_row.add_theme_constant_override("separation", 12)
    box.add_child(music_row)
    music_row.add_child(UITheme.make_label("Music", 16, UITheme.TEXT))
    _music_slider = HSlider.new()
    _music_slider.min_value = 0.0
    _music_slider.max_value = 1.0
    _music_slider.step = 0.01
    _music_slider.value = Settings.music_volume
    _music_slider.custom_minimum_size = Vector2(280, 24)
    _music_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    _music_slider.value_changed.connect(_on_music_changed)
    music_row.add_child(_music_slider)
    _music_value = UITheme.make_label(
        "%d%%" % int(Settings.music_volume * 100.0),
        14,
        UITheme.ACCENT
    )
    music_row.add_child(_music_value)

    var sfx_row := HBoxContainer.new()
    sfx_row.add_theme_constant_override("separation", 12)
    box.add_child(sfx_row)
    sfx_row.add_child(UITheme.make_label(
        "Effects", 16, UITheme.TEXT
    ))
    _sfx_slider = HSlider.new()
    _sfx_slider.min_value = 0.0
    _sfx_slider.max_value = 1.0
    _sfx_slider.step = 0.01
    _sfx_slider.value = Settings.sfx_volume
    _sfx_slider.custom_minimum_size = Vector2(280, 24)
    _sfx_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    _sfx_slider.value_changed.connect(_on_sfx_changed)
    sfx_row.add_child(_sfx_slider)
    _sfx_value = UITheme.make_label(
        "%d%%" % int(Settings.sfx_volume * 100.0),
        14,
        UITheme.ACCENT
    )
    sfx_row.add_child(_sfx_value)

    var toggles := GridContainer.new()
    toggles.columns = 2
    toggles.add_theme_constant_override("h_separation", 28)
    toggles.add_theme_constant_override("v_separation", 8)
    box.add_child(toggles)
    _music_check = CheckBox.new()
    _music_check.text = "Music enabled"
    _music_check.button_pressed = Settings.music_enabled
    _music_check.toggled.connect(_on_music_toggled)
    toggles.add_child(_music_check)
    _sfx_check = CheckBox.new()
    _sfx_check.text = "Effects enabled"
    _sfx_check.button_pressed = Settings.sfx_enabled
    _sfx_check.toggled.connect(_on_sfx_toggled)
    toggles.add_child(_sfx_check)
    _fullscreen_check = CheckBox.new()
    _fullscreen_check.text = "Fullscreen"
    _fullscreen_check.button_pressed = Settings.fullscreen
    _fullscreen_check.toggled.connect(_on_fullscreen_toggled)
    toggles.add_child(_fullscreen_check)
    _fps_check = CheckBox.new()
    _fps_check.text = "Show FPS"
    _fps_check.button_pressed = Settings.show_fps
    _fps_check.toggled.connect(_on_fps_toggled)
    toggles.add_child(_fps_check)

    var buttons := HBoxContainer.new()
    buttons.alignment = BoxContainer.ALIGNMENT_CENTER
    box.add_child(buttons)
    _close = UITheme.make_button("Done", true)
    _close.custom_minimum_size = Vector2(200, 44)
    _close.pressed.connect(_close_dialog)
    buttons.add_child(_close)

    var hint := UITheme.make_label(
        "ESC closes this panel  ·  Tab moves focus",
        12,
        UITheme.DIM
    )
    hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    box.add_child(hint)

    var x_button := Button.new()
    x_button.text = "X"
    x_button.custom_minimum_size = Vector2(34, 34)
    x_button.size = Vector2(34, 34)
    x_button.position = _panel.position + Vector2(
        _panel.size.x - 48, 14
    )
    x_button.pressed.connect(_close_dialog)
    add_child(x_button)


func _on_music_changed(value: float) -> void:
    Settings.set_music_volume(value)
    _music_value.text = "%d%%" % int(value * 100.0)


func _on_sfx_changed(value: float) -> void:
    Settings.set_sfx_volume(value)
    _sfx_value.text = "%d%%" % int(value * 100.0)


func _on_music_toggled(value: bool) -> void:
    Settings.set_music_enabled(value)
    if value:
        Audio.play_music()


func _on_sfx_toggled(value: bool) -> void:
    Settings.set_sfx_enabled(value)


func _on_fullscreen_toggled(value: bool) -> void:
    Settings.set_fullscreen(value)


func _on_fps_toggled(value: bool) -> void:
    Settings.set_show_fps(value)


func _close_dialog() -> void:
    queue_free()


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_ESCAPE:
            _close_dialog()
            get_viewport().set_input_as_handled()
