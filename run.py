#!/usr/bin/env python3
"""
Entry point script for FPP Temperature Controller.

This script can be run directly from the root directory to avoid
relative import issues when running the main application.
"""

import sys
import os

if __name__ == "__main__":
    # Add the src directory to the Python path
    src_dir = os.path.join(os.path.dirname(__file__), 'src')
    sys.path.insert(0, src_dir)
    
    # Import and run the main function
    try:
        from main import main
        sys.exit(main())
    except ImportError as e:
        print(f"Import error: {e}")
        print("Trying alternative approach...")
        
        # Alternative: run as module from root directory
        import subprocess
        cmd = [sys.executable, '-m', 'src.main'] + sys.argv[1:]
        sys.exit(subprocess.run(cmd).returncode)
