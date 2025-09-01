.PHONY: install run dry-run clean help

# デフォルトターゲット
all: install

# 依存関係のインストール
install:
	@echo "🔧 依存関係をセットアップ中..."
	@if [ ! -d "venv" ]; then \
		python3 -m venv venv; \
		echo "📦 依存関係をインストール中..."; \
		. venv/bin/activate && pip install --upgrade pip && pip install click Pillow python-dateutil pytz pyyaml exifread opencv-python; \
	else \
		echo "✅ 仮想環境は既に存在します"; \
	fi

# 通常実行
run: install
	@echo "🎬 DaVinci VLOG ユーティリティを起動..."
	@. venv/bin/activate && python main.py $(ARGS)

# ドライラン実行
dry-run: install
	@echo "👀 ドライランモードで実行..."
	@. venv/bin/activate && python main.py --dry-run $(ARGS)

# Poetry使用（Poetryがある場合）
poetry-install:
	@if command -v poetry >/dev/null 2>&1; then \
		echo "📝 Poetryで依存関係をインストール中..."; \
		poetry install; \
	else \
		echo "❌ Poetryがインストールされていません。通常のインストールを使用してください: make install"; \
		exit 1; \
	fi

poetry-run: poetry-install
	@poetry run python main.py $(ARGS)

# クリーンアップ
clean:
	@echo "🧹 クリーンアップ中..."
	@rm -rf venv/
	@rm -rf __pycache__/
	@rm -rf davinci_vlog/__pycache__/
	@echo "✅ クリーンアップ完了"

# ヘルプ
help:
	@echo "DaVinci Resolve VLOG編集ユーティリティ"
	@echo ""
	@echo "使用可能なコマンド:"
	@echo "  make install     - 依存関係をインストール"
	@echo "  make run         - ツールを実行"
	@echo "  make dry-run     - ドライランモードで実行"
	@echo "  make clean       - 仮想環境とキャッシュを削除"
	@echo "  make help        - このヘルプを表示"
	@echo ""
	@echo "Poetryユーザー向け:"
	@echo "  make poetry-install - Poetryで依存関係をインストール"
	@echo "  make poetry-run     - Poetryでツールを実行"
	@echo ""
	@echo "使用例:"
	@echo "  make run ARGS='-d /path/to/media -p \"MyProject\"'"
	@echo "  make dry-run ARGS='-d /path/to/media -p \"MyProject\"'"
	@echo "  ./run.sh -d /path/to/media -p \"MyProject\" --dry-run"