"""
DaVinci Resolve API連携モジュール

DaVinci ResolveのPython APIを使用してプロジェクトを操作
"""

import sys
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime


class DaVinciResolveAPI:
    """
    DaVinci Resolve APIラッパークラス
    
    Note: DaVinci Resolveが起動している必要があります
    """
    
    def __init__(self):
        """コンストラクタ"""
        self.resolve = None
        self.project_manager = None
        self.project = None
        self.media_pool = None
        self.timeline = None
        
        self._initialize_api()
    
    def _initialize_api(self) -> None:
        """
        DaVinci Resolve APIを初期化
        
        DaVinci ResolveのPython APIモジュールをインポート
        """
        try:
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
            
            # Resolveオブジェクトを取得
            self.resolve = dvr.scriptapp('Resolve')
            
            if self.resolve is None:
                raise RuntimeError(
                    "DaVinci Resolveに接続できませんでした。\n"
                    "DaVinci Resolveが起動していることを確認してください。"
                )
            
            self.project_manager = self.resolve.GetProjectManager()
            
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
    
    def create_timeline(self, timeline_name: str, fps: float = 30.0, 
                       width: int = 1920, height: int = 1080) -> bool:
        """
        タイムラインを作成
        
        Args:
            timeline_name: タイムライン名
            fps: フレームレート
            width: 解像度（幅）
            height: 解像度（高さ）
        
        Returns:
            成功した場合True
        """
        if not self.project:
            raise RuntimeError("プロジェクトが開かれていません")
        
        # タイムライン設定
        timeline_settings = {
            'timelineName': timeline_name,
            'timelineFrameRate': str(fps),
            'timelineResolutionWidth': str(width),
            'timelineResolutionHeight': str(height),
        }
        
        # 新しいタイムラインを作成
        self.timeline = self.media_pool.CreateEmptyTimeline(timeline_name)
        
        if self.timeline:
            # タイムライン設定を適用
            self.project.SetSetting('timelineFrameRate', str(fps))
            self.project.SetSetting('timelineResolutionWidth', str(width))
            self.project.SetSetting('timelineResolutionHeight', str(height))
            
            print(f"タイムライン '{timeline_name}' を作成しました")
            print(f"  FPS: {fps}, 解像度: {width}x{height}")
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
        
        # ファイルパスとクリップのマッピングを作成（複数の形式を試行）
        clip_map = {}
        print(f"🔍 メディアプールから{len(all_clips)}個のクリップを検索中...")
        
        for i, clip in enumerate(all_clips, 1):
            clip_property = clip.GetClipProperty()
            clip_name = clip.GetName()
            
            if clip_property:
                # 複数のパス形式を試す
                file_path = clip_property.get('File Path', '')
                file_name = clip_property.get('File Name', '')
                
                print(f"  {i:3d}. クリップ名: {clip_name}")
                if file_path:
                    print(f"       フルパス: {file_path}")
                    clip_map[file_path] = clip
                    # ファイル名のみでもマップ
                    basename = file_path.split('/')[-1]
                    if basename:
                        clip_map[basename] = clip
                        
                if file_name:
                    print(f"       ファイル名: {file_name}")
                    clip_map[file_name] = clip
                    
                # クリップ名でもマップ
                if clip_name:
                    clip_map[clip_name] = clip
            else:
                print(f"  {i:3d}. クリップ名: {clip_name} (プロパティ取得失敗)")
        
        print(f"📋 マッピング作成完了: {len(clip_map)}個のエントリ\n")
        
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
                    # 静止画の場合、デュレーションを設定
                    if clip_info.get('file_type') == 'image' and 'duration' in clip_info:
                        fps = float(self.project.GetSetting('timelineFrameRate') or 30)
                        frames = int(clip_info['duration'] * fps)
                        
                        # クリップのプロパティを設定
                        clip.SetClipProperty('End Frame', str(frames))
                        clip.SetClipProperty('Duration', str(frames))
                    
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
                # デバッグ情報
                available_keys = list(clip_map.keys())[:5]  # 最初の5個のキーを表示
                print(f"      利用可能なキーの例: {available_keys}")
        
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