"""
Pytest configuration for aes70py tests.
"""
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


def pytest_addoption(parser):
    parser.addoption(
        '--aes70-live', action='store_true',
        help='Run the read/write integration tests against usa.aes70x.net',
    )
