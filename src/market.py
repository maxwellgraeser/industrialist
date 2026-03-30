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

    def _demand(self, city_population: int, sector: str) -> float:
        divisor = DEMAND_DIVISORS.get(sector, 200.0)
        return max(1.0, city_population / divisor)

    def get_saturation(self, city_population: int, sector: str) -> float:
        demand = self._demand(city_population, sector)
        supply = self.player_supply.get(sector, 0)
        return min(1.0, supply / demand)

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

    def add_investment(self, sector: str):
        self.player_supply[sector] = self.player_supply.get(sector, 0) + 1

    def get_total_player_share_pct(self, city_population: int) -> float:
        """Aggregate market share % across all sectors where player is present."""
        if not self.player_supply:
            return 0.0
        saturations = [
            self.get_saturation(city_population, sector)
            for sector in self.player_supply
            if self.player_supply[sector] > 0
        ]
        if not saturations:
            return 0.0
        return (sum(saturations) / len(saturations)) * 100.0

    def to_dict(self) -> dict:
        return {
            "city_name": self.city_name,
            "region_name": self.region_name,
            "player_supply": dict(self.player_supply),
        }

    @staticmethod
    def from_dict(d: dict) -> "CityMarket":
        return CityMarket(
            city_name=d["city_name"],
            region_name=d["region_name"],
            player_supply=d.get("player_supply", {}),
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

    def to_dict(self) -> dict:
        return {k: v.to_dict() for k, v in self._markets.items()}

    @staticmethod
    def from_dict(d: dict) -> "MarketManager":
        mm = MarketManager()
        for k, v in d.items():
            mm._markets[k] = CityMarket.from_dict(v)
        return mm
