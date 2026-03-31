"""Supply and demand market simulation per city."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# How many people are needed per 1 unit of player supply in each sector.
# Higher divisor = market saturates more slowly (products used by fewer people per unit).
DEMAND_DIVISORS: Dict[str, float] = {
    "Trade":          150.0,
    "Extraction":     300.0,
    "Manufacturing":  200.0,
    "Transportation": 250.0,
    "Finance":        400.0,
}


@dataclass
class CityMarket:
    city_name: str
    region_name: str
    # sector -> number of investment units the player owns in this city/sector
    player_supply: Dict[str, int] = field(default_factory=dict)
    # sector -> abstract NPC competitive supply (float, grows when player price-gouges)
    npc_supply: Dict[str, float] = field(default_factory=dict)

    def _demand(self, city_population: int, sector: str) -> float:
        divisor = DEMAND_DIVISORS.get(sector, 200.0)
        return max(1.0, city_population / divisor)

    def get_saturation(self, city_population: int, sector: str) -> float:
        """Total saturation including NPC competition."""
        demand = self._demand(city_population, sector)
        supply = self.player_supply.get(sector, 0) + self.npc_supply.get(sector, 0.0)
        return min(1.0, supply / demand)

    def get_player_saturation(self, city_population: int, sector: str) -> float:
        """Player-only saturation (their share of demand capacity)."""
        demand = self._demand(city_population, sector)
        return min(1.0, self.player_supply.get(sector, 0) / demand)

    def get_income_multiplier(self, city_population: int, sector: str) -> float:
        """Returns a value in [0, 1]. Steep dropoff: 1 - saturation^2."""
        sat = self.get_saturation(city_population, sector)
        return 1.0 - (sat ** 2)

    def get_demand_label(self, city_population: int, sector: str) -> str:
        """Returns 'HIGH', 'MEDIUM', or 'LOW' based on current saturation."""
        sat = self.get_saturation(city_population, sector)
        if sat < 0.33:
            return "HIGH"
        elif sat < 0.66:
            return "MEDIUM"
        else:
            return "LOW"

    def tick_npc_competition(self, sector: str, demand: float, avg_price_modifier: float):
        """Monthly update of NPC competition. Grows when player dominates + price-gouges."""
        player_sat = self.player_supply.get(sector, 0) / max(1.0, demand)
        npc = self.npc_supply.get(sector, 0.0)
        if player_sat > 0.5 and avg_price_modifier > 1.5:
            # Competition enters; growth scales with aggressiveness of pricing and dominance
            growth = 0.1 * (avg_price_modifier - 1.0) * (player_sat - 0.3)
            npc = min(demand * 0.8, npc + growth)
        elif player_sat < 0.3 or avg_price_modifier < 1.2:
            # Player backs off pricing or loses share → competition slowly retreats
            npc = max(0.0, npc * 0.97)
        self.npc_supply[sector] = npc

    def get_competition_status(self, sector: str, demand: float, avg_price_modifier: float) -> str:
        """Returns 'NONE', 'STABLE', 'RISING', or 'FALLING'."""
        npc = self.npc_supply.get(sector, 0.0)
        player_sat = self.player_supply.get(sector, 0) / max(1.0, demand)
        if player_sat > 0.5 and avg_price_modifier > 1.5:
            return "RISING"
        elif npc > 0.1:
            if player_sat < 0.3 or avg_price_modifier < 1.2:
                return "FALLING"
            return "STABLE"
        return "NONE"

    def add_investment(self, sector: str):
        self.player_supply[sector] = self.player_supply.get(sector, 0) + 1

    def remove_investment(self, sector: str):
        self.player_supply[sector] = max(0, self.player_supply.get(sector, 0) - 1)

    def get_total_player_share_pct(self, city_population: int) -> float:
        """Aggregate player market share % (player supply / demand) across active sectors."""
        if not self.player_supply:
            return 0.0
        shares = []
        for sector in self.player_supply:
            if self.player_supply[sector] > 0:
                demand = self._demand(city_population, sector)
                shares.append(min(1.0, self.player_supply[sector] / demand))
        if not shares:
            return 0.0
        return (sum(shares) / len(shares)) * 100.0

    def to_dict(self) -> dict:
        return {
            "city_name": self.city_name,
            "region_name": self.region_name,
            "player_supply": dict(self.player_supply),
            "npc_supply": {k: v for k, v in self.npc_supply.items() if v > 0},
        }

    @staticmethod
    def from_dict(d: dict) -> "CityMarket":
        return CityMarket(
            city_name=d["city_name"],
            region_name=d["region_name"],
            player_supply=d.get("player_supply", {}),
            npc_supply=d.get("npc_supply", {}),
        )


class MarketManager:
    """Owns all CityMarket instances. Single source of truth for supply/demand."""

    def __init__(self):
        self._markets: Dict[str, CityMarket] = {}

    def reset(self):
        self._markets = {}

    def _key(self, region_name: str, city_name: str) -> str:
        return f"{region_name}/{city_name}"

    def get_or_create(self, region_name: str, city_name: str) -> CityMarket:
        k = self._key(region_name, city_name)
        if k not in self._markets:
            self._markets[k] = CityMarket(city_name=city_name, region_name=region_name)
        return self._markets[k]

    def add_investment(self, region_name: str, city_name: str, sector: str):
        self.get_or_create(region_name, city_name).add_investment(sector)

    def remove_investment(self, region_name: str, city_name: str, sector: str):
        self.get_or_create(region_name, city_name).remove_investment(sector)

    def get_multiplier(self, region_name: str, city_name: str,
                       city_population: int, sector: str) -> float:
        return self.get_or_create(region_name, city_name).get_income_multiplier(
            city_population, sector
        )

    def get_demand_label(self, region_name: str, city_name: str,
                         city_population: int, sector: str) -> str:
        return self.get_or_create(region_name, city_name).get_demand_label(
            city_population, sector
        )

    def get_player_market_share_pct(self, region_name: str, city_name: str,
                                     city_population: int) -> float:
        return self.get_or_create(region_name, city_name).get_total_player_share_pct(
            city_population
        )

    def get_player_sector_share_pct(self, region_name: str, city_name: str,
                                     city_population: int, sector: str) -> float:
        """Player's share of a specific sector's demand capacity (0–100%)."""
        market = self.get_or_create(region_name, city_name)
        return market.get_player_saturation(city_population, sector) * 100.0

    def get_npc_sector_share_pct(self, region_name: str, city_name: str,
                                  city_population: int, sector: str) -> float:
        """NPC's share of a specific sector's demand capacity (0–100%)."""
        market = self.get_or_create(region_name, city_name)
        demand = market._demand(city_population, sector)
        npc = market.npc_supply.get(sector, 0.0)
        return min(100.0, npc / demand * 100.0)

    def tick_npc_competition(self, region_name: str, city_name: str,
                              city_population: int, sector: str, avg_price_modifier: float):
        """Update NPC competition state for a city/sector. Call once per monthly tick."""
        market = self.get_or_create(region_name, city_name)
        demand = market._demand(city_population, sector)
        market.tick_npc_competition(sector, demand, avg_price_modifier)

    def get_competition_status(self, region_name: str, city_name: str,
                                city_population: int, sector: str, avg_price_modifier: float) -> str:
        """Returns 'NONE', 'STABLE', 'RISING', or 'FALLING'."""
        market = self.get_or_create(region_name, city_name)
        demand = market._demand(city_population, sector)
        return market.get_competition_status(sector, demand, avg_price_modifier)

    def to_dict(self) -> dict:
        return {k: v.to_dict() for k, v in self._markets.items()}

    @staticmethod
    def from_dict(d: dict) -> "MarketManager":
        mm = MarketManager()
        for k, v in d.items():
            mm._markets[k] = CityMarket.from_dict(v)
        return mm
