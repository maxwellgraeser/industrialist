"""World data: regions and cities with historical populations."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class City:
    name: str
    state: str          # e.g. "MA" — shown as "Boston, MA"
    region_name: str
    base_population: int   # population at founding_year (or 1700 if founded earlier)
    founding_year: int     # year the city was settled; clamp to 1700 for display
    growth_rate: float     # annual compound growth, e.g. 0.022 = 2.2%/yr
    unlocked: bool = False

    def population_at(self, year: int, bonus_jobs: int = 0) -> int:
        """Compound population growth from founding_year to year, plus player-generated jobs."""
        if year < self.founding_year:
            return 0
        years_elapsed = year - self.founding_year
        base = int(self.base_population * ((1.0 + self.growth_rate) ** years_elapsed))
        return base + bonus_jobs

    @property
    def display_name(self) -> str:
        return f"{self.name}, {self.state}"


@dataclass
class Region:
    name: str
    cities: List[City]
    unlocked: bool
    unlock_year: Optional[int]  # None = can be chosen as starting region
    color_key: str              # matches colors.REGION_COLORS key


# ---------------------------------------------------------------------------
# City definitions
# ---------------------------------------------------------------------------

_NE_CITIES = [
    City("New York City", "NY", "Northeast",  4937, 1700, 0.030),
    City("Boston",        "MA", "Northeast",  7000, 1700, 0.022),
    City("Philadelphia",  "PA", "Northeast",  4400, 1700, 0.026),
    City("Baltimore",     "MD", "Northeast",   300, 1700, 0.030),
    City("Providence",    "RI", "Northeast",  1500, 1700, 0.020),
    City("Hartford",      "CT", "Northeast",  1500, 1700, 0.017),
    City("Washington",    "DC", "Northeast",  3000, 1790, 0.028),
]

_SOUTH_CITIES = [
    City("Charleston",    "SC", "The South",  3500, 1700, 0.024),
    City("Richmond",      "VA", "The South",   400, 1700, 0.025),
    City("New Orleans",   "LA", "The South",  1500, 1718, 0.028),
    City("Savannah",      "GA", "The South",  1000, 1733, 0.022),
    City("Nashville",     "TN", "The South",   500, 1779, 0.032),
    City("Charlotte",     "NC", "The South",   200, 1768, 0.038),
    City("Memphis",       "TN", "The South",   500, 1819, 0.035),
    City("Atlanta",       "GA", "The South",   500, 1837, 0.050),
]

_MIDWEST_CITIES = [
    City("Detroit",       "MI", "Midwest",    500, 1701, 0.032),
    City("St. Louis",     "MO", "Midwest",   1000, 1764, 0.030),
    City("Cincinnati",    "OH", "Midwest",    800, 1788, 0.035),
    City("Cleveland",     "OH", "Midwest",    500, 1796, 0.033),
    City("Indianapolis",  "IN", "Midwest",    500, 1821, 0.034),
    City("Kansas City",   "MO", "Midwest",   1000, 1838, 0.038),
    City("Chicago",       "IL", "Midwest",   4000, 1833, 0.045),
    City("Minneapolis",   "MN", "Midwest",    500, 1849, 0.040),
]

_WEST_CITIES = [
    City("San Antonio",   "TX", "The West",   500, 1718, 0.038),
    City("Houston",       "TX", "The West",   500, 1837, 0.055),
    City("Dallas",        "TX", "The West",   500, 1841, 0.050),
    City("Denver",        "CO", "The West",   500, 1858, 0.042),
    City("Phoenix",       "AZ", "The West",   200, 1867, 0.060),
    City("Oklahoma City", "OK", "The West",   200, 1889, 0.045),
]

_PACIFIC_CITIES = [
    City("San Diego",     "CA", "Pacific",    300, 1769, 0.048),
    City("Los Angeles",   "CA", "Pacific",    300, 1781, 0.060),
    City("San Francisco", "CA", "Pacific",   1000, 1776, 0.055),
    City("Portland",      "OR", "Pacific",    500, 1845, 0.038),
    City("Sacramento",    "CA", "Pacific",    500, 1848, 0.040),
    City("Seattle",       "WA", "Pacific",    200, 1851, 0.045),
    City("Las Vegas",     "NV", "Pacific",    100, 1905, 0.065),
]

# ---------------------------------------------------------------------------
# Region definitions — unlock_year=None means eligible as starting region
# ---------------------------------------------------------------------------

ALL_REGIONS: List[Region] = [
    Region("Northeast", _NE_CITIES,     unlocked=False, unlock_year=None,  color_key="Northeast"),
    Region("The South", _SOUTH_CITIES,  unlocked=False, unlock_year=None,  color_key="The South"),
    Region("Midwest",   _MIDWEST_CITIES, unlocked=False, unlock_year=1833, color_key="Midwest"),
    Region("The West",  _WEST_CITIES,   unlocked=False, unlock_year=1845,  color_key="The West"),
    Region("Pacific",   _PACIFIC_CITIES, unlocked=False, unlock_year=1869, color_key="Pacific"),
]


def get_region(regions: List[Region], name: str) -> Optional[Region]:
    for r in regions:
        if r.name == name:
            return r
    return None


def get_city(regions: List[Region], region_name: str, city_name: str) -> Optional[City]:
    region = get_region(regions, region_name)
    if region:
        for c in region.cities:
            if c.name == city_name:
                return c
    return None


def tick_unlocks(year: int, regions: List[Region], transport_routes=None) -> List[str]:
    """Unlock regions and cities based on year (and transport routes). Returns list of newly-unlocked names."""
    newly_unlocked = []

    # Transport-triggered region unlocks: if a route connects to a locked region, unlock it
    if transport_routes:
        unlocked_region_names = {r.name for r in regions if r.unlocked}
        for route in transport_routes:
            for rname in (route.origin_region, route.dest_region):
                if rname not in unlocked_region_names:
                    for region in regions:
                        if region.name == rname and not region.unlocked:
                            region.unlocked = True
                            newly_unlocked.append(region.name)
                            unlocked_region_names.add(rname)

    for region in regions:
        if not region.unlocked and region.unlock_year and year >= region.unlock_year:
            region.unlocked = True
            newly_unlocked.append(region.name)
        if region.unlocked:
            for city in region.cities:
                if not city.unlocked and year >= city.founding_year:
                    city.unlocked = True
                    newly_unlocked.append(f"{city.name}, {region.name}")
    return newly_unlocked
