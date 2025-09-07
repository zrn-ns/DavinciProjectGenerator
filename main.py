#!/usr/bin/env python3
"""
DaVinci Resolve VLOG編集ユーティリティ

指定されたディレクトリ内のメディアファイルを読み込み、
撮影日時順にDaVinci Resolveのタイムラインに配置します。
"""

import sys
import os
from pathlib import Path
import click
from typing import Optional

from davinci_vlog.config import Config
from davinci_vlog.media_loader import MediaLoader
from davinci_vlog.timeline_generator import TimelineGenerator


@click.command()
@click.argument(
    'media_dir_arg',
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    required=False
)
@click.option(
    '--media-dir', '-d', 'media_dir_opt',
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    help='メディアファイルが入っているディレクトリ'
)
@click.option(
    '--project-name', '-p',
    type=str,
    default=None,
    help='DaVinci Resolveプロジェクト名（省略時はディレクトリ名を使用）'
)
@click.option(
    '--timeline-name', '-t',
    type=str,
    default=None,
    help='タイムライン名（省略時は現在日時）'
)
@click.option(
    '--config', '-c',
    type=click.Path(exists=False, file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help='設定ファイルのパス'
)
@click.option(
    '--save-config',
    is_flag=True,
    help='現在の設定をファイルに保存'
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='実行せずにファイルリストのみ表示'
)
@click.option(
    '--split-by-device',
    is_flag=True,
    help='撮影機材ごとにトラックを分ける'
)
@click.option(
    '--skip-color-check',
    is_flag=True,
    help='カラーマッピングが存在しない機材の確認をスキップ（自動的にデフォルト色を使用）'
)
def main(
    media_dir_arg: Optional[Path],
    media_dir_opt: Optional[Path],
    project_name: Optional[str],
    timeline_name: Optional[str],
    config: Optional[Path],
    save_config: bool,
    dry_run: bool,
    split_by_device: bool,
    skip_color_check: bool
):
    """
    DaVinci Resolve VLOG編集ユーティリティ
    
    指定されたディレクトリ内のメディアファイルを読み込み、
    撮影日時順にDaVinci Resolveのタイムラインに配置します。
    """
    print("="*60)
    print("DaVinci Resolve VLOG編集ユーティリティ")
    print("="*60)
    
    # オプションが優先、次に位置引数、どちらもなければプロンプト
    media_dir = media_dir_opt or media_dir_arg
    
    # メディアディレクトリが指定されていない場合はプロンプトを表示
    if media_dir is None:
        media_dir_str = click.prompt('メディアファイルが入っているディレクトリを指定してください', type=str)
        media_dir = Path(media_dir_str)
        if not media_dir.exists() or not media_dir.is_dir():
            print(f"エラー: ディレクトリが見つかりません: {media_dir}")
            sys.exit(1)
    
    # プロジェクト名が指定されていない場合はディレクトリ名を使用
    if project_name is None:
        project_name = media_dir.name
        print(f"\nℹ️  プロジェクト名が指定されていないため、ディレクトリ名 '{project_name}' を使用します")
    
    # 設定を読み込み
    config_obj = Config(config)
    
    # コマンドラインオプションで設定を上書き
    if split_by_device:
        if 'tracks' not in config_obj.config:
            config_obj.config['tracks'] = {}
        config_obj.config['tracks']['split_by_device'] = True
    
    # 設定を保存
    if save_config:
        config_obj.save()
        print(f"\n設定を保存しました: {config_obj.config_path}")
    
    # 設定内容を表示
    print(f"\n[設定]")
    print(f"  メディアディレクトリ: {media_dir}")
    print(f"  プロジェクト名: {project_name}")
    print(f"  タイムライン名: {timeline_name or '自動生成'}")
    print(f"  タイムゾーン: {config_obj.get('timezone')}")
    print(f"  機材ごとに色分け: {'有効' if config_obj.config.get('tracks', {}).get('split_by_device', False) else '無効'}")
    
    # メディアファイルを読み込み
    print(f"\n[メディアファイルの読み込み]")
    loader = MediaLoader(config_obj.config)
    
    try:
        media_files = loader.load_directory(media_dir)
    except Exception as e:
        print(f"\nエラー: {e}")
        sys.exit(1)
    
    if not media_files:
        print("\nメディアファイルが見つかりませんでした")
        sys.exit(1)
    
    print(f"\n合計 {len(media_files)} 個のメディアファイルを見つけました")
    
    # ファイルタイプごとの統計
    image_count = sum(1 for mf in media_files if mf.file_type == 'image')
    video_count = sum(1 for mf in media_files if mf.file_type == 'video')
    print(f"  静止画: {image_count}個")
    print(f"  動画: {video_count}個")
    
    # ドライランモード
    if dry_run:
        print(f"\n[ドライランモード] ファイルリスト:")
        for i, mf in enumerate(media_files, 1):
            datetime_str = mf.datetime.strftime('%Y-%m-%d %H:%M:%S') if mf.datetime else '日時不明'
            duration_str = f" (長さ: {mf.duration:.1f}秒)" if mf.duration else ""
            device_str = f" [{mf.get_device_name(config_obj.config)}]" if split_by_device else ""
            print(f"  {i:3d}. [{mf.file_type:5s}] {datetime_str} - {mf.file_path.name}{duration_str}{device_str}")
        
        # 日付ごとの統計を表示
        grouped = loader.group_by_date(media_files)
        if grouped:
            print(f"\n[日付ごとの統計]")
            for date_key in sorted(grouped.keys()):
                files = grouped[date_key]
                print(f"  {date_key}: {len(files)}個")
        
            # 機材ごとの統計を表示（色分けが有効な場合）
        if config_obj.config.get('tracks', {}).get('split_by_device', False):
            device_grouped = loader.group_by_device(media_files)
            if device_grouped:
                print(f"\n[機材ごとの統計]")
                for device_name in sorted(device_grouped.keys()):
                    files = device_grouped[device_name]
                    print(f"  {device_name}: {len(files)}個")
        
        print("\nドライランモードのため、実際の処理は実行されませんでした")
        return
    
    # カラーマッピングの確認
    if config_obj.config.get('tracks', {}).get('split_by_device', False) and not skip_color_check:
        device_colors = config_obj.config.get('tracks', {}).get('device_colors', {})
        detected_devices = set()
        
        for mf in media_files:
            device_name = mf.get_device_name(config_obj.config)
            detected_devices.add(device_name)
        
        missing_colors = []
        for device in detected_devices:
            if device not in device_colors:
                missing_colors.append(device)
        
        if missing_colors:
            print(f"\n⚠️  以下の機材にカラーマッピングが設定されていません:")
            for device in sorted(missing_colors):
                print(f"    • {device}")
            print(f"\nこれらの機材はデフォルト色（Tan）が適用されます。")
            print(f"設定を続行しますか？")
            
            while True:
                response = input("続行する場合は 'y'、中止する場合は 'n' を入力してください: ").lower().strip()
                if response == 'y':
                    print("処理を続行します...")
                    break
                elif response == 'n':
                    print("処理を中止しました。")
                    print(f"default_config.yamlのdevice_colorsに以下の機材を追加してください:")
                    for device in sorted(missing_colors):
                        print(f'    "{device}": "色名"  # {device}を識別')
                    return
                else:
                    print("'y' または 'n' を入力してください。")

    # DaVinci Resolveでタイムラインを生成
    print(f"\n[DaVinci Resolveタイムライン生成]")
    
    try:
        generator = TimelineGenerator(config_obj)
        success = generator.generate(media_files, project_name, timeline_name)
        
        if success:
            print("\n✅ タイムラインの生成が完了しました！")
            print("DaVinci Resolveでプロジェクトを確認してください。")
        else:
            print("\n❌ タイムラインの生成に失敗しました")
            sys.exit(1)
            
    except RuntimeError as e:
        print(f"\nエラー: {e}")
        print("\nDaVinci Resolveが起動していることを確認してください。")
        print("また、DaVinci ResolveのPython APIが正しくインストールされているか確認してください。")
        sys.exit(1)
    except Exception as e:
        print(f"\n予期しないエラーが発生しました: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()