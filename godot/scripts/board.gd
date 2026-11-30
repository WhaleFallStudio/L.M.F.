extends Node2D
class_name Board

## Draws the static board, the light beam and placement ghosts.
##
## The board is a plain Node2D rather than a TileMap so the Godot and
## pygame builds share exactly the same vector look and the same level
## data.

const BASE_TILE := 64.0
const PADDING := 6.0

var level: Dictionary = {}
var placements: Dictionary = {}
var zoom: float = 1.0
var camera_offset := Vector2.ZERO
var trail: Array = []
var trail_index: int = 0
var aim_direction: int = 0
var hover_cell := Vector2i(-1, -1)
var cursor_cell := Vector2i(-1, -1)
var selected_tile: String = "/"
var show_ghost: bool = false
var ghost_valid: bool = true
var show_arrow: bool = false

var _font: Font


func _ready() -> void:
    _font = UITheme.load_font()
    if _font == null:
        _font = ThemeDB.fallback_font


func configure(level_data: Dictionary, new_placements: Dictionary) -> void:
    level = level_data
    placements = new_placements
    queue_redraw()


func set_camera(offset: Vector2, new_zoom: float) -> void:
    camera_offset = offset
    zoom = new_zoom
    queue_redraw()


func tile_size() -> float:
    return BASE_TILE * zoom


func world_size() -> Vector2:
    var width := float(level.get("width", 0))
    var height := float(level.get("height", 0))
    var size := tile_size()
    return Vector2(
        width * size + PADDING * 2.0,
        height * size + PADDING * 2.0
    )


func tile_position(row: int, col: int) -> Vector2:
    var size := tile_size()
    return Vector2(
        PADDING + col * size - camera_offset.x,
        PADDING + row * size - camera_offset.y
    )


func tile_rect(row: int, col: int) -> Rect2:
    return Rect2(tile_position(row, col), Vector2.ONE * tile_size())


func cell_at(local_point: Vector2) -> Vector2i:
    var size := tile_size()
    var local := local_point + camera_offset - Vector2.ONE * PADDING
    var col := int(floor(local.x / size))
    var row := int(floor(local.y / size))
    if row < 0 or col < 0:
        return Vector2i(-1, -1)
    if row >= int(level.get("height", 0)):
        return Vector2i(-1, -1)
    if col >= int(level.get("width", 0)):
        return Vector2i(-1, -1)
    return Vector2i(col, row)


func tile_at(row: int, col: int) -> String:
    var key := Vector2i(col, row)
    if placements.has(key):
        return str(placements[key])
    return LevelParser.tile_at(level, row, col)


func _draw() -> void:
    if level.is_empty():
        return
    var viewport := get_viewport_rect().size
    draw_rect(Rect2(Vector2.ZERO, viewport), UITheme.BG_DEEP)
    var width := int(level.get("width", 0))
    var height := int(level.get("height", 0))
    var size := tile_size()
    var left := int(floor(camera_offset.x / size)) - 1
    var top := int(floor(camera_offset.y / size)) - 1
    var right := int(ceil((camera_offset.x + viewport.x) / size)) + 1
    var bottom := int(ceil((camera_offset.y + viewport.y) / size)) + 1
    left = maxi(0, left)
    top = maxi(0, top)
    right = mini(width, right)
    bottom = mini(height, bottom)

    for row in range(top, bottom):
        for col in range(left, right):
            _draw_tile(row, col)
    _draw_hover()
    _draw_trail()
    if show_arrow and not trail.is_empty():
        var last: Vector2i = trail[mini(trail_index, trail.size() - 1)]
        _draw_arrow(_center(last), aim_direction)


func _draw_tile(row: int, col: int) -> void:
    var rect := tile_rect(row, col)
    var tile := tile_at(row, col)
    var floor_color := (
        UITheme.FLOOR_A if (row + col) % 2 == 0 else UITheme.FLOOR_B
    )
    draw_rect(rect, floor_color)
    draw_rect(rect, UITheme.GRID, false, 1.0)
    match tile:
        "#":
            _draw_wall(rect)
        "*":
            _draw_glass(rect)
        "/", "\\", "X", "x":
            _draw_mirror(rect, tile)
        "$":
            _draw_goal(rect, UITheme.GOAL)
        "¥":
            _draw_goal(rect, Color("#c48aff"))
        "@":
            _draw_start(rect)
        "+":
            _draw_placeholder(rect)


func _draw_wall(rect: Rect2) -> void:
    var size := tile_size()
    draw_rect(rect, UITheme.WALL)
    draw_rect(
        Rect2(rect.position, Vector2(rect.size.x, maxf(2.0, size * 0.06))),
        UITheme.WALL_LIGHT
    )
    draw_rect(
        Rect2(rect.position, Vector2(maxf(2.0, size * 0.06), rect.size.y)),
        UITheme.WALL_LIGHT
    )
    draw_rect(
        Rect2(
            Vector2(rect.position.x, rect.end.y - size * 0.07),
            Vector2(rect.size.x, size * 0.07)
        ),
        UITheme.WALL_DARK
    )
    draw_rect(
        Rect2(
            Vector2(rect.end.x - size * 0.07, rect.position.y),
            Vector2(size * 0.07, rect.size.y)
        ),
        UITheme.WALL_DARK
    )
    var inset := maxf(6.0, size * 0.14)
    draw_rect(
        rect.grow(-inset),
        UITheme.WALL_DARK,
        false,
        maxf(1.0, size * 0.03)
    )


func _draw_glass(rect: Rect2) -> void:
    var size := tile_size()
    draw_rect(rect, Color("#2a4e5c"))
    draw_rect(rect, UITheme.GLASS, false, maxf(1.0, size * 0.03))
    var step := maxf(12.0, size / 4.0)
    var offset := step
    while offset < rect.size.x:
        draw_line(
            rect.position + Vector2(offset, 3),
            rect.position + Vector2(offset, rect.size.y - 3),
            Color("#467e90"),
            1.0
        )
        offset += step
    offset = step
    while offset < rect.size.y:
        draw_line(
            rect.position + Vector2(3, offset),
            rect.position + Vector2(rect.size.x - 3, offset),
            Color("#467e90"),
            1.0
        )
        offset += step


func _draw_goal(rect: Rect2, color: Color) -> void:
    var center := rect.get_center()
    var radius := tile_size() * 0.34
    draw_circle(
        center,
        radius * 1.5,
        Color(color.r, color.g, color.b, 0.12)
    )
    draw_circle(center, radius, color.darkened(0.35))
    draw_circle(center, radius - 3.0, color)
    draw_colored_polygon(_star_points(center, radius * 0.78), UITheme.BG_DEEP)
    draw_circle(center, 3.0, color.lightened(0.3))


func _draw_start(rect: Rect2) -> void:
    var center := rect.get_center()
    var radius := tile_size() * 0.3
    draw_circle(center, radius, UITheme.GREEN.darkened(0.3))
    draw_arc(center, radius, 0.0, TAU, 32, UITheme.GREEN, 3.0)
    draw_circle(center, tile_size() * 0.1, UITheme.GREEN)
    for angle in [0.0, 90.0, 180.0, 270.0]:
        var radians := deg_to_rad(angle)
        var start := center + Vector2(
            cos(radians), sin(radians)
        ) * tile_size() * 0.36
        var finish := center + Vector2(
            cos(radians), sin(radians)
        ) * tile_size() * 0.44
        draw_line(start, finish, UITheme.GREEN, 2.0)


func _draw_mirror(rect: Rect2, tile: String) -> void:
    var size := tile_size()
    var panel := rect.grow(-maxf(7.0, size * 0.14))
    draw_rect(panel, Color("#263856"))
    draw_rect(
        panel, UITheme.MIRROR, false, maxf(1.0, size * 0.03)
    )
    var padding := maxf(8.0, size * 0.16)
    var left := panel.position.x + padding
    var right := panel.end.x - padding
    var top := panel.position.y + padding
    var bottom := panel.end.y - padding
    var thickness := maxf(2.0, size * 0.07)
    if tile in ["/", "X", "x"]:
        draw_line(
            Vector2(left, bottom),
            Vector2(right, top),
            UITheme.MIRROR,
            thickness
        )
    if tile in ["\\", "X", "x"]:
        draw_line(
            Vector2(left, top),
            Vector2(right, bottom),
            UITheme.MIRROR,
            thickness
        )
    if tile in ["X", "x"]:
        draw_circle(panel.get_center(), maxf(2.0, size * 0.07), UITheme.ACCENT)


func _draw_placeholder(rect: Rect2) -> void:
    var size := tile_size()
    var box := rect.grow(-maxf(8.0, size * 0.16))
    var color := Color("#6e7694")
    var dash := maxf(5.0, size * 0.11)
    var cursor := box.position.x
    while cursor < box.end.x:
        draw_line(
            Vector2(cursor, box.position.y),
            Vector2(minf(cursor + dash, box.end.x), box.position.y),
            color,
            2.0
        )
        draw_line(
            Vector2(cursor, box.end.y),
            Vector2(minf(cursor + dash, box.end.x), box.end.y),
            color,
            2.0
        )
        cursor += dash * 2.0
    cursor = box.position.y
    while cursor < box.end.y:
        draw_line(
            Vector2(box.position.x, cursor),
            Vector2(box.position.x, minf(cursor + dash, box.end.y)),
            color,
            2.0
        )
        draw_line(
            Vector2(box.end.x, cursor),
            Vector2(box.end.x, minf(cursor + dash, box.end.y)),
            color,
            2.0
        )
        cursor += dash * 2.0
    draw_string(
        _font,
        box.position + Vector2(0, box.size.y * 0.7),
        "?",
        HORIZONTAL_ALIGNMENT_CENTER,
        box.size.x,
        int(size * 0.35),
        color
    )


func _draw_hover() -> void:
    if not show_ghost:
        return
    var cell := hover_cell
    if cell.x < 0:
        cell = cursor_cell
    if cell.x < 0:
        return
    var rect := tile_rect(cell.y, cell.x)
    var tile := tile_at(cell.y, cell.x)
    if not ghost_valid:
        draw_rect(rect, UITheme.RED, false, 2.0)
        return
    draw_rect(rect, Color(UITheme.ACCENT.r, UITheme.ACCENT.g,
        UITheme.ACCENT.b, 0.14))
    draw_rect(rect, UITheme.ACCENT, false, 2.0)
    if LevelParser.is_mirror(selected_tile):
        _draw_mirror(rect, selected_tile)
    elif selected_tile == "+":
        _draw_placeholder(rect)
    if tile == "+":
        draw_rect(rect, UITheme.GOLD, false, 1.0)


func _draw_trail() -> void:
    if trail.is_empty():
        return
    var visible := mini(trail_index + 1, trail.size())
    var previous := _center(trail[0])
    for index in range(1, visible):
        var current := _center(trail[index])
        draw_line(previous, current, Color(UITheme.ACCENT.r,
            UITheme.ACCENT.g, UITheme.ACCENT.b, 0.25), 12.0)
        draw_line(previous, current, Color(UITheme.LIGHT.r,
            UITheme.LIGHT.g, UITheme.LIGHT.b, 0.7), 4.0)
        draw_line(
            previous,
            current,
            Color(1.0, 0.97, 0.75, 0.95),
            1.5
        )
        previous = current
    var head: Vector2 = _center(trail[visible - 1])
    draw_circle(head, tile_size() * 0.45,
        Color(UITheme.LIGHT.r, UITheme.LIGHT.g, UITheme.LIGHT.b, 0.10))
    draw_circle(head, tile_size() * 0.22,
        Color(UITheme.LIGHT.r, UITheme.LIGHT.g, UITheme.LIGHT.b, 0.22))
    draw_circle(head, maxf(6.0, tile_size() * 0.11), UITheme.LIGHT)


func _draw_arrow(center: Vector2, direction: int) -> void:
    var size := maxf(8.0, tile_size() * 0.18)
    var vector: Vector2
    match direction:
        LightSim.Dir.UP:
            vector = Vector2(0, -1)
        LightSim.Dir.DOWN:
            vector = Vector2(0, 1)
        LightSim.Dir.LEFT:
            vector = Vector2(-1, 0)
        _:
            vector = Vector2(1, 0)
    var tip := center + vector * size
    var normal := Vector2(-vector.y, vector.x)
    var side := center - vector * size * 0.4
    draw_colored_polygon(
        PackedVector2Array([
            tip,
            side + normal * size * 0.6,
            side - normal * size * 0.6,
        ]),
        UITheme.GOLD
    )


func _center(cell: Vector2i) -> Vector2:
    return tile_position(cell.y, cell.x) + Vector2.ONE * tile_size() * 0.5


func _star_points(center: Vector2, radius: float) -> PackedVector2Array:
    var points: PackedVector2Array = PackedVector2Array()
    for index in range(10):
        var angle := -PI / 2.0 + index * PI / 5.0
        var current := radius if index % 2 == 0 else radius * 0.46
        points.append(
            center + Vector2(cos(angle), sin(angle)) * current
        )
    return points
