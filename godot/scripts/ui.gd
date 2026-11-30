extends Node

## Autoload that owns the application wide Godot theme.

var theme: Theme


func _ready() -> void:
    theme = UITheme.build()
    get_tree().root.theme = theme
