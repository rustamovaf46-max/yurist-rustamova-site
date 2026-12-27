"""Compatibility entry point; all languages now use one consent installer."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name('install-analytics.py')),run_name='__main__')
