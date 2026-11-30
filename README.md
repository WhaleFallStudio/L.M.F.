# L.M.F. — Light Mirror Flag（Godot 4 版）

本目录是 `源文件/` 中 Pygame 工程的 Godot 4 移植版。玩法、关卡数据、界面布局
与操作方式保持一致，绘制逻辑改写为 Godot 节点与 `_draw()`，音频、输入、存档
改用引擎 API。

- 引擎版本：Godot 4.3+，已在 **4.7.2 stable** 上完成导入、运行、冒烟测试与截图验证
- 代码风格：PEP 8（4 空格缩进、每行 ≤ 79 字符、`snake_case` 命名、文档注释）
- 许可：Mulan PSL v2，与源工程一致（见每个脚本文件头）

![开始界面](screenshots/01_aiming.png)

## 快速开始

1. 打开 Godot 4，在项目管理器中点击「导入」，选择本目录的 `project.godot`。
2. 按 `F5` 运行。

命令行运行：

```bash
godot --path godot
```

窗口固定 800×500，使用 `canvas_items` 拉伸并保持宽高比；如需其他分辨率，
修改 `project.godot` 中的 `display/window/size/viewport_*` 即可，HUD 会按字号
自动排版。

## 操作说明

| 按键 | 作用 |
| --- | --- |
| 方向键 | 瞄准阶段设置光线方向，同时可平移相机 |
| `W` `A` `S` `D` | 平移相机 |
| `Tab` | 进入 / 退出放置模式 |
| `1` / `2` / `3` / `4` | 选择 `/`、`\`、`X`、`+` |
| `Q` | 循环切换道具 |
| 鼠标左键 | 在放置模式中放置道具 |
| `Delete` / `Backspace` | 移除光线所在格的道具 |
| `R` | 重置关卡 |
| `P` | 暂停 / 继续 |
| `N` / `B` | 下一关 / 上一关 |
| `Enter` | 通关后进入下一关 |
| `Esc` | 退出游戏 |

界面右上角的齿轮按钮可以打开设置面板，调整音乐音量或关闭面板。

## 目录结构

```text
godot/
├── project.godot              # 工程配置（800×500、gl_compatibility）
├── icon.svg                   # 工程图标
├── scenes/
│   └── main.tscn              # 主场景（根节点挂 game.gd）
├── scripts/
│   ├── game.gd                # 主逻辑：关卡、光线、相机、输入、存档
│   ├── game_settings.gd       # 屏幕尺寸、字号与配色
│   ├── map_reader.gd          # 地图文件解析
│   ├── audio_manager.gd       # 音乐、音效与程序化提示音
│   ├── board/                 # 棋盘元素
│   │   ├── board_background.gd
│   │   ├── board_tile.gd
│   │   ├── wall_tile.gd
│   │   ├── mirror_tile.gd
│   │   ├── double_mirror_tile.gd
│   │   ├── goal_tile.gd
│   │   ├── placeholder_tile.gd
│   │   └── light_sprite.gd
│   └── ui/                    # 界面
│       ├── hud.gd
│       ├── minimap.gd
│       ├── settings_panel.gd
│       └── settings_gear.gd
├── assets/
│   └── maps/part0/map0.txt    # 关卡数据（来自源文件/maps）
├── tests/
│   ├── smoke_test.gd          # 无头冒烟测试
│   └── capture.gd             # 截图脚本
├── tools/
│   └── check_style.py         # PEP 8 风格检查
└── screenshots/               # 界面截图（.gdignore，不参与导入）
```

## Python → GDScript 对照

| 原文件 | 新文件 | 说明 |
| --- | --- | --- |
| `play.py` | `scripts/game.gd` | `LightPuzzleGame`（`class_name` 同名） |
| `mods/settings.py` | `scripts/game_settings.gd` | 字号改为按视口高度推导 |
| `mods/read_map.py` | `scripts/map_reader.gd` | 静态方法，坐标统一为 `Vector2i(col, row)` |
| `mods/mysprite.py` | `scripts/board/*.gd` | 基类 `BoardTile` + 各元素子类 |
| `mods/audio_manager.py` | `scripts/audio_manager.gd` | 去掉了 `multiprocessing`，改用 `AudioStreamPlayer` |
| `mods/ui_components.py` | `scripts/ui/*.gd` | 按钮、滑条改用 Godot 控件 |
| `mods/play_sound.py` | 未移植 | 原文件注释即说明为 legacy，`AudioManager` 已覆盖 |
| `mods/global_settings.py` | 未移植 | 改写 `settings.py` 文本的配置工具，Godot 用项目设置代替 |
| `maps/Part0/map0.txt` | `assets/maps/part0/map0.txt` | 内容原样复制 |
| `play.spec`、`build/`、`dist/` | 不适用 | PyInstaller 打包改为 Godot 导出 |

原 `play.py` 中的 `get_base_path()`、`get_exe_path()` 等 PyInstaller 路径处理
在 Godot 中没有对应需求：只读资源使用 `res://`，可写存档使用 `user://`。

## 移植时修正的问题

以下问题在源工程中存在，移植时一并修正：

1. `create_beep_sound()` 生成的波形是常量，实际几乎无声；现改为带淡入淡出包络
   的正弦波。
2. 界面提示写明 `N` / `B` 切换关卡，但原代码没有绑定按键；现已实现。
3. 放置道具覆盖占位符 `+` 时，原实现只新建精灵而未移除旧精灵；现在先移除再生成。
4. 设置面板打开时，游戏仍会响应方向键、`Tab` 等按键；现在面板打开时屏蔽游戏
   输入（`Esc` 除外）。
5. 背景音乐循环改用 `AudioStreamPlayer.finished` 信号重播，兼容 ogg / mp3 / wav，
   不依赖各音频格式的 `loop` 属性。
6. 通关时间保存路径由「exe 同目录」改为 `user://data/use_time/part0/`，符合
   Godot 的可写目录约定。
7. 小地图、HUD、暂停 / 通关提示的坐标改为相对窗口尺寸计算。

## 代码风格约定（PEP 8）

- 缩进使用 4 个空格，不使用制表符；单行不超过 79 个字符。
- 命名：类 `PascalCase`，函数与变量 `snake_case`，常量 `UPPER_CASE`，
  私有成员以 `_` 开头。
- 每个脚本按「许可头 → 类文档 → `class_name` → `extends` → 常量 →
  成员变量 → 生命周期回调 → 公有方法 → 私有方法」排序。
- 类与方法使用 `##` 文档注释，行内说明使用 `#`；类内方法之间空一行。
- 显式标注类型（返回值、参数、关键变量），避免隐式 Variant 传递。

风格自检：

```bash
python tools/check_style.py .
```

检查项：制表符、行宽、行尾空白、文件末尾换行、缩进倍数、括号配对。

> 说明：Godot 编辑器默认使用制表符缩进。为保持本工程的空格风格，可在
> 「编辑器设置 → 文本编辑器 → 缩进」中把缩进类型改为 Spaces（宽度 4）。

## 测试

无头冒烟测试会加载主场景，验证全部关卡可载入、镜面反射规则、光线走到终点、
放置 / 删除道具、方向键 / Tab / R 输入以及设置面板拦截输入：

```bash
godot --headless --path . --script res://tests/smoke_test.gd
```

输出 `SMOKE TEST PASSED` 并以 0 退出即通过。

截图（需要渲染窗口，仅开发时使用，会把四种界面状态写入 `screenshots/`）：

```bash
godot --path . --script res://tests/capture.gd
```

## 素材说明

- 所有格子、光线、箭头、小地图与齿轮图标均由代码绘制，不依赖图片文件，
  因此可以脱离原始素材直接运行。
- `assets/sounds/bgm.ogg` 为可选项：文件存在时启动即循环播放，不存在则静默，
  不影响运行。音效由代码实时合成。

## 界面截图

| 瞄准阶段 | 放置模式 |
| --- | --- |
| ![瞄准](screenshots/01_aiming.png) | ![放置](screenshots/02_placement.png) |

| 设置面板 | 通关 |
| --- | --- |
| ![设置](screenshots/03_settings.png) | ![通关](screenshots/04_win.png) |
