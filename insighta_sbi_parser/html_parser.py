"""SBI証券 HTMLパーサー (注文履歴・保有銘柄)."""

from bs4 import BeautifulSoup

from .types import Holding, Trade
from .utils import to_decimal, to_jst_iso

EXCHANGE_CURRENCY = {
    "NYSE": "USD", "NASDAQ": "USD", "NYSE Arca": "USD", "NYSE American": "USD",
    "KOSPI": "KRW", "KOSDAQ": "KRW",
    "TSE": "JPY",
}


def _text(el, selector: str) -> str:
    found = el.select_one(selector)
    return found.text.strip() if found else ""


def _attr(el, selector: str, attr: str) -> str:
    found = el.select_one(selector)
    return found[attr] if found else ""


def _label_text(el) -> str:
    label = el.select_one("label") if el else None
    if not label:
        return ""
    return label.text.strip().replace(" USD", "").replace(" JPY", "")


def parse_history_html(filepath: str) -> tuple[list[Trade], list[str]]:
    """注文履歴HTMLをパースし、約定済み取引リストとスキップ理由を返す."""
    with open(filepath, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    trades, skipped = [], []
    for row in soup.select("li.table-row"):
        status = _text(row, ".sticker")
        dt_raw = _text(row, '[data-label="国内注文日時："]')
        ticker = _attr(row, "[data-security-code]", "data-security-code")
        trade_type = _text(row, '[data-label="取引"]')
        is_buy = "買" in trade_type
        acct_raw = _text(row, '[data-label="預り"]')
        acct = "TT" if acct_raw == "特定" else acct_raw
        qty_str = _text(row, '[data-label="数量(未約定数量)"] label')
        avg_str = _text(row, '[data-label="平均約定単価"] label')
        price_str = _text(row, '[data-label="現在値"] label')
        payment = _text(row, '[data-label="決済方法"]')
        cur = "USD" if payment == "外貨" else "JPY"
        qty_signed = qty_str if is_buy else f"-{qty_str}"

        if status != "完了":
            skipped.append(f"[{status}] {dt_raw} {ticker} {qty_signed}")
            continue
        if avg_str in ("-", ""):
            skipped.append(f"[avg無し] {dt_raw} {ticker} {qty_signed}")
            continue

        code_el = row.select_one("[data-security-code]")
        exchange = ""
        if code_el:
            p_el = code_el.select_one("p.md-font-xs")
            if p_el:
                exchange = p_el.text.replace(ticker, "").strip()
        base = EXCHANGE_CURRENCY.get(exchange, "USD")

        trades.append(Trade(
            dt=to_jst_iso(dt_raw), ticker=ticker,
            qty=int(qty_signed), acct=acct,
            price=to_decimal(price_str), avg=to_decimal(avg_str),
            cur=cur, base=base,
        ))
    return trades, skipped


def parse_summary_html(filepath: str) -> list[Holding]:
    """保有銘柄HTMLをパースし、銘柄リストを返す."""
    with open(filepath, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    holdings = []
    current_acct = ""
    for sec in soup.select("li.css-djjzqp"):
        header = sec.select_one("div.bb-light > .font-bold.font-sm") or \
                 sec.select_one(".font-bold.font-sm.p-x-1")
        if header:
            txt = header.text.strip()
            if "特定" in txt:
                current_acct = "TT"
            elif "NISA" in txt:
                current_acct = "NISA"
            continue
        if not current_acct:
            continue
        for el in sec.select("[data-security-code]"):
            ticker = el["data-security-code"]
            parent = el.find_parent("div", class_="p-half")
            if not parent:
                continue
            siblings = parent.find_next_siblings("div")
            vals = [_label_text(s) for s in siblings[:4]]
            if vals[0]:
                holdings.append(Holding(
                    ticker=ticker, acct=current_acct, qty=int(vals[0]),
                    cost=to_decimal(vals[1]), price=to_decimal(vals[2]), pnl=to_decimal(vals[3]),
                ))
    return holdings
