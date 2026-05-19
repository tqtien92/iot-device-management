#!/usr/bin/env python
"""
Test runner script for SCRUM-129 Handshake Feature Tests
Provides unified interface to run unit tests, integration tests, and coverage reporting.
"""

import sys
import unittest
import argparse
from io import StringIO


def run_tests(verbosity=2, pattern="test_handshake*.py", test_class=None, test_method=None):
    """
    Run tests with specified parameters.
    
    Args:
        verbosity: Test output verbosity (0-2)
        pattern: File pattern to match (default: test_handshake*.py)
        test_class: Specific test class to run
        test_method: Specific test method to run
    
    Returns:
        TestResult object
    """
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    if test_method:
        # Load specific test method
        try:
            suite.addTest(loader.loadTestsFromName(test_method))
            print(f"Running: {test_method}")
        except Exception as e:
            print(f"Error loading test: {e}")
            return None
    
    elif test_class:
        # Load specific test class
        try:
            suite.addTest(loader.loadTestsFromName(test_class))
            print(f"Running: {test_class}")
        except Exception as e:
            print(f"Error loading test: {e}")
            return None
    
    else:
        # Load all tests matching pattern
        suite.addTests(loader.discover(".", pattern=pattern))
        print(f"Running all tests matching: {pattern}")
    
    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)
    
    return result


def print_summary(result):
    """Print test summary statistics."""
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    
    if result.wasSuccessful():
        print("\n✓ ALL TESTS PASSED!")
    else:
        print("\n✗ SOME TESTS FAILED")
        if result.failures:
            print("\nFailures:")
            for test, traceback in result.failures:
                print(f"  - {test}")
        if result.errors:
            print("\nErrors:")
            for test, traceback in result.errors:
                print(f"  - {test}")
    
    print("=" * 70)


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(
        description="SCRUM-129 Handshake Feature Test Runner"
    )
    
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="Run all tests (default)"
    )
    
    parser.add_argument(
        "--unit", "-u",
        action="store_true",
        help="Run unit tests only (test_handshake.py)"
    )
    
    parser.add_argument(
        "--integration", "-i",
        action="store_true",
        help="Run integration tests only (test_handshake_integration.py)"
    )
    
    parser.add_argument(
        "--class", "-c",
        dest="test_class",
        help="Run specific test class (e.g., test_handshake.TestHandshakeCommandStructure)"
    )
    
    parser.add_argument(
        "--method", "-m",
        dest="test_method",
        help="Run specific test method (e.g., test_handshake.TestHandshakeCommandStructure.test_handshake_payload_structure)"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="count",
        default=2,
        help="Increase verbosity (default: 2)"
    )
    
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Quiet mode (verbosity=0)"
    )
    
    args = parser.parse_args()
    
    # Determine verbosity
    verbosity = 0 if args.quiet else args.verbose
    
    # Determine pattern
    if args.unit:
        pattern = "test_handshake.py"
    elif args.integration:
        pattern = "test_handshake_integration.py"
    else:
        pattern = "test_handshake*.py"
    
    # Run tests
    result = run_tests(
        verbosity=verbosity,
        pattern=pattern,
        test_class=args.test_class,
        test_method=args.test_method
    )
    
    # Print summary
    if result:
        print_summary(result)
        sys.exit(0 if result.wasSuccessful() else 1)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
