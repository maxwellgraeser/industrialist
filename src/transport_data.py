"""Transport system: routes between cities, distance pricing, income."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Optional

from investment_data import Age


# Region adjacency for distance calculation
REGION_ADJACENCY: Dict[str, List[str]] = {
    "Northeast": ["The South", "Midwest"],
    "The South": ["Northeast", "Midwest", "The West"],
    "Midwest":   ["Northeast", "The South", "The West", "Pacific"],
    "The West":  ["The South", "Midwest", "Pacific"],
    "Pacific":   ["The West", "Midwest"],
}


def get_distance(origin_region: str, dest_region: str) -> int:
    """1 = same region, 2 = adjacent, 3 = two hops."""
    if origin_region == dest_region:
        return 1
    if dest_region in REGION_ADJACENCY.get(origin_region, []):
        return 2
    return 3


@dataclass
class TransportRouteDefinition:
    name: str
    route_type: str  # "canal", "railroad", "trucking", "airline", "logistics"
    age: Age
    base_cost_per_unit: float
    base_income_per_unit: float
    operating_cost_monthly: float
    start_year: int
    peak_year: int
    end_year: int

    def get_cost(self, distance: int) -> float:
        return self.base_cost_per_unit * distance

    def get_base_income(self, distance: int) -> float:
        return self.base_income_per_unit * distance


@dataclass
class TransportRoute:
    id: int
    name: str
    route_type: str
    origin_city: str
    origin_region: str
    dest_city: str
    dest_region: str
    cost: float
    base_income: float
    operating_cost_monthly: float
    start_year: int
    peak_year: int
    end_year: int

    def _get_base_for_year(self, year: int) -> float:
        if year < self.start_year or year >= self.end_year:
            return 0.0
        if year <= self.peak_year:
            return self.base_income
        progress = (year - self.peak_year) / (self.end_year - self.peak_year)
        return self.base_income * (1.0 - progress)

    def get_monthly_income(self, year: int, origin_pop: int, dest_pop: int) -> float:
        base = self._get_base_for_year(year)
        if base <= 0:
            return -self.operating_cost_monthly
        pop_factor = min(3.0, (origin_pop * dest_pop) ** 0.5 / 10000.0)
        return (base / 12.0) * max(0.1, pop_factor) - self.operating_cost_monthly

    def get_sale_price(self, year: int) -> float:
        if year < self.start_year or year >= self.end_year:
            return 0.0
        if year <= self.peak_year:
            fraction = 1.0
        else:
            fraction = (self.end_year - year) / (self.end_year - self.peak_year)
        return self.cost * fraction * 0.6

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "route_type": self.route_type,
            "origin_city": self.origin_city,
            "origin_region": self.origin_region,
            "dest_city": self.dest_city,
            "dest_region": self.dest_region,
            "cost": self.cost,
            "base_income": self.base_income,
            "operating_cost_monthly": self.operating_cost_monthly,
            "start_year": self.start_year,
            "peak_year": self.peak_year,
            "end_year": self.end_year,
        }

    @staticmethod
    def from_dict(d: dict) -> "TransportRoute":
        return TransportRoute(
            id=d["id"],
            name=d["name"],
            route_type=d["route_type"],
            origin_city=d["origin_city"],
            origin_region=d["origin_region"],
            dest_city=d["dest_city"],
            dest_region=d["dest_region"],
            cost=d["cost"],
            base_income=d["base_income"],
            operating_cost_monthly=d["operating_cost_monthly"],
            start_year=d["start_year"],
            peak_year=d["peak_year"],
            end_year=d["end_year"],
        )


# fmt: off
ALL_TRANSPORT_ROUTES = [
    # Colonial Age
    TransportRouteDefinition("Horseback Route",   "horseback", Age.COLONIAL,    100,    8,   1, 1700, 1780, 1870),
    TransportRouteDefinition("Boat Route",        "boat",      Age.COLONIAL,    300,   22,   3, 1700, 1820, 1980),

    # Industrial Age
    TransportRouteDefinition("Canal Barge",       "canal",     Age.INDUSTRIAL,   800,   30,   3, 1783, 1840, 1890),
    TransportRouteDefinition("Railroad Line",     "railroad",  Age.INDUSTRIAL,  2000,  100,  10, 1830, 1900, 1970),

    # Corporate Age
    TransportRouteDefinition("Trucking Route",    "trucking",  Age.CORPORATE,   3000,  140,  15, 1920, 1970, 2040),
    TransportRouteDefinition("Airline Route",     "airline",   Age.CORPORATE,   8000,  300,  40, 1950, 1990, 2050),

    # Digital Age
    TransportRouteDefinition("Logistics Network", "logistics", Age.DIGITAL,    15000,  500,  60, 1985, 2020, 2070),
]
# fmt: on


def get_transport_for_age(age: Age) -> List[TransportRouteDefinition]:
    """Return all route types available in this age or any earlier age."""
    return [t for t in ALL_TRANSPORT_ROUTES if t.age <= age]


class TransportManager:
    """Owns all transport routes."""

    def __init__(self):
        self.routes: List[TransportRoute] = []
        self._next_route_id: int = 1

    def reset(self):
        self.routes = []
        self._next_route_id = 1

    def add_route(self, defn: TransportRouteDefinition, origin_city: str,
                  origin_region: str, dest_city: str, dest_region: str) -> TransportRoute:
        distance = get_distance(origin_region, dest_region)
        route = TransportRoute(
            id=self._next_route_id,
            name=defn.name,
            route_type=defn.route_type,
            origin_city=origin_city,
            origin_region=origin_region,
            dest_city=dest_city,
            dest_region=dest_region,
            cost=defn.get_cost(distance),
            base_income=defn.get_base_income(distance),
            operating_cost_monthly=defn.operating_cost_monthly,
            start_year=defn.start_year,
            peak_year=defn.peak_year,
            end_year=defn.end_year,
        )
        self._next_route_id += 1
        self.routes.append(route)
        return route

    def remove_route(self, route_id: int) -> Optional[TransportRoute]:
        for i, r in enumerate(self.routes):
            if r.id == route_id:
                return self.routes.pop(i)
        return None

    def get_routes_from_city(self, city_name: str) -> List[TransportRoute]:
        return [r for r in self.routes if r.origin_city == city_name]

    def get_total_monthly_income(self, year: int, regions, player_data=None) -> float:
        total = 0.0
        for route in self.routes:
            origin_pop = _lookup_pop(route.origin_city, route.origin_region, regions, year, player_data)
            dest_pop = _lookup_pop(route.dest_city, route.dest_region, regions, year, player_data)
            total += route.get_monthly_income(year, origin_pop, dest_pop)
        return total

    def to_dict(self) -> dict:
        return {
            "routes": [r.to_dict() for r in self.routes],
            "next_route_id": self._next_route_id,
        }

    def from_saved(self, d: dict):
        self.routes = [TransportRoute.from_dict(rd) for rd in d.get("routes", [])]
        self._next_route_id = d.get("next_route_id", 1)


def _lookup_pop(city_name: str, region_name: str, regions, year: int, player_data=None) -> int:
    bonus = player_data.get_jobs_in_city(city_name) if player_data else 0
    for region in regions:
        if region.name == region_name:
            for city in region.cities:
                if city.name == city_name:
                    return city.population_at(year, bonus)
    return 1000
