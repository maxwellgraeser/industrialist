"""Save/load game state to JSON."""

import json
import os
from pathlib import Path

from investment_data import Age, Investment
from time_manager import TimeManager, Speed
from player_data import PlayerData

SAVE_DIR = Path.home() / ".industrialist"
SAVE_FILE = SAVE_DIR / "save.json"


def has_save() -> bool:
    return SAVE_FILE.exists()


def delete_save():
    if SAVE_FILE.exists():
        SAVE_FILE.unlink()


def save_game(time_manager: TimeManager, player_data: PlayerData):
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "year": time_manager.year,
        "age": time_manager.current_age.name,
        "speed": time_manager.speed.name,
        "money": player_data.money,
        "investments": [inv.to_dict() for inv in player_data.investments],
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_game(time_manager: TimeManager, player_data: PlayerData) -> bool:
    """Load saved state into the given managers. Returns True on success."""
    if not has_save():
        return False
    try:
        with open(SAVE_FILE, "r") as f:
            data = json.load(f)
        time_manager.year = data["year"]
        time_manager.current_age = Age[data["age"]]
        time_manager.speed = Speed[data["speed"]]
        time_manager._accumulator = 0.0
        player_data.money = data["money"]
        player_data.investments = [Investment.from_dict(d) for d in data["investments"]]
        return True
    except (json.JSONDecodeError, KeyError, TypeError):
        return False
