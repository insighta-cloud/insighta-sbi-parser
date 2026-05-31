"""SBI証券 CSVパーサー (約定履歴・国内投信)."""

import re
from decimal import Decimal

import pandas as pd

from .html_parser import EXCHANGE_CURRENCY
from .types import Deposit, ParseResult, Trade
from .utils import lookup_rate, to_jst_iso

_EXCHANGE_MAP = {
    "NASDAQ": "NASDAQ",
    "NYSE ARCA": "NYSE Arca",
    "New York Stock Exchange": "NYSE",
    "NYSE": "NYSE",
}
_TICKER_RE = re.compile(r"(\S+)\s*/\s*(.+)$")


def _parse_meigara(name: str) -> tuple[str, str, str]:
    m = _TICKER_RE.search(name)
    if not m:
        return name, "", "USD"
    ticker = m.group(1)
    exchange_raw = m.group(2).strip()
    exchange = _EXCHANGE_MAP.get(exchange_raw, exchange_raw)
    base = EXCHANGE_CURRENCY.get(exchange, "USD")
    return ticker, exchange, base


def _find_header_row(filepath: str, marker: str, encoding: str = "shift_jis") -> int:
    with open(filepath, "rb") as f:
        raw = f.read()
    text = raw.decode(encoding, errors="ignore")
    for i, line in enumerate(text.splitlines()):
        if marker in line:
            return i
    return 0


def parse_yakujo_csv(filepath: str, rates: list[dict] | None = None) -> ParseResult:
    """約定履歴CSV (Shift_JIS) をパース."""
    result = ParseResult()
    skip = _find_header_row(filepath, "国内約定日,通貨,銘柄名")
    df = pd.read_csv(filepath, encoding="shift_jis", skiprows=skip)
    for _, row in df.iterrows():
        dt_raw = str(row["国内約定日"]).replace("年", "/").replace("月", "/").replace("日", "")
        ticker, exchange, base = _parse_meigara(str(row["銘柄名"]))
        is_buy = row["取引"] == "買付"
        qty = int(row["約定数量"])
        acct = "TT" if row["預り区分"] == "特定" else row["預り区分"]
        price = Decimal(str(row["約定単価"]))
        cur = "USD" if row["通貨"] == "米国ドル" else "JPY"
        settle = Decimal(str(row["受渡金額"]))
        dt_iso = to_jst_iso(dt_raw)
        result.trades.append(Trade(
            dt=dt_iso, ticker=ticker, qty=qty if is_buy else -qty,
            acct=acct, price=price, avg=price, cur=cur, base=base,
        ))
        calc = price * qty
        if cur == "USD":
            fee = (settle - calc) if is_buy else (calc - settle)
        elif rates:
            rate = lookup_rate(rates, dt_iso, cur, base)
            if rate:
                fee = (settle - calc * rate) if is_buy else (calc * rate - settle)
            else:
                result.warnings.append(f"rate未設定: {dt_iso[:10]} {ticker} {cur}")
                continue
        else:
            continue
        if fee > 0:
            result.deposits.append(Deposit(dt=dt_iso, amount=-fee, cur=cur, type="budget", ticker=f"fee:{ticker}"))
    return result


def parse_domestic_fund(filepath: str) -> ParseResult:
    """国内投信約定履歴CSV (Shift_JIS) をパース."""
    result = ParseResult()
    skip = _find_header_row(filepath, "約定日,銘柄", encoding="shift_jis")
    df = pd.read_csv(filepath, encoding="shift_jis", skiprows=skip)
    df = df.dropna(subset=["約定日"])
    for _, row in df.iterrows():
        dt_raw = str(row["約定日"]).strip()
        trade_type = str(row["取引"]).strip() if pd.notna(row.get("取引")) else ""
        settle_str = str(row["受渡金額/決済損益"]).strip().replace(",", "")
        try:
            amount = Decimal(settle_str)
        except Exception:
            continue
        if "買" in trade_type:
            amount = -amount
        elif "売" not in trade_type:
            continue
        meigara = str(row["銘柄"]).strip() if pd.notna(row.get("銘柄")) else ""
        result.deposits.append(Deposit(dt=to_jst_iso(dt_raw), amount=amount, cur="JPY", type="budget", ticker=meigara))
    return result
