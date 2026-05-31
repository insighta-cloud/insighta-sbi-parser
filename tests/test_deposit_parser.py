"""入出金パーサーテスト."""

from decimal import Decimal

from insighta_sbi_parser.deposit_parser import (
    parse_exchange,
    parse_gaika_nyushukkin,
    parse_transfer,
)


class TestParseTransfer:
    def test_parse_transfer_basic(self, tmp_path):
        csv_content = (
            "SBI証券 入出金振替操作履歴\n"
            "受付日時,区分,入金指示金額,出金指示金額,状態\n"
            "2024/01/15 10:00,入金,\"100,000\",-,完了\n"
            "2024/01/16 11:00,出金,-,\"50,000\",完了\n"
            "2024/01/17 12:00,入金,\"200,000\",-,取消\n"
        )
        f = tmp_path / "transfer.csv"
        f.write_text(csv_content, encoding="utf-8")
        deposits = parse_transfer(str(f))
        assert len(deposits) == 2
        assert deposits[0].amount == Decimal("100000")
        assert deposits[0].cur == "JPY"
        assert deposits[1].amount == Decimal("-50000")

    def test_parse_transfer_empty(self, tmp_path):
        f = tmp_path / "empty.csv"
        f.write_text("no header here\n", encoding="utf-8")
        assert parse_transfer(str(f)) == []


class TestParseExchange:
    def test_parse_exchange_buy(self, tmp_path):
        csv_content = (
            "為替取引注文履歴\n"
            "口座区分,通貨,注文種別,数量,約定レート,受渡金額,約定日時,注文状況\n"
            "特定,米ドル,買付,1000,150.00,150000,2024/01/15 10:00,約定済\n"
        )
        f = tmp_path / "exchange.csv"
        f.write_bytes(csv_content.encode("shift_jis"))
        deposits = parse_exchange(str(f))
        assert len(deposits) == 2
        # JPY出金
        assert deposits[0].amount == Decimal("-150000")
        assert deposits[0].cur == "JPY"
        # USD入金
        assert deposits[1].amount == Decimal("1000")
        assert deposits[1].cur == "USD"


class TestParseGaika:
    def test_parse_dividend(self, tmp_path):
        csv_content = (
            "外貨入出金明細\n"
            "入出金日,区分,摘要,入金額,出金額\n"
            "2024/03/15,配当金,AAPL 配当,5.50,0\n"
        )
        f = tmp_path / "gaika.csv"
        f.write_text(csv_content, encoding="utf-8-sig")
        deposits = parse_gaika_nyushukkin(str(f))
        assert len(deposits) == 1
        assert deposits[0].amount == Decimal("5.50")
        assert deposits[0].cur == "USD"
        assert deposits[0].type == "dividend"
        assert deposits[0].ticker == "AAPL"
