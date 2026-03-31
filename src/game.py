"""Game class: state machine, main loop, owns all subsystems."""

import copy
import pygame
from enum import IntEnum

from time_manager import TimeManager
from player_data import PlayerData
from investment_data import Age
from world_data import ALL_REGIONS, tick_unlocks
from market import MarketManager
from real_estate_data import Property
from transport_data import TransportManager
import save_manager

WIDTH, HEIGHT = 1280, 720


class GameState(IntEnum):
    MAIN_MENU     = 0
    CHOOSE_REGION = 1
    PLAYING       = 2
    GAME_OVER     = 3
    WON           = 4


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.state = GameState.MAIN_MENU
        self.time_manager = TimeManager()
        self.player_data = PlayerData()
        self.regions = copy.deepcopy(ALL_REGIONS)
        self.market_manager = MarketManager()
        self.transport_manager = TransportManager()

        # Import screens here to avoid circular imports
        from ui.main_menu import MainMenuScreen
        from ui.game_world import GameWorldScreen
        from ui.start_region_screen import StartRegionScreen
        self.menu_screen = MainMenuScreen(self)
        self.game_world_screen = GameWorldScreen(self)
        self.start_region_screen = StartRegionScreen(self)

    @property
    def current_screen(self):
        if self.state == GameState.MAIN_MENU:
            return self.menu_screen
        if self.state == GameState.CHOOSE_REGION:
            return self.start_region_screen
        return self.game_world_screen

    def start_new_game(self):
        self.time_manager.reset()
        self.player_data.reset()
        self.regions = copy.deepcopy(ALL_REGIONS)
        self.market_manager.reset()
        self.transport_manager.reset()
        self.state = GameState.CHOOSE_REGION

    def begin_game(self, chosen_region: str):
        """Called by StartRegionScreen after player chooses a starting region."""
        for region in self.regions:
            if region.name == chosen_region:
                region.unlocked = True
                for city in region.cities:
                    if city.founding_year <= self.time_manager.year:
                        city.unlocked = True
                # Starting city = first (largest) city in region
                self.player_data.starting_region = region.name
                self.player_data.starting_city = region.cities[0].name
                # Grant Cornelius's warehouse
                warehouse = Property(
                    id=0, name="Cornelius's Warehouse",
                    property_type="commercial", cost=0,
                    base_monthly_rent=2, start_year=1700, end_year=1850,
                    city=region.cities[0].name, region=region.name,
                    year_purchased=1700,
                )
                self.player_data.add_property(warehouse)
                break

        # The other startable region (Northeast / The South) unlocks at Industrial Age
        # Mark its unlock_year explicitly so tick_unlocks handles it at 1783
        for region in self.regions:
            if region.unlock_year is None and not region.unlocked:
                region.unlock_year = 1783

        self.state = GameState.PLAYING
        self.game_world_screen.show_banner("")
        self.game_world_screen._current_view = "map"

    def load_game(self):
        if save_manager.load_game(
            self.time_manager, self.player_data,
            self.regions, self.market_manager,
            self.transport_manager,
        ):
            self.state = GameState.PLAYING
            self.game_world_screen.show_banner("")
            self.game_world_screen._current_view = "map"

    def save_and_return_to_menu(self):
        if self.state == GameState.PLAYING:
            self._save()
        self.state = GameState.MAIN_MENU

    def _save(self):
        save_manager.save_game(
            self.time_manager, self.player_data,
            self.regions, self.market_manager,
            self.transport_manager,
        )

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    if self.state == GameState.PLAYING:
                        self._save()
                    running = False
                    break
                self.current_screen.handle_event(event)

            if not running:
                break

            # Update
            if self.state == GameState.PLAYING:
                events = self.time_manager.update(dt)
                for ev in events:
                    if ev == "month_advanced":
                        # Transport income added before bankruptcy check
                        transport_income = self.transport_manager.get_total_monthly_income(
                            self.time_manager.year, self.regions, self.player_data
                        )
                        self.player_data.add_money(transport_income)
                        bankrupt = self.player_data.tick_monthly(
                            self.time_manager.year,
                            self.regions,
                            self.market_manager,
                        )
                        if bankrupt:
                            self.state = GameState.GAME_OVER
                            self.game_world_screen.show_banner(
                                "BANKRUPT — Game Over!", persistent=True
                            )
                        # Tick city/region unlocks each month
                        newly_unlocked = tick_unlocks(
                            self.time_manager.year, self.regions,
                            self.transport_manager.routes,
                        )
                        if newly_unlocked:
                            # Show banner for region unlocks only (not individual cities)
                            region_names = [
                                n for n in newly_unlocked
                                if "/" not in n and "," not in n
                            ]
                            if region_names:
                                self.game_world_screen.show_banner(
                                    f"{region_names[0]} is now accessible!"
                                )
                            # Refresh region screen if open
                            self.game_world_screen.refresh_if_needed()

                    elif ev == "year_advanced":
                        if self.time_manager.is_win_date:
                            self.state = GameState.WON
                            self.game_world_screen.show_banner(
                                "January 2026 — You WIN! Digital Empire complete!",
                                persistent=True,
                            )

                    elif ev == "age_transitioned":
                        age_name = self.time_manager.get_age_name()
                        self.game_world_screen.show_banner(
                            f"{self.time_manager.year} — {age_name} begins!"
                        )
                        self._save()

            self.current_screen.update(dt)

            # Draw
            self.current_screen.draw(self.screen)
            pygame.display.flip()
