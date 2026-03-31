"""Save/load game state to JSON."""

import json
from pathlib import Path
from typing import List

from investment_data import Age, Investment
from loan_data import Loan
from real_estate_data import Property
from time_manager import TimeManager, Speed
from player_data import PlayerData
from market import MarketManager
from transport_data import TransportManager
from world_data import Region

SAVE_DIR = Path.home() / ".industrialist"
SAVE_FILE = SAVE_DIR / "save.json"
SAVE_VERSION = 5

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
              regions: List[Region], market_manager: MarketManager,
              transport_manager: TransportManager = None):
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
        "next_investment_id": player_data._next_investment_id,
        "investments": [inv.to_dict() for inv in player_data.investments],
        "next_loan_id": player_data._next_loan_id,
        "loans": [loan.to_dict() for loan in player_data.loans],
        "next_property_id": player_data._next_property_id,
        "properties": [p.to_dict() for p in player_data.properties],
        "transport": transport_manager.to_dict() if transport_manager else {},
        "market": market_manager.to_dict(),
        "region_state": _serialize_region_state(regions),
    }
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_game(time_manager: TimeManager, player_data: PlayerData,
              regions: List[Region], market_manager: MarketManager,
              transport_manager: TransportManager = None) -> bool:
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

        version = data.get("version", 1)

        # v4→v5 migration: add facility fields to raw dicts before loading
        if version < 5:
            for inv in data.get("investments", []):
                inv.setdefault("facility_type", "")
            for prop in data.get("properties", []):
                prop.setdefault("provides_facility", "")
                prop.setdefault("capacity", 0)

        player_data.money = data["money"]
        player_data.starting_region = data.get("starting_region", "")
        player_data.starting_city = data.get("starting_city", "")
        player_data.investments = [
            Investment.from_dict(d) for d in data.get("investments", [])
        ]
        # Restore or assign investment IDs (v2 saves lack IDs)
        player_data._next_investment_id = data.get("next_investment_id", 1)
        if not any(inv.id > 0 for inv in player_data.investments):
            for inv in player_data.investments:
                inv.id = player_data._next_investment_id
                player_data._next_investment_id += 1

        # Loans (absent in v2 saves)
        player_data.loans = [
            Loan.from_dict(d) for d in data.get("loans", [])
        ]
        player_data._next_loan_id = data.get("next_loan_id", 1)

        # Properties (absent in v2 saves)
        player_data.properties = [
            Property.from_dict(d) for d in data.get("properties", [])
        ]
        player_data._next_property_id = data.get("next_property_id", 1)
        if not any(p.id > 0 for p in player_data.properties):
            for p in player_data.properties:
                p.id = player_data._next_property_id
                player_data._next_property_id += 1

        # Transport (absent in v2 saves)
        if transport_manager and "transport" in data:
            transport_manager.from_saved(data["transport"])
        elif transport_manager:
            transport_manager.reset()

        # Market (may be absent in v1 saves)
        if "market" in data:
            market_data = data["market"]
            # v3→v4 migration: add npc_supply to each city market if absent
            if version < 4:
                for entry in market_data.values():
                    entry.setdefault("npc_supply", {})
            mm = MarketManager.from_dict(market_data)
            market_manager._markets = mm._markets
        else:
            market_manager.reset()

        # Region unlock state (may be absent in v1 saves)
        if "region_state" in data:
            _restore_region_state(data["region_state"], regions)

        return True
    except (json.JSONDecodeError, KeyError, TypeError):
        return False
