"""Game class: state machine, main loop, owns all subsystems."""

import pygame
from enum import IntEnum

from time_manager import TimeManager
from player_data import PlayerData
from investment_data import Age
import save_manager

WIDTH, HEIGHT = 1280, 720


class GameState(IntEnum):
    MAIN_MENU = 0
    PLAYING = 1
    GAME_OVER = 2
    WON = 3


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.state = GameState.MAIN_MENU
        self.time_manager = TimeManager()
        self.player_data = PlayerData()

        # Import screens here to avoid circular imports
        from ui.main_menu import MainMenuScreen
        from ui.game_world import GameWorldScreen
        self.menu_screen = MainMenuScreen(self)
        self.game_world_screen = GameWorldScreen(self)

    @property
    def current_screen(self):
        if self.state == GameState.MAIN_MENU:
            return self.menu_screen
        return self.game_world_screen

    def start_new_game(self):
        self.time_manager.reset()
        self.player_data.reset()
        self.state = GameState.PLAYING
        self.game_world_screen._banner_text = ""
        self.game_world_screen._panel_visible = False

    def load_game(self):
        if save_manager.load_game(self.time_manager, self.player_data):
            self.state = GameState.PLAYING
            self.game_world_screen._banner_text = ""
            self.game_world_screen._panel_visible = False

    def save_and_return_to_menu(self):
        if self.state == GameState.PLAYING:
            save_manager.save_game(self.time_manager, self.player_data)
        self.state = GameState.MAIN_MENU

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    if self.state == GameState.PLAYING:
                        save_manager.save_game(self.time_manager, self.player_data)
                    running = False
                    break
                self.current_screen.handle_event(event)

            if not running:
                break

            # Update
            if self.state == GameState.PLAYING:
                events = self.time_manager.update(dt)
                for ev in events:
                    if ev == "year_advanced":
                        bankrupt = self.player_data.tick(self.time_manager.year)
                        if bankrupt:
                            self.state = GameState.GAME_OVER
                            self.game_world_screen.show_banner(
                                "BANKRUPT — Game Over!", persistent=True
                            )
                    elif ev == "age_transitioned":
                        if self.time_manager.current_age == Age.DIGITAL:
                            self.state = GameState.WON
                            self.game_world_screen.show_banner(
                                f"{self.time_manager.year} — You WIN! Digital Age reached!",
                                persistent=True,
                            )
                        else:
                            age_name = self.time_manager.get_age_name()
                            self.game_world_screen.show_banner(
                                f"{self.time_manager.year} — {age_name} begins!"
                            )
                            # Auto-save on age transition
                            save_manager.save_game(self.time_manager, self.player_data)

            self.current_screen.update(dt)

            # Draw
            self.current_screen.draw(self.screen)
            pygame.display.flip()
