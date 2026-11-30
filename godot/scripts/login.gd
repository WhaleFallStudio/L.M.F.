extends Control

## Local account dialog (login and registration).

signal logged_in(username: String)

var mode: String = "login"
var _panel: PanelContainer
var _title: Label
var _username: LineEdit
var _password: LineEdit
var _confirm_label: Label
var _confirm: LineEdit
var _submit: Button
var _switch: Button
var _message: Label
var _close: Button


func _ready() -> void:
    UITheme.full_rect(self)
    _build()
    _update_mode()
    _username.grab_focus()


func _build() -> void:
    var dim := ColorRect.new()
    dim.color = Color(0, 0, 0, 0.72)
    dim.mouse_filter = Control.MOUSE_FILTER_STOP
    add_child(dim)
    UITheme.full_rect(dim)

    _panel = UITheme.make_panel()
    _panel.custom_minimum_size = Vector2(480, 470)
    _panel.size = Vector2(480, 470)
    add_child(_panel)
    _panel.position = (
        (get_viewport_rect().size - _panel.size) * 0.5
    )

    var margin := MarginContainer.new()
    margin.add_theme_constant_override("margin_left", 30)
    margin.add_theme_constant_override("margin_right", 30)
    margin.add_theme_constant_override("margin_top", 22)
    margin.add_theme_constant_override("margin_bottom", 22)
    _panel.add_child(margin)

    var box := VBoxContainer.new()
    box.add_theme_constant_override("separation", 8)
    margin.add_child(box)

    _title = UITheme.make_label("Sign In", 30, UITheme.GOLD)
    box.add_child(_title)
    var subtitle := UITheme.make_label(
        "Local account - only stored on this computer",
        14,
        UITheme.MUTED
    )
    box.add_child(subtitle)
    box.add_child(HSeparator.new())

    box.add_child(UITheme.make_label("Username", 14, UITheme.MUTED))
    _username = LineEdit.new()
    _username.placeholder_text = "3-20 letters, digits, _ or -"
    _username.max_length = 20
    _username.custom_minimum_size = Vector2(0, 42)
    _username.text_submitted.connect(_on_submitted)
    box.add_child(_username)

    box.add_child(UITheme.make_label("Password", 14, UITheme.MUTED))
    _password = LineEdit.new()
    _password.placeholder_text = "4-64 characters"
    _password.secret = true
    _password.max_length = 64
    _password.custom_minimum_size = Vector2(0, 42)
    _password.text_submitted.connect(_on_submitted)
    box.add_child(_password)

    _confirm_label = UITheme.make_label(
        "Confirm password", 14, UITheme.MUTED
    )
    box.add_child(_confirm_label)
    _confirm = LineEdit.new()
    _confirm.placeholder_text = "Repeat the password"
    _confirm.secret = true
    _confirm.max_length = 64
    _confirm.custom_minimum_size = Vector2(0, 42)
    _confirm.text_submitted.connect(_on_submitted)
    box.add_child(_confirm)

    var buttons := HBoxContainer.new()
    buttons.add_theme_constant_override("separation", 10)
    box.add_child(buttons)
    _submit = UITheme.make_button("Sign In", true)
    _submit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _submit.pressed.connect(_submit_form)
    buttons.add_child(_submit)
    _switch = UITheme.make_button("Register")
    _switch.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _switch.pressed.connect(_switch_mode)
    buttons.add_child(_switch)

    _message = UITheme.make_label("", 14, UITheme.RED)
    _message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    _message.custom_minimum_size = Vector2(0, 42)
    box.add_child(_message)

    var hint := UITheme.make_label(
        "Tab switches fields  ·  Enter submits  ·  ESC closes",
        12,
        UITheme.DIM
    )
    box.add_child(hint)

    _close = Button.new()
    _close.text = "X"
    _close.custom_minimum_size = Vector2(34, 34)
    _close.size = Vector2(34, 34)
    _close.position = _panel.position + Vector2(
        _panel.size.x - 48, 14
    )
    _close.pressed.connect(_close_dialog)
    add_child(_close)


func _update_mode() -> void:
    if mode == "login":
        _title.text = "Sign In"
        _submit.text = "Sign In"
        _switch.text = "Register"
        _confirm_label.visible = false
        _confirm.visible = false
    else:
        _title.text = "Create Account"
        _submit.text = "Create Account"
        _switch.text = "Back to Sign In"
        _confirm_label.visible = true
        _confirm.visible = true
    _message.text = ""


func _switch_mode() -> void:
    mode = "register" if mode == "login" else "login"
    _password.text = ""
    _confirm.text = ""
    _update_mode()
    _username.grab_focus()


func _on_submitted(_text: String) -> void:
    _submit_form()


func _submit_form() -> void:
    if mode == "login":
        var result := GameData.login(_username.text, _password.text)
        if bool(result.get("ok", false)):
            Audio.play_sfx("res://assets/sounds/drum.ogg", 0.7)
            logged_in.emit(str(result.get("username", _username.text)))
            _close_dialog()
        else:
            _show_message(str(result.get("message", "")), UITheme.RED)
        return
    var registered := GameData.register(
        _username.text,
        _password.text,
        _confirm.text
    )
    if bool(registered.get("ok", false)):
        Audio.play_sfx("res://assets/sounds/drum.ogg", 0.7)
        mode = "login"
        _update_mode()
        _username.text = str(registered.get("username", _username.text))
        _password.text = ""
        _confirm.text = ""
        _show_message(
            "Account created. Please sign in.",
            UITheme.GREEN
        )
    else:
        _show_message(
            str(registered.get("message", "")),
            UITheme.RED
        )


func _show_message(text: String, color: Color) -> void:
    _message.text = text
    _message.add_theme_color_override("font_color", color)


func _close_dialog() -> void:
    queue_free()


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_ESCAPE:
            _close_dialog()
            get_viewport().set_input_as_handled()
