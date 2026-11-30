# Mulan Permissive Software License, Version 2
#
# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
#
# January 2020 http://license.coscl.org.cn/MulanPSL2
#
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the
# Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#          http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY
# KIND, EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
# NON-INFRINGEMENT, MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.

## 单面镜格子：/ 与 \。
##
## 对应原 Python 工程中 mods/mysprite.py 的 Mirror 类。
class_name MirrorTile
extends BoardTile

const FILL_COLOR := Color(0.784, 0.902, 1.0, 0.588)
const BORDER_COLOR := Color(0.392, 0.588, 1.0)
const LINE_COLOR := Color(1.0, 1.0, 1.0)

const MIRROR_SLASH := "/"
const MIRROR_BACKSLASH := "\\"

var mirror_type := MIRROR_SLASH

## 配置镜子朝向与位置。
func configure(cell: Vector2i, size: int, type: String) -> void:
    setup(cell, size)
    mirror_type = type
    queue_redraw()

func _draw() -> void:
    _draw_background(FILL_COLOR, BORDER_COLOR, 3.0)
    var inset := 5.0
    var edge := float(tile_size) - inset
    if mirror_type == MIRROR_BACKSLASH:
        draw_line(Vector2(inset, inset), Vector2(edge, edge), LINE_COLOR, 4.0)
    else:
        draw_line(
            Vector2(edge, inset),
            Vector2(inset, edge),
            LINE_COLOR,
            4.0
        )

## 返回镜子类型字符。
func get_type() -> String:
    return mirror_type
