"""Investment definitions and catalogue for Industrialist."""

from __future__ import annotations
from dataclasses import dataclass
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
    region: str

    def create_instance(self) -> "Investment":
        return Investment(
            name=self.name,
            sector=self.sector,
            cost=self.cost,
            base_income=self.base_income,
            start_year=self.start_year,
            peak_year=self.peak_year,
            end_year=self.end_year,
            region=self.region,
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
    region: str

    def get_income_for_year(self, year: int) -> float:
        if year < self.start_year or year >= self.end_year:
            return 0.0
        if year <= self.peak_year:
            return self.base_income
        progress = (year - self.peak_year) / (self.end_year - self.peak_year)
        return self.base_income * (1.0 - progress)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "sector": self.sector,
            "cost": self.cost,
            "base_income": self.base_income,
            "start_year": self.start_year,
            "peak_year": self.peak_year,
            "end_year": self.end_year,
            "region": self.region,
        }

    @staticmethod
    def from_dict(d: dict) -> "Investment":
        return Investment(**d)


# fmt: off
ALL_INVESTMENTS = [
    # Colonial Age (1700-1782)
    InvestmentDefinition("Merchant Warehouse",   "Trade",          Age.COLONIAL,    500,    80, 1700, 1750, 1820, "Northeast"),
    InvestmentDefinition("Fishing Fleet",        "Extraction",     Age.COLONIAL,    400,    60, 1700, 1740, 1800, "Northeast"),
    InvestmentDefinition("Shipyard",             "Manufacturing",  Age.COLONIAL,   1200,   180, 1700, 1780, 1860, "Northeast"),
    InvestmentDefinition("Tobacco Plantation",   "Extraction",     Age.COLONIAL,    800,   140, 1700, 1760, 1870, "South"),
    InvestmentDefinition("Sawmill",              "Extraction",     Age.COLONIAL,    600,   100, 1700, 1760, 1880, "South"),
    InvestmentDefinition("Fur Trading Post",     "Trade",          Age.COLONIAL,    300,    50, 1700, 1730, 1790, "Midwest"),
    InvestmentDefinition("Gristmill",            "Manufacturing",  Age.COLONIAL,    450,    70, 1700, 1750, 1830, "Midwest"),
    InvestmentDefinition("Indigo Farm",          "Extraction",     Age.COLONIAL,    350,    55, 1700, 1750, 1800, "South"),

    # Industrial Age (1783-1899)
    InvestmentDefinition("Textile Mill",         "Manufacturing",  Age.INDUSTRIAL,  2500,   420, 1783, 1850, 1930, "Northeast"),
    InvestmentDefinition("Iron Works",           "Manufacturing",  Age.INDUSTRIAL,  3000,   550, 1800, 1860, 1930, "Northeast"),
    InvestmentDefinition("Coal Mine",            "Extraction",     Age.INDUSTRIAL,  2000,   400, 1783, 1870, 1950, "Midwest"),
    InvestmentDefinition("Railroad Company",     "Transportation", Age.INDUSTRIAL,  5000,   900, 1830, 1880, 1960, "Midwest"),
    InvestmentDefinition("Cattle Ranch",         "Extraction",     Age.INDUSTRIAL,  1500,   280, 1800, 1880, 1940, "West"),
    InvestmentDefinition("Grain Farm",           "Extraction",     Age.INDUSTRIAL,  1200,   220, 1800, 1870, 1950, "Midwest"),
    InvestmentDefinition("Steel Mill",           "Manufacturing",  Age.INDUSTRIAL,  8000,  1400, 1870, 1920, 1975, "Midwest"),
    InvestmentDefinition("Oil Well",             "Extraction",     Age.INDUSTRIAL,  4000,   750, 1860, 1920, 2000, "South"),
    InvestmentDefinition("Lumber Company",       "Extraction",     Age.INDUSTRIAL,  1800,   340, 1800, 1870, 1940, "Pacific"),
    InvestmentDefinition("Canal Company",        "Transportation", Age.INDUSTRIAL,  2200,   300, 1783, 1820, 1870, "Northeast"),

    # Corporate Age (1900-1979)
    InvestmentDefinition("Auto Factory",         "Manufacturing",  Age.CORPORATE,  15000,  2800, 1900, 1960, 2010, "Midwest"),
    InvestmentDefinition("Oil Refinery",         "Extraction",     Age.CORPORATE,  20000,  3500, 1900, 1970, 2030, "South"),
    InvestmentDefinition("Commercial Bank",      "Finance",        Age.CORPORATE,  10000,  2000, 1900, 1960, 2040, "Northeast"),
    InvestmentDefinition("Insurance Firm",       "Finance",        Age.CORPORATE,   8000,  1600, 1900, 1960, 2050, "Northeast"),
    InvestmentDefinition("Chemical Plant",       "Manufacturing",  Age.CORPORATE,  12000,  2200, 1920, 1965, 2020, "South"),
    InvestmentDefinition("Trucking Company",     "Transportation", Age.CORPORATE,   9000,  1700, 1920, 1970, 2030, "Midwest"),
    InvestmentDefinition("Airline Company",      "Transportation", Age.CORPORATE,  25000,  4000, 1950, 1980, 2035, "West"),
    InvestmentDefinition("Uranium Mine",         "Extraction",     Age.CORPORATE,  18000,  3000, 1940, 1970, 2010, "West"),
    InvestmentDefinition("Consumer Goods Co.",   "Manufacturing",  Age.CORPORATE,  11000,  2100, 1920, 1970, 2030, "Northeast"),

    # Digital Age (1980-present)
    InvestmentDefinition("Tech Startup",         "Manufacturing",  Age.DIGITAL,    50000,  8000, 1980, 2010, 2060, "Pacific"),
    InvestmentDefinition("Logistics Network",    "Transportation", Age.DIGITAL,    40000,  6500, 1985, 2010, 2060, "Midwest"),
    InvestmentDefinition("Investment Fund",      "Finance",        Age.DIGITAL,    30000,  5500, 1980, 2010, 2060, "Northeast"),
    InvestmentDefinition("Data Center",          "Manufacturing",  Age.DIGITAL,    60000,  9000, 1995, 2015, 2065, "Pacific"),
    InvestmentDefinition("Streaming Service",    "Trade",          Age.DIGITAL,    45000,  7000, 2000, 2020, 2060, "Pacific"),
    InvestmentDefinition("E-Commerce Platform",  "Trade",          Age.DIGITAL,    55000,  8500, 1995, 2020, 2065, "West"),
    InvestmentDefinition("Venture Capital Firm", "Finance",        Age.DIGITAL,    35000,  6000, 1980, 2015, 2065, "Pacific"),
    InvestmentDefinition("Renewable Energy Co.", "Extraction",     Age.DIGITAL,    42000,  6800, 2000, 2025, 2070, "West"),
]
# fmt: on


def get_for_age_and_region(age: Age, region: str) -> List[InvestmentDefinition]:
    return [i for i in ALL_INVESTMENTS if i.age == age and i.region == region]
