"""insighta-sbi-parser: SBI証券データパーサー."""

import glob
import os
from datetime import datetime

from .classifier import classify
from .csv_parser import parse_domestic_fund, parse_yakujo_csv
from .deposit_parser import (
    parse_distribution,
    parse_exchange,
    parse_gaika_nyushukkin,
    parse_transfer,
)
from .html_parser import parse_history_html, parse_summary_html
from .types import Deposit, Holding, ParseResult, Trade
from .utils import load_rate_file, lookup_rate

__all__ = [
    "classify",
    "process_sbi_dir",
    "parse_history_html",
    "parse_summary_html",
    "parse_yakujo_csv",
    "parse_domestic_fund",
    "parse_transfer",
    "parse_distribution",
    "parse_exchange",
    "parse_gaika_nyushukkin",
    "load_rate_file",
    "lookup_rate",
    "Trade",
    "Holding",
    "Deposit",
    "ParseResult",
]

_HANDLERS: dict[str, callable] = {
    "summary": lambda fp: ParseResult(holdings=parse_summary_html(fp)),
    "history_html": lambda fp: ParseResult(trades=parse_history_html(fp)[0], skipped=parse_history_html(fp)[1]),
    "domestic_fund": lambda fp: parse_domestic_fund(fp),
    "deposit_transfer": lambda fp: ParseResult(deposits=parse_transfer(fp)),
    "deposit_gaika": lambda fp: ParseResult(deposits=parse_gaika_nyushukkin(fp)),
    "currency_exchange": lambda fp: ParseResult(deposits=parse_exchange(fp)),
    "deposit_dividend": lambda fp: ParseResult(deposits=parse_distribution(fp)),
}


def _dedup_deposits(deposits: list[Deposit]) -> tuple[list[Deposit], list[str]]:
    kept: list[Deposit] = []
    skipped: list[str] = []

    def _parse_dt(iso: str) -> datetime | None:
        try:
            return datetime.fromisoformat(iso)
        except Exception:
            return None

    for d in deposits:
        dt = _parse_dt(d.dt)
        dup = False
        if dt:
            for k in kept:
                kt = _parse_dt(k.dt)
                if kt and k.cur == d.cur and k.amount == d.amount and abs((dt - kt).days) <= 2:
                    skipped.append(f"重複除去: {d.dt} {d.amount} {d.cur} {d.ticker}")
                    dup = True
                    break
        if not dup:
            kept.append(d)
    return kept, skipped


def process_sbi_dir(sbi_dir: str, rate_file: str = "") -> ParseResult:
    """input/sbi/ ディレクトリ内の全ファイルを自動分類・パース.

    Args:
        sbi_dir: SBIファイルが格納されたディレクトリパス.
        rate_file: 為替レートCSVパス (任意).

    Returns:
        ParseResult: 全ファイルの統合パース結果.
    """
    rates = load_rate_file(rate_file) if rate_file else []
    result = ParseResult()
    files = sorted(glob.glob(os.path.join(sbi_dir, "*")))

    for fp in files:
        if os.path.isdir(fp):
            continue
        file_type = classify(fp)
        if file_type == "history_csv":
            result.merge(parse_yakujo_csv(fp, rates=rates))
        elif file_type and file_type in _HANDLERS:
            result.merge(_HANDLERS[file_type](fp))
        elif file_type is None:
            result.warnings.append(f"分類不能: {os.path.basename(fp)}")
        else:
            result.warnings.append(f"未対応タイプ ({file_type}): {os.path.basename(fp)}")

    result.deposits, dup_skipped = _dedup_deposits(result.deposits)
    result.skipped.extend(dup_skipped)
    return result
