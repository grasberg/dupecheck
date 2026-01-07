"""
Configuration Manager for Duplicate File Finder
Handles loading and saving user settings to JSON file
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any


class ConfigManager:
    """Manages application configuration with auto-save functionality"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = self._load_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Returns default configuration settings"""
        return {
            "temp_folder": "",
            "detection_strategy": "Partial Hash",  # Default for video files
            "appearance_mode": "system",
            "selected_directories": [],
            "window_geometry": "1000x700",
            "window_position": None
        }
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                # Merge with defaults to handle new settings
                default_config = self._get_default_config()
                default_config.update(config)
                return default_config
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading config: {e}. Using defaults.")
                return self._get_default_config()
        else:
            return self._get_default_config()
    
    def save_config(self) -> None:
        """Save current configuration to JSON file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving config: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value"""
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set a configuration value and auto-save"""
        self.config[key] = value
        self.save_config()
    
    def get_temp_folder(self) -> str:
        """Get temp folder path"""
        return self.config.get("temp_folder", "")
    
    def set_temp_folder(self, path: str) -> None:
        """Set temp folder path and save"""
        self.set("temp_folder", path)
    
    def get_detection_strategy(self) -> str:
        """Get selected detection strategy"""
        return self.config.get("detection_strategy", "Partial Hash")
    
    def set_detection_strategy(self, strategy: str) -> None:
        """Set detection strategy and save"""
        self.set("detection_strategy", strategy)
    
    def get_selected_directories(self) -> List[str]:
        """Get list of selected directories"""
        return self.config.get("selected_directories", [])
    
    def set_selected_directories(self, directories: List[str]) -> None:
        """Set selected directories and save"""
        self.set("selected_directories", directories)
    
    def add_directory(self, directory: str) -> None:
        """Add a directory to the list and save"""
        directories = self.get_selected_directories()
        if directory not in directories:
            directories.append(directory)
            self.set_selected_directories(directories)
    
    def remove_directory(self, directory: str) -> None:
        """Remove a directory from the list and save"""
        directories = self.get_selected_directories()
        if directory in directories:
            directories.remove(directory)
            self.set_selected_directories(directories)
    
    def get_appearance_mode(self) -> str:
        """Get appearance mode"""
        return self.config.get("appearance_mode", "system")
    
    def set_appearance_mode(self, mode: str) -> None:
        """Set appearance mode and save"""
        self.set("appearance_mode", mode)
    
    def get_window_geometry(self) -> str:
        """Get window geometry (size)"""
        return self.config.get("window_geometry", "1000x700")
    
    def set_window_geometry(self, geometry: str) -> None:
        """Set window geometry and save"""
        self.set("window_geometry", geometry)
    
    def get_window_position(self) -> str:
        """Get window position"""
        return self.config.get("window_position")
    
    def set_window_position(self, position: str) -> None:
        """Set window position and save"""
        self.set("window_position", position)
