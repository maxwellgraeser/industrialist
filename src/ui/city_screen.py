"""City screen: goods & services tab with demand indicators."""

import pygame
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button
from investment_data import get_for_age_and_region, InvestmentDefinition

WIDTH, HEIGHT = 1280, 720
HUD_HEIGHT = 52

TAB_Y = HUD_HEIGHT + 50
CONTENT_X = 20
CONTENT_Y = TAB_Y + 44
CONTENT_W = WIDTH - 40
ENTRY_H = 72

DEMAND_COLORS = {
    "HIGH":   colors.DEMAND_HIGH,
    "MEDIUM": colors.DEMAND_MEDIUM,
    "LOW":    colors.DEMAND_LOW,
}


class CityScreen:
    def __init__(self, game):
        self.game = game
        self.region = None
        self.city = None
        self.back_callback = None
        self._active_tab = 0   # 0 = Goods & Services
        self._entries: list = []   # (InvestmentDefinition, Button)
        self._scroll_offset = 0

        self.back_btn = Button(
            (20, HUD_HEIGHT + 10, 100, 34),
            "< Back", font_size=14,
            on_click=self._do_back,
        )
        tab_w = 200
        self.tab_btns = [
            Button((CONTENT_X, TAB_Y, tab_w, 36), "Goods & Services",
                   font_size=14, on_click=lambda: self._set_tab(0)),
            Button((CONTENT_X + tab_w + 4, TAB_Y, tab_w, 36), "Real Estate",
                   font_size=14, on_click=lambda: self._set_tab(1), disabled=True),
            Button((CONTENT_X + (tab_w + 4) * 2, TAB_Y, tab_w, 36), "Transport",
                   font_size=14, on_click=lambda: self._set_tab(2), disabled=True),
        ]

    def _do_back(self):
        if self.back_callback:
            self.back_callback()

    def _set_tab(self, idx: int):
        self._active_tab = idx

    def refresh(self, region, city, back_callback):
        self.region = region
        self.city = city
        self.back_callback = back_callback
        self._active_tab = 0
        self._scroll_offset = 0
        self._build_entries()

    def _build_entries(self):
        self._entries = []
        if not self.region or not self.city:
            return
        tm = self.game.time_manager
        defs = get_for_age_and_region(tm.current_age, self.region.name)
        pd = self.game.player_data
        for d in defs:
            can_buy = pd.can_afford(d.cost)
            btn = Button(
                (0, 0, 70, 30),  # rect positioned at draw time
                "Buy", font_size=13,
                on_click=lambda defn=d: self._buy(defn),
                disabled=not can_buy,
            )
            self._entries.append((d, btn))

    def _buy(self, defn: InvestmentDefinition):
        pd = self.game.player_data
        if pd.can_afford(defn.cost):
            pd.spend_money(defn.cost)
            inv = defn.create_instance(self.city.name)
            pd.add_investment(inv)
            self.game.market_manager.add_investment(
                self.region.name, self.city.name, defn.sector
            )
            self._build_entries()

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            content_rect = pygame.Rect(CONTENT_X, CONTENT_Y, CONTENT_W, HEIGHT - CONTENT_Y)
            if content_rect.collidepoint(pygame.mouse.get_pos()):
                self._scroll_offset = max(0, self._scroll_offset - event.y * 30)

        self.back_btn.handle_event(event)
        for btn in self.tab_btns:
            btn.handle_event(event)
        for _, btn in self._entries:
            btn.handle_event(event)

    def update(self, dt):
        pass

    def draw(self, surface):
        surface.fill(colors.BG_GAME)
        if not self.city:
            return

        region_color = colors.REGION_COLORS.get(self.region.name, colors.WHITE)

        # Header bar
        header_rect = pygame.Rect(0, HUD_HEIGHT, WIDTH, 50)
        pygame.draw.rect(surface, colors.HUD_BG, header_rect)
        pygame.draw.line(surface, colors.GRAY, (0, HUD_HEIGHT + 50), (WIDTH, HUD_HEIGHT + 50))

        title_font = get_font(22)
        year = self.game.time_manager.year
        pop = self.city.population_at(year)
        title_text = f"{self.city.display_name}  —  Pop: {pop:,}"
        title_surf = title_font.render(title_text, True, region_color)
        surface.blit(title_surf, (130, HUD_HEIGHT + 12))

        self.back_btn.draw(surface)

        # Tabs
        for i, btn in enumerate(self.tab_btns):
            if not btn.disabled and i == self._active_tab:
                btn.color = colors.PANEL_BG
            elif not btn.disabled:
                btn.color = colors.BUTTON_BG
            btn.draw(surface)

        if self._active_tab == 0:
            self._draw_goods_tab(surface)
        else:
            # Stub
            stub_font = get_font(18)
            stub_surf = stub_font.render("Coming in a future update.", True, colors.GRAY)
            surface.blit(stub_surf, (CONTENT_X + 20, CONTENT_Y + 30))

    def _draw_goods_tab(self, surface):
        if not self._entries:
            font = get_font(16)
            s = font.render("No investments available in this region for the current age.",
                             True, colors.GRAY)
            surface.blit(s, (CONTENT_X + 10, CONTENT_Y + 20))
            return

        year = self.game.time_manager.year
        mm = self.game.market_manager
        pop = self.city.population_at(year)

        # Column headers
        hdr_font = get_font(13)
        pygame.draw.line(surface, colors.DARK_GRAY,
                         (CONTENT_X, CONTENT_Y), (CONTENT_X + CONTENT_W, CONTENT_Y))
        for text, x in [("Investment", CONTENT_X + 10), ("Cost", CONTENT_X + 420),
                         ("Income/yr", CONTENT_X + 560), ("Demand", CONTENT_X + 700)]:
            surf = hdr_font.render(text, True, colors.GRAY)
            surface.blit(surf, (x, CONTENT_Y - 18))

        content_bottom = HEIGHT - 10
        clip_rect = pygame.Rect(CONTENT_X, CONTENT_Y, CONTENT_W, content_bottom - CONTENT_Y)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        font_name = get_font(15)
        font_detail = get_font(13)
        y = CONTENT_Y - self._scroll_offset

        for defn, buy_btn in self._entries:
            row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, ENTRY_H - 4)
            if row_rect.bottom > CONTENT_Y - ENTRY_H and row_rect.top < content_bottom + ENTRY_H:
                pygame.draw.rect(surface, colors.PANEL_BG, row_rect, border_radius=3)
                pygame.draw.rect(surface, colors.DARK_GRAY, row_rect, 1, border_radius=3)

                # Name + sector tag
                name_surf = font_name.render(defn.name, True, colors.WHITE)
                surface.blit(name_surf, (CONTENT_X + 10, y + 10))
                tag_surf = font_detail.render(f"[{defn.sector}]", True, colors.LIGHT_GRAY)
                surface.blit(tag_surf, (CONTENT_X + 10, y + 32))

                # Cost
                cost_surf = font_detail.render(f"${defn.cost:,.0f}", True, colors.LIGHT_GRAY)
                surface.blit(cost_surf, (CONTENT_X + 420, y + 20))

                # Projected income (base * multiplier * 12)
                multiplier = mm.get_multiplier(
                    self.region.name, self.city.name, pop, defn.sector
                )
                proj = defn.base_income * multiplier * 12
                inc_surf = font_detail.render(f"${proj:,.0f}/yr", True, colors.GREEN)
                surface.blit(inc_surf, (CONTENT_X + 560, y + 20))

                # Demand indicator pill
                label = mm.get_demand_label(
                    self.region.name, self.city.name, pop, defn.sector
                )
                pill_color = DEMAND_COLORS.get(label, colors.GRAY)
                pill_rect = pygame.Rect(CONTENT_X + 700, y + 16, 76, 24)
                pygame.draw.rect(surface, pill_color, pill_rect, border_radius=12)
                pill_surf = font_detail.render(label, True, colors.WHITE)
                surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

                # Buy button
                buy_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 90, y + 18, 70, 30)
                buy_btn.disabled = not self.game.player_data.can_afford(defn.cost)
                buy_btn.draw(surface)

            y += ENTRY_H

        surface.set_clip(old_clip)
