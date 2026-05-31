"""process_sbi_dir 統合テスト."""

from insighta_sbi_parser import process_sbi_dir


class TestProcessSbiDir:
    def test_empty_dir(self, tmp_path):
        result = process_sbi_dir(str(tmp_path))
        assert result.trades == []
        assert result.holdings == []
        assert result.deposits == []

    def test_unrecognized_file(self, tmp_path):
        (tmp_path / "unknown.txt").write_text("hello")
        result = process_sbi_dir(str(tmp_path))
        assert any("分類不能" in w for w in result.warnings)

    def test_transfer_csv(self, tmp_path):
        csv_content = (
            "SBI証券\n"
            "受付日時,区分,入金指示金額,出金指示金額,状態\n"
            "2024/01/15 10:00,入金,\"100,000\",-,完了\n"
        )
        (tmp_path / "transfer.csv").write_text(
            "入出金振替操作履歴\n" + csv_content, encoding="utf-8"
        )
        result = process_sbi_dir(str(tmp_path))
        assert len(result.deposits) == 1

    def test_dedup_deposits(self, tmp_path):
        """同一金額・通貨・近い日付の入出金は重複除去される."""
        csv1 = (
            "入出金振替操作履歴\n"
            "受付日時,区分,入金指示金額,出金指示金額,状態\n"
            "2024/01/15 10:00,入金,\"100,000\",-,完了\n"
        )
        csv2 = (
            "入出金振替操作履歴\n"
            "受付日時,区分,入金指示金額,出金指示金額,状態\n"
            "2024/01/16 10:00,入金,\"100,000\",-,完了\n"
        )
        (tmp_path / "a_transfer.csv").write_text(csv1, encoding="utf-8")
        (tmp_path / "b_transfer.csv").write_text(csv2, encoding="utf-8")
        result = process_sbi_dir(str(tmp_path))
        # 2日以内の同額は重複除去
        assert len(result.deposits) == 1
        assert any("重複除去" in s for s in result.skipped)
