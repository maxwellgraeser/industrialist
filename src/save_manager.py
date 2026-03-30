"""Save/load game state to JSON."""

import json
from pathlib import Path
from typing import List

from investment_data import Age, Investment
from time_manager import TimeManager, Speed
from player_data import PlayerData
from market import MarketManager
from world_data import Region

SAVE_DIR = Path.home() / ".industrialist"
SAVE_FILE = SAVE_DIR / "save.json"
SAVE_VERSION = 2

# Migration map for old Speed names → new enum names
_SPEED_MIGRATION = {
    "SLOW": "X1",
    "NORMAL": "X2",
    "FAST": "X20",
}


def has_save() -> bool:
    return SAVE_FILE.exists()


def delete_save():
    if SAVE_FILE.exists():
        SAVE_FILE.unlink()


def _serialize_region_state(regions: List[Region]) -> list:
    result = []
    for region in regions:
        result.append({
            "name": region.name,
            "unlocked": region.unlocked,
            "cities": [
                {"name": c.name, "unlocked": c.unlocked}
                for c in region.cities
            ],
        })
    return result


def _restore_region_state(data: list, regions: List[Region]):
    region_map = {r.name: r for r in regions}
    for rdata in data:
        region = region_map.get(rdata["name"])
        if not region:
            continue
        region.unlocked = rdata.get("unlocked", False)
        city_map = {c.name: c for c in region.cities}
        for cdata in rdata.get("cities", []):
            city = city_map.get(cdata["name"])
            if city:
                city.unlocked = cdata.get("unlocked", False)


def save_game(time_manager: TimeManager, player_data: PlayerData,
              regions: List[Region], market_manager: MarketManager):
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "version": SAVE_VERSION,
        "year": time_manager.year,
        "month": time_manager.month,
        "age": time_manager.current_age.name,
        "speed": time_manager.speed.name,
        "money": player_data.money,
        "starting_region": player_data.starting_region,
        "starting_city": player_data.starting_city,
        "investments": [inv.to_dict() for inv in player_data.investments],
        "market": market_manager.to_dict(),
        "region_state": _serialize_region_state(regions),
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_game(time_manager: TimeManager, player_data: PlayerData,
              regions: List[Region], market_manager: MarketManager) -> bool:
    """Load saved state. Returns True on success."""
    if not has_save():
        return False
    try:
        with open(SAVE_FILE, "r") as f:
            data = json.load(f)

        time_manager.year = data["year"]
        time_manager.month = data.get("month", 1)
        time_manager.current_age = Age[data["age"]]
        time_manager._accumulator = 0.0

        # Migrate old speed names
        speed_name = data.get("speed", "X1")
        speed_name = _SPEED_MIGRATION.get(speed_name, speed_name)
        try:
            time_manager.speed = Speed[speed_name]
        except KeyError:
            time_manager.speed = Speed.X1

        player_data.money = data["money"]
        player_data.starting_region = data.get("starting_region", "")
        player_data.starting_city = data.get("starting_city", "")
        player_data.investments = [
            Investment.from_dict(d) for d in data.get("investments", [])
        ]

        # Market (may be absent in v1 saves)
        if "market" in data:
            mm = MarketManager.from_dict(data["market"])
            market_manager._markets = mm._markets
        else:
            market_manager.reset()

        # Region unlock state (may be absent in v1 saves)
        if "region_state" in data:
            _restore_region_state(data["region_state"], regions)

        return True
    except (json.JSONDecodeError, KeyError, TypeError):
        return False
