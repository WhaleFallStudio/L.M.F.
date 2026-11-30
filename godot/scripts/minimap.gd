extends Control
class_name Minimap

## Small overview map. Clicking a cell asks the game to center there.

signal cell_clicked(cell: Vector2i)

var level: Dictionary = {}
var placements: Dictionary = {}
var light_cell := Vector2i(-1, -1)
var camera := Vector2.ZERO
var board_tile: float = 64.0
var view_size := Vector2(960, 600)

var _font: Font
var _map_rect := Rect2()
var _scale: float = 1.0


func _ready() -> void:
    mouse_filter = Control.MOUSE_FILTER_STOP
    _font = UITheme.load_font()
    if _font == null:
        _font = ThemeDB.fallback_font


func configure(
    level_data: Dictionary,
    new_placements: Dictionary,
    new_light: Vector2i,
    new_camera: Vector2,
    tile_size: float
) -> void:
    level = level_data
    placements = new_placements
    light_cell = new_light
    camera = new_camera
    board_tile = tile_size
    queue_redraw()


func update_state(
    new_light: Vector2i,
    new_camera: Vector2,
    tile_size: float,
    viewport: Vector2
) -> void:
    light_cell = new_light
    camera = new_camera
    board_tile = tile_size
    view_size = viewport
    queue_redraw()


func _draw() -> void:
    draw_rect(Rect2(Vector2.ZERO, size), Color(0.06, 0.08, 0.14))
    draw_rect(Rect2(Vector2.ZERO, size), UITheme.BORDER, false, 1.0)
    draw_string(
        _font,
        Vector2(10, 19),
        "MINIMAP",
        HORIZONTAL_ALIGNMENT_LEFT,
        -1,
        12,
        UITheme.MUTED
    )
    if level.is_empty():
        return
    var width := int(level.get("width", 0))
    var height := int(level.get("height", 0))
    if width <= 0 or height <= 0:
        return
    var area := Rect2(
        Vector2(8, 28),
        size - Vector2(16, 36)
    )
    _scale = minf(
        area.size.x / float(width),
        area.size.y / float(height)
    )
    var map_size := Vector2(width, height) * _scale
    _map_rect = Rect2(area.position + (area.size - map_size) * 0.5, map_size)
    for row in range(height):
        for col in range(width):
            var tile := tile_at(row, col)
            var color := _tile_color(tile)
            draw_rect(
                Rect2(
                    _map_rect.position + Vector2(col, row) * _scale,
                    Vector2.ONE * maxf(1.0, _scale)
                ),
                color
            )
    if light_cell.x >= 0:
        draw_circle(
            _map_rect.position + (
                Vector2(light_cell.x, light_cell.y) + Vector2.ONE * 0.5
            ) * _scale,
            3.0,
            UITheme.LIGHT
        )
    var view_cells := view_size / maxf(1.0, board_tile)
    var view_position := camera / maxf(1.0, board_tile)
    var view_rect := Rect2(
        _map_rect.position + view_position * _scale,
        view_cells * _scale
    )
    view_rect = view_rect.intersection(_map_rect)
    if view_rect.size.x > 0.0 and view_rect.size.y > 0.0:
        draw_rect(view_rect, Color.WHITE, false, 1.0)


func tile_at(row: int, col: int) -> String:
    var key := Vector2i(col, row)
    if placements.has(key):
        return str(placements[key])
    return LevelParser.tile_at(level, row, col)


func _tile_color(tile: String) -> Color:
    match tile:
        "#":
            return Color("#5c647a")
        "*":
            return Color("#58a2b2")
        "$", "¥":
            return UITheme.GOAL
        "/", "\\", "X", "x":
            return UITheme.MIRROR
        "@":
            return UITheme.GREEN
        "+":
            return Color("#787e94")
        _:
            return Color("#222a3e")


func _gui_input(event: InputEvent) -> void:
    if event is InputEventMouseButton:
        if event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
            if _map_rect.has_point(event.position):
                var local: Vector2 = event.position - _map_rect.position
                var cell := Vector2i(
                    int(floor(local.x / maxf(0.001, _scale))),
                    int(floor(local.y / maxf(0.001, _scale)))
                )
                cell_clicked.emit(cell)
            accept_event()
