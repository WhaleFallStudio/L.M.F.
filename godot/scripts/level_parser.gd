extends RefCounted
class_name LevelParser

## Parser for the shared L.M.F. map format.
##
## A level is a rectangular block of characters; blank lines separate
## levels. Lines starting with ';' are comments and may carry
## name/author/par metadata.

const FLOOR := " "
const WALL := "#"
const GLASS := "*"
const MIRROR_SLASH := "/"
const MIRROR_BACKSLASH := "\\"
const DOUBLE_MIRROR := "X"
const DOUBLE_MIRROR_LOWER := "x"
const GOAL := "$"
const GHOST_GOAL := "¥"
const START := "@"
const PLACEHOLDER := "+"

const ALL_TILES := " #*/\\Xx$¥@+"
const MIRROR_TILES := ["/", "\\", "X", "x"]
const WALL_TILES := ["#", "*"]

const META_PATTERN := "^;\\s*(name|author|par)\\s*[:=]\\s*(.+)$"


static func parse(text: String, source: String = "") -> Dictionary:
    var levels: Array = []
    var warnings: Array = []
    var block: Array = []
    var meta: Dictionary = {}
    var block_line: int = 0
    var built_level: Dictionary = {}
    var lines := text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    for index in range(lines.size()):
        var line: String = lines[index].strip_edges(false, true)
        var stripped := line.strip_edges()
        if stripped.is_empty():
            if not block.is_empty():
                built_level = _build_level(
                    block,
                    meta,
                    levels.size() + 1,
                    source,
                    block_line,
                    warnings
                )
                if not built_level.is_empty():
                    levels.append(built_level)
            block = []
            meta = {}
            continue
        if stripped.begins_with(";"):
            var regex := RegEx.new()
            regex.compile(META_PATTERN)
            var found := regex.search(stripped)
            if found != null:
                var key := found.get_string(1).to_lower()
                var value := found.get_string(2).strip_edges()
                if key == "par":
                    if value.is_valid_int():
                        meta["par"] = maxi(0, int(value))
                    else:
                        warnings.append(
                            "%s:%d: invalid par %s"
                            % [source, index + 1, value]
                        )
                else:
                    meta[key] = value
            continue
        if line.contains("\t"):
            warnings.append(
                "%s:%d: tab replaced by a space"
                % [source, index + 1]
            )
            line = line.replace("\t", FLOOR)
        if block.is_empty():
            block_line = index + 1
        block.append(line)

    if not block.is_empty():
        built_level = _build_level(
            block,
            meta,
            levels.size() + 1,
            source,
            block_line,
            warnings
        )
        if not built_level.is_empty():
            levels.append(built_level)
    return {"levels": levels, "warnings": warnings}


static func _build_level(
    block: Array,
    meta: Dictionary,
    number: int,
    source: String,
    first_line: int,
    warnings: Array
) -> Dictionary:
    var width := 0
    for line in block:
        width = maxi(width, String(line).length())
    var rows: Array = []
    for line in block:
        var padded := String(line)
        rows.append(padded + FLOOR.repeat(width - padded.length()))
    var where := "%s:%d" % [source, first_line]
    for row in range(rows.size()):
        var row_text := String(rows[row])
        for col in range(row_text.length()):
            var current := row_text.substr(col, 1)
            if not ALL_TILES.contains(current):
                warnings.append(
                    "%s: skipped level, unknown tile %s at row %d col %d"
                    % [where, current, row, col]
                )
                return {}

    var starts: Array = []
    for row in range(rows.size()):
        var start_text := String(rows[row])
        for col in range(start_text.length()):
            if start_text.substr(col, 1) == START:
                starts.append(Vector2i(row, col))
    if starts.is_empty():
        warnings.append("%s: skipped level, no '@' start" % where)
        return {}
    if starts.size() > 1:
        warnings.append("%s: multiple '@', keeping the first" % where)
        var fixed: Array = []
        var first: Vector2i = starts[0]
        for row in range(rows.size()):
            var source_text := String(rows[row])
            var rebuilt := ""
            for col in range(source_text.length()):
                var current_cell := source_text.substr(col, 1)
                if current_cell == START and not (
                    row == first.x and col == first.y
                ):
                    current_cell = FLOOR
                rebuilt += current_cell
            fixed.append(rebuilt)
        rows = fixed

    var has_goal := false
    for line in rows:
        var goal_line := String(line)
        if goal_line.contains(GOAL) or goal_line.contains(GHOST_GOAL):
            has_goal = true
            break
    if not has_goal:
        warnings.append("%s: skipped level, no goal" % where)
        return {}

    var name := String(meta.get("name", "Level %d" % number))
    var author := String(meta.get("author", ""))
    var par := int(meta.get("par", 0))
    return {
        "number": number,
        "name": name,
        "author": author,
        "par": par,
        "rows": rows,
        "width": width,
        "height": rows.size(),
        "start_row": starts[0].x,
        "start_col": starts[0].y,
        "source": source,
    }


static func validate(level: Dictionary) -> Array:
    var problems: Array = []
    if level.is_empty():
        problems.append("empty level")
        return problems
    if int(level.get("width", 0)) < 3:
        problems.append("width below 3")
    if int(level.get("height", 0)) < 3:
        problems.append("height below 3")
    return problems


static func is_mirror(tile: String) -> bool:
    return MIRROR_TILES.has(tile)


static func is_wall(tile: String) -> bool:
    return WALL_TILES.has(tile)


static func is_goal(tile: String) -> bool:
    return tile == GOAL or tile == GHOST_GOAL


static func is_placeable(tile: String) -> bool:
    return tile == FLOOR or tile == PLACEHOLDER


static func tile_at(level: Dictionary, row: int, col: int) -> String:
    var rows: Array = level.get("rows", [])
    if row < 0 or row >= rows.size():
        return WALL
    var line := String(rows[row])
    if col < 0 or col >= line.length():
        return WALL
    return line.substr(col, 1)
