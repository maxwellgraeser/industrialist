"""Player state: money, investments, income."""

from __future__ import annotations
from typing import List
from investment_data import Investment

STARTING_MONEY = 2000.0


class PlayerData:
    def __init__(self):
        self.reset()

    def reset(self):
        self.money: float = STARTING_MONEY
        self.investments: List[Investment] = []

    def can_afford(self, cost: float) -> bool:
        return self.money >= cost

    def spend_money(self, amount: float):
        self.money -= amount

    def add_money(self, amount: float):
        self.money += amount

    def add_investment(self, investment: Investment):
        self.investments.append(investment)

    def get_total_annual_income(self, year: int) -> float:
        return sum(inv.get_income_for_year(year) for inv in self.investments)

    def tick(self, year: int) -> bool:
        """Process annual income. Returns True if bankrupt."""
        income = self.get_total_annual_income(year)
        self.money += income
        return self.money <= 0
