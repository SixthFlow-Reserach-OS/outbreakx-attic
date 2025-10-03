#!/usr/bin/env python3
"""
Test Runner - Runs all unit tests using pytest
"""

import sys
import subprocess

def main():
    """Run all pytest unit tests"""
    print("\n" + "="*60)
    print("  DATA CLEANING TOOLKIT - UNIT TESTS")
    print("="*60 + "\n")

    # Run pytest with verbose output
    result = subprocess.run(
        ['pytest', 'tests/', '-v', '--tb=short'],
        capture_output=False
    )

    print("\n" + "="*60)
    if result.returncode == 0:
        print("  ✓ ALL TESTS PASSED! 🎉")
    else:
        print("  ✗ SOME TESTS FAILED")
    print("="*60 + "\n")

    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
