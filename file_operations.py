"""
File Operations Module
Handles file deletion and moving operations with structure preservation
"""

import os
import shutil
from pathlib import Path
from typing import List, Tuple
import re


class FileOperations:
    """Handles file operations for duplicate management"""
    
    @staticmethod
    def delete_files(file_paths: List[str]) -> Tuple[int, int, List[str]]:
        """
        Delete specified files
        
        Args:
            file_paths: List of file paths to delete
        
        Returns:
            Tuple of (successful_count, failed_count, error_messages)
        """
        successful = 0
        failed = 0
        errors = []
        
        for filepath in file_paths:
            try:
                if os.path.exists(filepath):
                    os.remove(filepath)
                    successful += 1
                else:
                    errors.append(f"File not found: {filepath}")
                    failed += 1
            except PermissionError:
                errors.append(f"Permission denied: {filepath}")
                failed += 1
            except Exception as e:
                errors.append(f"Error deleting {filepath}: {str(e)}")
                failed += 1
        
        return successful, failed, errors
    
    @staticmethod
    def move_files(file_paths: List[str], temp_folder: str) -> Tuple[int, int, List[str]]:
        """
        Move files to temp folder preserving directory structure (format: temp_folder/C/path)
        
        Args:
            file_paths: List of file paths to move
            temp_folder: Destination temp folder path
        
        Returns:
            Tuple of (successful_count, failed_count, error_messages)
        """
        successful = 0
        failed = 0
        errors = []
        
        if not temp_folder:
            return 0, len(file_paths), ["No temp folder specified"]
        
        # Create temp folder if it doesn't exist
        try:
            os.makedirs(temp_folder, exist_ok=True)
        except Exception as e:
            return 0, len(file_paths), [f"Cannot create temp folder: {str(e)}"]
        
        for filepath in file_paths:
            try:
                if not os.path.exists(filepath):
                    errors.append(f"File not found: {filepath}")
                    failed += 1
                    continue
                
                # Get the destination path preserving structure
                dest_path = FileOperations._get_destination_path(filepath, temp_folder)
                
                # Create destination directory
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                
                # Move the file
                shutil.move(filepath, dest_path)
                successful += 1
                
            except PermissionError:
                errors.append(f"Permission denied: {filepath}")
                failed += 1
            except Exception as e:
                errors.append(f"Error moving {filepath}: {str(e)}")
                failed += 1
        
        return successful, failed, errors
    
    @staticmethod
    def _get_destination_path(source_path: str, temp_folder: str) -> str:
        r"""
        Get destination path preserving directory structure
        Format: temp_folder/C/Users/... for C:\Users\...
        
        Args:
            source_path: Original file path
            temp_folder: Base temp folder
        
        Returns:
            Full destination path
        """
        # Convert to absolute path
        abs_path = os.path.abspath(source_path)
        
        # Extract drive letter and path
        # Windows paths like C:\Users\... or \\network\share\...
        if len(abs_path) >= 2 and abs_path[1] == ':':
            # Standard Windows path with drive letter
            drive_letter = abs_path[0].upper()
            path_without_drive = abs_path[3:]  # Skip "C:\"
            
            # Create destination: temp_folder/C/Users/...
            dest_path = os.path.join(temp_folder, drive_letter, path_without_drive)
        elif abs_path.startswith('\\\\'):
            # UNC path (network share)
            # Convert \\server\share\path to temp_folder/network_server_share/path
            unc_parts = abs_path[2:].split('\\', 2)
            if len(unc_parts) >= 2:
                network_name = f"network_{unc_parts[0]}_{unc_parts[1]}"
                remaining_path = unc_parts[2] if len(unc_parts) > 2 else ""
                dest_path = os.path.join(temp_folder, network_name, remaining_path)
            else:
                # Fallback
                dest_path = os.path.join(temp_folder, "network", abs_path[2:])
        else:
            # Relative or unusual path - use as-is under temp folder
            # Remove any leading slashes/backslashes
            clean_path = abs_path.lstrip('\\/')
            dest_path = os.path.join(temp_folder, "other", clean_path)
        
        return dest_path
    
    @staticmethod
    def get_file_count_and_size(file_paths: List[str]) -> Tuple[int, int]:
        """
        Get count and total size of files
        
        Args:
            file_paths: List of file paths
        
        Returns:
            Tuple of (count, total_size_bytes)
        """
        count = 0
        total_size = 0
        
        for filepath in file_paths:
            try:
                if os.path.exists(filepath):
                    total_size += os.path.getsize(filepath)
                    count += 1
            except Exception:
                pass
        
        return count, total_size
    
    @staticmethod
    def format_size(size_bytes: int) -> str:
        """
        Format file size in human-readable format
        
        Args:
            size_bytes: Size in bytes
        
        Returns:
            Formatted string (e.g., "1.5 GB")
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
    
    @staticmethod
    def validate_temp_folder(temp_folder: str) -> Tuple[bool, str]:
        """
        Validate that temp folder is accessible and writable
        
        Args:
            temp_folder: Path to temp folder
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not temp_folder:
            return False, "No temp folder specified"
        
        # Check if folder exists or can be created
        try:
            os.makedirs(temp_folder, exist_ok=True)
        except Exception as e:
            return False, f"Cannot create temp folder: {str(e)}"
        
        # Check if writable
        if not os.access(temp_folder, os.W_OK):
            return False, "Temp folder is not writable"
        
        return True, ""
