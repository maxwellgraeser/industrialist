"""Region screen: list of cities with population and market share info."""

import pygame
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button

WIDTH, HEIGHT = 1280, 720
HUD_HEIGHT = 52

LIST_X = 20
LIST_Y = HUD_HEIGHT + 60
LIST_W = 380
ROW_H = 64

INFO_X = LIST_X + LIST_W + 20
INFO_W = WIDTH - INFO_X - 20


class RegionScreen:
    def __init__(self, game):
        self.game = game
        self.region = None
        self.back_callback = None
        self._city_rows: list = []   # list of (city, Button)
        self._scroll_offset = 0
        self.back_btn = Button(
            (LIST_X, HUD_HEIGHT + 12, 100, 34),
            "< Back", font_size=14,
            on_click=self._do_back,
        )

    def _do_back(self):
        if self.back_callback:
            self.back_callback()

    def _city_pop(self, city, year: int) -> int:
        bonus = self.game.player_data.get_jobs_in_city(city.name)
        return city.population_at(year, bonus)

    def refresh(self, region, back_callback):
        self.region = region
        self.back_callback = back_callback
        self._scroll_offset = 0
        self._build_city_rows()

    def _build_city_rows(self):
        self._city_rows = []
        if not self.region:
            return
        for city in self.region.cities:
            if city.unlocked:
                btn = Button(
                    (0, 0, 80, 30),  # positioned at draw time
                    "Enter", font_size=13,
                    on_click=lambda c=city: self._open_city(c),
                )
                self._city_rows.append((city, btn))

    def _open_city(self, city):
        self.game.game_world_screen.push_city(self.region, city)

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self._scroll_offset = max(0, self._scroll_offset - event.y * 30)

        self.back_btn.handle_event(event)
        for _, btn in self._city_rows:
            btn.handle_event(event)

    def update(self, dt):
        pass

    def draw(self, surface):
        surface.fill(colors.BG_GAME)
        if not self.region:
            return

        region_color = colors.REGION_COLORS.get(self.region.name, colors.WHITE)

        # Header bar
        header_rect = pygame.Rect(0, HUD_HEIGHT, WIDTH, 50)
        pygame.draw.rect(surface, colors.HUD_BG, header_rect)
        pygame.draw.line(surface, colors.GRAY, (0, HUD_HEIGHT + 50), (WIDTH, HUD_HEIGHT + 50))

        title_font = get_font(22)
        title_surf = title_font.render(self.region.name, True, region_color)
        surface.blit(title_surf, (LIST_X + 110, HUD_HEIGHT + 13))

        self.back_btn.draw(surface)

        # City list (left panel)
        self._draw_city_list(surface, region_color)

        # Region info (right panel)
        self._draw_region_info(surface, region_color)

    def _draw_city_list(self, surface, region_color):
        year = self.game.time_manager.year
        pd = self.game.player_data
        mm = self.game.market_manager

        font_name = get_font(16)
        font_detail = get_font(13)

        content_top = LIST_Y
        content_bottom = HEIGHT - 20
        clip_rect = pygame.Rect(LIST_X, content_top, LIST_W + 100, content_bottom - content_top)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        y = content_top - self._scroll_offset
        for city, enter_btn in self._city_rows:
            row_rect = pygame.Rect(LIST_X, y, LIST_W, ROW_H - 4)
            if row_rect.bottom > content_top - ROW_H and row_rect.top < content_bottom + ROW_H:
                pygame.draw.rect(surface, colors.PANEL_BG, row_rect, border_radius=4)
                pygame.draw.rect(surface, colors.DARK_GRAY, row_rect, 1, border_radius=4)

                pop = self._city_pop(city, year)
                share = mm.get_player_market_share_pct(self.region.name, city.name, pop)

                name_surf = font_name.render(city.display_name, True, colors.WHITE)
                surface.blit(name_surf, (LIST_X + 10, y + 8))

                detail = f"Pop: {pop:,}   Share: {share:.1f}%"
                detail_surf = font_detail.render(detail, True, colors.LIGHT_GRAY)
                surface.blit(detail_surf, (LIST_X + 10, y + 30))

                enter_btn.rect = pygame.Rect(LIST_X + LIST_W - 90, y + (ROW_H - 34) // 2, 80, 30)
                enter_btn.draw(surface)

            y += ROW_H

        surface.set_clip(old_clip)

        # Locked cities hint
        locked = [c for c in self.region.cities if not c.unlocked]
        if locked:
            hint_font = get_font(13)
            hint_y = max(content_top + len(self._city_rows) * ROW_H - self._scroll_offset + 10,
                         content_top + 10)
            for city in locked[:3]:
                surf = hint_font.render(
                    f"  {city.name} — founded {city.founding_year}", True, colors.GRAY
                )
                if hint_y < content_bottom:
                    surface.blit(surf, (LIST_X + 10, hint_y))
                hint_y += 22

    def _draw_region_info(self, surface, region_color):
        year = self.game.time_manager.year
        pd = self.game.player_data
        mm = self.game.market_manager
        regions = self.game.regions

        font_h = get_font(20)
        font_b = get_font(15)
        font_s = get_font(13)

        panel_rect = pygame.Rect(INFO_X, LIST_Y, INFO_W, HEIGHT - LIST_Y - 20)
        pygame.draw.rect(surface, colors.PANEL_BG, panel_rect, border_radius=6)
        pygame.draw.rect(surface, colors.DARK_GRAY, panel_rect, 1, border_radius=6)

        y = LIST_Y + 16

        # Region income total
        region_income = 0.0
        for inv in pd.investments:
            r_name = inv.regions[0] if inv.regions else ""
            if r_name == self.region.name:
                city_name = inv.city
                pop = 0
                for city in self.region.cities:
                    if city.name == city_name:
                        pop = self._city_pop(city, year)
                        break
                mult = mm.get_multiplier(r_name, city_name, pop, inv.sector)
                region_income += inv.get_monthly_income(year, mult) * 12

        h_surf = font_h.render("Region Overview", True, region_color)
        surface.blit(h_surf, (INFO_X + 16, y))
        y += 32

        inc_surf = font_b.render(f"Your income from this region:  ${region_income:,.0f}/yr",
                                  True, colors.GREEN)
        surface.blit(inc_surf, (INFO_X + 16, y))
        y += 28

        # City count
        unlocked_ct = sum(1 for c in self.region.cities if c.unlocked)
        total_ct = len(self.region.cities)
        ct_surf = font_s.render(f"Cities accessible: {unlocked_ct} / {total_ct}",
                                 True, colors.LIGHT_GRAY)
        surface.blit(ct_surf, (INFO_X + 16, y))
        y += 24

        # Total region population
        total_pop = sum(self._city_pop(c, year) for c in self.region.cities if c.unlocked)
        pop_surf = font_s.render(f"Total region population: {total_pop:,}", True, colors.LIGHT_GRAY)
        surface.blit(pop_surf, (INFO_X + 16, y))
        y += 32

        # Upcoming cities
        locked = sorted(
            [c for c in self.region.cities if not c.unlocked],
            key=lambda c: c.founding_year,
        )
        if locked:
            future_surf = font_s.render("Upcoming cities:", True, colors.GRAY)
            surface.blit(future_surf, (INFO_X + 16, y))
            y += 20
            for city in locked[:4]:
                s = font_s.render(f"  {city.name}, {city.state}  (est. {city.founding_year})",
                                   True, colors.GRAY)
                surface.blit(s, (INFO_X + 16, y))
                y += 20
