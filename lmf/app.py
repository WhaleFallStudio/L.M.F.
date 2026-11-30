# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Application shell: window, scene stack and shared services."""

import pygame

from lmf import __version__
from lmf.audio import AudioManager
from lmf.core.accounts import AccountStore
from lmf.core.levels import load_levels, parse_levels
from lmf.core.profiles import ProfileStore
from lmf.core.records import RecordBook, RunLog
from lmf.core.settings import Settings
from lmf.paths import Paths
from lmf.ui import theme
from lmf.ui.images import ImageCache

FALLBACK_MAP = """
; name: Fallback
; par: 0
#########
#@  \\   #
#   $   #
#########
"""


class App:
    """Own the pygame window, services and scene stack."""

    def __init__(self):
        pygame.display.init()
        pygame.font.init()
        pygame.key.set_repeat(380, 35)
        self.paths = Paths()
        self.paths.ensure_data_dirs()
        self.settings = Settings.load(self.paths.user("settings.json"))
        self.log = RunLog(self.paths.user("running_records"))
        self.log.log("start", "L.M.F. {} started".format(__version__))

        self.window = pygame.display.set_mode(
            self.settings.screen_size(), pygame.RESIZABLE
        )
        pygame.display.set_caption(
            "L.M.F. - Light Mirror Flag {}".format(__version__)
        )
        self._set_icon()
        self.canvas = pygame.Surface(theme.LOGICAL_SIZE)
        self.fonts = theme.FontBook()
        self.images = ImageCache(self.paths)
        self.background = theme.vertical_gradient(
            theme.LOGICAL_SIZE,
            theme.COLORS["bg_top"],
            theme.COLORS["bg_bottom"],
        )
        self.clock = pygame.time.Clock()
        self.running = True
        self.time = 0.0
        self.scenes = []
        self.toasts = []
        self.session_start = pygame.time.get_ticks()

        self.records = RecordBook(self.paths.user("records.json"))
        legacy_dir = self.paths.user("use_time", "Part0")
        imported = self.records.import_legacy(legacy_dir)
        if imported:
            self.log.log("records", "imported {} legacy".format(imported))
        self.accounts = AccountStore(
            self.paths.user("accounts.json"),
            legacy_path=self.paths.user("accounts.acc"),
        )
        self.profiles = ProfileStore(
            self.paths.user("users_data"), __version__
        )
        self.levels = self._load_levels()
        self.user = ""
        self.profile = {}
        self._restore_user()

        self.audio = AudioManager(
            self.paths.bundle,
            log_path=str(self.paths.user("logs", "audio.log")),
        )
        self.audio.set_music_volume(self.settings.music_gain())
        self.audio.set_sfx_volume(self.settings.sfx_gain())
        if self.settings.music_enabled:
            self.audio.play_music("sounds/bg_sound.ogg")
        self.play_click_sound = "sounds/hit_mirror.wav"

        from lmf.scenes.menu import MainMenuScene

        self.set_scene(MainMenuScene(self))

    # ------------------------------------------------------------------
    # Shared services
    # ------------------------------------------------------------------

    def _set_icon(self):
        try:
            icon = pygame.image.load(
                str(self.paths.user("鲸落工作室(图标).png"))
            )
            pygame.display.set_icon(icon)
        except (pygame.error, OSError):
            pass

    def _load_levels(self):
        path = self.paths.asset("maps", "Part0", "map0.txt")
        report = load_levels(path)
        for warning in report.warnings:
            self.log.log("levels", warning)
        levels = list(report.levels)
        if not levels:
            fallback = parse_levels(FALLBACK_MAP, source="<fallback>")
            levels = fallback.levels
            self.log.log("levels", "using built-in fallback level")
        return levels

    def _restore_user(self):
        name = self.settings.last_user
        if name and self.accounts.exists(name):
            self.user = name
            self.profile = self.profiles.touch(name)
        elif name:
            self.settings.last_user = ""

    def best_for(self, level_number):
        """Return the best record for a level."""
        return self.records.get(level_number)

    def first_incomplete_level(self):
        """Return the first level the player has not finished yet."""
        for index, level in enumerate(self.levels):
            if not self.records.get(level.number).completed:
                return index
        return max(0, len(self.levels) - 1)

    def set_user(self, username):
        """Mark a user as logged in."""
        self.user = username or ""
        self.settings.last_user = self.user
        if self.user:
            self.profile = self.profiles.touch(self.user)
            self.log.log("login", self.user)
        else:
            self.profile = {}
        self.save_settings()

    def logout(self):
        """Log the current user out."""
        if self.user:
            self.log.log("logout", self.user)
        self.set_user("")

    def play_click(self):
        """Play the short UI click sound."""
        self.audio.play_sfx(self.play_click_sound, 0.35)

    def toast(self, text, color=None, seconds=2.5):
        """Show a transient message at the bottom of the screen."""
        self.toasts.append(
            {
                "text": str(text),
                "color": color or theme.COLORS["text"],
                "life": float(seconds),
                "max": float(seconds),
            }
        )
        self.toasts = self.toasts[-4:]

    def save_settings(self):
        """Persist the current settings, ignoring write errors."""
        try:
            self.settings.save(self.paths.user("settings.json"))
        except OSError as exc:
            self.log.log("settings", "save failed: {}".format(exc))
            self.toast("Could not save settings", theme.COLORS["red"])

    # ------------------------------------------------------------------
    # Window and scene stack
    # ------------------------------------------------------------------

    def view_metrics(self):
        """Return letterbox scale and offset for the logical canvas."""
        win_width, win_height = self.window.get_size()
        logical_width, logical_height = theme.LOGICAL_SIZE
        scale = min(
            win_width / float(logical_width),
            win_height / float(logical_height),
        )
        width = int(logical_width * scale)
        height = int(logical_height * scale)
        return scale, (win_width - width) // 2, (win_height - height) // 2

    def window_to_logical(self, position):
        """Convert a window coordinate to canvas coordinates."""
        scale, offset_x, offset_y = self.view_metrics()
        if scale <= 0:
            return position
        return (
            int((position[0] - offset_x) / scale),
            int((position[1] - offset_y) / scale),
        )

    def set_scene(self, scene):
        """Replace the scene stack with one scene."""
        while self.scenes:
            self.scenes.pop().on_exit()
        self.scenes.append(scene)
        scene.on_enter()

    def push_scene(self, scene):
        """Push a scene, usually a modal overlay."""
        self.scenes.append(scene)
        scene.on_enter()

    def pop_scene(self):
        """Close the top scene; quitting when the stack is empty."""
        if not self.scenes:
            self.quit()
            return
        scene = self.scenes.pop()
        scene.on_exit()
        if not self.scenes:
            self.quit()

    @property
    def scene(self):
        """Return the active (top) scene."""
        return self.scenes[-1] if self.scenes else None

    def open_settings(self):
        """Open the settings overlay unless it is already open."""
        from lmf.scenes.settings_overlay import SettingsOverlay

        if isinstance(self.scene, SettingsOverlay):
            return
        self.push_scene(SettingsOverlay(self))

    def open_help(self):
        """Open the help overlay."""
        from lmf.scenes.help_scene import HelpScene

        if isinstance(self.scene, HelpScene):
            return
        self.push_scene(HelpScene(self, overlay=True))

    def open_login(self):
        """Open the login / register overlay."""
        from lmf.scenes.login_scene import LoginScene

        if isinstance(self.scene, LoginScene):
            return
        self.push_scene(LoginScene(self))

    def open_about(self):
        """Open the about page."""
        from lmf.scenes.about_scene import AboutScene

        self.set_scene(AboutScene(self))

    def start_game(self, level_index=0):
        """Start the puzzle scene at a level index."""
        from lmf.scenes.game_scene import GameScene

        self.set_scene(GameScene(self, level_index=level_index))

    def go_menu(self):
        """Return to the main menu."""
        from lmf.scenes.menu import MainMenuScene

        self.set_scene(MainMenuScene(self))

    def toggle_fullscreen(self):
        """Switch between windowed and borderless fullscreen."""
        self.settings.fullscreen = not self.settings.fullscreen
        if self.settings.fullscreen:
            self.window = pygame.display.set_mode(
                (0, 0), pygame.FULLSCREEN
            )
        else:
            self.window = pygame.display.set_mode(
                self.settings.screen_size(), pygame.RESIZABLE
            )
        self.save_settings()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self):
        """Run the main loop until the player quits."""
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            dt = min(dt, 0.1)
            self.time += dt
            self._handle_events()
            if not self.running:
                break
            if self.scene is not None:
                self.scene.update(dt)
            self._update_toasts(dt)
            self._draw()
        self.quit()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
                return
            if event.type == pygame.VIDEORESIZE:
                self.window = pygame.display.set_mode(
                    (max(640, event.w), max(400, event.h)),
                    pygame.RESIZABLE,
                )
                continue
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
                continue
            translated = self._translate_event(event)
            if self.scene is not None:
                self.scene.handle_event(translated)

    def _translate_event(self, event):
        if event.type in (
            pygame.MOUSEMOTION,
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
        ):
            data = dict(event.dict)
            data["pos"] = self.window_to_logical(event.pos)
            if "rel" in data:
                data["rel"] = (0, 0)
            return pygame.event.Event(event.type, data)
        return event

    def _update_toasts(self, dt):
        alive = []
        for toast in self.toasts:
            toast["life"] -= dt
            if toast["life"] > 0:
                alive.append(toast)
        self.toasts = alive

    def _draw(self):
        self.canvas.fill(theme.COLORS["bg_deep"])
        for scene in self.scenes:
            scene.draw(self.canvas)
        self._draw_toasts(self.canvas)
        self._present()

    def _present(self):
        scale, offset_x, offset_y = self.view_metrics()
        window_width, window_height = self.window.get_size()
        self.window.fill(theme.COLORS["black"])
        target_width = int(theme.LOGICAL_SIZE[0] * scale)
        target_height = int(theme.LOGICAL_SIZE[1] * scale)
        if target_width <= 0 or target_height <= 0:
            return
        scaled = pygame.transform.smoothscale(
            self.canvas, (target_width, target_height)
        )
        self.window.blit(scaled, (offset_x, offset_y))
        pygame.display.flip()

    def _draw_toasts(self, surface):
        if not self.toasts:
            return
        font = self.fonts.get(theme.SIZES["body"])
        y = theme.LOGICAL_SIZE[1] - 60
        for toast in reversed(self.toasts):
            alpha = min(1.0, toast["life"] / 0.4)
            width = font.size(toast["text"])[0] + 36
            rect = pygame.Rect(0, 0, width, 36)
            rect.center = (theme.LOGICAL_SIZE[0] // 2, y)
            panel = pygame.Surface(
                (rect.width, rect.height), pygame.SRCALPHA
            )
            theme.fill_round_rect(
                panel, (12, 16, 28, int(220 * alpha)), panel.get_rect(), 10
            )
            surface.blit(panel, rect)
            color = tuple(int(c * alpha) for c in toast["color"][:3])
            theme.draw_text(
                surface,
                toast["text"],
                rect.center,
                font,
                color,
                align="center",
            )
            y -= 44

    def quit(self):
        """Shut down services and leave the main loop."""
        if not self.running:
            return
        self.running = False
        self.save_settings()
        elapsed = (
            pygame.time.get_ticks() - self.session_start
        ) / 1000.0
        if self.user:
            try:
                self.profiles.add_play_time(self.user, elapsed)
            except OSError:
                pass
        try:
            self.audio.shutdown()
        except Exception:
            pass
        self.log.log("stop", "session ended")
        pygame.quit()
