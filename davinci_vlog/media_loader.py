"""メディアファイル読み込みモジュール"""

import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
import exifread
import cv2
from PIL import Image
from dateutil import parser
import pytz


class MediaFile:
    """メディアファイルを表現するクラス"""
    
    def __init__(self, file_path: Path, timezone: str = 'Asia/Tokyo', config: Dict[str, Any] = None):
        """
        コンストラクタ
        
        Args:
            file_path: ファイルパス
            timezone: タイムゾーン
        """
        self.file_path = file_path
        self.timezone = pytz.timezone(timezone)
        self.config = config or {}
        self.file_type = self._determine_file_type()
        self.metadata = {}
        self.datetime = None
        self.duration = None
        self.device_info = None  # 機材情報（Make/Model）
        
        self._load_metadata()
    
    def _determine_file_type(self) -> str:
        """ファイルタイプを判定"""
        ext = self.file_path.suffix.lower()
        image_exts = ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']
        video_exts = ['.mp4', '.mov', '.avi', '.mkv', '.m4v']
        
        if ext in image_exts:
            return 'image'
        elif ext in video_exts:
            return 'video'
        else:
            return 'unknown'
    
    def _load_metadata(self) -> None:
        """メタデータを読み込む"""
        if self.file_type == 'image':
            self._load_image_metadata()
        elif self.file_type == 'video':
            self._load_video_metadata()
        
        # ファイルの更新日時をフォールバックとして使用
        if self.datetime is None:
            stat = self.file_path.stat()
            self.datetime = datetime.fromtimestamp(stat.st_mtime, tz=self.timezone)
    
    def _load_image_metadata(self) -> None:
        """画像のメタデータを読み込む"""
        try:
            # EXIF情報の取得
            with open(self.file_path, 'rb') as f:
                tags = exifread.process_file(f, details=False)
                
                # 撮影日時の取得
                datetime_tags = [
                    'EXIF DateTimeOriginal',
                    'EXIF DateTimeDigitized',
                    'Image DateTime'
                ]
                
                for tag in datetime_tags:
                    if tag in tags:
                        datetime_str = str(tags[tag])
                        try:
                            # EXIFの日時形式: YYYY:MM:DD HH:MM:SS
                            dt = datetime.strptime(datetime_str, '%Y:%m:%d %H:%M:%S')
                            # タイムゾーンを設定
                            self.datetime = self.timezone.localize(dt)
                            break
                        except ValueError:
                            continue
                
                # 機材情報の取得
                make = tags.get('Image Make', '')
                model = tags.get('Image Model', '')
                if make or model:
                    self.device_info = {
                        'make': str(make).strip() if make else '',
                        'model': str(model).strip() if model else '',
                        'device_name': f"{str(make).strip()}/{str(model).strip()}".strip('/')
                    }
                
                # その他のメタデータを保存
                self.metadata['exif'] = {str(k): str(v) for k, v in tags.items()}
            
            # 画像サイズの取得
            with Image.open(self.file_path) as img:
                self.metadata['width'] = img.width
                self.metadata['height'] = img.height
                
        except Exception as e:
            print(f"画像メタデータの読み込みエラー ({self.file_path}): {e}")
    
    def _load_video_metadata(self) -> None:
        """動画のメタデータを読み込む"""
        try:
            cap = cv2.VideoCapture(str(self.file_path))
            
            # 動画の情報を取得
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            if fps > 0:
                self.duration = frame_count / fps
            
            self.metadata['fps'] = fps
            self.metadata['frame_count'] = frame_count
            self.metadata['width'] = width
            self.metadata['height'] = height
            self.metadata['duration'] = self.duration
            
            cap.release()
            
            # 動画ファイルにはEXIFがないため、ファイル名から日時を推測を試みる
            self._try_parse_datetime_from_filename()
            
            # 動画ファイルの場合、ファイル名から機材情報を推測
            self._try_detect_device_from_filename()
            
        except Exception as e:
            print(f"動画メタデータの読み込みエラー ({self.file_path}): {e}")
    
    def _try_parse_datetime_from_filename(self) -> None:
        """ファイル名から日時を解析を試みる"""
        filename = self.file_path.stem
        
        # 一般的な日時パターンを試す
        patterns = [
            r'\d{8}_\d{6}',  # YYYYMMDD_HHMMSS
            r'\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}',  # YYYY-MM-DD_HH-MM-SS
            r'\d{14}',  # YYYYMMDDHHMMSS
        ]
        
        import re
        for pattern in patterns:
            match = re.search(pattern, filename)
            if match:
                try:
                    dt = parser.parse(match.group(), fuzzy=False)
                    self.datetime = self.timezone.localize(dt)
                    return
                except:
                    continue
    
    def _try_detect_device_from_filename(self) -> None:
        """ファイル名から機材を推測する"""
        filename = self.file_path.name
        
        # 設定からファイル名パターンを取得
        filename_patterns = self.config.get('tracks', {}).get('filename_device_patterns', [])
        
        if not filename_patterns:
            # デフォルトパターンを使用
            filename_patterns = [
                {'pattern': r'^IMG_\d{4}\.(MOV|MP4)$', 'device_name': 'iPhone/iPad'},
                {'pattern': r'^(GH|GP|GX)\d{6}\.(MP4|MOV)$', 'device_name': 'GoPro'},
                {'pattern': r'^GOPR\d{4}\.(MP4|MOV)$', 'device_name': 'GoPro'},
                {'pattern': r'^DJI_\d{4}\.(MP4|MOV)$', 'device_name': 'DJI'},
                {'pattern': r'^(C\d{4}|DSC\d{5})\.(MP4|MOV)$', 'device_name': 'Sony'},
                {'pattern': r'^MVI_\d{4}\.(MOV|MP4)$', 'device_name': 'Canon'},
                {'pattern': r'^P\d{7}\.(MP4|MOV)$', 'device_name': 'Panasonic'},
                {'pattern': r'^(VID|LRV)_\d{8}_\d{6}.*\.(MP4|MOV|INSV)$', 'device_name': 'Insta360'},
            ]
        
        import re
        for pattern_config in filename_patterns:
            pattern = pattern_config.get('pattern', '')
            device_name = pattern_config.get('device_name', '')
            
            if pattern and device_name:
                try:
                    if re.match(pattern, filename, re.IGNORECASE):
                        self.device_info = {
                            'make': '',
                            'model': '',
                            'device_name': device_name,
                            'detected_from': 'filename'
                        }
                        print(f"  🎥 {filename} → {device_name} (ファイル名パターンで検出)")
                        return
                except re.error:
                    continue
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式に変換"""
        return {
            'file_path': str(self.file_path),
            'file_type': self.file_type,
            'datetime': self.datetime.isoformat() if self.datetime else None,
            'duration': self.duration,
            'metadata': self.metadata,
            'device_info': self.device_info
        }
    
    def get_device_name(self, config: Dict[str, Any]) -> str:
        """機材名を取得（設定に基づいてマッピング）
        
        Args:
            config: 設定辞書
        
        Returns:
            機材名文字列
        """
        # tracksがNoneの場合の対処
        tracks_config = config.get('tracks') or {}
        
        if not self.device_info:
            # 機材情報がない場合はデフォルト名を返す
            return tracks_config.get('default_track_name', 'その他')
        
        device_key = self.device_info.get('device_name', '')
        
        # カスタムマッピングがあれば使用
        device_mapping = tracks_config.get('device_name_mapping') or {}
        if device_mapping and device_key in device_mapping:
            return device_mapping[device_key]
        
        # マッピングがなければ機材名をそのまま使用
        if device_key:
            return device_key
        
        # 機材名が空の場合はデフォルト名を返す
        return tracks_config.get('default_track_name', 'その他')


class MediaLoader:
    """メディアファイルを読み込むクラス"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        コンストラクタ
        
        Args:
            config: 設定辞書
        """
        self.config = config
        self.timezone = config.get('timezone', 'Asia/Tokyo')
        self.supported_image_formats = config.get('media', {}).get(
            'supported_image_formats', ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']
        )
        self.supported_video_formats = config.get('media', {}).get(
            'supported_video_formats', ['.mp4', '.mov', '.avi', '.mkv', '.m4v']
        )
    
    def load_directory(self, directory_path: Union[str, Path]) -> List[MediaFile]:
        """
        ディレクトリからメディアファイルを読み込む
        
        Args:
            directory_path: ディレクトリパス
        
        Returns:
            MediaFileオブジェクトのリスト
        """
        directory_path = Path(directory_path)
        if not directory_path.exists():
            raise ValueError(f"ディレクトリが存在しません: {directory_path}")
        
        media_files = []
        supported_formats = self.supported_image_formats + self.supported_video_formats
        
        # サブディレクトリを含めて再帰的に検索
        for file_path in directory_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in supported_formats:
                media_file = MediaFile(file_path, self.timezone, self.config)
                media_files.append(media_file)
                print(f"読み込み: {file_path.name}")
        
        # 撮影日時でソート
        if self.config.get('sort_by_datetime', True):
            media_files.sort(key=lambda x: x.datetime or datetime.min.replace(tzinfo=pytz.UTC))
        
        return media_files
    
    def group_by_date(self, media_files: List[MediaFile]) -> Dict[str, List[MediaFile]]:
        """
        メディアファイルを日付ごとにグループ化
        
        Args:
            media_files: MediaFileオブジェクトのリスト
        
        Returns:
            日付をキーとしたMediaFileリストの辞書
        """
        grouped = {}
        for media_file in media_files:
            if media_file.datetime:
                date_key = media_file.datetime.strftime('%Y-%m-%d')
                if date_key not in grouped:
                    grouped[date_key] = []
                grouped[date_key].append(media_file)
        
        return grouped
    
    def group_by_device(self, media_files: List[MediaFile]) -> Dict[str, List[MediaFile]]:
        """
        メディアファイルを機材ごとにグループ化
        
        Args:
            media_files: MediaFileオブジェクトのリスト
        
        Returns:
            機材名をキーとしたMediaFileリストの辞書
        """
        grouped = {}
        for media_file in media_files:
            device_name = media_file.get_device_name(self.config)
            if device_name not in grouped:
                grouped[device_name] = []
            grouped[device_name].append(media_file)
        
        return grouped