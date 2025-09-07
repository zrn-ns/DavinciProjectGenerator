# DaVinci Resolve VLOG編集ユーティリティ

撮影した写真・動画を撮影日時順に自動整理し、DaVinci Resolveのタイムラインに配置するツールです。

## v0.3.2 機能概要

- **EXIF/メタデータ解析**: 撮影日時による正確な時系列並び替え
- **DaVinci Resolve API連携**: 連番画像自動グループ化問題の解決
- **機材別トラック分け**: 撮影機材ごとに自動でトラックを分割
  - 画像: EXIF情報から機材を自動検出
  - 動画: ファイル名パターンから機材を推測（NEW）
- **自動起動機能**: DaVinci Resolve未起動時の自動起動
- **簡単実行**: 
  - プロジェクト名省略時はディレクトリ名を自動使用
  - メディアディレクトリを末尾引数で指定可能（NEW）
- **設定管理**: YAML設定ファイルによる柔軟なカスタマイズ
- **CLI/シェルスクリプト**: 簡単な実行環境

## 特徴

- 📷 画像ファイルのEXIF情報から撮影日時を自動取得
- 🎥 動画ファイルのメタデータを解析
- 📱 撮影機材（カメラ/スマートフォン）ごとにトラックを自動分割
- 🕰️ タイムゾーンを考慮した正確な日時処理
- ⚙️ YAML設定ファイルによる柔軟なカスタマイズ
- 📁 サブディレクトリを含めた再帰的なファイル検索
- 🎨 DaVinci Resolve APIを使用した直接連携
- 🚀 DaVinci Resolve未起動時の自動起動

## サポートされるファイル形式

### 画像
- JPG/JPEG
- PNG
- TIFF
- BMP

### 動画
- MP4
- MOV
- AVI
- MKV
- M4V

## 必要環境

- Python 3.9以上
- DaVinci Resolve 17以上（Studio版推奨）
- DaVinci Resolve Python APIが有効化されていること

## インストール

### 1. Poetryを使用する場合

```bash
# Poetryをインストール（未インストールの場合）
curl -sSL https://install.python-poetry.org | python3 -

# 依存関係をインストール
poetry install
```

### 2. pipを使用する場合

```bash
pip install -r requirements.txt
```

### 3. 開発環境のセットアップ

```bash
# リポジトリをクローン
git clone <repository-url>
cd davinci_project_gen

# 仮想環境を作成
python3 -m venv venv
source venv/bin/activate  # Windowsの場合: venv\Scripts\activate

# 依存関係をインストール
pip install --upgrade pip
pip install -r requirements.txt
```

## DaVinci Resolveの設定

### 🔧 基本設定

DaVinci ResolveのPython APIを有効にする必要があります：

1. DaVinci Resolveを起動
2. メニューバーから `DaVinci Resolve` > `Preferences` を選択
3. `System` タブを選択
4. `General` セクションで `External scripting using` を `Local` に設定
5. DaVinci Resolveを再起動

### 🚀 自動起動機能

**v0.2.1の新機能**: DaVinci Resolveが起動していない場合、自動で起動します。

#### 設定オプション

`example_config.yaml`または自分の設定ファイルで制御できます：

```yaml
# DaVinci Resolve設定
davinci_resolve:
  # DaVinci Resolveが起動していない場合に自動で起動するか
  auto_launch_headless: true  # デフォルト: true
  # 起動待機時間（秒）
  launch_timeout: 30  # デフォルト: 30秒
```

#### 自動起動の利点

- **完全自動化**: 手動でDaVinci Resolveを起動する必要がない
- **ワンコマンド実行**: スクリプト実行から完了まで一切の手動操作不要
- **時間短縮**: 起動忘れによる待機時間を排除
- **確実な実行**: プロセス検出とリトライ機構による安定動作

## 使い方

### 🚀 簡単な使用方法

#### 方法1: シェルスクリプト（推奨）
```bash
# 初回実行時（自動で環境セットアップ）
./run.sh

# 最も簡単な使い方（末尾引数でディレクトリ指定） 🆕
./run.sh /path/to/media

# ドライランで確認
./run.sh --dry-run /path/to/media

# オプションでディレクトリを指定
./run.sh -d /path/to/media

# プロジェクト名を明示的に指定
./run.sh /path/to/media -p "MyVLOG"
```

#### 方法2: Makeを使用
```bash
# 初回セットアップ
make install

# 実行（プロジェクト名自動）
make run ARGS='-d /path/to/media'

# プロジェクト名を指定
make run ARGS='-d /path/to/media -p "MyVLOG"'

# ドライラン
make dry-run ARGS='-d /path/to/media'

# ヘルプ表示
make help
```

#### 方法3: Poetry使用（Poetry利用者向け）
```bash
# セットアップ
make poetry-install
# または
poetry install

# 実行（プロジェクト名自動）
make poetry-run ARGS='-d /path/to/media'
# または
poetry run python main.py -d /path/to/media

# プロジェクト名を指定
poetry run python main.py -d /path/to/media -p "MyVLOG"
```

### 従来の方法
```bash
# 仮想環境の手動管理
source venv/bin/activate
python main.py -d /path/to/media  # プロジェクト名自動
# または
python main.py -d /path/to/media -p "MyVLOG"  # プロジェクト名指定
```

### コマンドラインオプション

- `--media-dir, -d`: メディアファイルが入っているディレクトリ（必須）
- `--project-name, -p`: DaVinci Resolveプロジェクト名（省略時はディレクトリ名を使用）
- `--timeline-name, -t`: タイムライン名（省略時は現在日時）
- `--config, -c`: 設定ファイルのパス
- `--split-by-device`: 撮影機材ごとにトラックを分ける（NEW）
- `--save-config`: 現在の設定をファイルに保存
- `--dry-run`: 実行せずにファイルリストのみ表示

```bash
# 最も簡単な実行（末尾引数でディレクトリ指定） 🆕
./run.sh /path/to/media

# プロジェクト名を明示的に指定
./run.sh /path/to/media -p "MyVLOG"

# タイムライン名を指定
./run.sh /path/to/media -t "Timeline001"

# ドライラン（実際には実行しない）
./run.sh --dry-run /path/to/media

# 設定ファイルを使用
./run.sh -c config.yaml /path/to/media

# 現在の設定を保存
./run.sh /path/to/media --save-config

# 撮影機材ごとにトラックを分ける（カラー分け）
./run.sh /path/to/media --split-by-device

# 複数オプションの組み合わせ
./run.sh ~/VLOG/2024-01-15 -p "旅行VLOG" --split-by-device

# 従来の-dオプションも使用可能
./run.sh -d /path/to/media -p "MyVLOG"
```

### オプション一覧

| オプション | 短縮形 | 説明 |
|---------|-------|------|
| `--media-dir` | `-d` | メディアファイルが入っているディレクトリ |
| `--project-name` | `-p` | DaVinci Resolveプロジェクト名（省略時はディレクトリ名） |
| `--timeline-name` | `-t` | タイムライン名（省略時は現在日時） |
| `--config` | `-c` | 設定ファイルのパス |
| `--split-by-device` | | 撮影機材ごとにトラックを分ける |
| `--save-config` | | 現在の設定をファイルに保存 |
| `--dry-run` | | 実行せずにファイルリストのみ表示 |

## 設定ファイル

設定ファイルは `~/.davinci_vlog/config.yaml` に保存されます。

### 設定例

```yaml
timeline:
  fps: 30  # フレームレート
  resolution:
    width: 1920
    height: 1080
media:
  supported_image_formats:
    - .jpg
    - .jpeg
    - .png
    - .tiff
    - .bmp
  supported_video_formats:
    - .mp4
    - .mov
    - .avi
    - .mkv
    - .m4v
timezone: Asia/Tokyo  # タイムゾーン
sort_by_datetime: true  # 撮影日時でソート

# トラック分け設定（NEW v0.2.1）
tracks:
  split_by_device: false  # 機材ごとにトラックを分けるか
  
  # EXIF情報からのカスタム機材名マッピング
  device_name_mapping:
    "Canon/Canon EOS R5": "Canon R5"
    "Apple/iPhone 15 Pro": "iPhone 15 Pro"
    "DJI/FC3411": "DJI Mini 3 Pro"
  
  # 動画ファイル名パターンによる機材判定（NEW）
  filename_device_patterns:
    - pattern: "^IMG_\\d{4}\\.(MOV|MP4)$"
      device_name: "iPhone/iPad"
    - pattern: "^(GH|GP|GX)\\d{6}\\.(MP4|MOV)$"
      device_name: "GoPro"
    - pattern: "^DJI_\\d{4}\\.(MP4|MOV)$"
      device_name: "DJI"
    # その他のパターンは example_config.yaml を参照
  
  default_track_name: "その他"  # 機材情報が取得できない場合のトラック名
```

## ワークフロー例

1. **撮影**
   - カメラやスマートフォンで写真・動画を撮影

2. **素材の整理**
   - 撮影したファイルを一つのフォルダにまとめる

3. **DaVinci Resolveを起動**
   - DaVinci Resolveを起動し、Python APIを有効化

4. **スクリプト実行**
   ```bash
   # 最も簡単！ディレクトリを末尾引数で指定 🆕
   ./run.sh /path/to/media
   
   # または明示的にプロジェクト名を指定
   ./run.sh /path/to/media -p "VLOG_2024"
   ```

5. **静止画の調整**
   - DaVinci Resolve環境設定で「標準スチルの長さ」を調整
   - またはタイムライン上で個別に静止画の長さを調整

6. **編集**
   - DaVinci Resolveで自動生成されたタイムラインを編集
   - トランジション、エフェクト、BGMなどを追加

## ⚠️ 重要な注意事項

### 機能制限
- **静止画のデュレーション設定**: DaVinci Resolve Python APIの制限により、静止画の表示時間はプログラムから設定できません
- **静止画の時間調整方法**: 
  - DaVinci Resolve環境設定の「一般設定」→「標準スチルの長さ」で設定
  - またはタイムライン上で個別にクリップの長さを調整

### セキュリティとプライバシー
- **メディアファイルの取り扱い**: 本ツールは指定されたディレクトリ内のメディアファイルにアクセスします
- **DaVinci Resolve連携**: DaVinci ResolveのPython APIを使用するため、DaVinci Resolveが起動している必要があります
- **ファイルパス情報**: ログ出力にファイルパス情報が含まれる場合があります
- **ローカル実行**: 本ツールはローカル環境でのみ動作し、外部にデータを送信しません

### システム要件
- **macOS**: macOS 10.14以降（DaVinci Resolve要件に準拠）
- **Windows**: Windows 10以降（64-bit）
- **Linux**: CentOS 7.3以降またはUbuntu 16.04 LTS以降
- **メモリ**: 最低8GB RAM（16GB推奨）
- **Python**: Python 3.9以降

## トラブルシューティング

### DaVinci Resolveに接続できない

1. DaVinci Resolveが起動しているか確認
2. Python APIが有効化されているか確認（上記「DaVinci Resolveの設定」参照）
3. DaVinci Resolveを再起動

### メディアファイルの日時が正しくない

1. 画像ファイルにEXIF情報が含まれているか確認
2. 動画ファイルの場合、ファイル名に日時情報を含める（例: `20240101_120000.mp4`）
3. タイムゾーン設定を確認

### パッケージがインストールできない

```bash
# pipをアップグレード
pip install --upgrade pip

# パッケージを再インストール
pip install --force-reinstall Pillow python-dateutil pytz click pyyaml exifread opencv-python
```


## 🔧 技術的詳細

### 解決した課題
1. **DaVinci Resolveの連番画像自動グループ化**
   - 問題: `DSC[09033-09036].JPG` のように複数ファイルが1つにまとめられる
   - 解決: 個別インポートにより各ファイルを独立したクリップとして配置

2. **正確な撮影時刻ソート**
   - EXIF情報からの日時取得（静止画）
   - ファイル名パターン解析（動画）
   - タイムゾーン対応処理

### アーキテクチャ
- **モジュラー設計**: 各機能を独立したモジュールに分離
- **設定駆動**: YAML設定ファイルによる柔軟なカスタマイズ
- **エラーハンドリング**: 詳細なログと分かりやすいエラーメッセージ

## 📈 開発履歴

### v0.1.0 (2025-09-01)
- ✨ 初回リリース
- ✨ 基本的なメディア読み込み・タイムライン生成機能
- ✨ EXIF/メタデータ解析
- ✨ 連番画像自動グループ化対応
- ✨ CLI + シェルスクリプトでの簡単実行

## ライセンス

MIT License

## 作者

DaVinci VLOG Generator Contributors

## 🤝 コントリビューション

プルリクエストやイシューの報告を歓迎します！

### 開発に参加するには
1. このリポジトリをフォーク
2. 機能ブランチを作成 (`git checkout -b feature/new-feature`)
3. 変更をコミット (`git commit -m 'Add new feature'`)
4. ブランチにプッシュ (`git push origin feature/new-feature`)
5. プルリクエストを作成

### 報告・相談
- **バグ報告**: Issues でバグの詳細をご報告ください
- **機能提案**: Issues で新機能のアイデアをご提案ください
- **質問**: Discussions で技術的な質問をお気軽にどうぞ

### 開発環境
- Python 3.9以降
- DaVinci Resolve 17以降
- 仮想環境での開発を推奨

詳細な開発ガイドラインは [CLAUDE.md](./CLAUDE.md) をご覧ください。