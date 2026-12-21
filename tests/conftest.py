"""
Pytest configuration and fixtures for tactics-rpg tests.
"""
import sys
import os

# Add python/ directory to path so imports work
python_dir = os.path.join(os.path.dirname(__file__), '..', 'python')
sys.path.insert(0, python_dir)
