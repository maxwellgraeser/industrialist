"""Minimal pygame UI widgets: Button, Label, Panel."""

import pygame
from ui.fonts import get_font
from ui import colors


class Button:
    def __init__(self, rect, text, font_size=16, color=colors.BUTTON_BG,
                 text_color=colors.WHITE, on_click=None, disabled=False):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.font_size = font_size
        self.color = color
        self.text_color = text_color
        self.on_click = on_click
        self.disabled = disabled
        self._hovered = False

    def handle_event(self, event) -> bool:
        if self.disabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self._hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                if self.on_click:
                    self.on_click()
                return True
        return False

    def draw(self, surface):
        if self.disabled:
            bg = colors.BUTTON_DISABLED
            tc = colors.GRAY
        elif self._hovered:
            bg = colors.BUTTON_HOVER
            tc = self.text_color
        else:
            bg = self.color
            tc = self.text_color

        pygame.draw.rect(surface, bg, self.rect)
        pygame.draw.rect(surface, colors.GRAY, self.rect, 1)

        font = get_font(self.font_size)
        text_surf = font.render(self.text, True, tc)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)


class Label:
    def __init__(self, pos, text="", font_size=16, color=colors.WHITE, align="left"):
        self.pos = pos
        self.text = text
        self.font_size = font_size
        self.color = color
        self.align = align  # "left", "center", "right"

    def draw(self, surface, max_width=None):
        font = get_font(self.font_size)
        text_surf = font.render(self.text, True, self.color)
        if self.align == "center":
            rect = text_surf.get_rect(center=self.pos)
        elif self.align == "right":
            rect = text_surf.get_rect(topright=self.pos)
        else:
            rect = text_surf.get_rect(topleft=self.pos)
        surface.blit(text_surf, rect)


class Panel:
    def __init__(self, rect, color=colors.PANEL_BG, border_color=colors.GRAY):
        self.rect = pygame.Rect(rect)
        self.color = color
        self.border_color = border_color

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)
        if self.border_color:
            pygame.draw.rect(surface, self.border_color, self.rect, 1)
