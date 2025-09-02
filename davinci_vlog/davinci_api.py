"""
DaVinci Resolve API連携モジュール

DaVinci ResolveのPython APIを使用してプロジェクトを操作
"""

import sys
import os
import subprocess
import psutil
import time
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from .config import Config


# 定数定義
DEFAULT_INITIALIZATION_WAIT_TIME = 12  # 初期化待機時間（秒）
DEFAULT_RETRY_COUNT = 10  # API接続リトライ回数
DEFAULT_RETRY_INTERVAL = 1  # リトライ間隔（秒）


class DaVinciResolveAPI:
    """
    DaVinci Resolve APIラッパークラス
    
    Note: DaVinci Resolveが起動している必要があります
    """
    
    def __init__(self, config: Config = None, auto_launch_resolve: bool = None):
        """
        コンストラクタ
        
        Args:
            config: 設定オブジェクト
            auto_launch_resolve: DaVinci Resolveが起動していない場合に自動で起動するか
                                （設定ファイルの値を上書きする場合に指定）
        """
        self.resolve = None
        self.project_manager = None
        self.project = None
        self.media_pool = None
        self.timeline = None
        
        # 設定を取得
        self.config = config or Config()
        
        # 自動起動設定の決定（引数 > 設定ファイル > デフォルトTrue）
        if auto_launch_resolve is not None:
            self.auto_launch_resolve = auto_launch_resolve
        else:
            self.auto_launch_resolve = self.config.get('davinci_resolve.auto_launch_headless', True)
        
        # 起動タイムアウト設定
        self.launch_timeout = self.config.get('davinci_resolve.launch_timeout', 30)
        
        self._initialize_api()
    
    def _is_davinci_resolve_running(self) -> bool:
        """
        DaVinci Resolveが起動しているかチェック
        
        Returns:
            起動している場合True
        """
        try:
            for proc in psutil.process_iter(['name', 'exe']):
                proc_name = proc.info.get('name', '')
                proc_exe = proc.info.get('exe', '')
                
                # プロセス名または実行ファイルパスでDaVinci Resolveを検出
                if proc_name and proc_name.lower() == 'resolve':
                    print(f"✅ DaVinci Resolveプロセスを検出: {proc_name}")
                    return True
                if proc_exe and 'davinci resolve' in proc_exe.lower():
                    print(f"✅ DaVinci Resolveプロセスを検出: {proc_exe}")
                    return True
                    
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error):
            pass
        return False
    
    def _launch_davinci_resolve(self) -> bool:
        """
        DaVinci Resolveを起動
        
        Returns:
            起動に成功した場合True
        """
        print("🚀 DaVinci Resolveを起動中...")
        
        try:
            # プラットフォームごとの実行ファイルパスを定義
            if sys.platform == 'darwin':  # macOS
                resolve_path = '/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/MacOS/Resolve'
                args = [resolve_path]
            elif sys.platform == 'win32':  # Windows
                resolve_path = r'C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe'
                args = [resolve_path]
            else:  # Linux
                resolve_path = '/opt/resolve/bin/resolve'
                args = [resolve_path]
            
            # 実行ファイルの存在チェック
            if not os.path.exists(resolve_path):
                print(f"❌ DaVinci Resolve実行ファイルが見つかりません: {resolve_path}")
                return False
            
            # 通常モードで起動
            print(f"   実行コマンド: {' '.join(args)}")
            subprocess.Popen(args)
            
            # 起動待機
            print("⏳ DaVinci Resolveの起動を待機中...")
            for i in range(self.launch_timeout):  # 設定に基づく待機時間
                time.sleep(1)
                if self._is_davinci_resolve_running():
                    print(f"✅ DaVinci Resolveが起動しました ({i+1}秒)")
                    # ローンチ画面と初期化のため長めに待機
                    print("⏳ DaVinci Resolveの初期化を待機中（ローンチ画面処理）...")
                    time.sleep(DEFAULT_INITIALIZATION_WAIT_TIME)
                    return True
                
                if i % 5 == 4:  # 5秒ごとに進捗表示
                    print(f"   起動待機中... ({i+1}/{self.launch_timeout}秒)")
            
            print("❌ DaVinci Resolveの起動がタイムアウトしました")
            return False
            
        except Exception as e:
            print(f"❌ DaVinci Resolve起動エラー: {e}")
            return False
    
    def _initialize_api(self) -> None:
        """
        DaVinci Resolve APIを初期化
        
        DaVinci ResolveのPython APIモジュールをインポート
        """
        try:
            # DaVinci Resolveの起動状態をチェック
            if not self._is_davinci_resolve_running():
                if self.auto_launch_resolve:
                    print("ℹ️  DaVinci Resolveが起動していません")
                    if not self._launch_davinci_resolve():
                        raise RuntimeError(
                            "DaVinci Resolveの自動起動に失敗しました。\n"
                            "手動でDaVinci Resolveを起動してから再実行してください。"
                        )
                else:
                    raise RuntimeError(
                        "DaVinci Resolveが起動していません。\n"
                        "DaVinci Resolveを起動してから再実行してください。"
                    )
            
            # DaVinci Resolve APIのパスを設定
            # macOSの場合
            if sys.platform == 'darwin':
                api_paths = [
                    '/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/Scripts/Modules/',
                    '/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules/',
                    os.path.expanduser('~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules/')
                ]
            # Windowsの場合
            elif sys.platform == 'win32':
                api_paths = [
                    'C:\\ProgramData\\Blackmagic Design\\DaVinci Resolve\\Support\\Developer\\Scripting\\Modules\\',
                    'C:\\Program Files\\Blackmagic Design\\DaVinci Resolve\\Support\\Developer\\Scripting\\Modules\\'
                ]
            # Linuxの場合
            else:
                api_paths = [
                    '/opt/resolve/Developer/Scripting/Modules/',
                    '/opt/resolve/libs/Fusion/Scripts/Modules/'
                ]
            
            # APIパスをsys.pathに追加
            for path in api_paths:
                if os.path.exists(path) and path not in sys.path:
                    sys.path.append(path)
            
            # DaVinciResolveScriptモジュールをインポート
            import DaVinciResolveScript as dvr
            
            # Resolveオブジェクトを取得（設定可能なリトライ回数）
            for attempt in range(DEFAULT_RETRY_COUNT):
                self.resolve = dvr.scriptapp('Resolve')
                if self.resolve is not None:
                    break
                
                if attempt < DEFAULT_RETRY_COUNT - 1:
                    print(f"⏳ DaVinci Resolve APIへの接続を再試行中... ({attempt + 1}/{DEFAULT_RETRY_COUNT})")
                    time.sleep(DEFAULT_RETRY_INTERVAL)
            
            if self.resolve is None:
                raise RuntimeError(
                    "DaVinci Resolve APIに接続できませんでした。\n"
                    "DaVinci Resolveが正常に起動していることを確認してください。"
                )
            
            self.project_manager = self.resolve.GetProjectManager()
            print("✅ DaVinci Resolve APIに接続しました")
            
        except ImportError as e:
            raise RuntimeError(
                f"DaVinci Resolve APIモジュールが見つかりません: {e}\n"
                "DaVinci Resolveが正しくインストールされているか確認してください。"
            )
    
    def create_project(self, project_name: str) -> bool:
        """
        新しいプロジェクトを作成
        
        Args:
            project_name: プロジェクト名
        
        Returns:
            成功した場合True
        """
        # 既存のプロジェクトを確認
        existing_projects = self.project_manager.GetProjectListInCurrentFolder()
        if project_name in existing_projects:
            print(f"プロジェクト '{project_name}' は既に存在します")
            # 既存プロジェクトを開く
            self.project = self.project_manager.LoadProject(project_name)
        else:
            # 新規プロジェクトを作成
            self.project = self.project_manager.CreateProject(project_name)
        
        if self.project:
            self.media_pool = self.project.GetMediaPool()
            print(f"プロジェクト '{project_name}' を作成/開きました")
            return True
        
        return False
    
    def import_media_files(self, file_paths: List[str]) -> bool:
        """
        メディアファイルをインポート
        
        Args:
            file_paths: インポートするファイルパスのリスト
        
        Returns:
            成功した場合True
        """
        if not self.media_pool:
            raise RuntimeError("プロジェクトが開かれていません")
        
        # ルートフォルダを取得
        root_folder = self.media_pool.GetRootFolder()
        
        # 連番画像の自動グループ化を無効にするため、個別にインポート
        print("📁 メディアファイルを個別にインポート中...")
        clips = []
        success_count = 0
        
        for i, file_path in enumerate(file_paths, 1):
            try:
                # 1つずつインポートして自動グループ化を防ぐ
                imported_clips = self.media_pool.ImportMedia([file_path])
                if imported_clips:
                    clips.extend(imported_clips)
                    success_count += 1
                    if i % 10 == 0 or i == len(file_paths):
                        print(f"  進捗: {i}/{len(file_paths)} ({success_count}個成功)")
            except Exception as e:
                print(f"  ❌ インポート失敗: {file_path.split('/')[-1]} - {e}")
        
        if clips:
            print(f"✅ {len(clips)}個のメディアファイルをインポートしました")
            return True
        
        return False
    
    def create_timeline(self, timeline_name: str) -> bool:
        """
        タイムラインを作成
        
        Args:
            timeline_name: タイムライン名
        
        Returns:
            成功した場合True
        """
        if not self.project:
            raise RuntimeError("プロジェクトが開かれていません")
        
        # 新しいタイムラインを作成（DaVinci Resolveのデフォルト設定を使用）
        self.timeline = self.media_pool.CreateEmptyTimeline(timeline_name)
        
        if self.timeline:
            print(f"タイムライン '{timeline_name}' を作成しました（デフォルト設定使用）")
            return True
        
        return False
    
    def add_clips_to_timeline(self, clips_info: List[Dict[str, Any]]) -> bool:
        """
        クリップをタイムラインに追加
        
        Args:
            clips_info: クリップ情報のリスト
                       各要素は {'file_path': str, 'duration': float} の形式
        
        Returns:
            成功した場合True
        """
        if not self.timeline:
            raise RuntimeError("タイムラインが作成されていません")
        
        # メディアプールからクリップを取得
        root_folder = self.media_pool.GetRootFolder()
        all_clips = root_folder.GetClipList()
        
        # ファイルパスとクリップのマッピングを作成
        clip_map = {}
        for clip in all_clips:
            clip_property = clip.GetClipProperty()
            if clip_property:
                file_path = clip_property.get('File Path', '')
                file_name = clip_property.get('File Name', '')
                clip_name = clip.GetName()
                
                # クリップをマッピング（複数のキーで検索できるようにする）
                if file_path:
                    clip_map[file_path] = clip
                    basename = file_path.split('/')[-1]
                    if basename:
                        clip_map[basename] = clip
                if file_name:
                    clip_map[file_name] = clip
                if clip_name:
                    clip_map[clip_name] = clip
        
        # クリップをタイムラインに追加
        timeline_items = []
        added_count = 0
        failed_count = 0
        
        for i, clip_info in enumerate(clips_info):
            file_path = clip_info['file_path']
            file_name = clip_info['file_path'].split('/')[-1]  # ファイル名のみ
            
            # 複数の方法でクリップを検索
            clip = None
            search_keys = [file_path, file_name]
            
            for key in search_keys:
                if key in clip_map:
                    clip = clip_map[key]
                    break
            
            if clip:
                try:
                    # クリップをタイムラインに追加
                    result = self.media_pool.AppendToTimeline([clip])
                    if result:
                        timeline_items.extend(result)
                        added_count += 1
                        
                        print(f"  ✅ {i+1:3d}. 追加成功: {file_name}")
                    else:
                        failed_count += 1
                        print(f"  ❌ {i+1:3d}. 追加失敗: {file_name} (AppendToTimeline returned None)")
                        
                except Exception as e:
                    failed_count += 1
                    print(f"  ❌ {i+1:3d}. 追加エラー: {file_name} - {e}")
            else:
                failed_count += 1
                print(f"  ❌ {i+1:3d}. クリップ未発見: {file_name}")
        
        print(f"\n📊 結果: 成功={added_count}, 失敗={failed_count}, 合計={len(clips_info)}")
        
        if timeline_items:
            print(f"✅ {len(timeline_items)}個のクリップをタイムラインに追加しました")
            return True
        else:
            print("❌ タイムラインにクリップを追加できませんでした")
            return False
    
    def save_project(self) -> bool:
        """
        プロジェクトを保存
        
        Returns:
            成功した場合True
        """
        if self.project:
            result = self.project_manager.SaveProject()
            if result:
                print("プロジェクトを保存しました")
            return result
        return False
    
    def add_clips_to_timeline_with_device_markers(self, clips_by_track: Dict[str, List[Dict[str, Any]]]) -> bool:
        """
        機材ごとにマーカーを付けてクリップを追加
        
        注：DaVinci Resolve APIの制限により、直接特定トラックへの配置が困難なため、
        マーカーを使用して機材情報を記録します。
        
        Args:
            clips_by_track: 機材名をキーとしたクリップ情報の辞書
        
        Returns:
            成功した場合True
        """
        if not self.timeline:
            raise RuntimeError("タイムラインが作成されていません")
        
        # メディアプールからクリップを取得
        root_folder = self.media_pool.GetRootFolder()
        all_clips = root_folder.GetClipList()
        
        # ファイルパスとクリップのマッピングを作成し、同時に機材名でクリップ名を更新
        clip_map = {}
        for clip in all_clips:
            clip_property = clip.GetClipProperty()
            if clip_property:
                file_path = clip_property.get('File Path', '')
                file_name = clip_property.get('File Name', '')
                clip_name = clip.GetName()
                
                # クリップをマッピング
                if file_path:
                    clip_map[file_path] = clip
                    basename = file_path.split('/')[-1]
                    if basename:
                        clip_map[basename] = clip
                if file_name:
                    clip_map[file_name] = clip
                if clip_name:
                    clip_map[clip_name] = clip
        
        # 機材ごとの色分け設定を設定ファイルから取得
        # デフォルト値（設定ファイルに記載がない場合）
        default_device_colors = {
            'その他': 'Tan'  # デフォルトはタン（中間色）
        }
        
        # 設定ファイルから色分け設定を読み込み
        tracks_config = self.config.config.get('tracks') or {}
        device_colors = tracks_config.get('device_colors') or default_device_colors
        
        # タイムライン作成後にカラー設定を行う
        
        print(f"\n🎬 機材別にクリップを配置中...")
        print(f"ℹ️  DaVinci Resolve APIの制限により、すべてのクリップはトラック1に配置されます")
        print(f"ℹ️  機材情報は色分けで記録されます\n")
        
        total_added = 0
        timeline_items = []
        
        # すべてのクリップを元の順序（日時順）のまま処理
        # 機材ごとのクリップを元の順序で結合
        all_clips_with_device = []
        for device_name, clips_info in clips_by_track.items():
            for clip_info in clips_info:
                all_clips_with_device.append((device_name, clip_info))
        
        # 元の日時順でソート（datetime フィールドでソート）
        all_clips_with_device.sort(key=lambda x: x[1].get('datetime') or datetime.min)
        
        # 機材ごとのカウンタ
        device_counts = {}
        
        # 日時順で処理
        for device_name, clip_info in all_clips_with_device:
            file_path = clip_info['file_path']
            file_name = file_path.split('/')[-1]
            
            # 機材ごとのカウント
            if device_name not in device_counts:
                device_counts[device_name] = 0
            
            # クリップを検索
            clip = None
            for key in [file_path, file_name]:
                if key in clip_map:
                    clip = clip_map[key]
                    break
            
            if clip:
                try:
                    # クリップをタイムラインに追加
                    result = self.media_pool.AppendToTimeline([clip])
                    
                    if result:
                        timeline_items.extend(result)
                        device_counts[device_name] += 1
                        total_added += 1
                        datetime_str = clip_info.get('datetime').strftime('%Y-%m-%d %H:%M:%S') if clip_info.get('datetime') else '不明'
                        print(f"    ✅ [{datetime_str}] {file_name} ({device_name})")
                    else:
                        print(f"    ❌ {file_name} (追加失敗)")
                except Exception as e:
                    print(f"    ❌ {file_name} (エラー: {e})")
            else:
                print(f"    ❌ {file_name} (クリップ未発見)")
        
        print(f"\n📊 合計: {total_added}個のクリップをタイムラインに追加")
        
        # 機材ごとの集計を表示
        if device_counts:
            print(f"\n📷 機材ごとの内訳:")
            for device_name in sorted(device_counts.keys()):
                print(f"    {device_name}: {device_counts[device_name]}個")
        
        if total_added > 0:
            # タイムライン上のクリップに色を設定
            self._assign_clip_colors(clips_by_track, device_colors)
        
        print(f"\n🎨 機材ごとにカラーフラグで色分けされています:")
        for device_name, color in device_colors.items():
            if device_name in clips_by_track:
                print(f"     📸 {device_name}: {color}")
        print(f"💡 ヒント: カラーフィルターを使って機材ごとにクリップを選択できます")
        
        return total_added > 0
    
    def _assign_clip_colors(self, clips_by_track: Dict[str, List[Dict[str, Any]]], 
                           device_colors: Dict[str, str]) -> None:
        """
        タイムラインアイテムに機材ごとの色を設定
        
        Args:
            clips_by_track: 機材名をキーとしたクリップ情報の辞書
            device_colors: 機材名と色の対応辞書
        """
        if not self.timeline:
            print("⚠️  タイムラインが利用できません")
            return
        
        # ビデオトラックのタイムラインアイテムを取得
        video_track_count = self.timeline.GetTrackCount("video")
        audio_track_count = self.timeline.GetTrackCount("audio")
        print(f"\n🎨 タイムラインアイテムにカラー設定中... (ビデオトラック数: {video_track_count}, オーディオトラック数: {audio_track_count})")
        
        timeline_items = []
        
        # ビデオトラックのアイテムを追加
        for track_index in range(1, video_track_count + 1):
            track_items = self.timeline.GetItemListInTrack("video", track_index)
            if track_items:
                timeline_items.extend(track_items)
        
        # オーディオトラックのアイテムも追加
        for track_index in range(1, audio_track_count + 1):
            track_items = self.timeline.GetItemListInTrack("audio", track_index)
            if track_items:
                timeline_items.extend(track_items)
        
        print(f"📋 タイムラインアイテム数: {len(timeline_items)}")
        
        # クリップ情報を機材ごとに整理し、タイムラインアイテムとマッチング
        clip_device_map = {}
        for device_name, clips_info in clips_by_track.items():
            for clip_info in clips_info:
                file_name = clip_info['file_path'].split('/')[-1]
                clip_device_map[file_name] = device_name
        
        # タイムラインアイテムにカラー設定
        success_count = 0
        for i, timeline_item in enumerate(timeline_items):
            try:
                # クリップ名を取得
                item_name = timeline_item.GetName()
                if not item_name:
                    print(f"    ⚠️  アイテム{i+1}: 名前取得失敗")
                    continue
                
                # 機材名を特定
                device_name = None
                for file_name, dev_name in clip_device_map.items():
                    if file_name in item_name or item_name in file_name:
                        device_name = dev_name
                        break
                
                if not device_name:
                    print(f"    ⚠️  アイテム{i+1} ({item_name}): 機材特定失敗")
                    continue
                
                color = device_colors.get(device_name, 'Tan')  # デフォルトはタン
                
                # カラーを設定
                if timeline_item.SetClipColor(color):
                    success_count += 1
                    print(f"    ✅ {item_name} → {color} ({device_name})")
                else:
                    print(f"    ⚠️  {item_name}: カラー設定失敗")
                    
            except Exception as e:
                print(f"    ❌ アイテム{i+1}: 処理エラー - {e}")
        
        print(f"\n✅ カラー設定完了: {success_count}/{len(timeline_items)}個のアイテムに設定")