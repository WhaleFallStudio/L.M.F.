extends Control

## About pages for the game, the studio and the developer.

const PAGES := [
    {
        "title": "About L.M.F.",
        "subtitle": "A light path puzzle",
        "body": "res://assets/data/studio/about_lmf.txt",
        "image": "res://assets/data/studio/studio_promo.jpeg",
    },
    {
        "title": "Whale Fall Studio",
        "subtitle": "One whale fall, all things born",
        "body": "res://assets/data/studio/about_studio.txt",
        "image": "res://icon.png",
    },
    {
        "title": "BerryFox",
        "subtitle": "Developer and level designer",
        "body": "res://assets/data/studio/about_berryfox.txt",
        "image": "res://assets/data/studio/berryfox_portrait.png",
    },
    {
        "title": "Thank You",
        "subtitle": "For playing",
        "body": "",
        "image": "",
    },
]

const THANKS := (
    "Thanks to Carbon and Andy for the original idea and the levels.\n\n"
    + "Thanks to every player who reported a bug or suggested a mirror.\n\n"
    + "Thanks to the Godot and pygame communities for their tools.\n\n"
    + "This build is part of the v2.2 rewrite: the pygame version and "
    + "this Godot 4 version share the same levels and assets.\n\n"
    + "L.M.F. is released under the Mulan PSL v2 license."
)

var page: int = 0
var _title: Label
var _subtitle: Label
var _body_scroll: ScrollContainer
var _body: RichTextLabel
var _image: TextureRect
var _page_label: Label
var _prev: Button
var _next: Button


func _ready() -> void:
    UITheme.full_rect(self)
    UITheme.add_background(self)
    _build()
    _set_page(0)


func _build() -> void:
    var panel := UITheme.make_panel()
    panel.position = Vector2(60, 36)
    panel.size = Vector2(840, 528)
    add_child(panel)

    _title = UITheme.make_label("", 32, UITheme.GOLD)
    _title.position = Vector2(90, 58)
    add_child(_title)
    _subtitle = UITheme.make_label("", 15, UITheme.MUTED)
    _subtitle.position = Vector2(92, 98)
    add_child(_subtitle)

    _image = TextureRect.new()
    _image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    _image.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    _image.position = Vector2(90, 132)
    _image.size = Vector2(300, 360)
    _image.custom_minimum_size = Vector2(300, 360)
    _image.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(_image)

    _body = RichTextLabel.new()
    _body.bbcode_enabled = false
    _body.fit_content = true
    _body.scroll_active = false
    _body.custom_minimum_size = Vector2(410, 0)
    _body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _body.add_theme_font_size_override("normal_font_size", 15)
    _body.add_theme_color_override("default_color", UITheme.TEXT)

    _body_scroll = ScrollContainer.new()
    _body_scroll.horizontal_scroll_mode = (
        ScrollContainer.SCROLL_MODE_DISABLED
    )
    _body_scroll.position = Vector2(422, 132)
    _body_scroll.size = Vector2(430, 330)
    _body_scroll.add_child(_body)
    add_child(_body_scroll)

    _prev = UITheme.make_button("Previous")
    _prev.position = Vector2(88, 500)
    _prev.custom_minimum_size = Vector2(116, 40)
    _prev.size = Vector2(116, 40)
    _prev.pressed.connect(_on_previous)
    add_child(_prev)

    _next = UITheme.make_button("Next", true)
    _next.position = Vector2(744, 500)
    _next.custom_minimum_size = Vector2(116, 40)
    _next.size = Vector2(116, 40)
    _next.pressed.connect(_on_next)
    add_child(_next)

    var back := UITheme.make_button("Main Menu")
    back.position = Vector2(390, 500)
    back.custom_minimum_size = Vector2(160, 40)
    back.size = Vector2(160, 40)
    back.pressed.connect(_go_back)
    add_child(back)

    _page_label = UITheme.make_label("", 13, UITheme.DIM)
    _page_label.position = Vector2(660, 80)
    add_child(_page_label)


func _set_page(index: int) -> void:
    page = clampi(index, 0, PAGES.size() - 1)
    var data: Dictionary = PAGES[page]
    _title.text = str(data.get("title", ""))
    _subtitle.text = str(data.get("subtitle", ""))
    _page_label.text = "%d / %d" % [page + 1, PAGES.size()]
    var body_path := str(data.get("body", ""))
    if body_path.is_empty():
        _body.text = THANKS
    else:
        _body.text = FileAccess.get_file_as_string(body_path)
    var image_path := str(data.get("image", ""))
    if image_path.is_empty():
        _image.visible = false
        _body_scroll.position = Vector2(90, 132)
        _body_scroll.size = Vector2(760, 330)
        _body.custom_minimum_size = Vector2(740, 0)
    else:
        _image.visible = true
        _image.texture = load(image_path)
        _body_scroll.position = Vector2(422, 132)
        _body_scroll.size = Vector2(430, 330)
        _body.custom_minimum_size = Vector2(410, 0)
    _body_scroll.scroll_vertical = 0
    _prev.disabled = page <= 0
    _next.disabled = page >= PAGES.size() - 1


func _on_previous() -> void:
    _set_page(page - 1)


func _on_next() -> void:
    _set_page(page + 1)


func _go_back() -> void:
    get_tree().change_scene_to_file(
        "res://scenes/main_menu.tscn"
    )


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_ESCAPE:
            _go_back()
            get_viewport().set_input_as_handled()
        elif event.keycode == KEY_LEFT:
            _on_previous()
            get_viewport().set_input_as_handled()
        elif event.keycode == KEY_RIGHT:
            _on_next()
            get_viewport().set_input_as_handled()
