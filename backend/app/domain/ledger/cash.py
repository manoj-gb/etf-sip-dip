"""Signed cash entries. The books match carry after every post."""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class CashEntry:
    type: str
    amount_paise: int
    balance_after_paise: int
    ref: str
    etf: str | None = None


@dataclass(frozen=True)
class Books:
    entries: tuple[CashEntry, ...]
    carry_paise: int


def books_balance(entries: tuple[CashEntry, ...] | list[CashEntry], carry_paise: int) -> bool:
    quota = sum(entry.amount_paise for entry in entries if entry.type == "QUOTA_ACCRUAL")
    deployed = -sum(entry.amount_paise for entry in entries if entry.type == "DEPLOYMENT")
    refunds = sum(entry.amount_paise for entry in entries if entry.type == "REFUND_UNFILLED")
    charges = -sum(entry.amount_paise for entry in entries if entry.type == "CHARGE")
    adjustments = sum(entry.amount_paise for entry in entries if entry.type in {"ADJUSTMENT", "MONTH_ROLLOVER"})
    return quota - (deployed - refunds) - charges + adjustments == carry_paise


def _post(state: Books, entry_type: str, amount: int, ref: str, carry_delta: int, etf: str | None = None) -> Books:
    balance = (state.entries[-1].balance_after_paise if state.entries else 0) + amount
    entry = CashEntry(entry_type, amount, balance, ref, etf)
    return Books(state.entries + (entry,), state.carry_paise + carry_delta)


def accrue_quota(state: Books, amount: int, ref: str) -> Books:
    return _post(state, "QUOTA_ACCRUAL", amount, ref, amount)


def deploy(state: Books, amount: int, ref: str) -> Books:
    if amount < 0 or amount > state.carry_paise:
        raise ValueError("deployment is outside carry")
    return _post(state, "DEPLOYMENT", -amount, ref, -amount)


def refund(state: Books, amount: int, ref: str) -> Books:
    if amount < 0:
        raise ValueError("refund must be >= 0")
    return _post(state, "REFUND_UNFILLED", amount, ref, amount)


def charge(state: Books, amount: int, ref: str) -> Books:
    """Charges are paid beside the SIP budget, so carry is unchanged and an adjustment balances the books."""
    charged = _post(state, "CHARGE", -amount, ref, 0)
    return _post(charged, "ADJUSTMENT", amount, ref + ":offset", 0)


def rollover(state: Books, ref: str) -> Books:
    if state.carry_paise == 0:
        return state
    amount = state.carry_paise
    return _post(state, "MONTH_ROLLOVER", -amount, ref, -amount)


def replace_ref(state: Books, ref: str, new_ref: str) -> Books:
    entries = tuple(replace(entry, ref=new_ref) if entry.ref == ref else entry for entry in state.entries)
    return Books(entries, state.carry_paise)
