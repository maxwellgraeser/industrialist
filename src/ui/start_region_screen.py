"""Starting region selection screen."""

import pygame
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button

WIDTH, HEIGHT = 1280, 720

FLAVOR = {
    "Northeast": (
        "You inherit your uncle's warehouse on Boston Harbor. The sea is your highway — "
        "fishing fleets, merchant vessels, and trade stretching from Newport to Philadelphia "
        "and New York. The bustling ports of the Northeast are open for business."
    ),
    "The South": (
        "Your inheritance comes with a modest stake in Charleston's prosperous trading houses. "
        "The warm climate yields tobacco and indigo in abundance. Wealthy planters and merchants "
        "fill the coffeehouses. Opportunity grows as fast as the crops."
    ),
}

CARD_W, CARD_H = 480, 360
CARD_Y = (HEIGHT - CARD_H) // 2 + 30
CARD_GAP = 40
CARD_NE_X = WIDTH // 2 - CARD_W - CARD_GAP // 2
CARD_SO_X = WIDTH // 2 + CARD_GAP // 2


def _wrap_text(text: str, font, max_width: int) -> list[str]:
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        if font.size(test)[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class StartRegionScreen:
    def __init__(self, game):
        self.game = game
        self._hovered = None   # "Northeast" or "The South"
        self._build_buttons()

    def _build_buttons(self):
        btn_w, btn_h = 220, 48
        self.ne_btn = Button(
            (CARD_NE_X + (CARD_W - btn_w) // 2, CARD_Y + CARD_H - btn_h - 20,
             btn_w, btn_h),
            "Start in the Northeast", font_size=15,
            on_click=lambda: self.game.begin_game("Northeast"),
        )
        self.south_btn = Button(
            (CARD_SO_X + (CARD_W - btn_w) // 2, CARD_Y + CARD_H - btn_h - 20,
             btn_w, btn_h),
            "Start in the South", font_size=15,
            on_click=lambda: self.game.begin_game("The South"),
        )

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            ne_rect = pygame.Rect(CARD_NE_X, CARD_Y, CARD_W, CARD_H)
            so_rect = pygame.Rect(CARD_SO_X, CARD_Y, CARD_W, CARD_H)
            if ne_rect.collidepoint(mx, my):
                self._hovered = "Northeast"
            elif so_rect.collidepoint(mx, my):
                self._hovered = "The South"
            else:
                self._hovered = None
        self.ne_btn.handle_event(event)
        self.south_btn.handle_event(event)

    def update(self, dt):
        pass

    def draw(self, surface):
        surface.fill(colors.BG_MENU)

        # Title
        title_font = get_font(38)
        title_surf = title_font.render("Choose Your Starting Region", True, colors.GOLD)
        surface.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, 90)))

        sub_font = get_font(17)
        sub_surf = sub_font.render(
            "Your empire begins here. Other regions unlock as history unfolds.",
            True, colors.LIGHT_GRAY,
        )
        surface.blit(sub_surf, sub_surf.get_rect(center=(WIDTH // 2, 136)))

        self._draw_card(surface, "Northeast", CARD_NE_X)
        self._draw_card(surface, "The South", CARD_SO_X)

    def _draw_card(self, surface, region_name: str, card_x: int):
        card_rect = pygame.Rect(card_x, CARD_Y, CARD_W, CARD_H)
        region_color = colors.REGION_COLORS.get(region_name, colors.WHITE)

        # Card background — brighter if hovered
        bg = (55, 58, 66) if self._hovered == region_name else (40, 42, 50)
        pygame.draw.rect(surface, bg, card_rect, border_radius=8)

        # Border — gold if hovered, region color otherwise
        border_color = colors.GOLD if self._hovered == region_name else region_color
        pygame.draw.rect(surface, border_color, card_rect, 2, border_radius=8)

        # Region name
        name_font = get_font(26)
        name_surf = name_font.render(region_name, True, region_color)
        surface.blit(name_surf, (card_x + 20, CARD_Y + 18))

        # Flavor text (word-wrapped)
        text_font = get_font(14)
        lines = _wrap_text(FLAVOR[region_name], text_font, CARD_W - 40)
        y = CARD_Y + 60
        for line in lines:
            line_surf = text_font.render(line, True, colors.LIGHT_GRAY)
            surface.blit(line_surf, (card_x + 20, y))
            y += 20

        # Select button
        if region_name == "Northeast":
            self.ne_btn.draw(surface)
        else:
            self.south_btn.draw(surface)
