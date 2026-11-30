extends RefCounted
class_name LightSim

## Deterministic light beam simulation.
##
## The beam moves one cell per step, wraps at map edges, passes through
## glass, stops on walls and goals and is reflected by mirrors. A
## repeated (row, column, direction) state proves a loop, so the run
## stops instead of hanging.

enum Dir {UP, RIGHT, DOWN, LEFT}
enum Outcome {MOVING, WIN, BLOCKED, LOOP, MAX_STEPS}

const VECTORS := {
    Dir.UP: Vector2i(0, -1),
    Dir.RIGHT: Vector2i(1, 0),
    Dir.DOWN: Vector2i(0, 1),
    Dir.LEFT: Vector2i(-1, 0),
}

const REFLECTIONS := {
    "/": {
        Dir.RIGHT: Dir.UP,
        Dir.UP: Dir.RIGHT,
        Dir.LEFT: Dir.DOWN,
        Dir.DOWN: Dir.LEFT,
    },
    "\\": {
        Dir.RIGHT: Dir.DOWN,
        Dir.DOWN: Dir.RIGHT,
        Dir.LEFT: Dir.UP,
        Dir.UP: Dir.LEFT,
    },
    "X": {
        Dir.RIGHT: Dir.DOWN,
        Dir.DOWN: Dir.LEFT,
        Dir.LEFT: Dir.UP,
        Dir.UP: Dir.RIGHT,
    },
    "x": {
        Dir.RIGHT: Dir.DOWN,
        Dir.DOWN: Dir.LEFT,
        Dir.LEFT: Dir.UP,
        Dir.UP: Dir.RIGHT,
    },
}

const DIRECTION_NAMES := {
    Dir.UP: "up",
    Dir.RIGHT: "right",
    Dir.DOWN: "down",
    Dir.LEFT: "left",
}

var level: Dictionary
var rows: Array
var overrides: Dictionary
var row: int
var col: int
var direction: int
var outcome: int = Outcome.MOVING
var trail: Array = []
var results: Array = []
var visited: Dictionary = {}
var steps: int = 0
var reflections: int = 0
var wraps: int = 0
var max_steps: int
var last_result: Dictionary = {}


func _init(
    level_data: Dictionary,
    start_dir: int,
    placement_overrides: Dictionary = {},
    limit: int = 5000
) -> void:
    level = level_data
    rows = level.get("rows", [])
    overrides = placement_overrides.duplicate()
    row = int(level.get("start_row", 0))
    col = int(level.get("start_col", 0))
    direction = start_dir
    max_steps = maxi(1, limit)
    trail = [Vector2i(col, row)]
    visited = {Vector3i(row, col, direction): true}


func tile_at(cell_row: int, cell_col: int) -> String:
    var key := Vector2i(cell_col, cell_row)
    if overrides.has(key):
        return String(overrides[key])
    return LevelParser.tile_at(level, cell_row, cell_col)


func step() -> Dictionary:
    if outcome != Outcome.MOVING:
        return {}
    var previous := Vector2i(col, row)
    var delta: Vector2i = VECTORS[direction]
    var next_col := col + delta.x
    var next_row := row + delta.y
    var wrapped := false
    var width := int(level.get("width", 0))
    var height := int(level.get("height", 0))

    if next_row < 0:
        next_row = height - 1
        wrapped = true
    elif next_row >= height:
        next_row = 0
        wrapped = true
    if next_col < 0:
        next_col = width - 1
        wrapped = true
    elif next_col >= width:
        next_col = 0
        wrapped = true
    if wrapped:
        wraps += 1

    var tile := tile_at(next_row, next_col)
    if tile == LevelParser.WALL:
        outcome = Outcome.BLOCKED
        var blocked := {
            "previous": previous,
            "position": previous,
            "direction": direction,
            "tile": tile,
            "outcome": outcome,
            "wrapped": wrapped,
            "reflected": false,
            "blocked": true,
        }
        last_result = blocked
        results.append(blocked)
        return blocked

    var reflected := REFLECTIONS.has(tile)
    if reflected:
        direction = int(REFLECTIONS[tile][direction])
        reflections += 1

    row = next_row
    col = next_col
    steps += 1
    trail.append(Vector2i(col, row))

    if LevelParser.is_goal(tile):
        outcome = Outcome.WIN
    else:
        var state := Vector3i(row, col, direction)
        if visited.has(state):
            outcome = Outcome.LOOP
        elif steps >= max_steps:
            outcome = Outcome.MAX_STEPS
        else:
            visited[state] = true

    var result := {
        "previous": previous,
        "position": Vector2i(col, row),
        "direction": direction,
        "tile": tile,
        "outcome": outcome,
        "wrapped": wrapped,
        "reflected": reflected,
        "blocked": false,
    }
    last_result = result
    results.append(result)
    return result


func run() -> void:
    while outcome == Outcome.MOVING:
        step()


static func simulate(
    level_data: Dictionary,
    start_dir: int,
    placement_overrides: Dictionary = {}
) -> LightSim:
    var simulation := LightSim.new(
        level_data, start_dir, placement_overrides
    )
    simulation.run()
    return simulation
