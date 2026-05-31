"""SBI証券 入出金・為替パーサー."""

import csv
from decimal import Decimal

from .types import Deposit
from .utils import to_jst_iso


def parse_transfer(filepath: str) -> list[Deposit]:
    """入出金振替操作履歴CSV (UTF-8)."""
    deposits: list[Deposit] = []
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "受付日時" in line and "状態" in line:
            header_idx = i
            break
    if header_idx is None:
        return deposits
    data_text = "\n".join(lines[header_idx:])
    for row in csv.DictReader(data_text.splitlines()):
        status = row.get("状態", "").strip()
        if status not in ("完了", "確定"):
            continue
        dt_raw = row.get("受付日時", "").strip()
        kubun = row.get("区分", "").strip()
        in_amt = row.get("入金指示金額", "-").strip()
        out_amt = row.get("出金指示金額", "-").strip()
        if kubun == "入金" and in_amt != "-":
            amount = Decimal(in_amt.replace(",", ""))
        elif kubun == "出金" and out_amt != "-":
            amount = -Decimal(out_amt.replace(",", ""))
        else:
            continue
        deposits.append(Deposit(dt=to_jst_iso(dt_raw), amount=amount, cur="JPY", type="budget"))
    return deposits


def parse_distribution(filepath: str) -> list[Deposit]:
    """配当金CSV (Shift_JIS)."""
    deposits: list[Deposit] = []
    with open(filepath, "r", encoding="shift_jis") as f:
        content = f.read()
    lines = content.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "受渡日" in line and "銘柄名" in line:
            header_idx = i
            break
    if header_idx is None:
        return deposits
    data_text = "\n".join(lines[header_idx:])
    for row in csv.DictReader(data_text.splitlines()):
        product = row.get("商品", "").strip()
        if "米国株式" in product:
            continue
        dt_raw = row.get("受渡日", "").strip()
        name = row.get("銘柄名", "").strip()
        amt_str = row.get("受取額(税引後・円)", "").strip().replace("\n", "").replace(",", "")
        if not dt_raw or not amt_str:
            continue
        try:
            amount = Decimal(amt_str)
        except Exception:
            continue
        ticker = name.split()[-1] if name else ""
        deposits.append(Deposit(dt=to_jst_iso(dt_raw), amount=amount, cur="JPY", type="dividend", ticker=ticker))
    return deposits


def parse_exchange(filepath: str) -> list[Deposit]:
    """為替取引注文履歴CSV (Shift_JIS)."""
    deposits: list[Deposit] = []
    with open(filepath, "rb") as f:
        raw = f.read()
    content = raw.decode("shift_jis", errors="ignore")
    lines = content.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "口座区分" in line and "約定レート" in line:
            header_idx = i
            break
    if header_idx is None:
        return deposits
    data_text = "\n".join(lines[header_idx:])
    currency_map = {"米ドル": "USD", "ユーロ": "EUR", "英ポンド": "GBP", "豪ドル": "AUD"}
    for row in csv.DictReader(data_text.splitlines()):
        status = row.get("注文状況", "").strip()
        if status != "約定済":
            continue
        dt_raw = row.get("約定日時", "").strip().replace("\n", "")
        qty_str = row.get("数量", "0").strip().replace(",", "")
        jpy_str = row.get("受渡金額", "0").strip().replace(",", "")
        rate_str = row.get("約定レート", "").strip()
        currency_ja = row.get("通貨", "").strip()
        order_type = row.get("注文種別", "").strip()
        foreign_cur = currency_map.get(currency_ja, currency_ja)
        try:
            qty = Decimal(qty_str)
            jpy_amount = Decimal(jpy_str)
            rate = Decimal(rate_str) if rate_str else None
        except Exception:
            continue
        dt_iso = to_jst_iso(dt_raw)
        if order_type == "買付":
            deposits.append(Deposit(dt=dt_iso, amount=-jpy_amount, cur="JPY", type="budget", rate=rate))
            deposits.append(Deposit(dt=dt_iso, amount=qty, cur=foreign_cur, type="budget", rate=rate))
        elif order_type == "売付":
            deposits.append(Deposit(dt=dt_iso, amount=-qty, cur=foreign_cur, type="budget", rate=rate))
            deposits.append(Deposit(dt=dt_iso, amount=jpy_amount, cur="JPY", type="budget", rate=rate))
    return deposits


def parse_gaika_nyushukkin(filepath: str) -> list[Deposit]:
    """外貨入出金明細CSV (UTF-8)."""
    deposits: list[Deposit] = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        content = f.read()
    lines = content.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "入出金日" in line and "区分" in line and "入金額" in line:
            header_idx = i
            break
    if header_idx is None:
        return deposits
    data_text = "\n".join(lines[header_idx:])
    for row in csv.DictReader(data_text.splitlines()):
        kubun = row.get("区分", "").strip()
        tekiyou = row.get("摘要", "").strip()
        dt_raw = row.get("入出金日", "").strip()
        if not dt_raw:
            continue
        if kubun in ("分配金", "配当金"):
            amount_str = row.get("入金額", "0").strip().replace(",", "")
            if not amount_str or amount_str == "0":
                continue
            try:
                amount = Decimal(amount_str)
            except Exception:
                continue
            ticker = tekiyou.split()[0] if tekiyou.split() else ""
            deposits.append(Deposit(dt=to_jst_iso(dt_raw), amount=amount, cur="USD", type="dividend", ticker=ticker))
        elif kubun == "-" and ("外貨出金" in tekiyou or "外貨入金" in tekiyou):
            out_str = row.get("出金額", "0").strip().replace(",", "")
            in_str = row.get("入金額", "0").strip().replace(",", "")
            try:
                out_amt = Decimal(out_str) if out_str and out_str != "0" else Decimal(0)
                in_amt = Decimal(in_str) if in_str and in_str != "0" else Decimal(0)
            except Exception:
                continue
            amount = in_amt - out_amt
            if amount == 0:
                continue
            deposits.append(Deposit(dt=to_jst_iso(dt_raw), amount=amount, cur="USD", type="budget"))
    return deposits
