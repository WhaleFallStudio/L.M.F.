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

## 占位符格子 +：可被玩家放置的道具替换。
##
## 对应原 Python 工程中 mods/mysprite.py 的 PlaceholderSprite 类。
class_name PlaceholderTile
extends BoardTile

const FILL_COLOR := Color(0.588, 0.588, 0.667, 0.784)
const BORDER_COLOR := Color(0.314, 0.314, 0.392)
const TEXT_COLOR := Color(0.196, 0.196, 0.275)

## 配置占位符位置。
func configure(cell: Vector2i, size: int) -> void:
    setup(cell, size)
    queue_redraw()

func _draw() -> void:
    _draw_background(FILL_COLOR, BORDER_COLOR, 2.0)
    var font_size := int(float(tile_size) * 0.6)
    _draw_centered_text("?", font_size, TEXT_COLOR)
