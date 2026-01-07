"""
Duplicate File Finder - Main Entry Point
A GUI application for finding and managing duplicate video files
"""

from gui import DuplicateFinderGUI


def main():
    """Main entry point for the application"""
    app = DuplicateFinderGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
