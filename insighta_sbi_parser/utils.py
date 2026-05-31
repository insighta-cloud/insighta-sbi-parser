"""SBI証券パーサー ユーティリティ."""

import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal

JST = timezone(timedelta(hours=9))


def to_jst_iso(dt_str: str) -> str:
    """日付文字列をJST ISO形式に変換."""
    if not dt_str:
        return ""
    for fmt in ("%Y/%m/%d %H:%M", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d"):
        try:
            return datetime.strptime(dt_str, fmt).replace(tzinfo=JST).isoformat()
        except ValueError:
            continue
    return dt_str


def to_decimal(val: str) -> Decimal:
    """文字列をDecimalに変換."""
    if not val or val == "-":
        return Decimal("0")
    return Decimal(val.replace(",", ""))


def load_rate_file(filepath: str) -> list[dict]:
    """為替レートCSVを読み込む。

    CSV形式: date,rate (ヘッダー付き)
    """
    if not filepath:
        return []
    rates: list[dict] = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rates.append({
                "date": row.get("date", "").strip(),
                "rate": Decimal(row["rate"].strip()) if row.get("rate", "").strip() else None,
            })
    return rates


def lookup_rate(rates: list[dict], dt_iso: str, cur: str, base: str) -> Decimal | None:
    """日付に対応する為替レートを検索."""
    if not rates or cur == base:
        return None
    date_str = dt_iso[:10]
    # 完全一致
    for r in rates:
        if r["date"] == date_str and r["rate"]:
            return r["rate"]
    # 直近の過去レート
    best = None
    for r in rates:
        if r["date"] <= date_str and r["rate"]:
            if best is None or r["date"] > best["date"]:
                best = r
    return best["rate"] if best else None
