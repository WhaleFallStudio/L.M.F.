# L.M.F. — Light Mirror Flag (v2.2)

一束光、几面镜子、一个终点。把光引到星星上。

![主菜单](docs/screenshots/menu.png)

本仓库是 v2.1 的双实现对等重写：

- **Python + pygame 版**：保留原玩法，代码按 PEP 8 重写，可离线运行。
- **Godot 4 版**：`project.godot` + `.tscn` 场景 + GDScript，和新版共享地图、音频与文案。
- v2.1 的旧代码完整保存在 `legacy/v2.1/`，只作参考，不参与新构建。

两份实现都由同一套规则驱动：直线前进、边界环绕、玻璃穿透、镜面反射、终点判定，
并用 `(行, 列, 方向)` 状态去重来识别死循环。

![游戏界面](docs/screenshots/game.png)

## 快速开始

### Python 版

需要 Python 3.8+ 和 pygame：

```powershell
pip install -r requirements.txt
python main.py          # 主菜单
python play.py          # 直接进入关卡
python play.py --level 5
python help.py          # 直接打开帮助
```

`setup/` 里带有 Python 3.8 / pygame 1.9.6 的离线安装材料；没有网络时可以按
`setup/picture/` 中的截图安装。程序只使用 pygame 1.9.6 就存在的 API，因此
pygame 2.x 也能运行。

存档写入 `data/`（账号、最佳记录、日志、每关成绩）。设置写入
`data/settings.json`。

### Godot 版

用 Godot 4.3+ 打开 `godot/project.godot`，按 F5 运行。本机使用 Godot 4.7.2
完成导入、启动、截图和自动化冒烟测试。

```powershell
godot --headless --path godot --import   # first run only: import assets + class cache
godot --headless --path godot --scene res://tests/smoke.tscn
```

> Opening `godot/project.godot` in the editor performs the same import
> automatically. The first command is only needed for a fresh headless
> checkout before running a scene directly.

## 操作

| 按键 | 作用 |
| --- | --- |
| 方向键 | 瞄准并发射；建造模式下移动光标 |
| Tab | 打开 / 关闭建造模式 |
| 1 / 2 / 3 / 4 | 选择 `/`、`\`、`X`、`+` |
| 鼠标左键 | 放置；瞄准时朝点击方向发射 |
| 鼠标右键 / Delete | 拆除已放置的镜子 |
| Z / C | 撤销 / 清空放置 |
| WASD | 移动相机 |
| 鼠标滚轮 | 缩放 |
| P / R / N / B | 暂停 / 重开 / 下一关 / 上一关 |
| F11 | 全屏 |
| Esc | 返回 / 关闭面板 |

## 目录结构

```text
main.py, play.py, help.py   Python 启动器
lmf/core/                   纯逻辑：地图、光路、账号、记录、设置、帮助标记
lmf/ui/                     pygame 控件、主题、棋盘、帮助渲染
lmf/scenes/                 Python 场景：菜单、游戏、帮助、关于、登录、设置
lmf/audio.py, audio_process.py
                            Python 音乐/音效：独立 OS 进程
tests/                      81 个单元测试 + pygame stub 冒烟测试
tools/                      PEP 8 检查、Godot 校验、关卡求解、LMF→BBCode
godot/                      Godot 4 工程（project.godot、scenes、scripts）
maps/Part0/map0.txt         两份实现共享的 9 关战役
data/                       运行数据与帮助文档
docs/screenshots/           实际运行截图（Godot 4.7.2）
legacy/v2.1/                v2.1 原代码（只读参考）
setup/                      随仓库附带的 Python/pygame 安装材料
setup.cfg                   pycodestyle / flake8 / pytest 配置
BUGFIXES.md                 v2.1 bug 清单与修复说明
```

## 音乐为什么是“多进程 / 独立线程”

Python 版把 pygame.mixer 完全交给子进程：`lmf/audio_process.py` 负责加载音乐、
循环、音量和音效，主进程只通过 `multiprocessing.Queue` 发送几个元组。这样
主循环不会被音频设备阻塞，也不会出现 v2.1 中“父进程和音乐子进程各开一个
mixer”的冲突。子进程使用 `spawn` 启动，兼容 Windows 和 PyInstaller。

Godot 版本的音频由 Godot 的 AudioServer 在独立音频线程中混音，主线程同样不会
被阻塞；这是 Godot 的原生做法，比额外开 OS 进程更稳。详见 `godot/README.md`。

## 质量检查

```powershell
python -m unittest discover -s tests
python tools/smoke_ui.py
python tools/pep8_check.py .
python tools/godot_check.py
```

当前结果：

- 81 个 Python 单元测试通过。
- 无头 pygame stub 冒烟测试通过（菜单、游戏、建造、暂停、帮助、关于、登录）。
- `tools/pep8_check.py` 检查 47 个 Python 文件，0 问题。
- Godot 工程通过导入、逐场景启动和 `res://tests/smoke.tscn` 集成测试，
  9 关的官方解法全部在 Godot 的 `LevelParser`/`LightSim` 中复算通过。

## 文档

- `BUGFIXES.md`：v2.1 中发现并修复的 bug 清单。
- `godot/README.md`：Godot 工程结构、自动加载、音频与测试说明。
- `godot/assets/data/help.lmf`：两份实现共享的帮助源文件；Godot 用
  `tools/lmf_to_bbcode.py` 生成的 `help.bbcode` 渲染。

## 许可

Copyright (c) 2026 BerryFox。L.M.F. 使用木兰宽松许可证第 2 版
（Mulan PSL v2）发布，详见原仓库 `LICENSE` / `README.md`。
