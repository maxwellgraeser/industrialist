"""Entry point for Industrialist (pygame version)."""

import pygame
from game import Game, WIDTH, HEIGHT


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Industrialist")
    game = Game(screen)
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()
