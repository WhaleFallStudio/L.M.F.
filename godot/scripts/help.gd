extends Control

## Scrollable manual, rendered from the shared BBCode export.

const HELP_PATH := "res://assets/data/help.bbcode"
const FALLBACK := "[b]Help[/b]\n\nThe help document could not be loaded."

var _panel: PanelContainer
var _scroll: ScrollContainer
var _text: RichTextLabel
var _back: Button


func _ready() -> void:
    UITheme.full_rect(self)
    UITheme.add_background(self)
    _build()
    _load_help()


func _build() -> void:
    _panel = UITheme.make_panel()
    _panel.position = Vector2(60, 36)
    _panel.size = Vector2(840, 528)
    add_child(_panel)

    var title := UITheme.make_label("Help", 32, UITheme.GOLD)
    title.position = Vector2(88, 58)
    add_child(title)
    var subtitle := UITheme.make_label(
        "L.M.F. manual  ·  scroll with the wheel or arrow keys",
        14,
        UITheme.MUTED
    )
    subtitle.position = Vector2(90, 98)
    add_child(subtitle)

    _scroll = ScrollContainer.new()
    _scroll.position = Vector2(88, 128)
    _scroll.size = Vector2(784, 356)
    _scroll.horizontal_scroll_mode = (
        ScrollContainer.SCROLL_MODE_DISABLED
    )
    add_child(_scroll)

    _text = RichTextLabel.new()
    _text.bbcode_enabled = true
    _text.fit_content = true
    _text.scroll_active = false
    _text.custom_minimum_size = Vector2(760, 0)
    _text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _text.add_theme_color_override("default_color", UITheme.TEXT)
    _text.add_theme_font_size_override("normal_font_size", 17)
    _text.meta_clicked.connect(_on_meta_clicked)
    _scroll.add_child(_text)

    _back = UITheme.make_button("Back", true)
    _back.position = Vector2(752, 502)
    _back.custom_minimum_size = Vector2(120, 40)
    _back.size = Vector2(120, 40)
    _back.pressed.connect(_go_back)
    add_child(_back)


func _load_help() -> void:
    var content := FileAccess.get_file_as_string(HELP_PATH)
    if content.is_empty():
        content = FALLBACK
    _text.text = content


func _on_meta_clicked(meta: Variant) -> void:
    var target := str(meta)
    if target.begins_with("http"):
        OS.shell_open(target)


func _go_back() -> void:
    get_tree().change_scene_to_file(
        "res://scenes/main_menu.tscn"
    )


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_ESCAPE:
            _go_back()
            get_viewport().set_input_as_handled()
