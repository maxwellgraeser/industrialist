"""Font cache."""

import pygame

_cache: dict[int, pygame.font.Font] = {}


def get_font(size: int) -> pygame.font.Font:
    if size not in _cache:
        _cache[size] = pygame.font.SysFont("arial", size)
    return _cache[size]
