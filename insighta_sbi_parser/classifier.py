"""SBI証券ファイル自動分類."""

import os


def _read_head(filepath: str, n: int = 10) -> tuple[str, list[str]]:
    """ファイル先頭をエンコーディング自動判定で読み込む."""
    raw = open(filepath, "rb").read(4096)
    for enc in ("shift_jis", "utf-8-sig", "utf-8"):
        try:
            text = raw.decode(enc)
            return enc, text.splitlines()[:n]
        except (UnicodeDecodeError, ValueError):
            continue
    return "utf-8", raw.decode("utf-8", errors="ignore").splitlines()[:n]


def classify(filepath: str) -> str | None:
    """ファイルを種類別に分類する.

    Returns:
        "summary" | "history_html" | "history_csv" | "domestic_fund" |
        "currency_exchange" | "deposit_gaika" | "deposit_transfer" |
        "deposit_dividend" | None
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".html":
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(2048)
        if "stock-holding-table" in head or "css-djjzqp" in head:
            return "summary"
        if "table-row" in head and "sticker" in head:
            return "history_html"
        return None
    if ext != ".csv":
        return None
    _, lines = _read_head(filepath)
    text = "\n".join(lines)
    if "期間（国内約定日）" in text or ("国内約定日" in text and "約定数量" in text):
        return "history_csv"
    if "約定履歴照会" in text:
        return "domestic_fund"
    if "為替取引注文履歴" in text:
        return "currency_exchange"
    if "外貨入出金明細" in text:
        return "deposit_gaika"
    if "入出金振替操作履歴" in text or "SBIインデックスファンド入出金" in text:
        return "deposit_transfer"
    if "検索件数" in text and "受渡日" in text:
        return "deposit_dividend"
    return None
