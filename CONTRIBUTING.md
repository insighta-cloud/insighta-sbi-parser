# コントリビューションガイド

`insighta-sbi-parser` へのコントリビューションを歓迎します！

## 開発環境のセットアップ

```bash
git clone https://github.com/insighta-cloud/insighta-sbi-parser.git
cd insighta-sbi-parser
pip install -e ".[dev]"
```

## 開発フロー

1. `main` ブランチから feature ブランチを作成
2. コードを変更
3. テストを実行して確認
4. Pull Request を作成

```bash
git checkout -b feature/your-feature
# コードを変更
pytest
ruff check .
git commit -m "feat: add xxx"
git push -u origin feature/your-feature
```

## テスト

```bash
pytest
```

テストデータは `tests/fixtures/` に配置してください。実際のSBI証券データを含める場合は、個人情報を必ず除去してください。

## コーディング規約

- Python 3.10+
- フォーマッター/リンター: [Ruff](https://docs.astral.sh/ruff/)
- 行の最大長: 120文字
- Docstring: 日本語OK（コード内コメントも日本語可）
- 型ヒント: 必須

```bash
ruff check .
ruff format .
```

## コミットメッセージ

[Conventional Commits](https://www.conventionalcommits.org/) に従ってください:

- `feat: 新機能追加`
- `fix: バグ修正`
- `docs: ドキュメント変更`
- `test: テスト追加・修正`
- `refactor: リファクタリング`

## 新しいファイル形式の対応追加

SBI証券の新しいCSV/HTMLフォーマットに対応する場合:

1. `tests/fixtures/` にサンプルファイルを追加
2. `classifier.py` に分類ルールを追加
3. 適切なパーサーモジュールにパース関数を追加
4. `__init__.py` の `_HANDLERS` に登録
5. テストを追加
6. `README.md` の対応フォーマット表を更新

## Pull Request

- タイトルは英語で簡潔に（70文字以内）
- 説明は日本語OK
- テストが通ることを確認してから提出

## 質問・相談

Issue を作成してください。日本語で大丈夫です。
