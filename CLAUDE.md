# DaVinci Resolve VLOG編集ユーティリティ - 開発ガイドライン

## プロジェクト概要

撮影した写真・動画を撮影日時順に自動整理し、DaVinci Resolveのタイムラインに配置するPythonツール。
VLOG編集の素材整理を大幅に効率化する。

## 🎯 プロジェクトの目的

- **手動での素材整理作業を自動化**
- **EXIF情報やメタデータを活用した正確な時系列並び替え**
- **DaVinci Resolve APIを使った直接的なタイムライン生成**

## 📋 現在の機能（v0.3.2）

- ✅ 画像ファイルのEXIF情報から撮影日時を自動取得
- ✅ 動画ファイルのメタデータ解析
- ✅ タイムゾーン対応の正確な日時処理
- ✅ 静止画の表示時間カスタマイズ
- ✅ DaVinci Resolve APIでの自動タイムライン生成
- ✅ 連番画像の自動グループ化回避
- ✅ 設定ファイル（YAML）による柔軟な設定管理
- ✅ CLI（コマンドライン）インターフェース
- ✅ ドライランモードでの事前確認
- ✅ 機材別カラーマッピング機能
  - 画像: EXIF情報から機材を自動検出
  - 動画: ファイル名パターンから機材を推測（iPhone、GoPro、DJI、Sony、Canon、Blackmagic等）
  - タイムライン上でクリップを機材別に色分け表示
  - オーディオトラックにも色分けを適用
  - カラーマッピングの確認・検証機能
- ✅ DaVinci Resolve自動起動機能
- ✅ プロジェクト名省略時のディレクトリ名自動使用
- ✅ メディアディレクトリを末尾引数で指定可能（-dオプション不要）

## 🔧 技術スタック

- **Python 3.9+**
- **DaVinci Resolve Python API**
- **主要ライブラリ**: Pillow, OpenCV, ExifRead, Click, PyYAML

## 📁 プロジェクト構造

```
davinci_project_gen/
├── davinci_vlog/           # メインパッケージ
│   ├── __init__.py
│   ├── config.py           # 設定管理・YAMLパース
│   ├── media_loader.py     # メディアファイル処理・EXIF解析
│   ├── davinci_api.py      # DaVinci Resolve API連携
│   └── timeline_generator.py # タイムライン生成ロジック
├── main.py                 # CLIエントリーポイント
├── run.sh                  # 実行用シェルスクリプト
├── Makefile               # ビルド・実行タスク
├── pyproject.toml         # Python依存関係
├── requirements.txt        # pip用依存関係リスト
├── config.yaml            # デフォルト設定ファイル
└── example_config.yaml    # 設定ファイル例
```


## 💡 アーキテクチャ設計方針

### 1. **モジュラー設計**
各機能を独立したモジュールに分離し、テスタビリティと拡張性を確保

### 2. **設定駆動**
ハードコードを避け、YAMLファイルでの柔軟な設定管理

### 3. **エラーハンドリング強化**
詳細なログ出力と分かりやすいエラーメッセージ

### 4. **API抽象化**
DaVinci Resolve API の複雑さを隠蔽し、使いやすいインターフェースを提供

## 🧪 テスト戦略

### 現在のテスト状況
- [x] **手動統合テスト**: 実際のメディアファイル122個での動作確認
- [ ] **単体テスト**: 各モジュールの単体テスト
- [ ] **自動化テスト**: CI/CD パイプライン

### テスト改善計画
1. **pytest**による単体テスト導入
2. **モックオブジェクト**を使用したDaVinci Resolve API部分のテスト
3. **GitHub Actions**での自動テスト実行

## 📊 パフォーマンス指標

### v0.1 実績
- **処理速度**: 122個のメディアファイルを約30秒で処理
- **成功率**: 100%（122/122個のクリップが正常配置）
- **メモリ使用量**: 軽量（主にI/O処理）

## 🔄 開発ワークフロー

### ブランチ戦略
- `main`: 安定版リリース
- `develop`: 開発版統合
- `feature/*`: 新機能開発
- `hotfix/*`: 緊急修正

### リリースプロセス
1. 機能開発・テスト
2. `develop`ブランチでの統合
3. リリース候補版での最終テスト
4. `main`ブランチへのマージ
5. バージョンタグ作成

## 🐛 既知の問題と制限事項

### 技術的制限
- **DaVinci Resolve依存**: DaVinci Resolveが起動している必要がある
- **Python API制限**: 一部の高度な機能はAPI経由では利用不可
- **ファイル形式制限**: サポート形式は設定ファイルで定義

### 今後の改善予定
- **オフライン処理**: DaVinci Resolve無しでのメタデータ前処理
- **バッチ処理**: 複数プロジェクトの一括処理
- **エラー復旧**: 部分失敗時の自動リトライ

## 📚 参考資料

### DaVinci Resolve API
- [公式API ドキュメント](https://www.blackmagicdesign.com/developer/)
- [Python API リファレンス](https://documents.blackmagicdesign.com/DaVinciResolve/20240424-b6ba27/DaVinci_Resolve_API_Manual.pdf)

### Python ライブラリ
- [Pillow (PIL Fork)](https://pillow.readthedocs.io/)
- [OpenCV-Python](https://opencv-python-tutroals.readthedocs.io/)
- [ExifRead](https://pypi.org/project/ExifRead/)
- [Click](https://click.palletsprojects.com/)

## 🎯 コントリビューション方針

1. **Issue駆動開発**: 新機能・バグ修正はIssueから開始
2. **小さなPR**: レビューしやすい単位での変更
3. **ドキュメント更新**: コード変更時は関連ドキュメントも更新
4. **テスト追加**: 新機能には対応するテストを追加

## 📈 成功指標

### v0.1 達成目標（完了）
- [x] 基本機能の完全動作
- [x] 122個メディアファイル100%成功処理
- [x] 使いやすいCLIインターフェース

### v0.2 達成目標（完了）
- [x] 機材別トラック分け機能の実装
- [x] YAML設定ファイル管理の導入
- [x] エラーハンドリングの改善

### v0.3 達成目標（完了）
- [x] 機材別カラーマッピング機能の実装
- [x] DaVinci Resolve自動起動機能
- [x] Blackmagic Camera App対応
- [x] カラーマッピング検証機能

### v0.4 目標
- [ ] トランジション機能追加
- [ ] 音声同期機能の実装
- [ ] プロキシファイル生成機能
- [ ] 処理速度20%向上

このプロジェクトは継続的な改善により、VLOG制作者の創作活動をより効率化することを目指します。