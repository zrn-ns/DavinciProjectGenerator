"""設定管理モジュール"""

import os
from pathlib import Path
from typing import Dict, Any
import yaml
import json


class Config:
    """アプリケーション設定を管理するクラス"""
    
    @classmethod
    def _load_default_config(cls) -> Dict[str, Any]:
        """デフォルト設定ファイルを読み込む"""
        default_config_path = Path(__file__).parent.parent / 'default_config.yaml'
        try:
            with open(default_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                if config:
                    return config
        except Exception as e:
            print(f"⚠️ デフォルト設定ファイルの読み込みに失敗: {e}")
        
        # フォールバック用のミニマム設定
        return {
            'davinci_resolve': {
                'auto_launch_headless': True,
                'launch_timeout': 30
            },
            'media': {
                'supported_image_formats': ['.jpg', '.jpeg', '.png', '.tiff', '.bmp'],
                'supported_video_formats': ['.mp4', '.mov', '.avi', '.mkv', '.m4v']
            },
            'timezone': 'Asia/Tokyo',
            'sort_by_datetime': True,
            'tracks': {
                'split_by_device': True,
                'default_track_name': 'その他'
            }
        }
    
    def __init__(self, config_path: Path = None):
        """
        コンストラクタ
        
        Args:
            config_path: 設定ファイルのパス
        """
        self.config_path = config_path or Path.home() / '.davinci_vlog' / 'config.yaml'
        self.was_path_specified = config_path is not None
        self.config = self._load_default_config()
        self.load()
    
    def load(self) -> None:
        """設定ファイルから設定を読み込む"""
        # パス情報を表示
        path_type = "指定されたパス" if self.was_path_specified else "デフォルトパス"
        print(f"🔧 設定ファイル読み込み - {path_type}: {self.config_path}")
        
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    user_config = yaml.safe_load(f)
                    if user_config:
                        self._merge_config(self.config, user_config)
                        print(f"✅ 設定ファイルを正常に読み込みました")
                        print("📋 読み込まれた設定内容:")
                        # 設定内容を読みやすい形式で出力
                        print(json.dumps(self.config, indent=2, ensure_ascii=False))
                    else:
                        print(f"⚠️  設定ファイルが空です")
                        print("📋 デフォルト設定を使用します:")
                        print(json.dumps(self.config, indent=2, ensure_ascii=False))
            except Exception as e:
                print(f"❌ 設定ファイルの読み込みに失敗しました: {e}")
                print("📋 デフォルト設定を使用します:")
                print(json.dumps(self.config, indent=2, ensure_ascii=False))
        else:
            print(f"ℹ️  設定ファイルが見つかりません")
            print("📋 default_config.yamlからデフォルト設定を使用します:")
            print(json.dumps(self.config, indent=2, ensure_ascii=False))
    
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