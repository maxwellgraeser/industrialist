"""Investment definitions and catalogue for Industrialist."""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import IntEnum
from typing import List


class Age(IntEnum):
    COLONIAL = 0
    INDUSTRIAL = 1
    CORPORATE = 2
    DIGITAL = 3


AGE_NAMES = {
    Age.COLONIAL: "Colonial Age",
    Age.INDUSTRIAL: "Industrial Age",
    Age.CORPORATE: "Corporate Age",
    Age.DIGITAL: "Digital Age",
}

# Commodity chain pairs: downstream investment → upstream investment it pairs with.
# Owning both in the same city grants a +20% vertical integration bonus to each.
COMMODITY_CHAINS = {
    "Fish Market":           "Fishing Fleet",
    "Tobacco Export House":  "Tobacco Plantation",
    "Timber Yard":           "Sawmill",
    "Fur Exchange":          "Fur Trading Post",
    "Coal Distributor":      "Coal Mine",
    "Grain Exchange":        "Grain Farm",
    "Steel Distributor":     "Steel Mill",
    "Cattle Market":         "Cattle Ranch",
    "Petroleum Exchange":    "Oil Refinery",
    "Auto Dealership":       "Auto Factory",
    "Software Marketplace":  "Tech Startup",
    "Cloud Broker":          "Data Center",
}
COMMODITY_CHAINS_REVERSE = {v: k for k, v in COMMODITY_CHAINS.items()}


@dataclass
class InvestmentDefinition:
    name: str
    sector: str
    age: Age
    cost: float
    base_income: float
    start_year: int
    peak_year: int
    end_year: int
    regions: List[str]  # list of region names where this investment is available
    facility_type: str = ""  # property facility type required (e.g. "dock", "warehouse")

    def get_scaled_cost(self, year: int, city_pop: int, region_name: str) -> float:
        """Dynamic purchase cost scaled by age, region wealth, city population, and time."""
        AGE_MULT = {Age.COLONIAL: 1.0, Age.INDUSTRIAL: 1.5, Age.CORPORATE: 3.0, Age.DIGITAL: 6.0}
        REGION_MULT = {
            "Northeast": 1.2, "The South": 0.8,
            "Midwest": 1.0, "The West": 0.9, "Pacific": 1.1,
        }
        age_m = AGE_MULT.get(self.age, 1.0)
        region_m = REGION_MULT.get(region_name, 1.0)
        pop_factor = max(0.5, min(2.5, math.sqrt(max(1, city_pop) / 5000.0)))
        time_inflation = 1.0 + 0.003 * max(0, year - self.start_year)
        return self.cost * age_m * region_m * pop_factor * time_inflation

    def create_instance(self, city: str) -> "Investment":
        return Investment(
            name=self.name,
            sector=self.sector,
            cost=self.cost,
            base_income=self.base_income,
            start_year=self.start_year,
            peak_year=self.peak_year,
            end_year=self.end_year,
            regions=list(self.regions),
            city=city,
            facility_type=self.facility_type,
        )


@dataclass
class Investment:
    name: str
    sector: str
    cost: float
    base_income: float
    start_year: int
    peak_year: int
    end_year: int
    regions: List[str]
    city: str = ""
    id: int = 0
    price_modifier: float = 1.0
    facility_type: str = ""  # property facility type required for this investment

    def get_income_for_year(self, year: int) -> float:
        if year < self.start_year or year >= self.end_year:
            return 0.0
        if year <= self.peak_year:
            return self.base_income
        progress = (year - self.peak_year) / (self.end_year - self.peak_year)
        return self.base_income * (1.0 - progress)

    def get_monthly_income(self, year: int, demand_multiplier: float = 1.0) -> float:
        income_for_year = self.get_income_for_year(year)
        if income_for_year <= 0.0:
            # Fully declined: just bleed the operating cost
            return -(self.base_income * 0.05 / 12.0)
        # Derive saturation from demand_multiplier (multiplier = 1 - sat^2)
        sat = math.sqrt(max(0.0, 1.0 - demand_multiplier))
        # Quadratic pricing penalty: at sat=0 (competitive) demand collapses fast at high prices;
        # at sat=1 (monopoly) penalty is softer. 100× in a competitive market ≈ operating loss.
        excess = max(0.0, self.price_modifier - 1.0)
        penalty = 1.0 / (1.0 + excess ** 2 * (0.8 - 0.6 * sat))
        gross = (income_for_year / 12.0) * self.price_modifier * demand_multiplier * penalty
        # 5% of current-year income as implicit operating cost (fixed overhead per unit)
        operating_cost = income_for_year * 0.05 / 12.0
        return gross - operating_cost

    def get_sale_price(self, year: int) -> float:
        if year < self.start_year or year >= self.end_year:
            return 0.0
        if year <= self.peak_year:
            fraction = 1.0
        else:
            fraction = (self.end_year - year) / (self.end_year - self.peak_year)
        return self.cost * fraction * 0.75

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "sector": self.sector,
            "cost": self.cost,
            "base_income": self.base_income,
            "start_year": self.start_year,
            "peak_year": self.peak_year,
            "end_year": self.end_year,
            "regions": self.regions,
            "city": self.city,
            "id": self.id,
            "price_modifier": self.price_modifier,
            "facility_type": self.facility_type,
        }

    @staticmethod
    def from_dict(d: dict) -> "Investment":
        # Migrate old saves: single "region" string -> list
        if "region" in d and "regions" not in d:
            d = dict(d)
            d["regions"] = [d.pop("region")]
        if "regions" not in d:
            d = dict(d)
            d["regions"] = []
        if "city" not in d:
            d = dict(d)
            d["city"] = ""
        return Investment(
            name=d["name"],
            sector=d["sector"],
            cost=d["cost"],
            base_income=d["base_income"],
            start_year=d["start_year"],
            peak_year=d["peak_year"],
            end_year=d["end_year"],
            regions=d["regions"],
            city=d["city"],
            id=d.get("id", 0),
            price_modifier=d.get("price_modifier", 1.0),
            facility_type=d.get("facility_type", ""),
        )


# fmt: off
ALL_INVESTMENTS = [
    # ── Colonial Age (1700–1782) ─────────────────────────────────────────────
    InvestmentDefinition("Merchant Warehouse",   "Trade",          Age.COLONIAL,    500,    16, 1700, 1750, 1820, ["Northeast"],                  facility_type="warehouse"),
    InvestmentDefinition("Fishing Fleet",        "Extraction",     Age.COLONIAL,    400,    12, 1700, 1740, 1800, ["Northeast"],                  facility_type="dock"),
    InvestmentDefinition("Shipyard",             "Manufacturing",  Age.COLONIAL,   1200,    36, 1700, 1780, 1860, ["Northeast"],                  facility_type="dock"),
    InvestmentDefinition("Tobacco Plantation",   "Extraction",     Age.COLONIAL,    800,    28, 1700, 1760, 1870, ["The South"],                  facility_type="plantation"),
    InvestmentDefinition("Sawmill",              "Extraction",     Age.COLONIAL,    600,    20, 1700, 1760, 1880, ["The South"],                  facility_type="factory"),
    InvestmentDefinition("Fur Trading Post",     "Trade",          Age.COLONIAL,    300,    10, 1700, 1730, 1790, ["Midwest"],                    facility_type="warehouse"),
    InvestmentDefinition("Gristmill",            "Manufacturing",  Age.COLONIAL,    450,    14, 1700, 1750, 1830, ["Midwest"],                    facility_type="factory"),
    InvestmentDefinition("Indigo Farm",          "Extraction",     Age.COLONIAL,    350,    11, 1700, 1750, 1800, ["The South"],                  facility_type="plantation"),

    # Colonial Trade (downstream commodity chain investments)
    InvestmentDefinition("Fish Market",          "Trade",          Age.COLONIAL,    300,     9, 1700, 1750, 1820, ["Northeast"],                  facility_type="retail"),
    InvestmentDefinition("Tobacco Export House", "Trade",          Age.COLONIAL,    600,    22, 1700, 1760, 1870, ["The South"],                  facility_type="retail"),
    InvestmentDefinition("Timber Yard",          "Trade",          Age.COLONIAL,    450,    15, 1700, 1760, 1880, ["The South"],                  facility_type="warehouse"),
    InvestmentDefinition("Fur Exchange",         "Trade",          Age.COLONIAL,    250,     8, 1700, 1730, 1790, ["Midwest"],                    facility_type="warehouse"),

    # ── Industrial Age (1783–1899) ───────────────────────────────────────────
    InvestmentDefinition("Textile Mill",         "Manufacturing",  Age.INDUSTRIAL,  2500,    84, 1783, 1850, 1930, ["Northeast"],                  facility_type="factory"),
    InvestmentDefinition("Iron Works",           "Manufacturing",  Age.INDUSTRIAL,  3000,   110, 1800, 1860, 1930, ["Northeast"],                  facility_type="factory"),
    InvestmentDefinition("Coal Mine",            "Extraction",     Age.INDUSTRIAL,  2000,    80, 1783, 1870, 1950, ["Midwest"],                    facility_type="factory"),
    InvestmentDefinition("Railroad Company",     "Transportation", Age.INDUSTRIAL,  5000,   180, 1830, 1880, 1960, ["Midwest"],                    facility_type="transit"),
    InvestmentDefinition("Cattle Ranch",         "Extraction",     Age.INDUSTRIAL,  1500,    56, 1800, 1880, 1940, ["The West"],                   facility_type=""),
    InvestmentDefinition("Grain Farm",           "Extraction",     Age.INDUSTRIAL,  1200,    44, 1800, 1870, 1950, ["Midwest"],                    facility_type=""),
    InvestmentDefinition("Steel Mill",           "Manufacturing",  Age.INDUSTRIAL,  8000,   280, 1870, 1920, 1975, ["Midwest"],                    facility_type="factory"),
    InvestmentDefinition("Oil Well",             "Extraction",     Age.INDUSTRIAL,  4000,   150, 1860, 1920, 2000, ["The South"],                  facility_type=""),
    InvestmentDefinition("Lumber Company",       "Extraction",     Age.INDUSTRIAL,  1800,    68, 1800, 1870, 1940, ["Pacific"],                    facility_type="factory"),
    InvestmentDefinition("Canal Company",        "Transportation", Age.INDUSTRIAL,  2200,    60, 1783, 1820, 1870, ["Northeast"],                  facility_type="transit"),

    # Industrial Trade (downstream commodity chain investments)
    InvestmentDefinition("Coal Distributor",     "Trade",          Age.INDUSTRIAL,  1500,    55, 1783, 1870, 1950, ["Midwest"],                    facility_type="warehouse"),
    InvestmentDefinition("Grain Exchange",       "Trade",          Age.INDUSTRIAL,  1000,    36, 1800, 1870, 1950, ["Midwest"],                    facility_type="warehouse"),
    InvestmentDefinition("Steel Distributor",    "Trade",          Age.INDUSTRIAL,  6000,   200, 1870, 1920, 1975, ["Midwest"],                    facility_type="warehouse"),
    InvestmentDefinition("Cattle Market",        "Trade",          Age.INDUSTRIAL,  1200,    42, 1800, 1880, 1940, ["The West"],                   facility_type="warehouse"),

    # ── Corporate Age (1900–1979) ────────────────────────────────────────────
    InvestmentDefinition("Auto Factory",         "Manufacturing",  Age.CORPORATE,  15000,   560, 1900, 1960, 2010, ["Midwest"],                    facility_type="factory"),
    InvestmentDefinition("Oil Refinery",         "Extraction",     Age.CORPORATE,  20000,   700, 1900, 1970, 2030, ["The South"],                  facility_type=""),
    InvestmentDefinition("Commercial Bank",      "Finance",        Age.CORPORATE,  10000,   400, 1900, 1960, 2040, ["Northeast"],                  facility_type="office"),
    InvestmentDefinition("Insurance Firm",       "Finance",        Age.CORPORATE,   8000,   320, 1900, 1960, 2050, ["Northeast"],                  facility_type="office"),
    InvestmentDefinition("Chemical Plant",       "Manufacturing",  Age.CORPORATE,  12000,   440, 1920, 1965, 2020, ["The South"],                  facility_type="factory"),
    InvestmentDefinition("Trucking Company",     "Transportation", Age.CORPORATE,   9000,   340, 1920, 1970, 2030, ["Midwest"],                    facility_type="transit"),
    InvestmentDefinition("Airline Company",      "Transportation", Age.CORPORATE,  25000,   800, 1950, 1980, 2035, ["The West"],                   facility_type="transit"),
    InvestmentDefinition("Uranium Mine",         "Extraction",     Age.CORPORATE,  18000,   600, 1940, 1970, 2010, ["The West"],                   facility_type=""),
    InvestmentDefinition("Consumer Goods Co.",   "Manufacturing",  Age.CORPORATE,  11000,   420, 1920, 1970, 2030, ["Northeast"],                  facility_type="factory"),

    # Corporate Trade (downstream commodity chain investments)
    InvestmentDefinition("Petroleum Exchange",   "Trade",          Age.CORPORATE,  15000,   500, 1900, 1970, 2030, ["The South"],                  facility_type="retail"),
    InvestmentDefinition("Auto Dealership",      "Trade",          Age.CORPORATE,  12000,   420, 1920, 1970, 2030, ["Midwest"],                    facility_type="retail"),

    # ── Digital Age (1980–present) ───────────────────────────────────────────
    InvestmentDefinition("Tech Startup",         "Manufacturing",  Age.DIGITAL,    50000,  1600, 1980, 2010, 2060, ["Pacific"],                    facility_type="tech"),
    InvestmentDefinition("Logistics Network",    "Transportation", Age.DIGITAL,    40000,  1300, 1985, 2010, 2060, ["Midwest"],                    facility_type="logistics"),
    InvestmentDefinition("Investment Fund",      "Finance",        Age.DIGITAL,    30000,  1100, 1980, 2010, 2060, ["Northeast"],                  facility_type="office"),
    InvestmentDefinition("Data Center",          "Manufacturing",  Age.DIGITAL,    60000,  1800, 1995, 2015, 2065, ["Pacific"],                    facility_type="tech"),
    InvestmentDefinition("Streaming Service",    "Trade",          Age.DIGITAL,    45000,  1400, 2000, 2020, 2060, ["Pacific"],                    facility_type="retail"),
    InvestmentDefinition("E-Commerce Platform",  "Trade",          Age.DIGITAL,    55000,  1700, 1995, 2020, 2065, ["The West"],                   facility_type="retail"),
    InvestmentDefinition("Venture Capital Firm", "Finance",        Age.DIGITAL,    35000,  1200, 1980, 2015, 2065, ["Pacific"],                    facility_type="office"),
    InvestmentDefinition("Renewable Energy Co.", "Extraction",     Age.DIGITAL,    42000,  1360, 2000, 2025, 2070, ["The West"],                   facility_type="tech"),

    # Digital Trade (downstream commodity chain investments)
    InvestmentDefinition("Software Marketplace", "Trade",          Age.DIGITAL,    40000,  1300, 1990, 2015, 2065, ["Pacific"],                    facility_type="retail"),
    InvestmentDefinition("Cloud Broker",         "Trade",          Age.DIGITAL,    50000,  1550, 2000, 2020, 2065, ["Pacific"],                    facility_type="retail"),
]
# fmt: on


def get_for_age_and_region(age: Age, region: str) -> List[InvestmentDefinition]:
    return [i for i in ALL_INVESTMENTS if i.age == age and region in i.regions]
