# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""The puzzle scene: board, beam, HUD and overlays."""

from enum import Enum

import pygame

from lmf.core import light
from lmf.core import tiles as t
from lmf.core.records import format_duration, format_moves
from lmf.core.solver import check_placement
from lmf.scenes.base import Scene
from lmf.ui import theme
from lmf.ui.board import BASE_TILE, PADDING, BoardRenderer
from lmf.ui.widgets import Button, IconButton

ITEM_ORDER = ("/", "\\", "X", "+")
ITEM_LABELS = {"/": "1", "\\": "2", "X": "3", "+": "4"}
STEP_INTERVAL = 0.085
CAMERA_SPEED = 520.0
MINIMAP_RECT = pygame.Rect(748, 424, 196, 160)
PALETTE_SLOT = 56
PALETTE_GAP = 8


class State(Enum):
    """Puzzle phases."""

    AIMING = "aiming"
    PLACEMENT = "placement"
    RUNNING = "running"
    PAUSED = "paused"
    WIN = "win"
    STOP = "stop"


STATE_TEXT = {
    State.AIMING: "AIMING  -  choose a direction",
    State.PLACEMENT: "BUILDING  -  place mirrors, then Tab",
    State.RUNNING: "LIGHT RUNNING",
    State.PAUSED: "PAUSED",
    State.WIN: "LEVEL COMPLETE",
    State.STOP: "LIGHT STOPPED",
}

DIRECTION_KEYS = {
    pygame.K_LEFT: light.Direction.LEFT,
    pygame.K_RIGHT: light.Direction.RIGHT,
    pygame.K_UP: light.Direction.UP,
    pygame.K_DOWN: light.Direction.DOWN,
}

CAMERA_KEYS = {
    pygame.K_a: (-1, 0),
    pygame.K_d: (1, 0),
    pygame.K_w: (0, -1),
    pygame.K_s: (0, 1),
}


class GameScene(Scene):
    """Interactive L.M.F. puzzle board."""

    def __init__(self, app, level_index=0):
        super().__init__(app)
        self.tab_focus = False
        self.level_index = 0
        self.level = app.levels[0]
        self.placements = {}
        self.history = []
        self.selected_tile = "/"
        self.state = State.AIMING
        self.resume_state = State.AIMING
        self.aim_direction = light.Direction.RIGHT
        self.zoom = 1.0
        self.camera = [0.0, 0.0]
        self.camera_keys = set()
        self.path = None
        self.trail_index = 0
        self.step_timer = 0.0
        self.elapsed = 0.0
        self.moves = 0
        self.hover_cell = None
        self.cursor_cell = self.level.start
        self.pulse = 0.0
        self.reason = ""
        self.new_best = False
        self.minimap_surface = None
        self.minimap_map_rect = pygame.Rect(0, 0, 1, 1)
        self.minimap_scale = 1.0
        self.palette_rects = []
        self.account = app.user
        self._beam_overlay = None
        self._load_level(level_index)

    # ------------------------------------------------------------------
    # Level lifecycle
    # ------------------------------------------------------------------

    def _load_level(self, index):
        index = max(0, min(len(self.app.levels) - 1, int(index)))
        self.level_index = index
        self.level = self.app.levels[index]
        self.placements = {}
        self.history = []
        self.path = None
        self.trail_index = 0
        self.step_timer = 0.0
        self.elapsed = 0.0
        self.moves = 0
        self.reason = ""
        self.new_best = False
        self.aim_direction = light.Direction.RIGHT
        self.zoom = self._fit_zoom()
        self.board = BoardRenderer(
            self.app, self.level, self.placements, self.zoom
        )
        self.cursor_cell = self._first_placeable()
        self.hover_cell = None
        self._center_camera()
        self._rebuild_minimap()
        self._set_state(State.AIMING)
        self._refresh_best()

    def _fit_zoom(self):
        view_width, view_height = theme.LOGICAL_SIZE
        world_width = (
            self.level.width * BASE_TILE + PADDING * 2
        )
        world_height = (
            self.level.height * BASE_TILE + PADDING * 2
        )
        fit = min(
            (view_width - 40) / float(world_width),
            (view_height - 40) / float(world_height),
        )
        return max(0.65, min(1.0, fit))

    def _first_placeable(self):
        for row in range(self.level.height):
            for col in range(self.level.width):
                if t.is_placeable(self.level.tile(row, col)):
                    return (row, col)
        return self.level.start

    def _refresh_best(self):
        self.best = self.app.records.get(self.level.number)

    def _reset_level(self):
        self.placements = {}
        self.history = []
        self.path = None
        self.trail_index = 0
        self.step_timer = 0.0
        self.elapsed = 0.0
        self.moves = 0
        self.reason = ""
        self.new_best = False
        self.zoom = self._fit_zoom()
        self.board = BoardRenderer(
            self.app, self.level, self.placements, self.zoom
        )
        self._rebuild_minimap()
        self._center_camera()
        self._set_state(State.AIMING)
        self.app.audio.play_sfx("sounds/hit_mirror.wav", 0.4)

    def _next_level(self):
        if self.level_index + 1 < len(self.app.levels):
            self._load_level(self.level_index + 1)
        else:
            self.app.toast("Campaign complete!", theme.COLORS["gold"])
            self.app.go_menu()

    def _previous_level(self):
        if self.level_index > 0:
            self._load_level(self.level_index - 1)

    def _go_menu(self):
        self.app.go_menu()

    # ------------------------------------------------------------------
    # State and widgets
    # ------------------------------------------------------------------

    def _set_state(self, state):
        self.state = state
        self.camera_keys.clear()
        self._build_widgets()
        if state is State.WIN:
            self._refresh_best()

    def _overlay_geometry(self):
        if self.state is State.PAUSED:
            return pygame.Rect(250, 100, 460, 400)
        if self.state is State.WIN:
            return pygame.Rect(250, 120, 460, 360)
        return pygame.Rect(260, 150, 440, 300)

    def _build_widgets(self):
        self.widgets = []
        self.focus_index = -1
        self.tab_focus = self.state in (
            State.PAUSED,
            State.WIN,
            State.STOP,
        )
        if self.state in (State.PAUSED, State.WIN, State.STOP):
            self._build_overlay_widgets()
            return
        self._add_icon((904, 8, 40, 40), "gear", self.app.open_settings)
        self._add_icon((856, 8, 40, 40), "help", self.app.open_help)
        self._add_icon((808, 8, 40, 40), "menu", self._go_menu)
        self._add_icon((760, 8, 40, 40), "restart", self._reset_level)
        icon = "pause" if self.state is not State.PAUSED else "play"
        self._add_icon((712, 8, 40, 40), icon, self._toggle_pause)

    def _add_icon(self, rect, icon, callback):
        widget = IconButton(
            self.app, rect, icon, callback, accent=theme.COLORS["text"]
        )
        widget.focusable = False
        self.widgets.append(widget)
        return widget

    def _build_overlay_widgets(self):
        panel = self._overlay_geometry()
        if self.state is State.PAUSED:
            entries = [
                ("Resume", self._toggle_pause),
                ("Restart", self._reset_level),
                ("Settings", self.app.open_settings),
                ("Main Menu", self._go_menu),
            ]
        elif self.state is State.WIN:
            entries = [
                ("Next Level", self._next_level),
                ("Replay", self._reset_level),
                ("Main Menu", self._go_menu),
            ]
        else:
            entries = [
                ("Retry", self._reset_level),
                ("Main Menu", self._go_menu),
            ]
        width = 200
        height = 44
        x = panel.centerx - width // 2
        y = panel.y + 154
        first = None
        for label, callback in entries:
            button = Button(
                self.app,
                (x, y, width, height),
                label,
                callback,
                style="primary" if first is None else "secondary",
                font_size=18,
            )
            self.widgets.append(button)
            if first is None:
                first = button
            y += height + 8
        if first is not None:
            self.set_focus(first)

    def _toggle_pause(self):
        if self.state is State.PAUSED:
            self._set_state(self.resume_state)
            self.step_timer = 0.0
            return
        if self.state in (State.AIMING, State.PLACEMENT, State.RUNNING):
            self.resume_state = self.state
            self._set_state(State.PAUSED)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _launch(self, direction):
        if self.state is not State.AIMING:
            return
        self.aim_direction = direction
        self.path = light.LightPath(
            self.level, direction, overrides=self.placements
        ).run()
        self.trail_index = 0
        self.step_timer = 0.0
        self.elapsed = 0.0
        self.moves += 1
        self._set_state(State.RUNNING)
        self.app.audio.play_sfx("sounds/dance.ogg", 0.45)

    def _finish_run(self):
        if self.path is None:
            return
        outcome = self.path.outcome
        if outcome is light.Outcome.WIN:
            self.elapsed = max(0.1, self.elapsed)
            update = self.app.records.submit(
                self.level.number,
                self.elapsed,
                max(1, self.moves),
                True,
            )
            self.new_best = update.is_new_best
            self.reason = ""
            self._set_state(State.WIN)
            self.app.audio.play_sfx("sounds/Complished.ogg", 0.8)
            if self.new_best:
                self.app.toast("New best!", theme.COLORS["gold"])
            else:
                self.app.toast(
                    "Level complete in {}".format(
                        format_duration(self.elapsed)
                    ),
                    theme.COLORS["green"],
                )
        else:
            if outcome is light.Outcome.LOOP:
                self.reason = "The beam is trapped in a loop."
            elif outcome is light.Outcome.BLOCKED:
                self.reason = "The beam hit an opaque wall."
            else:
                self.reason = "The beam ran for too long."
            self._set_state(State.STOP)
            self.app.audio.play_sfx("sounds/Failed.ogg", 0.7)

    def _select_tile(self, index):
        index = index % len(ITEM_ORDER)
        self.selected_tile = ITEM_ORDER[index]
        self.app.play_click()

    def _select_by_tile(self, tile):
        if tile in ITEM_ORDER:
            self.selected_tile = tile
            self.app.play_click()

    def _cycle_tile(self):
        index = ITEM_ORDER.index(self.selected_tile)
        self._select_tile(index + 1)

    def _toggle_placement(self):
        if self.state is State.AIMING:
            if not any(
                t.is_placeable(self.level.tile(row, col))
                for row in range(self.level.height)
                for col in range(self.level.width)
            ):
                self.app.toast("This level has no free cells")
                return
            self._set_state(State.PLACEMENT)
            self.cursor_cell = self._first_placeable()
            self.app.toast("Build mode: click a cell to place")
        elif self.state is State.PLACEMENT:
            self._set_state(State.AIMING)
        else:
            self.app.toast("Building is only possible while aiming")

    def _place(self, cell):
        if self.state is not State.PLACEMENT or cell is None:
            return False
        row, col = cell
        tile = self.selected_tile
        if cell in self.placements:
            self.app.toast("That cell already has a piece")
            return False
        if not check_placement(self.level, row, col, tile):
            self.app.toast("You cannot build there")
            return False
        self.placements[cell] = tile
        self.history.append(("place", cell, tile))
        self.board.rebuild(self.placements)
        self._rebuild_minimap()
        self.cursor_cell = cell
        self.app.audio.play_sfx("sounds/drum.ogg", 0.45)
        return True

    def _remove(self, cell):
        if cell is None:
            return False
        tile = self.placements.get(cell)
        if tile is None:
            return False
        del self.placements[cell]
        self.history.append(("remove", cell, tile))
        self.board.rebuild(self.placements)
        self._rebuild_minimap()
        self.app.audio.play_sfx("sounds/drum.ogg", 0.35)
        return True

    def _undo(self):
        if not self.history:
            self.app.toast("Nothing to undo")
            return
        kind, cell, tile = self.history.pop()
        if kind == "place":
            if self.placements.get(cell) == tile:
                del self.placements[cell]
        else:
            self.placements[cell] = tile
        self.board.rebuild(self.placements)
        self._rebuild_minimap()
        self.app.audio.play_sfx("sounds/hit_mirror.wav", 0.3)

    def _clear_placements(self):
        if not self.placements:
            return
        self.placements = {}
        self.history = []
        self.board.rebuild(self.placements)
        self._rebuild_minimap()
        self.app.toast("Board cleared")

    def _move_cursor(self, delta_row, delta_col):
        row, col = self.cursor_cell
        row = max(0, min(self.level.height - 1, row + delta_row))
        col = max(0, min(self.level.width - 1, col + delta_col))
        self.cursor_cell = (row, col)
        self.hover_cell = self.cursor_cell

    # ------------------------------------------------------------------
    # Camera and zoom
    # ------------------------------------------------------------------

    def _center_camera(self):
        tile = self.board.tile
        row, col = self.level.start
        world_x = PADDING + (col + 0.5) * tile
        world_y = PADDING + (row + 0.5) * tile
        self.camera[0] = world_x - theme.LOGICAL_SIZE[0] / 2.0
        self.camera[1] = world_y - theme.LOGICAL_SIZE[1] / 2.0
        self._clamp_camera()

    def _clamp_camera(self):
        world_width, world_height = self.board.world_size()
        view_width, view_height = theme.LOGICAL_SIZE
        if world_width <= view_width:
            self.camera[0] = (world_width - view_width) / 2.0
        else:
            self.camera[0] = max(
                0.0, min(self.camera[0], world_width - view_width)
            )
        if world_height <= view_height:
            self.camera[1] = (world_height - view_height) / 2.0
        else:
            self.camera[1] = max(
                0.0, min(self.camera[1], world_height - view_height)
            )

    def _zoom(self, factor, anchor):
        old_tile = self.board.tile
        old_zoom = self.zoom
        new_zoom = max(0.6, min(1.65, old_zoom * factor))
        if abs(new_zoom - old_zoom) < 0.001:
            return
        world_x = (anchor[0] + self.camera[0] - PADDING) / old_tile
        world_y = (anchor[1] + self.camera[1] - PADDING) / old_tile
        self.zoom = new_zoom
        self.board = BoardRenderer(
            self.app, self.level, self.placements, self.zoom
        )
        self.camera[0] = world_x * self.board.tile - anchor[0] + PADDING
        self.camera[1] = world_y * self.board.tile - anchor[1] + PADDING
        self._clamp_camera()

    def _update_camera(self, dt):
        if not self.camera_keys:
            return
        delta_x = 0
        delta_y = 0
        for key in self.camera_keys:
            vector = CAMERA_KEYS.get(key)
            if vector:
                delta_x += vector[0]
                delta_y += vector[1]
        self.camera[0] += delta_x * CAMERA_SPEED * dt
        self.camera[1] += delta_y * CAMERA_SPEED * dt
        self._clamp_camera()

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def on_update(self, dt):
        self.pulse += dt
        self._update_camera(dt)
        if self.state is State.RUNNING:
            self._update_run(dt)

    def _update_run(self, dt):
        if self.path is None:
            return
        self.elapsed += dt
        self.step_timer += dt
        last_index = len(self.path.trail) - 1
        while self.step_timer >= STEP_INTERVAL:
            if self.trail_index >= last_index:
                break
            self.step_timer -= STEP_INTERVAL
            self.trail_index += 1
            result = self.path.results[self.trail_index - 1]
            if result.reflected:
                self.app.audio.play_sfx("sounds/hit_mirror.wav", 0.35)
            elif result.wrapped:
                self.app.audio.play_sfx("sounds/hit_mirror.wav", 0.22)
        if self.trail_index >= last_index:
            self._finish_run()

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    def on_event(self, event):
        if event.type == pygame.KEYUP:
            if event.key in CAMERA_KEYS:
                self.camera_keys.discard(event.key)
                return True
        if event.type == pygame.KEYDOWN:
            return self._handle_keydown(event)
        if event.type == pygame.MOUSEMOTION:
            cell = self.board.cell_at(event.pos, self.camera)
            self.hover_cell = cell
            if self.state is State.PLACEMENT and cell is not None:
                self.cursor_cell = cell
            return False
        if event.type == pygame.MOUSEBUTTONDOWN:
            return self._handle_click(event)
        return super().on_event(event)

    def _handle_keydown(self, event):
        if event.key in CAMERA_KEYS:
            self.camera_keys.add(event.key)
            return True
        if event.key == pygame.K_F11:
            return False
        if event.key == pygame.K_ESCAPE:
            return self._handle_escape()
        if event.key == pygame.K_p:
            self._toggle_pause()
            return True
        if event.key == pygame.K_r:
            self._reset_level()
            return True
        if event.key in (pygame.K_F1, pygame.K_h):
            self.app.open_help()
            return True
        if event.key == pygame.K_n:
            self._next_level()
            return True
        if event.key == pygame.K_b:
            self._previous_level()
            return True
        if event.key == pygame.K_TAB:
            self._toggle_placement()
            return True
        if event.key == pygame.K_z:
            if self.state is State.PLACEMENT:
                self._undo()
            return True
        if event.key == pygame.K_c:
            if self.state is State.PLACEMENT:
                self._clear_placements()
            return True
        if event.key == pygame.K_q:
            if self.state is State.PLACEMENT:
                self._cycle_tile()
            return True
        if event.key in (
            pygame.K_1,
            pygame.K_2,
            pygame.K_3,
            pygame.K_4,
        ):
            if self.state is State.PLACEMENT:
                index = event.key - pygame.K_1
                self._select_tile(index)
            return True
        if event.key in DIRECTION_KEYS:
            if self.state is State.AIMING:
                self._launch(DIRECTION_KEYS[event.key])
            elif self.state is State.PLACEMENT:
                vectors = {
                    pygame.K_LEFT: (0, -1),
                    pygame.K_RIGHT: (0, 1),
                    pygame.K_UP: (-1, 0),
                    pygame.K_DOWN: (1, 0),
                }
                self._move_cursor(*vectors[event.key])
            return True
        if event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
            if self.state is State.PLACEMENT:
                cell = self.hover_cell or self.cursor_cell
                self._remove(cell)
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.state is State.PLACEMENT:
                self._place(self.cursor_cell)
            elif self.state is State.WIN:
                self._next_level()
            elif self.state is State.STOP:
                self._reset_level()
            return True
        if event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
            self._zoom(1.1, (theme.LOGICAL_SIZE[0] // 2,
                             theme.LOGICAL_SIZE[1] // 2))
            return True
        if event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self._zoom(1 / 1.1, (theme.LOGICAL_SIZE[0] // 2,
                                 theme.LOGICAL_SIZE[1] // 2))
            return True
        return super().on_event(event)

    def _handle_escape(self):
        if self.state is State.PLACEMENT:
            self._set_state(State.AIMING)
        elif self.state is State.RUNNING:
            self._toggle_pause()
        elif self.state is State.PAUSED:
            self._toggle_pause()
        elif self.state is State.WIN:
            self._go_menu()
        elif self.state is State.STOP:
            self._go_menu()
        else:
            self._go_menu()
        return True

    def _handle_click(self, event):
        if event.button in (4, 5):
            self._zoom(
                1.1 if event.button == 4 else 1 / 1.1,
                event.pos,
            )
            return True
        if event.button == 1:
            if self._minimap_click(event.pos):
                return True
            if self.state is State.PLACEMENT:
                for rect, tile in self.palette_rects:
                    if rect.collidepoint(event.pos):
                        self._select_by_tile(tile)
                        return True
                cell = self.board.cell_at(event.pos, self.camera)
                if cell is not None:
                    self._place(cell)
                    return True
            elif self.state is State.AIMING:
                cell = self.board.cell_at(event.pos, self.camera)
                if cell is not None:
                    self._aim_at(cell)
                    return True
            return False
        if event.button == 3:
            if self.state is State.PLACEMENT:
                cell = self.board.cell_at(event.pos, self.camera)
                if cell is not None:
                    self._remove(cell)
                    return True
            return False
        return False

    def _aim_at(self, cell):
        row, col = cell
        start_row, start_col = self.level.start
        delta_row = row - start_row
        delta_col = col - start_col
        if abs(delta_row) > abs(delta_col):
            direction = (
                light.Direction.DOWN
                if delta_row > 0
                else light.Direction.UP
            )
        else:
            direction = (
                light.Direction.RIGHT
                if delta_col > 0
                else light.Direction.LEFT
            )
        self._launch(direction)

    def _minimap_click(self, position):
        if not MINIMAP_RECT.collidepoint(position):
            return False
        rect = self.minimap_map_rect
        if not rect.collidepoint(position):
            return True
        ratio_x = (position[0] - rect.x) / max(1, rect.width)
        ratio_y = (position[1] - rect.y) / max(1, rect.height)
        world_x = ratio_x * self.level.width * self.board.tile
        world_y = ratio_y * self.level.height * self.board.tile
        self.camera[0] = (
            PADDING + world_x - theme.LOGICAL_SIZE[0] / 2
        )
        self.camera[1] = (
            PADDING + world_y - theme.LOGICAL_SIZE[1] / 2
        )
        self._clamp_camera()
        return True

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def on_draw(self, surface):
        surface.blit(self.app.background, (0, 0))
        viewport = pygame.Rect(0, 0, *theme.LOGICAL_SIZE)
        self.board.draw(surface, self.camera, viewport)
        if self.state is State.PLACEMENT:
            cell = self.hover_cell or self.cursor_cell
            self.board.draw_hover(
                surface,
                self.camera,
                cell,
                self.selected_tile,
                valid=check_placement(
                    self.level, cell[0], cell[1], self.selected_tile
                ) if cell else False,
            )
        elif self.state is State.AIMING and self.hover_cell:
            self.board.draw_selected(surface, self.camera, self.hover_cell)
        self._draw_beam(surface)
        self._draw_hud(surface)
        self._draw_minimap(surface)
        if self.state is State.PLACEMENT:
            self._draw_palette(surface)
        self._draw_hints(surface)
        if self.state in (State.PAUSED, State.WIN, State.STOP):
            self._draw_overlay(surface)
        if self.app.settings.show_fps:
            font = self.app.fonts.get(theme.SIZES["tiny"])
            theme.draw_text(
                surface,
                "{:.0f} FPS".format(self.app.clock.get_fps()),
                (16, 62),
                font,
                theme.COLORS["dim"],
            )

    def _screen_center(self, cell):
        rect = self.board.screen_rect(cell[0], cell[1], self.camera)
        return rect.center

    def _draw_beam(self, surface):
        tile = self.board.tile
        if self.path is None:
            center = self._screen_center(self.level.start)
            glow = theme.glow_surface(int(tile * 0.75), theme.COLORS["light"])
            surface.blit(
                glow,
                (center[0] - glow.get_width() // 2,
                 center[1] - glow.get_height() // 2),
            )
            pygame.draw.circle(
                surface, theme.COLORS["light"], center, max(6, tile // 9)
            )
            if self.state is State.AIMING:
                self._draw_arrow(surface, center, self.aim_direction)
            return

        visible = min(self.trail_index + 1, len(self.path.trail))
        segments = []
        current = [self.path.trail[0]]
        for index in range(1, visible):
            result = self.path.results[index - 1]
            if result.wrapped:
                if len(current) > 1:
                    segments.append(current)
                current = [self.path.trail[index]]
            else:
                current.append(self.path.trail[index])
        if len(current) > 1:
            segments.append(current)
        if self._beam_overlay is None:
            self._beam_overlay = pygame.Surface(
                surface.get_size(), pygame.SRCALPHA
            )
        overlay = self._beam_overlay
        overlay.fill((0, 0, 0, 0))
        for segment in segments:
            points = [self._screen_center(cell) for cell in segment]
            pygame.draw.lines(
                overlay, (96, 206, 255, 55), False, points, 12
            )
            pygame.draw.lines(
                overlay, (150, 230, 255, 140), False, points, 5
            )
            pygame.draw.lines(
                overlay, (255, 250, 210, 235), False, points, 2
            )
        surface.blit(overlay, (0, 0))

        head_cell = self.path.trail[visible - 1]
        head = self._screen_center(head_cell)
        glow = theme.glow_surface(int(tile * 0.8), theme.COLORS["light"])
        surface.blit(
            glow,
            (head[0] - glow.get_width() // 2,
             head[1] - glow.get_height() // 2),
        )
        pygame.draw.circle(
            surface, theme.COLORS["light"], head, max(6, tile // 9)
        )
        if visible >= 2:
            direction = self.path.results[visible - 2].direction
        else:
            direction = self.aim_direction
        if self.state in (State.RUNNING, State.WIN):
            self._draw_arrow(surface, head, direction)
        if self.path.outcome is light.Outcome.LOOP:
            pygame.draw.circle(
                surface,
                theme.COLORS["red"],
                head,
                max(10, tile // 5),
                2,
            )

    def _draw_arrow(self, surface, center, direction):
        vector = light.VECTORS[direction]
        size = max(8, self.board.tile // 5)
        tip = (
            center[0] + vector[1] * size,
            center[1] + vector[0] * size,
        )
        side = (
            center[0] - vector[1] * size // 2,
            center[1] - vector[0] * size // 2,
        )
        normal = (-vector[1], vector[0])
        points = [
            tip,
            (
                side[0] + normal[0] * size // 2,
                side[1] + normal[1] * size // 2,
            ),
            (
                side[0] - normal[0] * size // 2,
                side[1] - normal[1] * size // 2,
            ),
        ]
        pygame.draw.polygon(surface, theme.COLORS["gold"], points)

    def _draw_hud(self, surface):
        bar = pygame.Rect(0, 0, theme.LOGICAL_SIZE[0], 56)
        pygame.draw.rect(surface, (10, 14, 26), bar)
        pygame.draw.line(
            surface,
            theme.COLORS["border"],
            (0, 55),
            (theme.LOGICAL_SIZE[0], 55),
            1,
        )
        title_font = self.app.fonts.get(18, bold=True)
        theme.draw_text(
            surface,
            "{}  ·  {}".format(self.level.number, self.level.name),
            (16, 8),
            title_font,
            theme.COLORS["text"],
        )
        state_font = self.app.fonts.get(theme.SIZES["small"])
        theme.draw_text(
            surface,
            STATE_TEXT.get(self.state, ""),
            (16, 31),
            state_font,
            theme.COLORS["accent"],
        )
        stats_font = self.app.fonts.get(theme.SIZES["small"])
        best_text = "—"
        if self.best.completed:
            best_text = format_duration(self.best.best_time)
        stats = "TIME {}   MOVES {}   BEST {}".format(
            format_duration(self.elapsed),
            format_moves(self.moves),
            best_text,
        )
        theme.draw_text(
            surface,
            stats,
            (700, 20),
            stats_font,
            theme.COLORS["muted"],
            align="right",
        )

    def _draw_hints(self, surface):
        rect = pygame.Rect(16, 500, 324, 84)
        panel = pygame.Surface(
            (rect.width, rect.height), pygame.SRCALPHA
        )
        theme.fill_round_rect(
            panel, (10, 14, 26, 190), panel.get_rect(), 10
        )
        surface.blit(panel, rect)
        theme.draw_round_rect(
            surface, theme.COLORS["border"], rect, 10, 1
        )
        font = self.app.fonts.get(theme.SIZES["tiny"])
        if self.state is State.PLACEMENT:
            lines = (
                "1-4 select  ·  click place  ·  RMB remove",
                "Z undo  ·  C clear  ·  Tab back",
                "Arrows move cursor  ·  Enter place",
            )
        elif self.state is State.RUNNING:
            lines = (
                "The beam is moving...",
                "P pause  ·  R restart  ·  ESC pause",
            )
        else:
            lines = (
                "Arrows aim and fire  ·  Tab build",
                "WASD camera  ·  wheel zoom",
                "R reset  ·  N/B level  ·  H help",
            )
        y = rect.y + 10
        for line in lines:
            theme.draw_text(
                surface, line, (rect.x + 12, y), font, theme.COLORS["muted"]
            )
            y += 22

    def _draw_palette(self, surface):
        total = len(ITEM_ORDER) * PALETTE_SLOT + (
            len(ITEM_ORDER) - 1
        ) * PALETTE_GAP
        start_x = (theme.LOGICAL_SIZE[0] - total) // 2
        y = 512
        self.palette_rects = []
        panel = pygame.Rect(start_x - 12, y - 12, total + 24, 80)
        theme.draw_shadow(surface, panel, radius=12, alpha=80)
        theme.fill_round_rect_border(
            surface,
            theme.COLORS["panel"],
            theme.COLORS["border"],
            panel,
            radius=12,
            width=2,
        )
        for index, tile in enumerate(ITEM_ORDER):
            rect = pygame.Rect(
                start_x + index * (PALETTE_SLOT + PALETTE_GAP),
                y,
                PALETTE_SLOT,
                PALETTE_SLOT,
            )
            self.palette_rects.append((rect, tile))
            selected = tile == self.selected_tile
            fill = (
                theme.COLORS["accent_dark"]
                if selected
                else theme.COLORS["panel_light"]
            )
            theme.fill_round_rect_border(
                surface,
                fill,
                theme.COLORS["gold"] if selected else theme.COLORS["border"],
                rect,
                radius=8,
                width=2,
            )
            self._draw_item_icon(surface, rect, tile)
            key_font = self.app.fonts.get(12, bold=True)
            theme.draw_text(
                surface,
                ITEM_LABELS[tile],
                (rect.x + 5, rect.y + 3),
                key_font,
                theme.COLORS["gold"] if selected else theme.COLORS["muted"],
            )

    def _draw_item_icon(self, surface, rect, tile):
        inner = rect.inflate(-18, -18)
        if tile == "+":
            color = theme.COLORS["muted"]
            pygame.draw.rect(surface, color, inner, 2)
            font = self.app.fonts.get(20, bold=True)
            theme.draw_text(
                surface, "?", inner.center, font, color, align="center"
            )
            return
        theme.fill_round_rect(surface, (38, 56, 86), inner, 6)
        theme.draw_round_rect(
            surface, theme.COLORS["mirror_glow"], inner, 6, 2
        )
        padding = 7
        left = inner.x + padding
        right = inner.right - padding
        top = inner.y + padding
        bottom = inner.bottom - padding
        if tile in ("/", "X"):
            pygame.draw.line(
                surface,
                theme.COLORS["mirror"],
                (left, bottom),
                (right, top),
                3,
            )
        if tile in ("\\", "X"):
            pygame.draw.line(
                surface,
                theme.COLORS["mirror"],
                (left, top),
                (right, bottom),
                3,
            )

    def _rebuild_minimap(self):
        inner_width = MINIMAP_RECT.width - 16
        inner_height = MINIMAP_RECT.height - 36
        scale = min(
            inner_width / float(self.level.width),
            inner_height / float(self.level.height),
        )
        scale = max(1.0, scale)
        width = max(1, int(self.level.width * scale))
        height = max(1, int(self.level.height * scale))
        surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.minimap_scale = scale
        for row in range(self.level.height):
            for col in range(self.level.width):
                tile = self.placements.get(
                    (row, col), self.level.tile(row, col)
                )
                color = _minimap_color(tile)
                pygame.draw.rect(
                    surface,
                    color,
                    (
                        int(col * scale),
                        int(row * scale),
                        max(1, int(scale)),
                        max(1, int(scale)),
                    ),
                )
        self.minimap_surface = surface
        self.minimap_map_rect = pygame.Rect(
            MINIMAP_RECT.x + 8,
            MINIMAP_RECT.y + 28,
            width,
            height,
        )

    def _draw_minimap(self, surface):
        theme.fill_round_rect_border(
            surface,
            (16, 20, 34),
            theme.COLORS["border"],
            MINIMAP_RECT,
            radius=10,
            width=1,
        )
        font = self.app.fonts.get(12, bold=True)
        theme.draw_text(
            surface,
            "MINIMAP",
            (MINIMAP_RECT.x + 10, MINIMAP_RECT.y + 8),
            font,
            theme.COLORS["muted"],
        )
        if self.minimap_surface is not None:
            surface.blit(
                self.minimap_surface,
                self.minimap_map_rect.topleft,
            )
        if self.path is None:
            light_cell = self.level.start
        else:
            light_cell = self.path.trail[
                min(self.trail_index, len(self.path.trail) - 1)
            ]
        point = (
            self.minimap_map_rect.x
            + int((light_cell[1] + 0.5) * self.minimap_scale),
            self.minimap_map_rect.y
            + int((light_cell[0] + 0.5) * self.minimap_scale),
        )
        pygame.draw.circle(surface, theme.COLORS["light"], point, 3)
        view = self._camera_view_in_minimap()
        if view is not None:
            pygame.draw.rect(
                surface, theme.COLORS["white"], view, 1
            )

    def _camera_view_in_minimap(self):
        scale = self.minimap_scale
        left = (self.camera[0] - PADDING) / self.board.tile
        top = (self.camera[1] - PADDING) / self.board.tile
        width = theme.LOGICAL_SIZE[0] / self.board.tile
        height = theme.LOGICAL_SIZE[1] / self.board.tile
        rect = pygame.Rect(
            self.minimap_map_rect.x + int(left * scale),
            self.minimap_map_rect.y + int(top * scale),
            max(2, int(width * scale)),
            max(2, int(height * scale)),
        )
        return rect.clip(self.minimap_map_rect)

    def _draw_overlay(self, surface):
        self.draw_dim(surface, 190)
        panel = self._overlay_geometry()
        titles = {
            State.PAUSED: ("PAUSED", "The light waits for you."),
            State.WIN: ("LEVEL COMPLETE", self.level.name),
            State.STOP: ("LIGHT STOPPED", self.reason),
        }
        title, subtitle = titles[self.state]
        self.draw_panel(surface, panel, title, subtitle)
        font = self.app.fonts.get(theme.SIZES["body"])
        y = panel.y + 96
        if self.state is State.WIN:
            stats = "Time {}    Moves {}".format(
                format_duration(self.elapsed),
                format_moves(self.moves),
            )
            theme.draw_text(
                surface, stats, (panel.centerx, y), font,
                theme.COLORS["text"], align="center",
            )
            best_text = "Best {}".format(
                format_duration(self.best.best_time)
            )
            theme.draw_text(
                surface,
                best_text,
                (panel.centerx, y + 26),
                self.app.fonts.get(theme.SIZES["small"]),
                theme.COLORS["muted"],
                align="center",
            )
            if self.new_best:
                theme.draw_text(
                    surface,
                    "NEW BEST!",
                    (panel.centerx, y + 52),
                    self.app.fonts.get(16, bold=True),
                    theme.COLORS["gold"],
                    align="center",
                )
        elif self.state is State.PAUSED:
            theme.draw_text(
                surface,
                "Press P to resume, R to restart.",
                (panel.centerx, y),
                font,
                theme.COLORS["muted"],
                align="center",
            )
        else:
            theme.draw_text(
                surface,
                "Try another mirror layout.",
                (panel.centerx, y),
                font,
                theme.COLORS["muted"],
                align="center",
            )


def _minimap_color(tile):
    if tile == t.WALL:
        return (92, 100, 122)
    if tile == t.GLASS:
        return (88, 162, 178)
    if t.is_goal(tile):
        return (255, 208, 92)
    if t.is_mirror(tile):
        return (214, 234, 255)
    if tile == t.START:
        return (108, 226, 148)
    if tile == t.PLACEHOLDER:
        return (120, 126, 148)
    return (34, 42, 62)
