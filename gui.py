"""
GUI Module for Duplicate File Finder
CustomTkinter-based interface for duplicate detection and management
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import time
from datetime import datetime
from typing import Dict, List
from duplicate_finder import DuplicateFinder
from file_operations import FileOperations
from config_manager import ConfigManager


class DuplicateFinderGUI(ctk.CTk):
    """Main GUI application for duplicate file finder"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize configuration
        self.config = ConfigManager()
        
        # Set appearance mode from config
        ctk.set_appearance_mode(self.config.get_appearance_mode())
        ctk.set_default_color_theme("blue")
        
        # Window configuration
        self.title("Duplicate File Finder")
        geometry = self.config.get_window_geometry()
        self.geometry(geometry)
        
        # State variables
        self.selected_directories = self.config.get_selected_directories()
        self.duplicates = {}
        self.scan_thread = None
        self.cancel_scan = False
        self.duplicate_checkboxes = {}  # Store checkboxes for each file
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Create UI
        self._create_header()
        self._create_main_content()
        self._create_footer()
        
        # Bind window close event to save geometry
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _create_header(self):
        """Create header section with title and settings"""
        header_frame = ctk.CTkFrame(self)
        header_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Title
        title_label = ctk.CTkLabel(
            header_frame,
            text="Duplicate File Finder",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, padx=10, pady=10)
    
    def _create_main_content(self):
        """Create main content area"""
        content_frame = ctk.CTkFrame(self)
        content_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_rowconfigure(2, weight=1)
        
        # Directory selection section
        self._create_directory_section(content_frame)
        
        # Settings section
        self._create_settings_section(content_frame)
        
        # Results section
        self._create_results_section(content_frame)
    
    def _create_directory_section(self, parent):
        """Create directory selection section"""
        dir_frame = ctk.CTkFrame(parent)
        dir_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        dir_frame.grid_columnconfigure(1, weight=1)
        
        # Label
        ctk.CTkLabel(
            dir_frame,
            text="Directories to Scan:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=5, sticky="w")
        
        # Directory list
        self.dir_listbox = ctk.CTkTextbox(dir_frame, height=100)
        self.dir_listbox.grid(row=1, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        self._update_directory_list()
        
        # Buttons
        button_frame = ctk.CTkFrame(dir_frame)
        button_frame.grid(row=2, column=0, columnspan=2, padx=10, pady=5)
        
        ctk.CTkButton(
            button_frame,
            text="Add Directory",
            command=self._add_directory
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="Remove Last",
            command=self._remove_directory
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="Clear All",
            command=self._clear_directories
        ).pack(side="left", padx=5)
    
    def _create_settings_section(self, parent):
        """Create settings section"""
        settings_frame = ctk.CTkFrame(parent)
        settings_frame.grid(row=1, column=0, padx=10, pady=10, sticky="ew")
        settings_frame.grid_columnconfigure(1, weight=1)
        
        # Detection strategy
        ctk.CTkLabel(
            settings_frame,
            text="Detection Strategy:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=5, sticky="w")
        
        self.strategy_var = ctk.StringVar(value=self.config.get_detection_strategy())
        self.strategy_selector = ctk.CTkSegmentedButton(
            settings_frame,
            values=["Full Hash", "Partial Hash", "Size Only"],
            variable=self.strategy_var,
            command=self._on_strategy_change
        )
        self.strategy_selector.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        
        # Temp folder
        ctk.CTkLabel(
            settings_frame,
            text="Temp Folder:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).grid(row=1, column=0, padx=10, pady=5, sticky="w")
        
        temp_frame = ctk.CTkFrame(settings_frame)
        temp_frame.grid(row=1, column=1, padx=10, pady=5, sticky="ew")
        temp_frame.grid_columnconfigure(0, weight=1)
        
        self.temp_folder_entry = ctk.CTkEntry(temp_frame)
        self.temp_folder_entry.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        self.temp_folder_entry.insert(0, self.config.get_temp_folder())
        
        ctk.CTkButton(
            temp_frame,
            text="Browse",
            command=self._browse_temp_folder,
            width=100
        ).grid(row=0, column=1)
        
        # Scan button
        self.scan_button = ctk.CTkButton(
            settings_frame,
            text="Start Scan",
            command=self._start_scan,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=40
        )
        self.scan_button.grid(row=2, column=0, columnspan=2, padx=10, pady=10, sticky="ew")
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(settings_frame)
        self.progress_bar.grid(row=3, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        self.progress_bar.set(0)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            settings_frame,
            text="Ready to scan",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.grid(row=4, column=0, columnspan=2, padx=10, pady=5)
    
    def _create_results_section(self, parent):
        """Create results display section"""
        results_frame = ctk.CTkFrame(parent)
        results_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        results_frame.grid_columnconfigure(0, weight=1)
        results_frame.grid_rowconfigure(1, weight=1)
        
        # Header
        header_frame = ctk.CTkFrame(results_frame)
        header_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header_frame,
            text="Duplicate Files:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=10)
        
        self.results_info_label = ctk.CTkLabel(
            header_frame,
            text="No scan performed yet",
            font=ctk.CTkFont(size=12)
        )
        self.results_info_label.pack(side="left", padx=10)
        
        # Scrollable results area
        self.results_scroll = ctk.CTkScrollableFrame(results_frame)
        self.results_scroll.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.results_scroll.grid_columnconfigure(0, weight=1)
        
        # Action buttons
        action_frame = ctk.CTkFrame(results_frame)
        action_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="ew")
        
        self.delete_button = ctk.CTkButton(
            action_frame,
            text="Delete Selected",
            command=self._delete_selected,
            fg_color="red",
            hover_color="darkred"
        )
        self.delete_button.pack(side="left", padx=5, expand=True, fill="x")
        
        self.move_button = ctk.CTkButton(
            action_frame,
            text="Move Selected to Temp Folder",
            command=self._move_selected,
            fg_color="orange",
            hover_color="darkorange"
        )
        self.move_button.pack(side="left", padx=5, expand=True, fill="x")
    
    def _create_footer(self):
        """Create footer section"""
        footer_frame = ctk.CTkFrame(self)
        footer_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="ew")
        
        ctk.CTkLabel(
            footer_frame,
            text="Duplicate File Finder - Video File Optimizer",
            font=ctk.CTkFont(size=10)
        ).pack(pady=5)
    
    def _add_directory(self):
        """Add directory to scan list"""
        directory = filedialog.askdirectory(title="Select Directory to Scan")
        if directory and directory not in self.selected_directories:
            self.selected_directories.append(directory)
            self.config.add_directory(directory)
            self._update_directory_list()
    
    def _remove_directory(self):
        """Remove last directory from list"""
        if self.selected_directories:
            removed = self.selected_directories.pop()
            self.config.remove_directory(removed)
            self._update_directory_list()
    
    def _clear_directories(self):
        """Clear all directories"""
        self.selected_directories.clear()
        self.config.set_selected_directories([])
        self._update_directory_list()
    
    def _update_directory_list(self):
        """Update directory listbox display"""
        self.dir_listbox.configure(state="normal")
        self.dir_listbox.delete("1.0", "end")
        for i, directory in enumerate(self.selected_directories, 1):
            self.dir_listbox.insert("end", f"{i}. {directory}\n")
        if not self.selected_directories:
            self.dir_listbox.insert("end", "No directories selected")
        self.dir_listbox.configure(state="disabled")
    
    def _browse_temp_folder(self):
        """Browse for temp folder"""
        folder = filedialog.askdirectory(title="Select Temp Folder")
        if folder:
            self.temp_folder_entry.delete(0, "end")
            self.temp_folder_entry.insert(0, folder)
            self.config.set_temp_folder(folder)
    
    def _on_strategy_change(self, value):
        """Handle strategy change"""
        self.config.set_detection_strategy(value)
    
    def _start_scan(self):
        """Start duplicate scan"""
        if not self.selected_directories:
            messagebox.showwarning("No Directories", "Please select at least one directory to scan.")
            return
        
        if self.scan_thread and self.scan_thread.is_alive():
            # Cancel ongoing scan
            self.cancel_scan = True
            self.scan_button.configure(text="Start Scan")
            return
        
        # Start new scan
        self.cancel_scan = False
        self.duplicates.clear()
        self.duplicate_checkboxes.clear()
        self._clear_results()
        
        self.scan_button.configure(text="Cancel Scan")
        self.progress_bar.set(0)
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()
        
        # Start scan in thread
        self.scan_thread = threading.Thread(target=self._scan_worker, daemon=True)
        self.scan_thread.start()
    
    def _scan_worker(self):
        """Worker thread for scanning"""
        try:
            finder = DuplicateFinder(
                progress_callback=self._update_scan_progress,
                cancel_check=lambda: self.cancel_scan
            )
            
            strategy = self.strategy_var.get()
            self.duplicates = finder.find_duplicates(self.selected_directories, strategy)
            
            # Update UI in main thread
            self.after(0, self._scan_complete)
            
        except Exception as e:
            self.after(0, lambda: self._scan_error(str(e)))
    
    def _update_scan_progress(self, current_file, files_scanned, total_size, speed, elapsed_time):
        """Update progress during scan"""
        # Truncate long file paths
        display_file = current_file
        if len(display_file) > 60:
            display_file = "..." + display_file[-57:]
        
        status_text = f"Scanning: {files_scanned} files | {FileOperations.format_size(total_size)} | {speed:.1f} MB/s | {elapsed_time:.0f}s\n{display_file}"
        
        self.after(0, lambda: self.status_label.configure(text=status_text))
    
    def _scan_complete(self):
        """Handle scan completion"""
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")
        self.progress_bar.set(1.0)
        self.scan_button.configure(text="Start Scan")
        
        if self.cancel_scan:
            self.status_label.configure(text="Scan cancelled")
            return
        
        # Display results
        self._display_results()
        
        # Update status
        total_files, total_groups, wasted_space = DuplicateFinder(None, None).get_duplicate_stats(self.duplicates)
        status_text = f"Scan complete: {total_groups} duplicate groups found, {total_files} files, {FileOperations.format_size(wasted_space)} wasted space"
        self.status_label.configure(text=status_text)
    
    def _scan_error(self, error_message):
        """Handle scan error"""
        self.progress_bar.stop()
        self.progress_bar.set(0)
        self.scan_button.configure(text="Start Scan")
        self.status_label.configure(text=f"Error: {error_message}")
        messagebox.showerror("Scan Error", f"An error occurred during scanning:\n{error_message}")
    
    def _display_results(self):
        """Display duplicate results"""
        self._clear_results()
        
        if not self.duplicates:
            no_dupes_label = ctk.CTkLabel(
                self.results_scroll,
                text="No duplicates found!",
                font=ctk.CTkFont(size=16)
            )
            no_dupes_label.pack(pady=20)
            self.results_info_label.configure(text="No duplicates found")
            return
        
        # Update info label
        total_files, total_groups, wasted_space = DuplicateFinder(None, None).get_duplicate_stats(self.duplicates)
        self.results_info_label.configure(
            text=f"{total_groups} groups | {total_files} files | {FileOperations.format_size(wasted_space)} wasted"
        )
        
        # Display each duplicate group
        for group_idx, (hash_key, files) in enumerate(self.duplicates.items(), 1):
            self._create_duplicate_group(group_idx, hash_key, files)
    
    def _create_duplicate_group(self, group_idx, hash_key, files):
        """Create UI for a duplicate group"""
        # Group frame
        group_frame = ctk.CTkFrame(self.results_scroll)
        group_frame.pack(fill="x", padx=5, pady=5)
        group_frame.grid_columnconfigure(0, weight=1)
        
        # Group header
        file_size = files[0]['size']
        wasted = (len(files) - 1) * file_size
        header_text = f"Group {group_idx}: {len(files)} files | Size: {FileOperations.format_size(file_size)} | Wasted: {FileOperations.format_size(wasted)}"
        
        header_label = ctk.CTkLabel(
            group_frame,
            text=header_text,
            font=ctk.CTkFont(size=13, weight="bold")
        )
        header_label.grid(row=0, column=0, padx=10, pady=5, sticky="w")
        
        # Select all except oldest button
        select_btn = ctk.CTkButton(
            group_frame,
            text="Select All Except Oldest",
            command=lambda gf=files: self._select_all_except_oldest(gf),
            width=180,
            height=28
        )
        select_btn.grid(row=0, column=1, padx=10, pady=5)
        
        # File list
        for file_idx, file_info in enumerate(files):
            self._create_file_entry(group_frame, file_idx + 1, file_info, is_oldest=(file_idx == 0))
    
    def _create_file_entry(self, parent, row, file_info, is_oldest=False):
        """Create UI for a single file entry"""
        file_frame = ctk.CTkFrame(parent)
        file_frame.grid(row=row, column=0, columnspan=2, padx=10, pady=2, sticky="ew")
        file_frame.grid_columnconfigure(1, weight=1)
        
        # Checkbox
        checkbox_var = ctk.BooleanVar(value=False)
        checkbox = ctk.CTkCheckBox(file_frame, text="", variable=checkbox_var, width=30)
        checkbox.grid(row=0, column=0, padx=5)
        
        # Store checkbox reference
        self.duplicate_checkboxes[file_info['path']] = checkbox_var
        
        # File info
        filepath = file_info['path']
        file_size = FileOperations.format_size(file_info['size'])
        file_date = datetime.fromtimestamp(file_info['modified_time']).strftime("%Y-%m-%d %H:%M:%S")
        
        # Label color and text based on oldest
        if is_oldest:
            label_text = f"📁 OLDEST (Keep?) - {filepath}\n    Size: {file_size} | Modified: {file_date}"
            text_color = ("green", "lightgreen")
        else:
            label_text = f"📁 {filepath}\n    Size: {file_size} | Modified: {file_date}"
            text_color = None
        
        file_label = ctk.CTkLabel(
            file_frame,
            text=label_text,
            font=ctk.CTkFont(size=11),
            anchor="w",
            justify="left"
        )
        if text_color:
            file_label.configure(text_color=text_color)
        file_label.grid(row=0, column=1, padx=5, sticky="w")
    
    def _select_all_except_oldest(self, files):
        """Select all files in group except the oldest"""
        for idx, file_info in enumerate(files):
            if idx == 0:  # Skip oldest
                if file_info['path'] in self.duplicate_checkboxes:
                    self.duplicate_checkboxes[file_info['path']].set(False)
            else:
                if file_info['path'] in self.duplicate_checkboxes:
                    self.duplicate_checkboxes[file_info['path']].set(True)
    
    def _clear_results(self):
        """Clear results display"""
        for widget in self.results_scroll.winfo_children():
            widget.destroy()
        self.duplicate_checkboxes.clear()
    
    def _delete_selected(self):
        """Delete selected files"""
        selected_files = self._get_selected_files()
        
        if not selected_files:
            messagebox.showwarning("No Selection", "Please select files to delete.")
            return
        
        count, total_size = FileOperations.get_file_count_and_size(selected_files)
        
        # Confirmation dialog
        response = messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to PERMANENTLY DELETE {count} files?\n\n"
            f"Total size: {FileOperations.format_size(total_size)}\n\n"
            f"This action cannot be undone!"
        )
        
        if not response:
            return
        
        # Perform deletion
        self.status_label.configure(text="Deleting files...")
        successful, failed, errors = FileOperations.delete_files(selected_files)
        
        # Show results
        result_msg = f"Deleted {successful} files successfully."
        if failed > 0:
            result_msg += f"\n{failed} files failed to delete."
            if errors:
                result_msg += "\n\nErrors:\n" + "\n".join(errors[:5])
                if len(errors) > 5:
                    result_msg += f"\n... and {len(errors) - 5} more errors"
        
        messagebox.showinfo("Deletion Complete", result_msg)
        self.status_label.configure(text=f"Deleted {successful} files")
        
        # Refresh results
        self._start_scan()
    
    def _move_selected(self):
        """Move selected files to temp folder"""
        selected_files = self._get_selected_files()
        
        if not selected_files:
            messagebox.showwarning("No Selection", "Please select files to move.")
            return
        
        temp_folder = self.temp_folder_entry.get().strip()
        if not temp_folder:
            messagebox.showwarning("No Temp Folder", "Please specify a temp folder.")
            return
        
        # Validate temp folder
        is_valid, error_msg = FileOperations.validate_temp_folder(temp_folder)
        if not is_valid:
            messagebox.showerror("Invalid Temp Folder", error_msg)
            return
        
        count, total_size = FileOperations.get_file_count_and_size(selected_files)
        
        # Confirmation dialog
        response = messagebox.askyesno(
            "Confirm Move",
            f"Move {count} files to temp folder?\n\n"
            f"Total size: {FileOperations.format_size(total_size)}\n"
            f"Destination: {temp_folder}\n\n"
            f"Directory structure will be preserved."
        )
        
        if not response:
            return
        
        # Perform move
        self.status_label.configure(text="Moving files...")
        successful, failed, errors = FileOperations.move_files(selected_files, temp_folder)
        
        # Show results
        result_msg = f"Moved {successful} files successfully."
        if failed > 0:
            result_msg += f"\n{failed} files failed to move."
            if errors:
                result_msg += "\n\nErrors:\n" + "\n".join(errors[:5])
                if len(errors) > 5:
                    result_msg += f"\n... and {len(errors) - 5} more errors"
        
        messagebox.showinfo("Move Complete", result_msg)
        self.status_label.configure(text=f"Moved {successful} files")
        
        # Refresh results
        self._start_scan()
    
    def _get_selected_files(self) -> List[str]:
        """Get list of selected file paths"""
        selected = []
        for filepath, checkbox_var in self.duplicate_checkboxes.items():
            if checkbox_var.get():
                selected.append(filepath)
        return selected
    
    def _on_closing(self):
        """Handle window closing"""
        # Save window geometry
        geometry = self.geometry()
        self.config.set_window_geometry(geometry)
        
        # Cancel any ongoing scan
        if self.scan_thread and self.scan_thread.is_alive():
            self.cancel_scan = True
            self.scan_thread.join(timeout=2)
        
        self.destroy()
