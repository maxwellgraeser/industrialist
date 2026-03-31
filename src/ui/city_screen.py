"""City screen: goods & services tab with demand indicators and owned investments."""

import pygame
from collections import defaultdict
from ui import colors
from ui.fonts import get_font
from ui.widgets import Button
from investment_data import (get_for_age_and_region, InvestmentDefinition, Investment,
                             COMMODITY_CHAINS, COMMODITY_CHAINS_REVERSE)
from real_estate_data import get_properties_for_age_and_region, PropertyDefinition, Property
from transport_data import get_transport_for_age, TransportRouteDefinition, TransportRoute, get_distance

WIDTH, HEIGHT = 1280, 720
HUD_HEIGHT = 52

TAB_Y = HUD_HEIGHT + 50
CONTENT_X = 20
CONTENT_Y = TAB_Y + 44
CONTENT_W = WIDTH - 40
ENTRY_H = 72         # standard row height (owned groups, properties, transport)
AVAIL_ENTRY_H = 88   # available investments (extra row for share/competition info)

DEMAND_COLORS = {
    "HIGH":   colors.DEMAND_HIGH,
    "MEDIUM": colors.DEMAND_MEDIUM,
    "LOW":    colors.DEMAND_LOW,
}

COMPETITION_COLORS = {
    "RISING":  (220, 80,  80),
    "STABLE":  (200, 160, 40),
    "FALLING": (60,  180, 80),
    "NONE":    colors.DARK_GRAY,
}

# Human-readable names for facility types (for UI hints)
FACILITY_DISPLAY_NAMES = {
    "dock":       "Dock Slip",
    "warehouse":  "Warehouse",
    "plantation": "Plantation House",
    "factory":    "Factory Building",
    "transit":    "Rail Depot",
    "office":     "Office Block",
    "retail":     "Shopping Center",
    "tech":       "Tech Campus",
    "logistics":  "Fulfillment Center",
}


def _get_price_step(pm: float) -> float:
    """Adaptive price step based on current modifier magnitude."""
    if pm < 2.0:
        return 0.1
    if pm < 5.0:
        return 0.5
    if pm < 20.0:
        return 1.0
    return 5.0


class CityScreen:
    def __init__(self, game):
        self.game = game
        self.region = None
        self.city = None
        self.back_callback = None
        self._active_tab = 0
        # Grouped owned investments: [(name, sector, [(inv, sell_btn, minus_btn, plus_btn)],
        #                              g_minus_btn, g_plus_btn, g_toggle_btn)]
        self._owned_groups: list = []
        self._expanded_groups: dict = {}  # group_name -> bool
        # Available investments: [(InvestmentDefinition, Button)]
        self._entries: list = []
        self._prop_buy_entries: list = []
        # Grouped owned properties: [(name, prop_type, [(prop, sell_btn)], toggle_btn)]
        self._prop_owned_groups: list = []
        self._expanded_prop_groups: dict = {}  # group_name -> bool
        self._transport_buy_entries: list = []
        self._transport_owned_entries: list = []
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
                   font_size=14, on_click=lambda: self._set_tab(1)),
            Button((CONTENT_X + (tab_w + 4) * 2, TAB_Y, tab_w, 36), "Transport",
                   font_size=14, on_click=lambda: self._set_tab(2)),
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

    def _toggle_group(self, group_name: str):
        self._expanded_groups[group_name] = not self._expanded_groups.get(group_name, False)
        self._build_entries()

    def _toggle_prop_group(self, group_name: str):
        self._expanded_prop_groups[group_name] = not self._expanded_prop_groups.get(group_name, False)
        self._build_entries()

    def _get_price_step_for_group(self, group_name: str) -> float:
        """Return adaptive step based on the group's min price modifier."""
        owned = self.game.player_data.get_investments_in_city(self.city.name)
        group_invs = [inv for inv in owned if inv.name == group_name]
        if not group_invs:
            return 0.1
        min_pm = min(inv.price_modifier for inv in group_invs)
        return _get_price_step(min_pm)

    def _is_integrated(self, group_name: str) -> bool:
        """Return True if any investment in this group has its commodity chain partner in city."""
        partner = COMMODITY_CHAINS.get(group_name) or COMMODITY_CHAINS_REVERSE.get(group_name)
        if not partner or not self.city:
            return False
        owned = self.game.player_data.get_investments_in_city(self.city.name)
        return any(inv.name == partner for inv in owned)

    def _get_sector_avg_price(self, sector: str) -> float:
        """Average price_modifier of all owned investments of the given sector in this city."""
        owned = self.game.player_data.get_investments_in_city(self.city.name)
        sector_invs = [inv for inv in owned if inv.sector == sector]
        if not sector_invs:
            return 1.0
        return sum(inv.price_modifier for inv in sector_invs) / len(sector_invs)

    def _build_entries(self):
        self._owned_groups = []
        self._entries = []
        if not self.region or not self.city:
            return

        tm = self.game.time_manager
        pd = self.game.player_data
        year = tm.year
        pop = self._get_current_city_pop(year)

        # --- Owned investments: group by investment name ---
        owned = pd.get_investments_in_city(self.city.name)
        grouped: dict = defaultdict(list)
        for inv in owned:
            grouped[inv.name].append(inv)

        for group_name in sorted(grouped.keys()):
            inv_list = grouped[group_name]
            sector = inv_list[0].sector
            expanded = self._expanded_groups.get(group_name, False)

            inv_pairs = []
            for inv in inv_list:
                sell_btn = Button(
                    (0, 0, 56, 26), "Sell", font_size=12,
                    on_click=lambda i=inv: self._sell(i),
                )
                minus_btn = Button(
                    (0, 0, 24, 24), "−", font_size=13,
                    on_click=lambda i=inv: self._adjust_price(i, -1),
                )
                plus_btn = Button(
                    (0, 0, 24, 24), "+", font_size=13,
                    on_click=lambda i=inv: self._adjust_price(i, +1),
                )
                inv_pairs.append((inv, sell_btn, minus_btn, plus_btn))

            toggle_label = "▼" if expanded else "▶"
            g_toggle = Button(
                (0, 0, 36, 28), toggle_label, font_size=13,
                on_click=lambda gn=group_name: self._toggle_group(gn),
            )
            g_minus = Button(
                (0, 0, 24, 24), "−", font_size=13,
                on_click=lambda gn=group_name: self._adjust_group_price(gn, -1),
            )
            g_plus = Button(
                (0, 0, 24, 24), "+", font_size=13,
                on_click=lambda gn=group_name: self._adjust_group_price(gn, +1),
            )
            self._owned_groups.append((group_name, sector, inv_pairs, g_minus, g_plus, g_toggle))

        # --- Available investments ---
        defs = get_for_age_and_region(tm.current_age, self.region.name)
        for d in defs:
            scaled_cost = d.get_scaled_cost(year, pop, self.region.name)
            can_buy = pd.can_afford(scaled_cost)
            btn = Button(
                (0, 0, 70, 30),
                "Buy", font_size=13,
                on_click=lambda defn=d: self._buy(defn),
                disabled=not can_buy,
            )
            self._entries.append((d, btn))

        # --- Property entries for Real Estate tab ---
        self._prop_buy_entries = []
        self._prop_owned_groups = []
        prop_defs = get_properties_for_age_and_region(tm.current_age, self.region.name)
        for pdef in prop_defs:
            scaled_cost = pdef.get_scaled_cost(year, pop, self.region.name)
            can_buy = pd.can_afford(scaled_cost)
            btn = Button(
                (0, 0, 70, 30), "Buy", font_size=13,
                on_click=lambda d=pdef: self._buy_property(d),
                disabled=not can_buy,
            )
            self._prop_buy_entries.append((pdef, btn))

        # Group owned properties by name
        owned_props = pd.get_properties_in_city(self.city.name)
        prop_grouped: dict = defaultdict(list)
        for prop in owned_props:
            prop_grouped[prop.name].append(prop)

        for group_name in sorted(prop_grouped.keys()):
            prop_list = prop_grouped[group_name]
            prop_type = prop_list[0].property_type
            expanded = self._expanded_prop_groups.get(group_name, False)
            prop_pairs = []
            for prop in prop_list:
                sell_btn = Button(
                    (0, 0, 56, 26), "Sell", font_size=12,
                    on_click=lambda p=prop: self._sell_property(p),
                )
                prop_pairs.append((prop, sell_btn))
            toggle_label = "▼" if expanded else "▶"
            g_toggle = Button(
                (0, 0, 36, 28), toggle_label, font_size=13,
                on_click=lambda gn=group_name: self._toggle_prop_group(gn),
            )
            self._prop_owned_groups.append((group_name, prop_type, prop_pairs, g_toggle))

        # --- Transport entries ---
        self._transport_buy_entries = []
        self._transport_owned_entries = []
        transport_defs = get_transport_for_age(tm.current_age)
        for tdef in transport_defs:
            for region in self.game.regions:
                if not region.unlocked:
                    continue
                for dest_city in region.cities:
                    if not dest_city.unlocked:
                        continue
                    if dest_city.name == self.city.name:
                        continue
                    distance = get_distance(self.region.name, region.name)
                    cost = tdef.get_cost(distance)
                    can_buy = pd.can_afford(cost)
                    btn = Button(
                        (0, 0, 70, 30), "Build", font_size=13,
                        on_click=lambda d=tdef, dc=dest_city.name, dr=region.name: self._build_route(d, dc, dr),
                        disabled=not can_buy,
                    )
                    self._transport_buy_entries.append((tdef, dest_city.name, region.name, distance, btn))

        if hasattr(self.game, 'transport_manager'):
            owned_routes = self.game.transport_manager.get_routes_from_city(self.city.name)
            for route in owned_routes:
                sell_btn = Button(
                    (0, 0, 56, 26), "Sell", font_size=12,
                    on_click=lambda r=route: self._sell_route(r),
                )
                self._transport_owned_entries.append((route, sell_btn))

    # --- Action methods ---

    def _buy(self, defn: InvestmentDefinition):
        pd = self.game.player_data
        year = self.game.time_manager.year
        pop = self._get_current_city_pop(year)
        scaled_cost = defn.get_scaled_cost(year, pop, self.region.name)
        if pd.can_afford(scaled_cost):
            pd.spend_money(scaled_cost)
            inv = defn.create_instance(self.city.name)
            inv.cost = scaled_cost  # record actual purchase price for sale calc
            pd.add_investment(inv)
            self.game.market_manager.add_investment(
                self.region.name, self.city.name, defn.sector
            )
            self._build_entries()

    def _sell(self, inv: Investment):
        year = self.game.time_manager.year
        sale_price = inv.get_sale_price(year)
        self.game.player_data.add_money(sale_price)
        removed = self.game.player_data.remove_investment(inv.id)
        if removed:
            region = removed.regions[0] if removed.regions else self.region.name
            self.game.market_manager.remove_investment(
                region, removed.city, removed.sector
            )
        self._build_entries()

    def _adjust_price(self, inv: Investment, direction: int):
        """Adjust price modifier by one adaptive step in the given direction (+1/-1)."""
        step = _get_price_step(inv.price_modifier)
        new_pm = inv.price_modifier + direction * step
        inv.price_modifier = round(max(0.5, min(100.0, new_pm)), 1)
        self._build_entries()

    def _adjust_group_price(self, group_name: str, direction: int):
        """Apply one adaptive price step to all investments of this group."""
        owned = self.game.player_data.get_investments_in_city(self.city.name)
        for inv in owned:
            if inv.name == group_name:
                step = _get_price_step(inv.price_modifier)
                new_pm = inv.price_modifier + direction * step
                inv.price_modifier = round(max(0.5, min(100.0, new_pm)), 1)
        self._build_entries()

    def _buy_property(self, defn: PropertyDefinition):
        pd = self.game.player_data
        year = self.game.time_manager.year
        pop = self._get_current_city_pop(year)
        scaled_cost = defn.get_scaled_cost(year, pop, self.region.name)
        if pd.can_afford(scaled_cost):
            pd.spend_money(scaled_cost)
            prop = defn.create_instance(self.city.name, self.region.name)
            prop.cost = scaled_cost
            prop.year_purchased = year
            pd.add_property(prop)
            self._build_entries()

    def _sell_property(self, prop: Property):
        year = self.game.time_manager.year
        pop = self._get_current_city_pop(year)
        sale_price = prop.get_sale_price(year, pop)
        self.game.player_data.add_money(sale_price)
        self.game.player_data.remove_property(prop.id)
        self._build_entries()

    def _build_route(self, defn: TransportRouteDefinition, dest_city: str, dest_region: str):
        pd = self.game.player_data
        distance = get_distance(self.region.name, dest_region)
        cost = defn.get_cost(distance)
        if pd.can_afford(cost):
            pd.spend_money(cost)
            self.game.transport_manager.add_route(
                defn, self.city.name, self.region.name, dest_city, dest_region,
            )
            self._build_entries()

    def _sell_route(self, route: TransportRoute):
        year = self.game.time_manager.year
        sale_price = route.get_sale_price(year)
        self.game.player_data.add_money(sale_price)
        self.game.transport_manager.remove_route(route.id)
        self._build_entries()

    # --- Event handling ---

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            content_rect = pygame.Rect(CONTENT_X, CONTENT_Y, CONTENT_W, HEIGHT - CONTENT_Y)
            if content_rect.collidepoint(pygame.mouse.get_pos()):
                self._scroll_offset = max(0, self._scroll_offset - event.y * 30)

        self.back_btn.handle_event(event)
        for btn in self.tab_btns:
            btn.handle_event(event)

        if self._active_tab == 0:
            for group_name, sector, inv_pairs, g_minus, g_plus, g_toggle in self._owned_groups:
                g_toggle.handle_event(event)
                g_minus.handle_event(event)
                g_plus.handle_event(event)
                if self._expanded_groups.get(group_name, False):
                    for _, sell_btn, minus_btn, plus_btn in inv_pairs:
                        sell_btn.handle_event(event)
                        minus_btn.handle_event(event)
                        plus_btn.handle_event(event)
            for _, btn in self._entries:
                btn.handle_event(event)
        elif self._active_tab == 1:
            for group_name, _, prop_pairs, g_toggle in self._prop_owned_groups:
                g_toggle.handle_event(event)
                if self._expanded_prop_groups.get(group_name, False):
                    for _, sell_btn in prop_pairs:
                        sell_btn.handle_event(event)
            for _, btn in self._prop_buy_entries:
                btn.handle_event(event)
        elif self._active_tab == 2:
            for _, sell_btn in self._transport_owned_entries:
                sell_btn.handle_event(event)
            for _, _, _, _, btn in self._transport_buy_entries:
                btn.handle_event(event)

    def update(self, dt):
        pass

    # --- Drawing ---

    def draw(self, surface):
        surface.fill(colors.BG_GAME)
        if not self.city:
            return

        region_color = colors.REGION_COLORS.get(self.region.name, colors.WHITE)

        header_rect = pygame.Rect(0, HUD_HEIGHT, WIDTH, 50)
        pygame.draw.rect(surface, colors.HUD_BG, header_rect)
        pygame.draw.line(surface, colors.GRAY, (0, HUD_HEIGHT + 50), (WIDTH, HUD_HEIGHT + 50))

        title_font = get_font(22)
        year = self.game.time_manager.year
        pop = self._get_current_city_pop(year)
        title_text = f"{self.city.display_name}  —  Pop: {pop:,}"
        title_surf = title_font.render(title_text, True, region_color)
        surface.blit(title_surf, (130, HUD_HEIGHT + 12))

        self.back_btn.draw(surface)

        for i, btn in enumerate(self.tab_btns):
            if not btn.disabled and i == self._active_tab:
                btn.color = colors.PANEL_BG
            elif not btn.disabled:
                btn.color = colors.BUTTON_BG
            btn.draw(surface)

        if self._active_tab == 0:
            self._draw_goods_tab(surface)
        elif self._active_tab == 1:
            self._draw_real_estate_tab(surface)
        else:
            self._draw_transport_tab(surface)

    def _draw_goods_tab(self, surface):
        year = self.game.time_manager.year
        mm = self.game.market_manager
        pop = self._get_current_city_pop(year)

        content_bottom = HEIGHT - 10
        clip_rect = pygame.Rect(CONTENT_X, CONTENT_Y, CONTENT_W, content_bottom - CONTENT_Y)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        font_name = get_font(15)
        font_detail = get_font(13)
        font_small = get_font(12)
        font_section = get_font(14)
        y = CONTENT_Y - self._scroll_offset

        # ── Owned Investments (grouped) ──────────────────────────────────────
        if self._owned_groups:
            hdr_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, 28)
            pygame.draw.rect(surface, colors.HUD_BG, hdr_rect)
            sect_surf = font_section.render("YOUR INVESTMENTS", True, colors.GOLD)
            surface.blit(sect_surf, (CONTENT_X + 10, y + 6))
            for text, x in [("Investment", CONTENT_X + 10), ("Income/yr", CONTENT_X + 370),
                             ("Price", CONTENT_X + 510)]:
                surf = font_detail.render(text, True, colors.GRAY)
                surface.blit(surf, (x, y + 6))
            y += 30

            for group_name, sector, inv_pairs, g_minus, g_plus, g_toggle in self._owned_groups:
                expanded = self._expanded_groups.get(group_name, False)
                count = len(inv_pairs)

                # Compute group average price and total income
                avg_pm = sum(iv.price_modifier for iv, *_ in inv_pairs) / count
                multiplier = mm.get_multiplier(self.region.name, self.city.name, pop, sector)
                total_income_yr = sum(
                    iv.get_monthly_income(year, multiplier) * 12 for iv, *_ in inv_pairs
                )

                # ── Group header row ──────────────────────────────────────
                row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, ENTRY_H - 4)
                if row_rect.bottom > CONTENT_Y - ENTRY_H and row_rect.top < content_bottom + ENTRY_H:
                    pygame.draw.rect(surface, (30, 34, 42), row_rect, border_radius=3)
                    pygame.draw.rect(surface, colors.GOLD if expanded else colors.DARK_GRAY,
                                     row_rect, 1, border_radius=3)

                    label = f"{group_name}  ×{count}"
                    name_surf = font_name.render(label, True, colors.WHITE)
                    surface.blit(name_surf, (CONTENT_X + 10, y + 10))

                    # Facility status badge
                    facility_type = inv_pairs[0][0].facility_type if inv_pairs else ""
                    tag_x = CONTENT_X + 10
                    tag_surf = font_small.render(f"[{sector}]", True, colors.LIGHT_GRAY)
                    surface.blit(tag_surf, (tag_x, y + 32))
                    tag_x += tag_surf.get_width() + 8
                    if facility_type:
                        pd = self.game.player_data
                        used = pd.get_facility_slots_used(self.city.name, facility_type)
                        cap = pd.get_facility_capacity(self.city.name, facility_type)
                        if cap == 0:
                            badge = f"[renting]"
                            badge_color = (220, 100, 60)
                        elif used > cap:
                            badge = f"[{facility_type} {used}/{cap} over]"
                            badge_color = colors.RED
                        else:
                            badge = f"[{facility_type} {used}/{cap}]"
                            badge_color = (80, 200, 100)
                        badge_surf = font_small.render(badge, True, badge_color)
                        surface.blit(badge_surf, (tag_x, y + 32))
                        tag_x += badge_surf.get_width() + 8

                    # Vertical integration badge
                    if self._is_integrated(group_name):
                        int_surf = font_small.render("* Integrated", True, colors.GOLD)
                        surface.blit(int_surf, (tag_x, y + 32))

                    inc_color = colors.GREEN if total_income_yr >= 0 else colors.RED
                    inc_surf = font_detail.render(f"${total_income_yr:,.0f}/yr", True, inc_color)
                    surface.blit(inc_surf, (CONTENT_X + 370, y + 20))

                    # Batch price controls
                    g_minus.rect = pygame.Rect(CONTENT_X + 510, y + 18, 24, 24)
                    g_minus.draw(surface)
                    price_str = f"{avg_pm:.1f}×" if avg_pm < 10 else f"{avg_pm:.0f}×"
                    price_surf = font_detail.render(price_str, True, colors.WHITE)
                    surface.blit(price_surf, (CONTENT_X + 540, y + 21))
                    g_plus.rect = pygame.Rect(CONTENT_X + 590, y + 18, 24, 24)
                    g_plus.draw(surface)

                    # Toggle button (far right)
                    g_toggle.rect = pygame.Rect(CONTENT_X + CONTENT_W - 46, y + 20, 36, 28)
                    g_toggle.draw(surface)

                y += ENTRY_H

                # ── Expanded individual investment rows ───────────────────
                if expanded:
                    for inv, sell_btn, minus_btn, plus_btn in inv_pairs:
                        row_rect2 = pygame.Rect(CONTENT_X + 16, y, CONTENT_W - 16, ENTRY_H - 4)
                        if row_rect2.bottom > CONTENT_Y - ENTRY_H and row_rect2.top < content_bottom + ENTRY_H:
                            pygame.draw.rect(surface, (35, 38, 48), row_rect2, border_radius=3)
                            pygame.draw.rect(surface, colors.DARK_GRAY, row_rect2, 1, border_radius=3)

                            inv_surf = font_detail.render(f"  {inv.name}", True, colors.LIGHT_GRAY)
                            surface.blit(inv_surf, (CONTENT_X + 26, y + 10))

                            indiv_income = inv.get_monthly_income(year, multiplier) * 12
                            ic_color = colors.GREEN if indiv_income >= 0 else colors.RED
                            ic_surf = font_detail.render(f"${indiv_income:,.0f}/yr", True, ic_color)
                            surface.blit(ic_surf, (CONTENT_X + 370, y + 20))

                            minus_btn.rect = pygame.Rect(CONTENT_X + 510, y + 18, 24, 24)
                            minus_btn.draw(surface)
                            pm_str = f"{inv.price_modifier:.1f}×" if inv.price_modifier < 10 else f"{inv.price_modifier:.0f}×"
                            pm_surf = font_detail.render(pm_str, True, colors.WHITE)
                            surface.blit(pm_surf, (CONTENT_X + 540, y + 21))
                            plus_btn.rect = pygame.Rect(CONTENT_X + 590, y + 18, 24, 24)
                            plus_btn.draw(surface)

                            sale_val = inv.get_sale_price(year)
                            sale_surf = font_small.render(f"Sale: ${sale_val:,.0f}", True, colors.LIGHT_GRAY)
                            surface.blit(sale_surf, (CONTENT_X + 660, y + 20))

                            sell_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 86, y + 20, 56, 26)
                            sell_btn.draw(surface)

                        y += ENTRY_H

            pygame.draw.line(surface, colors.DARK_GRAY,
                             (CONTENT_X, y + 4), (CONTENT_X + CONTENT_W, y + 4))
            y += 12

        # ── Available Investments ────────────────────────────────────────────
        hdr_rect2 = pygame.Rect(CONTENT_X, y, CONTENT_W, 28)
        pygame.draw.rect(surface, colors.HUD_BG, hdr_rect2)
        sect_surf2 = font_section.render("AVAILABLE INVESTMENTS", True, colors.GOLD)
        surface.blit(sect_surf2, (CONTENT_X + 10, y + 6))
        for text, x in [("Investment", CONTENT_X + 10), ("Cost", CONTENT_X + 420),
                         ("Income/yr", CONTENT_X + 560), ("Demand", CONTENT_X + 700)]:
            surf = font_detail.render(text, True, colors.GRAY)
            surface.blit(surf, (x, y + 6))
        y += 30

        if not self._entries:
            s = font_detail.render("No investments available for the current age.",
                                   True, colors.GRAY)
            surface.blit(s, (CONTENT_X + 10, y + 10))
        else:
            for defn, buy_btn in self._entries:
                row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, AVAIL_ENTRY_H - 4)
                if row_rect.bottom > CONTENT_Y - AVAIL_ENTRY_H and row_rect.top < content_bottom + AVAIL_ENTRY_H:
                    pygame.draw.rect(surface, colors.PANEL_BG, row_rect, border_radius=3)
                    pygame.draw.rect(surface, colors.DARK_GRAY, row_rect, 1, border_radius=3)

                    name_surf = font_name.render(defn.name, True, colors.WHITE)
                    surface.blit(name_surf, (CONTENT_X + 10, y + 8))
                    # Sector tag, facility hint, chain hint
                    hint_x = CONTENT_X + 10
                    tag_surf = font_small.render(f"[{defn.sector}]", True, colors.LIGHT_GRAY)
                    surface.blit(tag_surf, (hint_x, y + 28))
                    hint_x += tag_surf.get_width() + 8
                    if defn.facility_type:
                        prop_name = FACILITY_DISPLAY_NAMES.get(defn.facility_type, defn.facility_type)
                        needs_surf = font_small.render(f"Needs: {prop_name}", True, (160, 140, 80))
                        surface.blit(needs_surf, (hint_x, y + 28))
                        hint_x += needs_surf.get_width() + 8
                    chain_partner = COMMODITY_CHAINS.get(defn.name) or COMMODITY_CHAINS_REVERSE.get(defn.name)
                    if chain_partner:
                        pair_surf = font_small.render(f"Pairs with: {chain_partner}", True, (100, 160, 220))
                        surface.blit(pair_surf, (hint_x, y + 28))

                    # Scaled cost
                    scaled_cost = defn.get_scaled_cost(year, pop, self.region.name)
                    cost_surf = font_detail.render(f"${scaled_cost:,.0f}", True, colors.LIGHT_GRAY)
                    surface.blit(cost_surf, (CONTENT_X + 420, y + 18))

                    # Projected income
                    multiplier = mm.get_multiplier(
                        self.region.name, self.city.name, pop, defn.sector
                    )
                    proj = defn.base_income * multiplier * 12
                    inc_surf = font_detail.render(f"${proj:,.0f}/yr", True, colors.GREEN)
                    surface.blit(inc_surf, (CONTENT_X + 560, y + 18))

                    # Demand pill
                    label = mm.get_demand_label(
                        self.region.name, self.city.name, pop, defn.sector
                    )
                    pill_color = DEMAND_COLORS.get(label, colors.GRAY)
                    pill_rect = pygame.Rect(CONTENT_X + 700, y + 10, 76, 24)
                    pygame.draw.rect(surface, pill_color, pill_rect, border_radius=12)
                    pill_surf = font_small.render(label, True, colors.WHITE)
                    surface.blit(pill_surf, pill_surf.get_rect(center=pill_rect.center))

                    # Market share & competition status
                    player_share = mm.get_player_sector_share_pct(
                        self.region.name, self.city.name, pop, defn.sector
                    )
                    avg_pm = self._get_sector_avg_price(defn.sector)
                    comp_status = mm.get_competition_status(
                        self.region.name, self.city.name, pop, defn.sector, avg_pm
                    )
                    share_surf = font_small.render(f"Your share: {player_share:.0f}%", True, colors.LIGHT_GRAY)
                    surface.blit(share_surf, (CONTENT_X + 700, y + 40))
                    comp_color = COMPETITION_COLORS.get(comp_status, colors.DARK_GRAY)
                    if comp_status != "NONE":
                        comp_surf = font_small.render(f"Competition: {comp_status}", True, comp_color)
                        surface.blit(comp_surf, (CONTENT_X + 700, y + 56))

                    # Buy button
                    buy_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 90, y + 24, 70, 30)
                    buy_btn.disabled = not self.game.player_data.can_afford(scaled_cost)
                    buy_btn.draw(surface)

                y += AVAIL_ENTRY_H

        surface.set_clip(old_clip)

    def _draw_real_estate_tab(self, surface):
        year = self.game.time_manager.year
        pop = self._get_current_city_pop(year)

        content_bottom = HEIGHT - 10
        clip_rect = pygame.Rect(CONTENT_X, CONTENT_Y, CONTENT_W, content_bottom - CONTENT_Y)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        font_name = get_font(15)
        font_detail = get_font(13)
        font_section = get_font(14)
        y = CONTENT_Y - self._scroll_offset

        # ── Owned Properties (grouped) ────────────────────────────────────────
        if self._prop_owned_groups:
            hdr_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, 28)
            pygame.draw.rect(surface, colors.HUD_BG, hdr_rect)
            sect_surf = font_section.render("YOUR PROPERTIES", True, colors.GOLD)
            surface.blit(sect_surf, (CONTENT_X + 10, y + 6))
            for text, x in [("Property", CONTENT_X + 10), ("Rent/mo", CONTENT_X + 420),
                             ("Value", CONTENT_X + 560), ("Sale Price", CONTENT_X + 700)]:
                surf = font_detail.render(text, True, colors.GRAY)
                surface.blit(surf, (x, y + 6))
            y += 30

            for group_name, prop_type, prop_pairs, g_toggle in self._prop_owned_groups:
                expanded = self._expanded_prop_groups.get(group_name, False)
                count = len(prop_pairs)
                # Compute rent with fraction_used for facility properties
                pd = self.game.player_data
                sample_prop = prop_pairs[0][0]
                total_rent = 0.0
                for p, _ in prop_pairs:
                    if p.provides_facility and p.capacity > 0:
                        used = pd.get_facility_slots_used(p.city, p.provides_facility)
                        cap = pd.get_facility_capacity(p.city, p.provides_facility)
                        fraction = min(1.0, used / cap) if cap > 0 else 0.0
                    else:
                        fraction = 0.0
                    total_rent += p.get_monthly_rent(year, pop, fraction)
                total_value = sum(p.get_current_value(year, pop) for p, _ in prop_pairs)
                total_sale = sum(p.get_sale_price(year, pop) for p, _ in prop_pairs)

                # ── Group header row ──────────────────────────────────────
                row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, ENTRY_H - 4)
                if row_rect.bottom > CONTENT_Y - ENTRY_H and row_rect.top < content_bottom + ENTRY_H:
                    pygame.draw.rect(surface, (30, 34, 42), row_rect, border_radius=3)
                    pygame.draw.rect(surface, colors.GOLD if expanded else colors.DARK_GRAY,
                                     row_rect, 1, border_radius=3)

                    label = f"{group_name}  ×{count}"
                    name_surf = font_name.render(label, True, colors.WHITE)
                    surface.blit(name_surf, (CONTENT_X + 10, y + 10))
                    tag_x = CONTENT_X + 10
                    tag_surf = get_font(12).render(f"[{prop_type}]", True, colors.LIGHT_GRAY)
                    surface.blit(tag_surf, (tag_x, y + 32))
                    tag_x += tag_surf.get_width() + 8

                    # Capacity bar for facility properties
                    if sample_prop.provides_facility and sample_prop.capacity > 0:
                        total_cap = pd.get_facility_capacity(sample_prop.city, sample_prop.provides_facility)
                        total_used = pd.get_facility_slots_used(sample_prop.city, sample_prop.provides_facility)
                        npc_slots = max(0, total_cap - total_used)
                        cap_str = f"{total_used}/{total_cap} slots used"
                        if npc_slots > 0:
                            cap_str += f"  |  {npc_slots} NPC tenants"
                        cap_color = (80, 200, 100) if total_used <= total_cap else colors.RED
                        cap_surf = get_font(12).render(cap_str, True, cap_color)
                        surface.blit(cap_surf, (tag_x, y + 32))

                    rent_surf = font_detail.render(f"${total_rent:,.0f}/mo", True, colors.GREEN)
                    surface.blit(rent_surf, (CONTENT_X + 420, y + 20))

                    val_surf = font_detail.render(f"${total_value:,.0f}", True, colors.LIGHT_GRAY)
                    surface.blit(val_surf, (CONTENT_X + 560, y + 20))

                    sale_surf = font_detail.render(f"${total_sale:,.0f}", True, colors.LIGHT_GRAY)
                    surface.blit(sale_surf, (CONTENT_X + 700, y + 20))

                    g_toggle.rect = pygame.Rect(CONTENT_X + CONTENT_W - 46, y + 20, 36, 28)
                    g_toggle.draw(surface)

                y += ENTRY_H

                # ── Expanded individual property rows ─────────────────────
                if expanded:
                    for prop, sell_btn in prop_pairs:
                        row_rect2 = pygame.Rect(CONTENT_X + 16, y, CONTENT_W - 16, ENTRY_H - 4)
                        if row_rect2.bottom > CONTENT_Y - ENTRY_H and row_rect2.top < content_bottom + ENTRY_H:
                            pygame.draw.rect(surface, (35, 38, 48), row_rect2, border_radius=3)
                            pygame.draw.rect(surface, colors.DARK_GRAY, row_rect2, 1, border_radius=3)

                            inv_surf = font_detail.render(f"  {prop.name}", True, colors.LIGHT_GRAY)
                            surface.blit(inv_surf, (CONTENT_X + 26, y + 10))

                            if prop.provides_facility and prop.capacity > 0:
                                used = pd.get_facility_slots_used(prop.city, prop.provides_facility)
                                cap = pd.get_facility_capacity(prop.city, prop.provides_facility)
                                fraction = min(1.0, used / cap) if cap > 0 else 0.0
                            else:
                                fraction = 0.0
                            rent = prop.get_monthly_rent(year, pop, fraction)
                            rent_surf = font_detail.render(f"${rent:,.0f}/mo", True, colors.GREEN)
                            surface.blit(rent_surf, (CONTENT_X + 420, y + 20))

                            value = prop.get_current_value(year, pop)
                            val_surf = font_detail.render(f"${value:,.0f}", True, colors.LIGHT_GRAY)
                            surface.blit(val_surf, (CONTENT_X + 560, y + 20))

                            sale = prop.get_sale_price(year, pop)
                            sale_surf = font_detail.render(f"${sale:,.0f}", True, colors.LIGHT_GRAY)
                            surface.blit(sale_surf, (CONTENT_X + 700, y + 20))

                            sell_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 86, y + 20, 56, 26)
                            sell_btn.draw(surface)

                        y += ENTRY_H

            pygame.draw.line(surface, colors.DARK_GRAY,
                             (CONTENT_X, y + 4), (CONTENT_X + CONTENT_W, y + 4))
            y += 12

        # ── Available Properties ─────────────────────────────────────────────
        hdr_rect2 = pygame.Rect(CONTENT_X, y, CONTENT_W, 28)
        pygame.draw.rect(surface, colors.HUD_BG, hdr_rect2)
        sect_surf2 = font_section.render("AVAILABLE PROPERTIES", True, colors.GOLD)
        surface.blit(sect_surf2, (CONTENT_X + 10, y + 6))
        for text, x in [("Property", CONTENT_X + 10), ("Cost", CONTENT_X + 420),
                         ("Rent/mo", CONTENT_X + 560)]:
            surf = font_detail.render(text, True, colors.GRAY)
            surface.blit(surf, (x, y + 6))
        y += 30

        if not self._prop_buy_entries:
            s = font_detail.render("No properties available for the current age.",
                                   True, colors.GRAY)
            surface.blit(s, (CONTENT_X + 10, y + 10))
        else:
            for pdef, buy_btn in self._prop_buy_entries:
                row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, ENTRY_H - 4)
                if row_rect.bottom > CONTENT_Y - ENTRY_H and row_rect.top < content_bottom + ENTRY_H:
                    pygame.draw.rect(surface, colors.PANEL_BG, row_rect, border_radius=3)
                    pygame.draw.rect(surface, colors.DARK_GRAY, row_rect, 1, border_radius=3)

                    name_surf = font_name.render(pdef.name, True, colors.WHITE)
                    surface.blit(name_surf, (CONTENT_X + 10, y + 10))
                    hint_x = CONTENT_X + 10
                    tag_surf = font_detail.render(f"[{pdef.property_type}]", True, colors.LIGHT_GRAY)
                    surface.blit(tag_surf, (hint_x, y + 32))
                    hint_x += tag_surf.get_width() + 8
                    if pdef.provides_facility and pdef.capacity > 0:
                        slot_surf = font_detail.render(
                            f"{pdef.capacity} {pdef.provides_facility} slots", True, (100, 180, 140)
                        )
                        surface.blit(slot_surf, (hint_x, y + 32))

                    scaled_cost = pdef.get_scaled_cost(year, pop, self.region.name)
                    cost_surf = font_detail.render(f"${scaled_cost:,.0f}", True, colors.LIGHT_GRAY)
                    surface.blit(cost_surf, (CONTENT_X + 420, y + 20))

                    rent = pdef.base_monthly_rent * max(0.5, min(3.0, pop / 5000.0))
                    rent_surf = font_detail.render(f"${rent:,.0f}/mo", True, colors.GREEN)
                    surface.blit(rent_surf, (CONTENT_X + 560, y + 20))

                    buy_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 90, y + 18, 70, 30)
                    buy_btn.disabled = not self.game.player_data.can_afford(scaled_cost)
                    buy_btn.draw(surface)

                y += ENTRY_H

        surface.set_clip(old_clip)

    def _draw_transport_tab(self, surface):
        year = self.game.time_manager.year

        content_bottom = HEIGHT - 10
        clip_rect = pygame.Rect(CONTENT_X, CONTENT_Y, CONTENT_W, content_bottom - CONTENT_Y)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        font_name = get_font(15)
        font_detail = get_font(13)
        font_section = get_font(14)
        y = CONTENT_Y - self._scroll_offset

        # ── Owned Routes ─────────────────────────────────────────────────────
        if self._transport_owned_entries:
            hdr_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, 28)
            pygame.draw.rect(surface, colors.HUD_BG, hdr_rect)
            sect_surf = font_section.render("YOUR ROUTES", True, colors.GOLD)
            surface.blit(sect_surf, (CONTENT_X + 10, y + 6))
            for text, x in [("Route", CONTENT_X + 10), ("Income/mo", CONTENT_X + 420),
                             ("Sale Value", CONTENT_X + 600)]:
                surf = font_detail.render(text, True, colors.GRAY)
                surface.blit(surf, (x, y + 6))
            y += 30

            for route, sell_btn in self._transport_owned_entries:
                row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, ENTRY_H - 4)
                if row_rect.bottom > CONTENT_Y - ENTRY_H and row_rect.top < content_bottom + ENTRY_H:
                    pygame.draw.rect(surface, (35, 38, 44), row_rect, border_radius=3)
                    pygame.draw.rect(surface, colors.DARK_GRAY, row_rect, 1, border_radius=3)

                    name_surf = font_name.render(route.name, True, colors.WHITE)
                    surface.blit(name_surf, (CONTENT_X + 10, y + 10))
                    dest_surf = font_detail.render(
                        f"{route.origin_city} → {route.dest_city}", True, colors.LIGHT_GRAY
                    )
                    surface.blit(dest_surf, (CONTENT_X + 10, y + 32))

                    origin_pop = self._lookup_city_pop(route.origin_city, route.origin_region, year)
                    dest_pop = self._lookup_city_pop(route.dest_city, route.dest_region, year)
                    monthly = route.get_monthly_income(year, origin_pop, dest_pop)
                    inc_color = colors.GREEN if monthly > 0 else colors.RED
                    inc_surf = font_detail.render(f"${monthly:,.0f}/mo", True, inc_color)
                    surface.blit(inc_surf, (CONTENT_X + 420, y + 20))

                    sale = route.get_sale_price(year)
                    sale_surf = font_detail.render(f"${sale:,.0f}", True, colors.LIGHT_GRAY)
                    surface.blit(sale_surf, (CONTENT_X + 600, y + 20))

                    sell_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 76, y + 20, 56, 26)
                    sell_btn.draw(surface)

                y += ENTRY_H

            pygame.draw.line(surface, colors.DARK_GRAY,
                             (CONTENT_X, y + 4), (CONTENT_X + CONTENT_W, y + 4))
            y += 12

        # ── Available Routes ─────────────────────────────────────────────────
        hdr_rect2 = pygame.Rect(CONTENT_X, y, CONTENT_W, 28)
        pygame.draw.rect(surface, colors.HUD_BG, hdr_rect2)
        sect_surf2 = font_section.render("AVAILABLE ROUTES", True, colors.GOLD)
        surface.blit(sect_surf2, (CONTENT_X + 10, y + 6))
        for text, x in [("Route", CONTENT_X + 10), ("Cost", CONTENT_X + 420),
                         ("Distance", CONTENT_X + 560)]:
            surf = font_detail.render(text, True, colors.GRAY)
            surface.blit(surf, (x, y + 6))
        y += 30

        if not self._transport_buy_entries:
            s = font_detail.render("No transport routes available for the current age.",
                                   True, colors.GRAY)
            surface.blit(s, (CONTENT_X + 10, y + 10))
        else:
            for tdef, dest_city, dest_region, distance, build_btn in self._transport_buy_entries:
                row_rect = pygame.Rect(CONTENT_X, y, CONTENT_W, ENTRY_H - 4)
                if row_rect.bottom > CONTENT_Y - ENTRY_H and row_rect.top < content_bottom + ENTRY_H:
                    pygame.draw.rect(surface, colors.PANEL_BG, row_rect, border_radius=3)
                    pygame.draw.rect(surface, colors.DARK_GRAY, row_rect, 1, border_radius=3)

                    name_surf = font_name.render(tdef.name, True, colors.WHITE)
                    surface.blit(name_surf, (CONTENT_X + 10, y + 10))
                    dest_surf = font_detail.render(
                        f"→ {dest_city} ({dest_region})", True, colors.LIGHT_GRAY
                    )
                    surface.blit(dest_surf, (CONTENT_X + 10, y + 32))

                    cost = tdef.get_cost(distance)
                    cost_surf = font_detail.render(f"${cost:,.0f}", True, colors.LIGHT_GRAY)
                    surface.blit(cost_surf, (CONTENT_X + 420, y + 20))

                    dist_labels = {1: "Local", 2: "Regional", 3: "Long-haul"}
                    dist_surf = font_detail.render(
                        dist_labels.get(distance, "?"), True, colors.LIGHT_GRAY
                    )
                    surface.blit(dist_surf, (CONTENT_X + 560, y + 20))

                    build_btn.rect = pygame.Rect(CONTENT_X + CONTENT_W - 90, y + 18, 70, 30)
                    build_btn.disabled = not self.game.player_data.can_afford(tdef.get_cost(distance))
                    build_btn.draw(surface)

                y += ENTRY_H

        surface.set_clip(old_clip)

    def _lookup_city_pop(self, city_name: str, region_name: str, year: int) -> int:
        bonus = self.game.player_data.get_jobs_in_city(city_name)
        for region in self.game.regions:
            if region.name == region_name:
                for city in region.cities:
                    if city.name == city_name:
                        return city.population_at(year, bonus)
        return 1000

    def _get_current_city_pop(self, year: int) -> int:
        bonus = self.game.player_data.get_jobs_in_city(self.city.name)
        return self.city.population_at(year, bonus)
