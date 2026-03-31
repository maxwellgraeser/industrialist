"""Real estate: properties, rent income, valuation."""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import List

from investment_data import Age


@dataclass
class PropertyDefinition:
    name: str
    property_type: str  # "residential", "commercial", "industrial"
    age: Age
    cost: float
    base_monthly_rent: float
    start_year: int
    end_year: int
    regions: List[str]
    provides_facility: str = ""  # facility_type this property covers (e.g. "dock", "warehouse")
    capacity: int = 0            # max investments of that facility_type this property can house

    def get_scaled_cost(self, year: int, city_pop: int, region_name: str) -> float:
        """Dynamic purchase cost scaled by age, region wealth, and city population."""
        AGE_MULT = {Age.COLONIAL: 1.0, Age.INDUSTRIAL: 1.5, Age.CORPORATE: 3.0, Age.DIGITAL: 6.0}
        REGION_MULT = {
            "Northeast": 1.2, "The South": 0.8,
            "Midwest": 1.0, "The West": 0.9, "Pacific": 1.1,
        }
        age_m = AGE_MULT.get(self.age, 1.0)
        region_m = REGION_MULT.get(region_name, 1.0)
        # Real estate is more sensitive to population than investments
        pop_factor = max(0.5, min(3.0, max(1, city_pop) / 5000.0))
        return self.cost * age_m * region_m * pop_factor

    def create_instance(self, city: str, region: str) -> "Property":
        return Property(
            id=0,
            name=self.name,
            property_type=self.property_type,
            cost=self.cost,
            base_monthly_rent=self.base_monthly_rent,
            start_year=self.start_year,
            end_year=self.end_year,
            city=city,
            region=region,
            year_purchased=0,
            provides_facility=self.provides_facility,
            capacity=self.capacity,
        )


@dataclass
class Property:
    id: int
    name: str
    property_type: str
    cost: float
    base_monthly_rent: float
    start_year: int
    end_year: int
    city: str
    region: str
    year_purchased: int
    provides_facility: str = ""  # facility_type this property covers
    capacity: int = 0            # max investments it can house

    def get_monthly_rent(self, year: int, city_population: int,
                         fraction_used: float = 0.0) -> float:
        """Return monthly rent income.

        For facility properties (capacity > 0), fraction_used is the proportion of
        total city capacity for this facility type that is occupied by player investments.
        NPC tenants fill unused slots, so rent scales with (1 - fraction_used).
        For non-facility properties, full rent is always earned.
        """
        if year >= self.end_year or year < self.start_year:
            return 0.0
        pop_factor = min(3.0, city_population / 5000.0)
        base = self.base_monthly_rent * max(0.5, pop_factor)
        if self.capacity > 0:
            # Earn rent only on unused slots (NPC tenants)
            return base * (1.0 - fraction_used)
        return base

    def get_current_value(self, year: int, city_population: int) -> float:
        if year >= self.end_year or year < self.start_year:
            return 0.0
        pop_factor = min(3.0, city_population / 5000.0)
        lifecycle = 1.0
        decline_start = self.end_year - 30
        if year > decline_start:
            lifecycle = max(0.0, (self.end_year - year) / 30.0)
        return self.cost * max(0.5, pop_factor) * lifecycle

    def get_sale_price(self, year: int, city_population: int) -> float:
        return self.get_current_value(year, city_population) * 0.85

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "property_type": self.property_type,
            "cost": self.cost,
            "base_monthly_rent": self.base_monthly_rent,
            "start_year": self.start_year,
            "end_year": self.end_year,
            "city": self.city,
            "region": self.region,
            "year_purchased": self.year_purchased,
            "provides_facility": self.provides_facility,
            "capacity": self.capacity,
        }

    @staticmethod
    def from_dict(d: dict) -> "Property":
        return Property(
            id=d.get("id", 0),
            name=d["name"],
            property_type=d["property_type"],
            cost=d["cost"],
            base_monthly_rent=d["base_monthly_rent"],
            start_year=d["start_year"],
            end_year=d["end_year"],
            city=d["city"],
            region=d["region"],
            year_purchased=d.get("year_purchased", 0),
            provides_facility=d.get("provides_facility", ""),
            capacity=d.get("capacity", 0),
        )


# fmt: off
ALL_PROPERTIES = [
    # ── Colonial Age ─────────────────────────────────────────────────────────
    PropertyDefinition("Warehouse",          "commercial",  Age.COLONIAL,    300,   4, 1700, 1850, ["Northeast", "The South"],   provides_facility="warehouse", capacity=6),
    PropertyDefinition("Tavern",             "commercial",  Age.COLONIAL,    200,   3, 1700, 1870, ["Northeast", "The South"],   provides_facility="",          capacity=0),
    PropertyDefinition("Dock Slip",          "industrial",  Age.COLONIAL,    500,   6, 1700, 1860, ["Northeast"],                provides_facility="dock",       capacity=5),
    PropertyDefinition("Plantation House",   "residential", Age.COLONIAL,    600,   5, 1700, 1870, ["The South"],                provides_facility="plantation", capacity=4),

    # ── Industrial Age ───────────────────────────────────────────────────────
    PropertyDefinition("Row Housing",        "residential", Age.INDUSTRIAL, 1500,  20, 1783, 1940, ["Northeast", "Midwest"],     provides_facility="",          capacity=0),
    PropertyDefinition("Factory Building",   "industrial",  Age.INDUSTRIAL, 3000,  40, 1783, 1950, ["Northeast", "Midwest"],     provides_facility="factory",   capacity=6),
    PropertyDefinition("Office Block",       "commercial",  Age.INDUSTRIAL, 2500,  30, 1800, 1960, ["Northeast"],                provides_facility="office",    capacity=4),
    PropertyDefinition("Rail Depot",         "industrial",  Age.INDUSTRIAL, 2000,  25, 1830, 1940, ["Midwest"],                  provides_facility="transit",   capacity=3),

    # ── Corporate Age ────────────────────────────────────────────────────────
    PropertyDefinition("Apartment Block",    "residential", Age.CORPORATE, 10000, 120, 1900, 2030, ["Northeast", "Midwest"],     provides_facility="",          capacity=0),
    PropertyDefinition("Office Tower",       "commercial",  Age.CORPORATE, 20000, 200, 1920, 2040, ["Northeast", "The West"],    provides_facility="office",    capacity=8),
    PropertyDefinition("Shopping Center",    "commercial",  Age.CORPORATE, 15000, 160, 1950, 2040, ["Midwest", "The West"],      provides_facility="retail",    capacity=6),
    PropertyDefinition("Industrial Park",    "industrial",  Age.CORPORATE, 12000, 140, 1920, 2030, ["The South", "Midwest"],     provides_facility="factory",   capacity=10),

    # ── Digital Age ──────────────────────────────────────────────────────────
    PropertyDefinition("Luxury Condo Tower", "residential", Age.DIGITAL,   50000, 500, 1980, 2060, ["Pacific", "Northeast"],     provides_facility="",          capacity=0),
    PropertyDefinition("Tech Campus",        "commercial",  Age.DIGITAL,   80000, 700, 1990, 2070, ["Pacific"],                  provides_facility="tech",      capacity=8),
    PropertyDefinition("Mixed-Use Complex",  "commercial",  Age.DIGITAL,   60000, 550, 2000, 2065, ["The West", "Pacific"],      provides_facility="retail",    capacity=6),
    PropertyDefinition("Fulfillment Center", "industrial",  Age.DIGITAL,   40000, 400, 2000, 2060, ["Midwest", "The West"],      provides_facility="logistics", capacity=10),
]
# fmt: on


def get_properties_for_age_and_region(age: Age, region: str) -> List[PropertyDefinition]:
    return [p for p in ALL_PROPERTIES if p.age == age and region in p.regions]
