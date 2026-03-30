"""Game world screen: HUD, map, region/city navigation, event banner."""

import sys
import pygame
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button
from world_data import get_region
import save_manager

WIDTH, HEIGHT = 1280, 720
HUD_HEIGHT = 52

# Region button layout: (name, rect)
REGION_LAYOUT = [
    ("Northeast", (870,  60, 370, 220)),
    ("The South", (600, 310, 420, 270)),
    ("Midwest",   (430,  60, 430, 320)),
    ("The West",  (140,  60, 280, 460)),
    ("Pacific",   ( 10,  60, 120, 520)),
]

MENU_OL_W, MENU_OL_H = 320, 300
MENU_OL_X = (WIDTH - MENU_OL_W) // 2
MENU_OL_Y = (HEIGHT - MENU_OL_H) // 2


class GameWorldScreen:
    def __init__(self, game):
        self.game = game

        # Navigation
        self._current_view = "map"   # "map" | "region" | "city"

        # Banner
        self._banner_text = ""
        self._banner_timer = 0.0
        self._banner_persistent = False

        # Pause/menu overlay
        self._menu_visible = False

        self._build_ui()

        # Sub-screens (instantiated after _build_ui so game is ready)
        from ui.region_screen import RegionScreen
        from ui.city_screen import CityScreen
        self.region_screen = RegionScreen(game)
        self.city_screen = CityScreen(game)

    def _build_ui(self):
        from time_manager import Speed, SPEED_LABELS

        # Speed buttons
        btn_x = WIDTH - 240
        btn_w = 44
        self.speed_buttons = []
        for i, speed in enumerate(Speed):
            label = SPEED_LABELS[speed]
            btn = Button(
                (btn_x + i * (btn_w + 4), 8, btn_w, 36),
                label, font_size=14,
                on_click=lambda s=speed: self._set_speed(s),
            )
            self.speed_buttons.append((speed, btn))

        # MENU button
        self.menu_btn = Button(
            (WIDTH - 330, 8, 80, 36),
            "MENU", font_size=14,
            on_click=self._open_menu,
        )

        # Region buttons (map view)
        self.region_buttons = []
        for name, rect in REGION_LAYOUT:
            color = colors.REGION_COLORS.get(name, colors.BUTTON_BG)
            dark = tuple(max(0, c // 3) for c in color)
            btn = Button(
                rect, name, font_size=18,
                color=dark, text_color=color,
                on_click=lambda r=name: self._click_region(r),
            )
            self.region_buttons.append((name, btn))

        # Pause/menu overlay buttons
        btn_w2, btn_h2 = 240, 42
        bx = MENU_OL_X + (MENU_OL_W - btn_w2) // 2
        by = MENU_OL_Y + 60
        gap = 52
        self.overlay_buttons = [
            Button((bx, by,           btn_w2, btn_h2), "Resume",         font_size=16, on_click=self._close_menu),
            Button((bx, by + gap,     btn_w2, btn_h2), "Save Game",      font_size=16, on_click=self._save_game),
            Button((bx, by + gap * 2, btn_w2, btn_h2), "Return to Menu", font_size=16, on_click=self.game.save_and_return_to_menu),
            Button((bx, by + gap * 3, btn_w2, btn_h2), "Quit Game",      font_size=16, on_click=self._quit_game),
        ]

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def push_region(self, region):
        self._current_view = "region"
        self.region_screen.refresh(region, back_callback=self._back_to_map)

    def push_city(self, region, city):
        self._current_view = "city"
        self.city_screen.refresh(
            region, city,
            back_callback=lambda: self.push_region(region),
        )

    def _back_to_map(self):
        self._current_view = "map"

    def refresh_if_needed(self):
        """Called when world state changes (e.g. new region unlocked).
        Rebuilds city rows if currently showing a region screen."""
        if self._current_view == "region" and self.region_screen.region:
            self.region_screen._build_city_rows()

    # ------------------------------------------------------------------
    # Speed / menu helpers
    # ------------------------------------------------------------------

    def _set_speed(self, speed):
        self.game.time_manager.speed = speed

    def _open_menu(self):
        self._menu_visible = True

    def _close_menu(self):
        self._menu_visible = False

    def _save_game(self):
        save_manager.save_game(
            self.game.time_manager, self.game.player_data,
            self.game.regions, self.game.market_manager,
        )
        self._close_menu()
        self.show_banner("Game saved!")

    def _quit_game(self):
        save_manager.save_game(
            self.game.time_manager, self.game.player_data,
            self.game.regions, self.game.market_manager,
        )
        pygame.quit()
        sys.exit()

    def _click_region(self, region_name: str):
        region = get_region(self.game.regions, region_name)
        if region and region.unlocked:
            self.push_region(region)

    def show_banner(self, text, persistent=False):
        self._banner_text = text
        self._banner_timer = 4.0
        self._banner_persistent = persistent

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------

    def handle_event(self, event):
        # ESC key: navigate back through views
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self._menu_visible:
                self._close_menu()
            elif self._current_view == "city":
                self.city_screen._do_back()
            elif self._current_view == "region":
                self._back_to_map()
            else:
                self._open_menu()
            return

        # Pause overlay takes priority over everything
        if self._menu_visible:
            for btn in self.overlay_buttons:
                btn.handle_event(event)
            return

        # HUD buttons are always active regardless of current view
        if self.menu_btn.handle_event(event):
            return
        for _, btn in self.speed_buttons:
            if btn.handle_event(event):
                return

        # Delegate to sub-screen
        if self._current_view == "region":
            self.region_screen.handle_event(event)
            return
        if self._current_view == "city":
            self.city_screen.handle_event(event)
            return

        # Map screen: region buttons only
        for _, btn in self.region_buttons:
            if btn.handle_event(event):
                return

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt):
        if self._banner_text and not self._banner_persistent:
            self._banner_timer -= dt
            if self._banner_timer <= 0:
                self._banner_text = ""

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self, surface):
        if self._current_view == "region":
            self.region_screen.draw(surface)
        elif self._current_view == "city":
            self.city_screen.draw(surface)
        else:
            surface.fill(colors.BG_GAME)
            self._draw_map(surface)

        # HUD is always on top
        self._draw_hud(surface)

        if self._banner_text:
            self._draw_banner(surface)
        if self._menu_visible:
            self._draw_menu_overlay(surface)

    def _draw_hud(self, surface):
        pygame.draw.rect(surface, colors.HUD_BG, (0, 0, WIDTH, HUD_HEIGHT))
        pygame.draw.line(surface, colors.GRAY, (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT))

        from time_manager import Speed
        tm = self.game.time_manager
        pd = self.game.player_data
        font = get_font(17)

        # Date
        date_surf = font.render(tm.get_date_string(), True, colors.WHITE)
        surface.blit(date_surf, (15, 15))

        # Age
        age_surf = font.render(tm.get_age_name(), True, colors.LIGHT_GRAY)
        surface.blit(age_surf, (155, 15))

        # Money
        money_surf = font.render(f"${pd.money:,.0f}", True, colors.GREEN)
        surface.blit(money_surf, (390, 15))

        # Projected annual income
        income = pd.get_projected_annual_income(
            tm.year, self.game.regions, self.game.market_manager
        )
        income_surf = font.render(f"+${income:,.0f}/yr", True, colors.GOLD)
        surface.blit(income_surf, (590, 15))

        # MENU button
        self.menu_btn.draw(surface)

        # Speed buttons (highlight active)
        for speed, btn in self.speed_buttons:
            btn.color = colors.PANEL_BG if tm.speed == speed else colors.BUTTON_BG
            btn.draw(surface)

    def _draw_map(self, surface):
        for name, btn in self.region_buttons:
            region = get_region(self.game.regions, name)
            base_color = colors.REGION_COLORS.get(name, colors.BUTTON_BG)
            if region and region.unlocked:
                btn.color = tuple(max(0, c // 3) for c in base_color)
                btn.text_color = base_color
            else:
                btn.color = (35, 36, 40)
                btn.text_color = colors.GRAY
            btn.draw(surface)

        # Draw locked region hint text
        font_hint = get_font(12)
        for name, btn in self.region_buttons:
            region = get_region(self.game.regions, name)
            if region and not region.unlocked and region.unlock_year:
                hint = f"Unlocks {region.unlock_year}"
                hint_surf = font_hint.render(hint, True, colors.GRAY)
                surface.blit(hint_surf, hint_surf.get_rect(
                    center=(btn.rect.centerx, btn.rect.centery + 18)
                ))

    def _draw_banner(self, surface):
        bx = int(WIDTH * 0.1)
        bw = int(WIDTH * 0.8)
        banner_rect = pygame.Rect(bx, 58, bw, 52)
        pygame.draw.rect(surface, colors.BANNER_BG, banner_rect)
        pygame.draw.rect(surface, colors.GOLD, banner_rect, 2)

        font = get_font(20)
        text_surf = font.render(self._banner_text, True, colors.GOLD)
        surface.blit(text_surf, text_surf.get_rect(center=banner_rect.center))

    def _draw_menu_overlay(self, surface):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        panel_rect = pygame.Rect(MENU_OL_X, MENU_OL_Y, MENU_OL_W, MENU_OL_H)
        pygame.draw.rect(surface, colors.PANEL_BG, panel_rect)
        pygame.draw.rect(surface, colors.GOLD, panel_rect, 2)

        font_title = get_font(22)
        title_surf = font_title.render("GAME MENU", True, colors.GOLD)
        surface.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, MENU_OL_Y + 30)))

        for btn in self.overlay_buttons:
            btn.draw(surface)
