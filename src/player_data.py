"""Player state: money, investments, loans, income."""

from __future__ import annotations
from typing import List, TYPE_CHECKING

from investment_data import Investment, COMMODITY_CHAINS, COMMODITY_CHAINS_REVERSE
from loan_data import Loan, create_loan, get_max_loan_amount
from real_estate_data import Property

if TYPE_CHECKING:
    from investment_data import Age
    from market import MarketManager
    from world_data import Region

STARTING_MONEY = 2000.0


def _get_city_population(city_name: str, region_name: str,
                          regions: List["Region"], year: int,
                          player_data: "PlayerData" = None) -> int:
    """Look up a city's population at the given year. Returns 1000 if not found."""
    bonus = player_data.get_jobs_in_city(city_name) if player_data else 0
    for region in regions:
        if region.name == region_name:
            for city in region.cities:
                if city.name == city_name:
                    return city.population_at(year, bonus)
    return 1000


class PlayerData:
    def __init__(self):
        self.reset()

    def reset(self):
        self.money: float = STARTING_MONEY
        self.investments: List[Investment] = []
        self.properties: List[Property] = []
        self.loans: List[Loan] = []
        self.starting_region: str = ""
        self.starting_city: str = ""
        self._next_investment_id: int = 1
        self._next_property_id: int = 1
        self._next_loan_id: int = 1

    def can_afford(self, cost: float) -> bool:
        return self.money >= cost

    def spend_money(self, amount: float):
        self.money -= amount

    def add_money(self, amount: float):
        self.money += amount

    def add_investment(self, investment: Investment):
        investment.id = self._next_investment_id
        self._next_investment_id += 1
        self.investments.append(investment)

    def remove_investment(self, inv_id: int):
        for i, inv in enumerate(self.investments):
            if inv.id == inv_id:
                return self.investments.pop(i)
        return None

    def get_investments_in_city(self, city_name: str) -> List[Investment]:
        return [inv for inv in self.investments if inv.city == city_name]

    # --- Properties ---

    def add_property(self, prop: Property):
        prop.id = self._next_property_id
        self._next_property_id += 1
        self.properties.append(prop)

    def remove_property(self, prop_id: int):
        for i, p in enumerate(self.properties):
            if p.id == prop_id:
                return self.properties.pop(i)
        return None

    def get_properties_in_city(self, city_name: str) -> List[Property]:
        return [p for p in self.properties if p.city == city_name]

    def get_jobs_in_city(self, city_name: str) -> int:
        """Player-generated jobs: 1 per $200 invested + 1 per $300 in property."""
        jobs = 0
        for inv in self.investments:
            if inv.city == city_name:
                jobs += int(inv.cost / 200)
        for prop in self.properties:
            if prop.city == city_name:
                jobs += int(prop.cost / 300)
        return jobs

    # --- Facility helpers ---

    def get_facility_slots_used(self, city: str, facility_type: str) -> int:
        """Count investments in city that require this facility_type."""
        return sum(1 for inv in self.investments
                   if inv.city == city and inv.facility_type == facility_type)

    def get_facility_capacity(self, city: str, facility_type: str) -> int:
        """Total property slots of this facility_type owned in city."""
        return sum(p.capacity for p in self.properties
                   if p.city == city and p.provides_facility == facility_type)

    def get_vertical_integration_bonus(self, inv: Investment) -> float:
        """Return 1.20 if the commodity chain partner is owned in the same city, else 1.0."""
        partner_name = COMMODITY_CHAINS.get(inv.name) or COMMODITY_CHAINS_REVERSE.get(inv.name)
        if not partner_name:
            return 1.0
        for other in self.investments:
            if other.name == partner_name and other.city == inv.city:
                return 1.20
        return 1.0

    def get_monthly_facility_rent_penalty(self, year: int) -> float:
        """12% of annual income / 12 for each investment lacking facility coverage.

        Counts slots used vs capacity per (city, facility_type). The last N investments
        (by insertion order) without coverage pay the renting penalty.
        """
        # Build maps of used counts and total capacity per (city, facility_type)
        city_ft_used: dict = {}
        city_ft_cap: dict = {}
        for inv in self.investments:
            if not inv.facility_type:
                continue
            key = (inv.city, inv.facility_type)
            city_ft_used[key] = city_ft_used.get(key, 0) + 1
        for prop in self.properties:
            if not prop.provides_facility or prop.capacity == 0:
                continue
            key = (prop.city, prop.provides_facility)
            city_ft_cap[key] = city_ft_cap.get(key, 0) + prop.capacity

        penalty = 0.0
        for key, used in city_ft_used.items():
            cap = city_ft_cap.get(key, 0)
            uncovered = max(0, used - cap)
            if uncovered > 0:
                city, ft = key
                matching = [inv for inv in self.investments
                            if inv.city == city and inv.facility_type == ft]
                for inv in matching[-uncovered:]:
                    annual = inv.get_income_for_year(year)
                    penalty += annual * 0.12 / 12.0
        return penalty

    def get_total_monthly_property_income(self, year: int, regions: List["Region"]) -> float:
        """Property rent income, accounting for facility slot usage by player investments."""
        # Build facility usage and capacity maps across whole portfolio
        city_ft_used: dict = {}
        city_ft_cap: dict = {}
        for inv in self.investments:
            if inv.facility_type:
                key = (inv.city, inv.facility_type)
                city_ft_used[key] = city_ft_used.get(key, 0) + 1
        for prop in self.properties:
            if prop.provides_facility and prop.capacity > 0:
                key = (prop.city, prop.provides_facility)
                city_ft_cap[key] = city_ft_cap.get(key, 0) + prop.capacity

        total = 0.0
        for prop in self.properties:
            pop = _get_city_population(prop.city, prop.region, regions, year, self)
            if prop.provides_facility and prop.capacity > 0:
                key = (prop.city, prop.provides_facility)
                used = city_ft_used.get(key, 0)
                cap = city_ft_cap.get(key, 0)
                fraction = min(1.0, used / cap) if cap > 0 else 0.0
            else:
                fraction = 0.0
            total += prop.get_monthly_rent(year, pop, fraction)
        return total

    # --- Loans ---

    def take_loan(self, principal: float, age: "Age", year: int, month: int) -> Loan:
        loan = create_loan(self._next_loan_id, principal, age, year, month)
        self._next_loan_id += 1
        self.loans.append(loan)
        self.money += principal
        return loan

    def pay_off_loan(self, loan_id: int) -> bool:
        for loan in self.loans:
            if loan.id == loan_id and not loan.is_paid_off:
                if self.money >= loan.remaining_balance:
                    self.money -= loan.remaining_balance
                    loan.remaining_balance = 0.0
                    return True
        return False

    def get_total_debt(self) -> float:
        return sum(l.remaining_balance for l in self.loans)

    def get_total_monthly_loan_payments(self) -> float:
        return sum(l.monthly_payment for l in self.loans if not l.is_paid_off)

    def get_max_borrowable(self, age: "Age", year: int, regions: List["Region"],
                           market_manager: "MarketManager") -> float:
        total_assets = self.money
        for inv in self.investments:
            total_assets += inv.get_sale_price(year)
        for prop in self.properties:
            pop = _get_city_population(prop.city, prop.region, regions, year, self)
            total_assets += prop.get_sale_price(year, pop)
        return get_max_loan_amount(total_assets, self.get_total_debt(), age)

    def get_total_monthly_income(self, year: int, regions: List["Region"],
                                  market_manager: "MarketManager") -> float:
        total = 0.0
        for inv in self.investments:
            region_name = inv.regions[0] if inv.regions else self.starting_region
            city_name = inv.city if inv.city else self.starting_city
            pop = _get_city_population(city_name, region_name, regions, year, self)
            multiplier = market_manager.get_multiplier(region_name, city_name, pop, inv.sector)
            base = inv.get_monthly_income(year, multiplier)
            total += base * self.get_vertical_integration_bonus(inv)
        return total

    def get_projected_annual_income(self, year: int, regions: List["Region"],
                                     market_manager: "MarketManager") -> float:
        gross = self.get_total_monthly_income(year, regions, market_manager) * 12.0
        gross += self.get_total_monthly_property_income(year, regions) * 12.0
        expenses = self.get_total_monthly_loan_payments() * 12.0
        expenses += self.get_monthly_facility_rent_penalty(year) * 12.0
        return gross - expenses

    def _tick_npc_competition(self, year: int, regions: List["Region"],
                              market_manager: "MarketManager"):
        """Update NPC competition state once per monthly tick (before income calc)."""
        city_sector_prices: dict = {}
        for inv in self.investments:
            region_name = inv.regions[0] if inv.regions else self.starting_region
            city_name = inv.city if inv.city else self.starting_city
            key = (city_name, region_name, inv.sector)
            city_sector_prices.setdefault(key, []).append(inv.price_modifier)
        for (city_name, region_name, sector), prices in city_sector_prices.items():
            avg_pm = sum(prices) / len(prices)
            pop = _get_city_population(city_name, region_name, regions, year, self)
            market_manager.tick_npc_competition(region_name, city_name, pop, sector, avg_pm)

    def tick_monthly(self, year: int, regions: List["Region"],
                     market_manager: "MarketManager") -> bool:
        """Process monthly income and expenses. Returns True if bankrupt."""
        self._tick_npc_competition(year, regions, market_manager)
        income = self.get_total_monthly_income(year, regions, market_manager)
        income += self.get_total_monthly_property_income(year, regions)
        income -= self.get_monthly_facility_rent_penalty(year)
        expenses = 0.0
        for loan in self.loans:
            expenses += loan.tick_monthly()
        self.loans = [l for l in self.loans if not l.is_paid_off]
        self.money += income - expenses
        return self.money <= 0
