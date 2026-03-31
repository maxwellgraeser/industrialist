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

        # Bank overlay
        self._bank_visible = False
        self._bank_buttons: list = []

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

        # BANK button
        self.bank_btn = Button(
            (WIDTH - 420, 8, 80, 36),
            "BANK", font_size=14,
            on_click=self._open_bank,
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

    def _open_bank(self):
        self._bank_visible = True
        self._build_bank_buttons()

    def _close_bank(self):
        self._bank_visible = False

    def _build_bank_buttons(self):
        from loan_data import AGE_INTEREST_RATES
        self._bank_buttons = []
        pd = self.game.player_data
        tm = self.game.time_manager
        max_loan = pd.get_max_borrowable(
            tm.current_age, tm.year, self.game.regions, self.game.market_manager
        )
        # Bank panel position (must match _draw_bank_overlay)
        panel_w, panel_h = 380, 400
        panel_x = (WIDTH - panel_w) // 2
        panel_y = (HEIGHT - panel_h) // 2
        # Preset loan amounts
        presets = [500, 1000, 2500, 5000, 10000, 25000, 50000]
        bx = panel_x + 20
        by = panel_y + 168
        for i, amt in enumerate(presets):
            if amt > max_loan:
                break
            btn = Button(
                (bx + (i % 4) * 86, by + (i // 4) * 38, 78, 30),
                f"${amt:,}", font_size=12,
                on_click=lambda a=amt: self._take_loan(a),
            )
            self._bank_buttons.append(btn)

        # Pay off buttons for active loans
        pay_y = panel_y + 300
        for loan in pd.loans:
            if not loan.is_paid_off:
                can_pay = pd.money >= loan.remaining_balance
                btn = Button(
                    (bx, pay_y, 340, 28),
                    f"Pay off ${loan.remaining_balance:,.0f}", font_size=12,
                    on_click=lambda lid=loan.id: self._payoff_loan(lid),
                    disabled=not can_pay,
                )
                self._bank_buttons.append(btn)
                pay_y += 34

        # Close button
        self._bank_close_btn = Button(
            (MENU_OL_X + MENU_OL_W - 70, MENU_OL_Y + 10, 60, 28),
            "Close", font_size=12,
            on_click=self._close_bank,
        )

    def _take_loan(self, amount: float):
        tm = self.game.time_manager
        self.game.player_data.take_loan(
            amount, tm.current_age, tm.year, tm.month
        )
        self._build_bank_buttons()

    def _payoff_loan(self, loan_id: int):
        self.game.player_data.pay_off_loan(loan_id)
        self._build_bank_buttons()

    def _save_game(self):
        self.game._save()
        self._close_menu()
        self.show_banner("Game saved!")

    def _quit_game(self):
        self.game._save()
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
            if self._bank_visible:
                self._close_bank()
            elif self._menu_visible:
                self._close_menu()
            elif self._current_view == "city":
                self.city_screen._do_back()
            elif self._current_view == "region":
                self._back_to_map()
            else:
                self._open_menu()
            return

        # Bank overlay takes priority
        if self._bank_visible:
            if hasattr(self, '_bank_close_btn'):
                self._bank_close_btn.handle_event(event)
            for btn in self._bank_buttons:
                btn.handle_event(event)
            return

        # Pause overlay takes priority over everything
        if self._menu_visible:
            for btn in self.overlay_buttons:
                btn.handle_event(event)
            return

        # HUD buttons are always active regardless of current view
        if self.menu_btn.handle_event(event):
            return
        if self.bank_btn.handle_event(event):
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
        if self._bank_visible:
            self._draw_bank_overlay(surface)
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

        # Projected annual income (net of all sources)
        income = pd.get_projected_annual_income(
            tm.year, self.game.regions, self.game.market_manager
        )
        # Add transport income
        transport_monthly = self.game.transport_manager.get_total_monthly_income(
            tm.year, self.game.regions, pd
        )
        income += transport_monthly * 12
        if income >= 0:
            income_text = f"+${income:,.0f}/yr"
            income_color = colors.GOLD
        else:
            income_text = f"-${abs(income):,.0f}/yr"
            income_color = colors.RED
        income_surf = font.render(income_text, True, income_color)
        surface.blit(income_surf, (590, 15))

        # MENU and BANK buttons
        self.menu_btn.draw(surface)
        self.bank_btn.draw(surface)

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
                hint2 = "or build a transport route"
                hint2_surf = font_hint.render(hint2, True, colors.GRAY)
                surface.blit(hint2_surf, hint2_surf.get_rect(
                    center=(btn.rect.centerx, btn.rect.centery + 34)
                ))

        # Draw transport route lines between region centers
        region_btns = {name: btn for name, btn in self.region_buttons}
        drawn_pairs = set()
        for route in self.game.transport_manager.routes:
            pair = tuple(sorted([route.origin_region, route.dest_region]))
            if pair in drawn_pairs:
                continue
            drawn_pairs.add(pair)
            btn_a = region_btns.get(route.origin_region)
            btn_b = region_btns.get(route.dest_region)
            if btn_a and btn_b:
                pygame.draw.line(
                    surface, colors.GOLD,
                    btn_a.rect.center, btn_b.rect.center, 2
                )

    def _draw_banner(self, surface):
        bx = int(WIDTH * 0.1)
        bw = int(WIDTH * 0.8)
        banner_rect = pygame.Rect(bx, 58, bw, 52)
        pygame.draw.rect(surface, colors.BANNER_BG, banner_rect)
        pygame.draw.rect(surface, colors.GOLD, banner_rect, 2)

        font = get_font(20)
        text_surf = font.render(self._banner_text, True, colors.GOLD)
        surface.blit(text_surf, text_surf.get_rect(center=banner_rect.center))

    def _draw_bank_overlay(self, surface):
        from loan_data import AGE_INTEREST_RATES
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        surface.blit(overlay, (0, 0))

        # Wider panel for bank
        bw, bh = 380, 400
        bx = (WIDTH - bw) // 2
        by = (HEIGHT - bh) // 2
        # Update overlay constants for bank
        panel_rect = pygame.Rect(bx, by, bw, bh)
        pygame.draw.rect(surface, colors.PANEL_BG, panel_rect)
        pygame.draw.rect(surface, colors.GOLD, panel_rect, 2)

        font_title = get_font(20)
        font_body = get_font(14)
        font_small = get_font(12)

        title_surf = font_title.render("BANK", True, colors.GOLD)
        surface.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, by + 24)))

        pd = self.game.player_data
        tm = self.game.time_manager

        # Current debt
        debt = pd.get_total_debt()
        debt_surf = font_body.render(f"Outstanding Debt: ${debt:,.0f}", True, colors.WHITE)
        surface.blit(debt_surf, (bx + 20, by + 50))

        # Monthly payment
        monthly = pd.get_total_monthly_loan_payments()
        monthly_surf = font_body.render(f"Monthly Payments: ${monthly:,.0f}", True, colors.RED if monthly > 0 else colors.GRAY)
        surface.blit(monthly_surf, (bx + 20, by + 74))

        # Interest rate
        rate = AGE_INTEREST_RATES.get(tm.current_age, 0.08)
        rate_surf = font_body.render(f"Current Rate: {rate*100:.0f}%", True, colors.LIGHT_GRAY)
        surface.blit(rate_surf, (bx + 20, by + 98))

        # Max borrowable
        max_loan = pd.get_max_borrowable(
            tm.current_age, tm.year, self.game.regions, self.game.market_manager
        )
        max_surf = font_body.render(f"Max Loan: ${max_loan:,.0f}", True, colors.LIGHT_GRAY)
        surface.blit(max_surf, (bx + 20, by + 122))

        # Borrow section
        borrow_surf = font_small.render("Borrow:", True, colors.GOLD)
        surface.blit(borrow_surf, (bx + 20, by + 152))

        # Loan amount buttons (built by _build_bank_buttons)
        for btn in self._bank_buttons:
            # Only draw borrow buttons (they have $ in text)
            if btn.text.startswith("$"):
                btn.draw(surface)

        # Active loans section
        if pd.loans:
            loans_y = by + 238
            loans_surf = font_small.render("Active Loans:", True, colors.GOLD)
            surface.blit(loans_surf, (bx + 20, loans_y))
            loans_y += 20
            for loan in pd.loans:
                if not loan.is_paid_off:
                    info = f"${loan.principal:,.0f} @ {loan.interest_rate*100:.0f}% — Bal: ${loan.remaining_balance:,.0f}"
                    info_surf = font_small.render(info, True, colors.LIGHT_GRAY)
                    surface.blit(info_surf, (bx + 20, loans_y))
                    loans_y += 16

        # Pay off buttons
        for btn in self._bank_buttons:
            if btn.text.startswith("Pay"):
                btn.draw(surface)

        # Close button
        if hasattr(self, '_bank_close_btn'):
            self._bank_close_btn.rect = pygame.Rect(bx + bw - 70, by + 10, 60, 28)
            self._bank_close_btn.draw(surface)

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
