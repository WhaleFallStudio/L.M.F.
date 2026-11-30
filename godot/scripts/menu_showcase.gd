extends Control

## Animated light path shown on the main menu.

const PATH := [
    Vector2(0.5, 1.5),
    Vector2(4.5, 1.5),
    Vector2(4.5, 3.5),
    Vector2(7.5, 3.5),
    Vector2(7.5, 1.5),
    Vector2(9.5, 1.5),
]

var elapsed: float = 0.0


func _ready() -> void:
    mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(delta: float) -> void:
    elapsed = fmod(elapsed + delta, 3.2)
    queue_redraw()


func _draw() -> void:
    draw_rect(Rect2(Vector2.ZERO, size), UITheme.PANEL_DARK)
    draw_rect(
        Rect2(Vector2.ZERO, size),
        UITheme.BORDER,
        false,
        2.0
    )
    var cell := minf(size.x / 11.0, size.y / 7.0)
    var origin := size * 0.5 - Vector2(cell * 5.0, cell * 3.0)
    for row in range(6):
        for col in range(10):
            var rect := Rect2(
                origin + Vector2(col, row) * cell,
                Vector2.ONE * cell
            )
            var color := (
                UITheme.FLOOR_A if (row + col) % 2 == 0
                else UITheme.FLOOR_B
            )
            draw_rect(rect, color)
            draw_rect(rect, UITheme.GRID, false, 1.0)
    var points: Array[Vector2] = []
    for point in PATH:
        points.append(origin + point * cell)
    for index in range(1, points.size(), 2):
        var corner := points[index]
        draw_rect(
            Rect2(corner - Vector2.ONE * cell * 0.22, Vector2.ONE * cell * 0.44),
            UITheme.MIRROR,
            false,
            2.0
        )
        draw_line(
            corner + Vector2(-cell * 0.18, cell * 0.18),
            corner + Vector2(cell * 0.18, -cell * 0.18),
            UITheme.MIRROR,
            2.0
        )
    var goal: Vector2 = points[points.size() - 1]
    draw_circle(goal, cell * 0.5, UITheme.GOAL.darkened(0.35))
    draw_circle(goal, cell * 0.4, UITheme.GOAL)
    draw_circle(goal, cell * 0.12, UITheme.BG_DEEP)

    var total := 0.0
    var lengths: Array[float] = []
    for index in range(points.size() - 1):
        var length := points[index].distance_to(points[index + 1])
        lengths.append(length)
        total += length
    var distance := (elapsed / 3.2) * total
    var head: Vector2 = points[0]
    var trail: Array[Vector2] = [points[0]]
    for index in range(lengths.size()):
        if distance <= lengths[index]:
            var ratio := distance / maxf(0.001, lengths[index])
            head = points[index].lerp(points[index + 1], ratio)
            trail.append(head)
            break
        distance -= lengths[index]
        trail.append(points[index + 1])
        head = points[index + 1]
    for index in range(1, trail.size()):
        draw_line(
            trail[index - 1],
            trail[index],
            Color(UITheme.ACCENT.r, UITheme.ACCENT.g,
                UITheme.ACCENT.b, 0.22),
            10.0
        )
        draw_line(
            trail[index - 1],
            trail[index],
            Color(1.0, 0.97, 0.75, 0.95),
            2.0
        )
    draw_circle(head, cell * 0.5,
        Color(UITheme.LIGHT.r, UITheme.LIGHT.g,
            UITheme.LIGHT.b, 0.16))
    draw_circle(head, cell * 0.2, UITheme.LIGHT)
