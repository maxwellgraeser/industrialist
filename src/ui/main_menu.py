"""Main menu screen."""

import sys
import pygame
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button
import save_manager


PREMISE_TEXT = (
    "Your great-uncle Cornelius, a prosperous merchant in Boston, has died without heirs. "
    "His estate has passed to you: $2,000 in Colonial currency, a small warehouse near "
    "the docks, and a list of trading contacts. The year is 1700. What will you build?"
)


class MainMenuScreen:
    def __init__(self, game):
        self.game = game
        self._build_buttons()

    def _build_buttons(self):
        cx = 640
        self.new_game_btn = Button(
            (cx - 120, 480, 240, 50),
            "New Game", font_size=20,
            on_click=self.game.start_new_game,
        )
        self.continue_btn = Button(
            (cx - 120, 420, 240, 50),
            "Continue", font_size=20,
            on_click=self.game.load_game,
        )
        self.quit_btn = Button(
            (cx - 120, 550, 240, 50),
            "Quit", font_size=20,
            on_click=sys.exit,
        )

    def handle_event(self, event):
        if save_manager.has_save():
            self.continue_btn.handle_event(event)
        self.new_game_btn.handle_event(event)
        self.quit_btn.handle_event(event)

    def update(self, dt):
        pass

    def draw(self, surface):
        surface.fill(colors.BG_MENU)
        cx = 640

        # Title
        font_title = get_font(64)
        title_surf = font_title.render("INDUSTRIALIST", True, colors.GOLD)
        surface.blit(title_surf, title_surf.get_rect(center=(cx, 140)))

        # Subtitle
        font_sub = get_font(20)
        sub_surf = font_sub.render("From Colonial Merchant to Digital Empire", True, colors.LIGHT_GRAY)
        surface.blit(sub_surf, sub_surf.get_rect(center=(cx, 210)))

        # Premise (word-wrapped)
        font_premise = get_font(16)
        self._draw_wrapped(surface, PREMISE_TEXT, font_premise, colors.LIGHT_GRAY, cx, 270, 700)

        # Buttons
        if save_manager.has_save():
            self.continue_btn.draw(surface)
        self.new_game_btn.draw(surface)
        self.quit_btn.draw(surface)

    def _draw_wrapped(self, surface, text, font, color, cx, y, max_width):
        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            if font.size(test)[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        for line in lines:
            line_surf = font.render(line, True, color)
            surface.blit(line_surf, line_surf.get_rect(center=(cx, y)))
            y += font.get_linesize()
