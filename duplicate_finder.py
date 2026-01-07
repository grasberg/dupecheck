"""
Duplicate File Finder
Implements multiple strategies for finding duplicate files optimized for large video files
"""

import hashlib
import os
from pathlib import Path
from typing import Dict, List, Tuple, Callable
from collections import defaultdict
import time


class DuplicateFinder:
    """Finds duplicate files using various detection strategies"""
    
    def __init__(self, progress_callback: Callable = None, cancel_check: Callable = None):
        """
        Initialize DuplicateFinder
        
        Args:
            progress_callback: Function to call with progress updates (current_file, files_scanned, total_size_scanned)
            cancel_check: Function that returns True if scan should be cancelled
        """
        self.progress_callback = progress_callback
        self.cancel_check = cancel_check
        self.files_scanned = 0
        self.total_size_scanned = 0
        self.start_time = None
    
    def find_duplicates(self, directories: List[str], strategy: str = "Partial Hash") -> Dict[str, List[Dict]]:
        """
        Find duplicate files in given directories using specified strategy
        
        Args:
            directories: List of directory paths to scan
            strategy: Detection strategy ("Full Hash", "Partial Hash", "Size Only")
        
        Returns:
            Dictionary with hash/size as key and list of duplicate file info as value
            Each file info contains: path, size, modified_time
        """
        self.files_scanned = 0
        self.total_size_scanned = 0
        self.start_time = time.time()
        
        # Collect all files from directories
        all_files = []
        for directory in directories:
            if self._is_cancelled():
                return {}
            all_files.extend(self._get_all_files(directory))
        
        # Group files based on strategy
        if strategy == "Full Hash":
            return self._find_duplicates_full_hash(all_files)
        elif strategy == "Partial Hash":
            return self._find_duplicates_partial_hash(all_files)
        else:  # Size Only
            return self._find_duplicates_size_only(all_files)
    
    def _get_all_files(self, directory: str) -> List[str]:
        """Recursively get all files in a directory"""
        files = []
        print(f"[SCAN] Scanning directory: {directory}")
        try:
            for root, dirs, filenames in os.walk(directory):
                if self._is_cancelled():
                    break
                for filename in filenames:
                    filepath = os.path.join(root, filename)
                    if os.path.isfile(filepath):
                        files.append(filepath)
                        print(f"[FOUND] {filepath}")
        except (PermissionError, OSError) as e:
            print(f"[ERROR] Error accessing {directory}: {e}")
        print(f"[SCAN COMPLETE] Found {len(files)} files in {directory}")
        return files
    
    def _is_cancelled(self) -> bool:
        """Check if scan should be cancelled"""
        if self.cancel_check:
            return self.cancel_check()
        return False
    
    def _update_progress(self, current_file: str, file_size: int = 0):
        """Update progress callback with current status"""
        self.files_scanned += 1
        self.total_size_scanned += file_size
        
        if self.progress_callback:
            elapsed_time = time.time() - self.start_time if self.start_time else 0
            speed = (self.total_size_scanned / (1024 * 1024) / elapsed_time) if elapsed_time > 0 else 0
            self.progress_callback(current_file, self.files_scanned, self.total_size_scanned, speed, elapsed_time)
    
    def _get_file_info(self, filepath: str) -> Dict:
        """Get file information"""
        try:
            stat = os.stat(filepath)
            print(f"[FILE INFO] {filepath} - Size: {stat.st_size} bytes")
            return {
                'path': filepath,
                'size': stat.st_size,
                'modified_time': stat.st_mtime
            }
        except (OSError, FileNotFoundError) as e:
            print(f"[ERROR] Error getting file info for {filepath}: {e}")
            return None
    
    def _calculate_full_hash(self, filepath: str) -> str:
        """Calculate SHA256 hash of entire file using buffered reading"""
        print(f"[FULL HASH] Reading: {filepath}")
        hash_sha256 = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                # Read in 1MB chunks for efficiency with large files
                for chunk in iter(lambda: f.read(1024 * 1024), b''):
                    if self._is_cancelled():
                        return None
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except (IOError, OSError) as e:
            print(f"Error reading file {filepath}: {e}")
            return None
    
    def _calculate_partial_hash(self, filepath: str, sample_size: int = 1024 * 1024) -> str:
        """
        Calculate hash using samples from beginning, middle, and end of file
        
        Args:
            filepath: Path to file
            sample_size: Size of each sample in bytes (default 1MB)
        
        Returns:
            Hash string combining samples and file size
        """
        print(f"[PARTIAL HASH] Reading: {filepath}")
        hash_sha256 = hashlib.sha256()
        try:
            file_size = os.path.getsize(filepath)
            
            with open(filepath, 'rb') as f:
                # Read first sample
                first_chunk = f.read(sample_size)
                hash_sha256.update(first_chunk)
                
                if file_size > sample_size * 3:
                    # Read middle sample
                    f.seek(file_size // 2 - sample_size // 2)
                    middle_chunk = f.read(sample_size)
                    hash_sha256.update(middle_chunk)
                    
                    # Read last sample
                    f.seek(-sample_size, 2)  # 2 = from end of file
                    last_chunk = f.read(sample_size)
                    hash_sha256.update(last_chunk)
                elif file_size > sample_size:
                    # File is smaller than 3 samples, read end
                    f.seek(-min(sample_size, file_size - len(first_chunk)), 2)
                    last_chunk = f.read()
                    hash_sha256.update(last_chunk)
            
            # Include file size in hash to differentiate files with same samples but different sizes
            hash_sha256.update(str(file_size).encode())
            return hash_sha256.hexdigest()
            
        except (IOError, OSError) as e:
            print(f"Error reading file {filepath}: {e}")
            return None
    
    def _find_duplicates_full_hash(self, files: List[str]) -> Dict[str, List[Dict]]:
        """Find duplicates using full file SHA256 hash"""
        hash_map = defaultdict(list)
        
        for filepath in files:
            if self._is_cancelled():
                break
            
            file_info = self._get_file_info(filepath)
            if not file_info:
                continue
            
            self._update_progress(filepath, file_info['size'])
            
            file_hash = self._calculate_full_hash(filepath)
            if file_hash:
                hash_map[file_hash].append(file_info)
        
        # Return only groups with duplicates, sorted by oldest first
        return self._filter_and_sort_duplicates(hash_map)
    
    def _find_duplicates_partial_hash(self, files: List[str]) -> Dict[str, List[Dict]]:
        """Find duplicates using partial file hash (1MB samples)"""
        hash_map = defaultdict(list)
        
        for filepath in files:
            if self._is_cancelled():
                break
            
            file_info = self._get_file_info(filepath)
            if not file_info:
                continue
            
            self._update_progress(filepath, file_info['size'])
            
            file_hash = self._calculate_partial_hash(filepath)
            if file_hash:
                hash_map[file_hash].append(file_info)
        
        return self._filter_and_sort_duplicates(hash_map)
    
    def _find_duplicates_size_only(self, files: List[str]) -> Dict[str, List[Dict]]:
        """Find duplicates based on file size only"""
        size_map = defaultdict(list)
        
        for filepath in files:
            if self._is_cancelled():
                break
            
            file_info = self._get_file_info(filepath)
            if not file_info:
                continue
            
            self._update_progress(filepath, file_info['size'])
            
            # Use size as key
            size_key = str(file_info['size'])
            size_map[size_key].append(file_info)
        
        return self._filter_and_sort_duplicates(size_map)
    
    def _filter_and_sort_duplicates(self, file_map: Dict[str, List[Dict]]) -> Dict[str, List[Dict]]:
        """
        Filter to only groups with duplicates and sort by oldest first
        
        Args:
            file_map: Dictionary mapping hash/size to list of file info
        
        Returns:
            Filtered dictionary with only duplicate groups, files sorted by modification time
        """
        duplicates = {}
        
        for key, files in file_map.items():
            if len(files) > 1:  # Only keep groups with duplicates
                # Sort by modification time (oldest first)
                sorted_files = sorted(files, key=lambda x: x['modified_time'])
                duplicates[key] = sorted_files
        
        return duplicates
    
    def get_duplicate_stats(self, duplicates: Dict[str, List[Dict]]) -> Tuple[int, int, int]:
        """
        Calculate statistics about duplicates
        
        Returns:
            Tuple of (total_duplicate_files, total_groups, total_wasted_space_bytes)
        """
        total_files = 0
        total_groups = len(duplicates)
        total_wasted_space = 0
        
        for files in duplicates.values():
            # First file is the original, rest are duplicates
            total_files += len(files)
            if len(files) > 1:
                file_size = files[0]['size']
                # Wasted space = (number of duplicates - 1) * file size
                total_wasted_space += (len(files) - 1) * file_size
        
        return total_files, total_groups, total_wasted_space
