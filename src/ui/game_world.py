"""Game world screen: HUD, map, investment panel, event banner."""

import sys
import pygame
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button, Panel
from investment_data import get_for_age_and_region, InvestmentDefinition
import save_manager

WIDTH, HEIGHT = 1280, 720
HUD_HEIGHT = 52

REGIONS = [
    ("Northeast", (870, 60, 370, 220)),
    ("South",     (600, 310, 420, 270)),
    ("Midwest",   (430, 60, 430, 320)),
    ("West",      (140, 60, 280, 460)),
    ("Pacific",   (10, 60, 120, 520)),
]

PANEL_W, PANEL_H = 760, 540
PANEL_X = (WIDTH - PANEL_W) // 2
PANEL_Y = (HEIGHT - PANEL_H) // 2

MENU_OL_W, MENU_OL_H = 320, 280
MENU_OL_X = (WIDTH - MENU_OL_W) // 2
MENU_OL_Y = (HEIGHT - MENU_OL_H) // 2


class GameWorldScreen:
    def __init__(self, game):
        self.game = game
        self._selected_region = None
        self._panel_visible = False
        self._panel_entries: list[tuple[InvestmentDefinition, Button]] = []
        self._scroll_offset = 0

        # Banner
        self._banner_text = ""
        self._banner_timer = 0.0
        self._banner_persistent = False

        # Pause/menu overlay
        self._menu_visible = False

        self._build_ui()

    def _build_ui(self):
        # Speed buttons
        from time_manager import Speed
        btn_x = WIDTH - 200
        btn_w = 44
        self.speed_buttons = []
        labels = ["||", ">", ">>", ">>>"]
        for i, speed in enumerate(Speed):
            btn = Button(
                (btn_x + i * (btn_w + 4), 8, btn_w, 36),
                labels[i], font_size=14,
                on_click=lambda s=speed: self._set_speed(s),
            )
            self.speed_buttons.append((speed, btn))

        # MENU button in HUD
        self.menu_btn = Button(
            (830, 8, 80, 36),
            "MENU", font_size=14,
            on_click=self._open_menu,
        )

        # Region buttons
        self.region_buttons = []
        for name, rect in REGIONS:
            color = colors.REGION_COLORS.get(name, colors.BUTTON_BG)
            dark = tuple(max(0, c // 3) for c in color)
            btn = Button(
                rect, name, font_size=18,
                color=dark, text_color=color,
                on_click=lambda r=name: self._open_region(r),
            )
            self.region_buttons.append(btn)

        # Close button for investment panel
        self.close_btn = Button(
            (PANEL_X + PANEL_W - 100, PANEL_Y + PANEL_H - 45, 80, 35),
            "Close", font_size=14,
            on_click=self._close_panel,
        )

        # Pause/menu overlay buttons
        btn_w2 = 240
        btn_h2 = 42
        bx = MENU_OL_X + (MENU_OL_W - btn_w2) // 2
        by = MENU_OL_Y + 60
        gap = 50
        self.overlay_buttons = [
            Button((bx, by,          btn_w2, btn_h2), "Resume",           font_size=16, on_click=self._close_menu),
            Button((bx, by + gap,    btn_w2, btn_h2), "Save Game",        font_size=16, on_click=self._save_game),
            Button((bx, by + gap*2,  btn_w2, btn_h2), "Return to Menu",   font_size=16, on_click=self.game.save_and_return_to_menu),
            Button((bx, by + gap*3,  btn_w2, btn_h2), "Quit Game",        font_size=16, on_click=self._quit_game),
        ]

    def _set_speed(self, speed):
        self.game.time_manager.speed = speed

    def _open_menu(self):
        self._menu_visible = True

    def _close_menu(self):
        self._menu_visible = False

    def _save_game(self):
        save_manager.save_game(self.game.time_manager, self.game.player_data)
        self._close_menu()
        self.show_banner("Game saved!")

    def _quit_game(self):
        save_manager.save_game(self.game.time_manager, self.game.player_data)
        pygame.quit()
        sys.exit()

    def _open_region(self, region):
        self._selected_region = region
        self._scroll_offset = 0
        tm = self.game.time_manager
        defs = get_for_age_and_region(tm.current_age, region)
        self._panel_entries = []
        for d in defs:
            can_buy = self.game.player_data.can_afford(d.cost)
            btn = Button(
                (0, 0, 70, 28),  # positioned during draw
                "Buy", font_size=13,
                on_click=lambda defn=d: self._buy_investment(defn),
                disabled=not can_buy,
            )
            self._panel_entries.append((d, btn))
        self._panel_visible = True

    def _close_panel(self):
        self._panel_visible = False
        self._selected_region = None

    def _buy_investment(self, defn: InvestmentDefinition):
        pd = self.game.player_data
        if pd.can_afford(defn.cost):
            pd.spend_money(defn.cost)
            pd.add_investment(defn.create_instance())
            # Refresh panel
            self._open_region(self._selected_region)

    def show_banner(self, text, persistent=False):
        self._banner_text = text
        self._banner_timer = 4.0
        self._banner_persistent = persistent

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self._panel_visible:
                self._close_panel()
            elif self._menu_visible:
                self._close_menu()
            else:
                self._open_menu()
            return

        # Pause overlay takes priority over everything
        if self._menu_visible:
            for btn in self.overlay_buttons:
                btn.handle_event(event)
            return

        # Investment panel takes priority
        if self._panel_visible:
            if event.type == pygame.MOUSEWHEEL:
                mouse_pos = pygame.mouse.get_pos()
                panel_rect = pygame.Rect(PANEL_X, PANEL_Y, PANEL_W, PANEL_H)
                if panel_rect.collidepoint(mouse_pos):
                    self._scroll_offset = max(0, self._scroll_offset - event.y * 30)
            self.close_btn.handle_event(event)
            for _, btn in self._panel_entries:
                btn.handle_event(event)
            return

        # HUD menu button
        if self.menu_btn.handle_event(event):
            return

        # Speed buttons
        for _, btn in self.speed_buttons:
            if btn.handle_event(event):
                return

        # Region buttons
        for btn in self.region_buttons:
            if btn.handle_event(event):
                return

    def update(self, dt):
        # Banner timer
        if self._banner_text and not self._banner_persistent:
            self._banner_timer -= dt
            if self._banner_timer <= 0:
                self._banner_text = ""

    def draw(self, surface):
        surface.fill(colors.BG_GAME)
        self._draw_hud(surface)
        self._draw_map(surface)
        if self._banner_text:
            self._draw_banner(surface)
        if self._panel_visible:
            self._draw_investment_panel(surface)
        if self._menu_visible:
            self._draw_menu_overlay(surface)

    def _draw_hud(self, surface):
        # Top bar background
        pygame.draw.rect(surface, colors.HUD_BG, (0, 0, WIDTH, HUD_HEIGHT))
        pygame.draw.line(surface, colors.GRAY, (0, HUD_HEIGHT), (WIDTH, HUD_HEIGHT))

        tm = self.game.time_manager
        pd = self.game.player_data
        font = get_font(18)

        # Year
        year_surf = font.render(f"Year: {tm.year}", True, colors.WHITE)
        surface.blit(year_surf, (15, 14))

        # Age
        age_surf = font.render(tm.get_age_name(), True, colors.LIGHT_GRAY)
        surface.blit(age_surf, (180, 14))

        # Money
        money_surf = font.render(f"${pd.money:,.0f}", True, colors.GREEN)
        surface.blit(money_surf, (420, 14))

        # Income
        income = pd.get_total_annual_income(tm.year)
        income_surf = font.render(f"+${income:,.0f}/yr", True, colors.GOLD)
        surface.blit(income_surf, (620, 14))

        # MENU button
        self.menu_btn.draw(surface)

        # Speed buttons
        from time_manager import Speed
        for speed, btn in self.speed_buttons:
            if tm.speed == speed:
                btn.color = colors.PANEL_BG
            else:
                btn.color = colors.BUTTON_BG
            btn.draw(surface)

    def _draw_map(self, surface):
        for btn in self.region_buttons:
            btn.draw(surface)

    def _draw_banner(self, surface):
        bx = int(WIDTH * 0.1)
        bw = int(WIDTH * 0.8)
        banner_rect = pygame.Rect(bx, 58, bw, 52)
        pygame.draw.rect(surface, colors.BANNER_BG, banner_rect)
        pygame.draw.rect(surface, colors.GOLD, banner_rect, 2)

        font = get_font(20)
        text_surf = font.render(self._banner_text, True, colors.GOLD)
        surface.blit(text_surf, text_surf.get_rect(center=banner_rect.center))

    def _draw_investment_panel(self, surface):
        # Dim background
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        surface.blit(overlay, (0, 0))

        # Panel background
        panel_rect = pygame.Rect(PANEL_X, PANEL_Y, PANEL_W, PANEL_H)
        pygame.draw.rect(surface, colors.PANEL_BG, panel_rect)
        pygame.draw.rect(surface, colors.GRAY, panel_rect, 2)

        # Region title
        font_title = get_font(22)
        region_color = colors.REGION_COLORS.get(self._selected_region, colors.WHITE)
        title_surf = font_title.render(self._selected_region, True, region_color)
        surface.blit(title_surf, (PANEL_X + 20, PANEL_Y + 15))

        # Investment entries (clipped to panel)
        content_top = PANEL_Y + 55
        content_bottom = PANEL_Y + PANEL_H - 55
        content_height = content_bottom - content_top

        clip_rect = pygame.Rect(PANEL_X, content_top, PANEL_W, content_height)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        font_name = get_font(16)
        font_detail = get_font(13)
        entry_height = 70
        y = content_top - self._scroll_offset

        for defn, buy_btn in self._panel_entries:
            if y + entry_height > content_top - entry_height and y < content_bottom + entry_height:
                # Entry background
                entry_rect = pygame.Rect(PANEL_X + 15, y, PANEL_W - 30, entry_height - 5)
                pygame.draw.rect(surface, colors.DARK_GRAY, entry_rect)
                pygame.draw.rect(surface, colors.GRAY, entry_rect, 1)

                # Name + sector
                name_surf = font_name.render(f"{defn.name}  [{defn.sector}]", True, colors.WHITE)
                surface.blit(name_surf, (PANEL_X + 25, y + 8))

                # Details
                detail = f"Cost: ${defn.cost:,.0f}   Income: ${defn.base_income:,.0f}/yr   Peak: {defn.peak_year}   Fades: {defn.end_year}"
                detail_surf = font_detail.render(detail, True, colors.LIGHT_GRAY)
                surface.blit(detail_surf, (PANEL_X + 25, y + 32))

                # Buy button
                buy_btn.rect = pygame.Rect(PANEL_X + PANEL_W - 110, y + 18, 70, 28)
                buy_btn.disabled = not self.game.player_data.can_afford(defn.cost)
                buy_btn.draw(surface)

            y += entry_height

        surface.set_clip(old_clip)

        # Close button
        self.close_btn.draw(surface)

    def _draw_menu_overlay(self, surface):
        # Dim background
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        # Overlay panel
        panel_rect = pygame.Rect(MENU_OL_X, MENU_OL_Y, MENU_OL_W, MENU_OL_H)
        pygame.draw.rect(surface, colors.PANEL_BG, panel_rect)
        pygame.draw.rect(surface, colors.GOLD, panel_rect, 2)

        # Title
        font_title = get_font(22)
        title_surf = font_title.render("GAME MENU", True, colors.GOLD)
        surface.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, MENU_OL_Y + 30)))

        # Buttons
        for btn in self.overlay_buttons:
            btn.draw(surface)
