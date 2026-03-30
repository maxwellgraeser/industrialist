"""Player state: money, investments, income."""

from __future__ import annotations
from typing import List, TYPE_CHECKING

from investment_data import Investment

if TYPE_CHECKING:
    from market import MarketManager
    from world_data import Region

STARTING_MONEY = 2000.0


def _get_city_population(city_name: str, region_name: str,
                          regions: List["Region"], year: int) -> int:
    """Look up a city's population at the given year. Returns 1000 if not found."""
    for region in regions:
        if region.name == region_name:
            for city in region.cities:
                if city.name == city_name:
                    return city.population_at(year)
    return 1000


class PlayerData:
    def __init__(self):
        self.reset()

    def reset(self):
        self.money: float = STARTING_MONEY
        self.investments: List[Investment] = []
        self.starting_region: str = ""
        self.starting_city: str = ""

    def can_afford(self, cost: float) -> bool:
        return self.money >= cost

    def spend_money(self, amount: float):
        self.money -= amount

    def add_money(self, amount: float):
        self.money += amount

    def add_investment(self, investment: Investment):
        self.investments.append(investment)

    def get_total_monthly_income(self, year: int, regions: List["Region"],
                                  market_manager: "MarketManager") -> float:
        total = 0.0
        for inv in self.investments:
            region_name = inv.regions[0] if inv.regions else self.starting_region
            city_name = inv.city if inv.city else self.starting_city
            pop = _get_city_population(city_name, region_name, regions, year)
            multiplier = market_manager.get_multiplier(region_name, city_name, pop, inv.sector)
            total += inv.get_monthly_income(year, multiplier)
        return total

    def get_projected_annual_income(self, year: int, regions: List["Region"],
                                     market_manager: "MarketManager") -> float:
        return self.get_total_monthly_income(year, regions, market_manager) * 12.0

    def tick_monthly(self, year: int, regions: List["Region"],
                     market_manager: "MarketManager") -> bool:
        """Process monthly income. Returns True if bankrupt."""
        income = self.get_total_monthly_income(year, regions, market_manager)
        self.money += income
        return self.money <= 0
