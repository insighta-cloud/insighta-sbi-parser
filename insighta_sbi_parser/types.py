"""SBI証券パーサー データモデル定義."""

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Trade:
    """約定取引レコード."""

    dt: str
    ticker: str
    qty: int
    acct: str
    price: Decimal
    avg: Decimal
    cur: str
    base: str


@dataclass
class Holding:
    """保有銘柄レコード."""

    ticker: str
    acct: str
    qty: int
    cost: Decimal
    price: Decimal
    pnl: Decimal


@dataclass
class Deposit:
    """入出金レコード."""

    dt: str
    amount: Decimal
    cur: str
    type: str
    ticker: str = ""
    rate: Decimal | None = None


@dataclass
class ParseResult:
    """パース結果."""

    trades: list[Trade] = field(default_factory=list)
    holdings: list[Holding] = field(default_factory=list)
    deposits: list[Deposit] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def merge(self, other: "ParseResult"):
        self.trades.extend(other.trades)
        self.holdings.extend(other.holdings)
        self.deposits.extend(other.deposits)
        self.skipped.extend(other.skipped)
        self.warnings.extend(other.warnings)
