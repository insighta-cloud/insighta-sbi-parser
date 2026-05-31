"""基本テスト — 型定義・ユーティリティ・分類."""

from decimal import Decimal

from insighta_sbi_parser import (
    Deposit,
    Holding,
    ParseResult,
    Trade,
    classify,
    lookup_rate,
)
from insighta_sbi_parser.utils import to_decimal, to_jst_iso


class TestTypes:
    def test_trade_creation(self):
        t = Trade(dt="2024-01-15T10:00:00+09:00", ticker="AAPL", qty=10,
                  acct="TT", price=Decimal("150.00"), avg=Decimal("150.00"),
                  cur="USD", base="USD")
        assert t.ticker == "AAPL"
        assert t.qty == 10

    def test_holding_creation(self):
        h = Holding(ticker="TSLA", acct="NISA", qty=5,
                    cost=Decimal("200"), price=Decimal("250"), pnl=Decimal("250"))
        assert h.acct == "NISA"

    def test_deposit_creation(self):
        d = Deposit(dt="2024-01-15T10:00:00+09:00", amount=Decimal("100000"),
                    cur="JPY", type="budget")
        assert d.ticker == ""
        assert d.rate is None

    def test_parse_result_merge(self):
        r1 = ParseResult(trades=[Trade(dt="", ticker="A", qty=1, acct="TT",
                                       price=Decimal(0), avg=Decimal(0), cur="USD", base="USD")])
        r2 = ParseResult(trades=[Trade(dt="", ticker="B", qty=2, acct="TT",
                                       price=Decimal(0), avg=Decimal(0), cur="USD", base="USD")])
        r1.merge(r2)
        assert len(r1.trades) == 2


class TestUtils:
    def test_to_jst_iso_date_only(self):
        result = to_jst_iso("2024/01/15")
        assert "2024-01-15" in result
        assert "+09:00" in result

    def test_to_jst_iso_datetime(self):
        result = to_jst_iso("2024/01/15 10:30")
        assert "10:30" in result

    def test_to_jst_iso_empty(self):
        assert to_jst_iso("") == ""

    def test_to_decimal_normal(self):
        assert to_decimal("1,234.56") == Decimal("1234.56")

    def test_to_decimal_dash(self):
        assert to_decimal("-") == Decimal("0")

    def test_to_decimal_empty(self):
        assert to_decimal("") == Decimal("0")

    def test_lookup_rate_same_currency(self):
        assert lookup_rate([{"date": "2024-01-15", "rate": Decimal("150")}],
                          "2024-01-15T10:00:00+09:00", "USD", "USD") is None

    def test_lookup_rate_exact_match(self):
        rates = [{"date": "2024-01-15", "rate": Decimal("148.5")}]
        assert lookup_rate(rates, "2024-01-15T10:00:00+09:00", "JPY", "USD") == Decimal("148.5")

    def test_lookup_rate_fallback(self):
        rates = [
            {"date": "2024-01-10", "rate": Decimal("147")},
            {"date": "2024-01-14", "rate": Decimal("148")},
        ]
        assert lookup_rate(rates, "2024-01-15T10:00:00+09:00", "JPY", "USD") == Decimal("148")


class TestClassifier:
    def test_classify_unknown_extension(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello")
        assert classify(str(f)) is None

    def test_classify_csv_yakujo(self, tmp_path):
        f = tmp_path / "test.csv"
        # Shift_JIS로 작성
        content = "期間（国内約定日）\n国内約定日,通貨,銘柄名\n"
        f.write_bytes(content.encode("shift_jis"))
        assert classify(str(f)) == "history_csv"

    def test_classify_csv_transfer(self, tmp_path):
        f = tmp_path / "test.csv"
        f.write_text("入出金振替操作履歴\n受付日時,状態\n", encoding="utf-8")
        assert classify(str(f)) == "deposit_transfer"

    def test_classify_csv_exchange(self, tmp_path):
        f = tmp_path / "test.csv"
        content = "為替取引注文履歴\n口座区分,約定レート\n"
        f.write_bytes(content.encode("shift_jis"))
        assert classify(str(f)) == "currency_exchange"

    def test_classify_csv_gaika(self, tmp_path):
        f = tmp_path / "test.csv"
        f.write_text("外貨入出金明細\n入出金日,区分,入金額\n", encoding="utf-8")
        assert classify(str(f)) == "deposit_gaika"

    def test_classify_html_summary(self, tmp_path):
        f = tmp_path / "test.html"
        f.write_text('<html><div class="css-djjzqp"></div></html>', encoding="utf-8")
        assert classify(str(f)) == "summary"

    def test_classify_html_history(self, tmp_path):
        f = tmp_path / "test.html"
        f.write_text('<html><li class="table-row"><span class="sticker">完了</span></li></html>', encoding="utf-8")
        assert classify(str(f)) == "history_html"
