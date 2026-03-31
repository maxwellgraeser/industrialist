"""Loan system: borrowing, interest, repayment."""

from __future__ import annotations
from dataclasses import dataclass
from enum import IntEnum
from typing import Dict

from investment_data import Age

# Interest rates by age (annual)
AGE_INTEREST_RATES: Dict[Age, float] = {
    Age.COLONIAL:   0.12,
    Age.INDUSTRIAL: 0.08,
    Age.CORPORATE:  0.06,
    Age.DIGITAL:    0.04,
}

# Max loan as multiplier of total assets
AGE_LOAN_MULTIPLIERS: Dict[Age, float] = {
    Age.COLONIAL:   0.5,
    Age.INDUSTRIAL: 1.0,
    Age.CORPORATE:  1.5,
    Age.DIGITAL:    2.0,
}

LOAN_TERM_MONTHS = 120  # 10 game years


def _amortization_payment(principal: float, annual_rate: float, months: int) -> float:
    """Calculate fixed monthly payment for an amortizing loan."""
    if annual_rate <= 0 or months <= 0:
        return principal / max(1, months)
    r = annual_rate / 12.0
    return principal * (r * (1 + r) ** months) / ((1 + r) ** months - 1)


@dataclass
class Loan:
    id: int
    principal: float
    interest_rate: float
    term_months: int
    remaining_balance: float
    monthly_payment: float
    year_taken: int
    month_taken: int

    def tick_monthly(self) -> float:
        """Apply interest and payment. Returns amount deducted this month."""
        if self.remaining_balance <= 0.01:
            return 0.0
        monthly_interest = self.remaining_balance * (self.interest_rate / 12.0)
        self.remaining_balance += monthly_interest
        payment = min(self.monthly_payment, self.remaining_balance)
        self.remaining_balance = max(0.0, self.remaining_balance - payment)
        return payment

    @property
    def is_paid_off(self) -> bool:
        return self.remaining_balance <= 0.01

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "principal": self.principal,
            "interest_rate": self.interest_rate,
            "term_months": self.term_months,
            "remaining_balance": self.remaining_balance,
            "monthly_payment": self.monthly_payment,
            "year_taken": self.year_taken,
            "month_taken": self.month_taken,
        }

    @staticmethod
    def from_dict(d: dict) -> "Loan":
        return Loan(
            id=d["id"],
            principal=d["principal"],
            interest_rate=d["interest_rate"],
            term_months=d["term_months"],
            remaining_balance=d["remaining_balance"],
            monthly_payment=d["monthly_payment"],
            year_taken=d["year_taken"],
            month_taken=d["month_taken"],
        )


def create_loan(loan_id: int, principal: float, age: Age,
                year: int, month: int) -> Loan:
    rate = AGE_INTEREST_RATES.get(age, 0.08)
    payment = _amortization_payment(principal, rate, LOAN_TERM_MONTHS)
    return Loan(
        id=loan_id,
        principal=principal,
        interest_rate=rate,
        term_months=LOAN_TERM_MONTHS,
        remaining_balance=principal,
        monthly_payment=payment,
        year_taken=year,
        month_taken=month,
    )


def get_max_loan_amount(total_assets: float, current_debt: float, age: Age) -> float:
    multiplier = AGE_LOAN_MULTIPLIERS.get(age, 1.0)
    return max(0.0, total_assets * multiplier - current_debt)
