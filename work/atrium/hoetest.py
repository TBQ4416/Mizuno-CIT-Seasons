"""Ensure aiming with a hoe never changes a path or its CTM pattern."""
from railtest import run_test

if __name__ == "__main__":
    run_test("hoetest", {"uses": 3, "viewers": 2, "stable": True})
