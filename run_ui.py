# run_ui.py
import sys
import os

# Add project root to sys.path to allow importing budget_tracker.app
# This assumes run_ui.py is in the project root directory.
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from budget_tracker.app.main import start_ui # Use the renamed function

if __name__ == '__main__':
    print("Starting PyQt5 UI application...")
    start_ui()
