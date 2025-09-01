"""設定管理モジュール"""

import os
from pathlib import Path
from typing import Dict, Any
import yaml


class Config:
    """アプリケーション設定を管理するクラス"""
    
    DEFAULT_CONFIG = {
        'still_image_duration': 3.0,  # 静止画のデフォルト表示時間（秒）
        'timeline': {
            'fps': 30,  # フレームレート
            'resolution': {
                'width': 1920,
                'height': 1080
            }
        },
        'media': {
            'supported_image_formats': ['.jpg', '.jpeg', '.png', '.tiff', '.bmp'],
            'supported_video_formats': ['.mp4', '.mov', '.avi', '.mkv', '.m4v']
        },
        'timezone': 'Asia/Tokyo',  # デフォルトタイムゾーン
        'sort_by_datetime': True,  # 撮影日時でソートするか
    }
    
    def __init__(self, config_path: Path = None):
        """
        コンストラクタ
        
        Args:
            config_path: 設定ファイルのパス
        """
        self.config_path = config_path or Path.home() / '.davinci_vlog' / 'config.yaml'
        self.config = self.DEFAULT_CONFIG.copy()
        self.load()
    
    def load(self) -> None:
        """設定ファイルから設定を読み込む"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    user_config = yaml.safe_load(f)
                    if user_config:
                        self._merge_config(self.config, user_config)
            except Exception as e:
                print(f"設定ファイルの読み込みに失敗しました: {e}")
    
    def save(self) -> None:
        """現在の設定をファイルに保存"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
    
    def _merge_config(self, base: Dict[str, Any], update: Dict[str, Any]) -> None:
        """
        設定をマージする
        
        Args:
            base: ベースとなる設定
            update: 更新する設定
        """
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        設定値を取得
        
        Args:
            key: キー（ドット区切りでネストを指定可能）
            default: デフォルト値
        
        Returns:
            設定値
        """
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any) -> None:
        """
        設定値を設定
        
        Args:
            key: キー（ドット区切りでネストを指定可能）
            value: 設定する値
        """
        keys = key.split('.')
        target = self.config
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        target[keys[-1]] = value