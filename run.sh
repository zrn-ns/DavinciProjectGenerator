#!/bin/bash
# DaVinci Resolve VLOG編集ユーティリティ 実行スクリプト

# スクリプトのディレクトリに移動
cd "$(dirname "$0")"

# 仮想環境が存在しない場合は作成
if [ ! -d "venv" ]; then
    echo "仮想環境を作成中..."
    python3 -m venv venv
    echo "依存関係をインストール中..."
    source venv/bin/activate
    pip install --upgrade pip
    pip install click Pillow python-dateutil pytz pyyaml exifread opencv-python psutil
else
    # 仮想環境をアクティベート
    source venv/bin/activate
fi

# メインスクリプトを実行
python main.py "$@"