"""タイムライン生成モジュール"""

from typing import List, Dict, Any
from datetime import datetime, timedelta
import pytz

from .media_loader import MediaFile
from .davinci_api import DaVinciResolveAPI
from .config import Config


class TimelineGenerator:
    """
    メディアファイルからDaVinci Resolveのタイムラインを生成
    """
    
    def __init__(self, config: Config):
        """
        コンストラクタ
        
        Args:
            config: 設定オブジェクト
        """
        self.config = config
        self.davinci_api = DaVinciResolveAPI(config=config)
    
    def generate(self, media_files: List[MediaFile], project_name: str, 
                timeline_name: str = None) -> bool:
        """
        タイムラインを生成
        
        Args:
            media_files: MediaFileオブジェクトのリスト
            project_name: プロジェクト名
            timeline_name: タイムライン名（省略時は現在日時）
        
        Returns:
            成功した場合True
        """
        if not media_files:
            print("メディアファイルがありません")
            return False
        
        # タイムライン名の生成
        if timeline_name is None:
            timeline_name = datetime.now().strftime('VLOG_%Y%m%d_%H%M%S')
        
        try:
            # プロジェクトを作成/開く
            if not self.davinci_api.create_project(project_name):
                print("プロジェクトの作成に失敗しました")
                return False
            
            # メディアファイルをインポート
            file_paths = [str(mf.file_path) for mf in media_files]
            if not self.davinci_api.import_media_files(file_paths):
                print("メディアファイルのインポートに失敗しました")
                return False
            
            # タイムラインを作成（デフォルト設定使用）
            if not self.davinci_api.create_timeline(timeline_name):
                print("タイムラインの作成に失敗しました")
                return False
            
            # クリップ情報を準備
            clips_info = self._prepare_clips_info(media_files)
            
            # 機材ごとにトラックを分けるかどうかを確認
            split_by_device = self.config.config.get('tracks', {}).get('split_by_device', False)
            
            if split_by_device:
                # 機材ごとにクリップをグループ化
                clips_by_device = self._group_clips_by_device(media_files, clips_info)
                
                # 機材別にマーカー付きでクリップを追加
                if not self.davinci_api.add_clips_to_timeline_with_device_markers(clips_by_device):
                    print("クリップの追加に失敗しました")
                    return False
            else:
                # 従来の方法（単一トラックに追加）
                if not self.davinci_api.add_clips_to_timeline(clips_info):
                    print("クリップの追加に失敗しました")
                    return False
            
            # プロジェクトを保存
            self.davinci_api.save_project()
            
            print(f"\nタイムラインの生成が完了しました")
            print(f"  プロジェクト: {project_name}")
            print(f"  タイムライン: {timeline_name}")
            print(f"  クリップ数: {len(media_files)}")
            
            return True
            
        except Exception as e:
            print(f"タイムライン生成中にエラーが発生しました: {e}")
            return False
    
    def _prepare_clips_info(self, media_files: List[MediaFile]) -> List[Dict[str, Any]]:
        """
        クリップ情報を準備
        
        Args:
            media_files: MediaFileオブジェクトのリスト
        
        Returns:
            クリップ情報のリスト
        """
        clips_info = []
        
        print(f"\n📋 クリップ情報を準備中...")
        
        for i, media_file in enumerate(media_files, 1):
            clip_info = {
                'file_path': str(media_file.file_path),
                'file_type': media_file.file_type,
                'datetime': media_file.datetime,
                'file_name': media_file.file_path.name  # ファイル名も追加
            }
            
            if media_file.file_type == 'image':
                print(f"  {i:3d}. [IMAGE] {media_file.file_path.name}")
            elif media_file.file_type == 'video' and media_file.duration:
                print(f"  {i:3d}. [VIDEO] {media_file.file_path.name} (長さ: {media_file.duration:.1f}秒)")
            else:
                print(f"  {i:3d}. [VIDEO] {media_file.file_path.name} (長さ: 不明)")
            
            clips_info.append(clip_info)
        
        print(f"📋 合計 {len(clips_info)} 個のクリップを準備しました\n")
        return clips_info
    
    def _group_clips_by_device(self, media_files: List[MediaFile], 
                               clips_info: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        クリップ情報を機材ごとにグループ化
        
        Args:
            media_files: MediaFileオブジェクトのリスト
            clips_info: クリップ情報のリスト
        
        Returns:
            機材名をキーとしたクリップ情報の辞書
        """
        clips_by_device = {}
        
        print(f"\n📷 機材ごとにクリップをグループ化中...")
        
        # media_filesとclips_infoを対応付け
        for media_file, clip_info in zip(media_files, clips_info):
            device_name = media_file.get_device_name(self.config.config)
            
            if device_name not in clips_by_device:
                clips_by_device[device_name] = []
            
            clips_by_device[device_name].append(clip_info)
        
        # グループ化の結果を表示
        for device_name, clips in clips_by_device.items():
            print(f"  📸 {device_name}: {len(clips)}個のクリップ")
        
        return clips_by_device
    
    def generate_with_transitions(self, media_files: List[MediaFile], 
                                 project_name: str, 
                                 timeline_name: str = None,
                                 transition_duration: float = 0.5) -> bool:
        """
        トランジション付きのタイムラインを生成
        
        Args:
            media_files: MediaFileオブジェクトのリスト
            project_name: プロジェクト名
            timeline_name: タイムライン名
            transition_duration: トランジションの長さ（秒）
        
        Returns:
            成功した場合True
        """
        # 基本的なタイムラインを生成
        if not self.generate(media_files, project_name, timeline_name):
            return False
        
        # TODO: トランジションの追加実装
        # DaVinci Resolve APIでトランジションを追加する機能は
        # APIの制限により直接的にはサポートされていない可能性がある
        
        return True
    
    def create_daily_timeline(self, media_files: List[MediaFile], 
                            project_name: str) -> bool:
        """
        日付ごとにグループ化したタイムラインを作成
        
        Args:
            media_files: MediaFileオブジェクトのリスト
            project_name: プロジェクト名
        
        Returns:
            成功した場合True
        """
        from .media_loader import MediaLoader
        
        # メディアローダーを使用して日付ごとにグループ化
        loader = MediaLoader(self.config.config)
        grouped_files = loader.group_by_date(media_files)
        
        if not grouped_files:
            print("日付ごとにグループ化できるファイルがありません")
            return False
        
        # 各日付ごとにタイムラインを作成（通常は1つのタイムラインに統合）
        all_timeline_name = f"VLOG_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # すべてのファイルを一つのタイムラインに追加
        result = self.generate(media_files, project_name, all_timeline_name)
        
        if result:
            print(f"\n日付ごとの統計:")
            for date_key, files in sorted(grouped_files.items()):
                print(f"  {date_key}: {len(files)}個のファイル")
        
        return result