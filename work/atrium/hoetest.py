"""Check native and scripted till transactions, swing sources and stable CTM."""
from railtest import run_test

if __name__ == "__main__":
    run_test("hoetest", {"uses": 32, "nativeSwings": 16, "viewers": 2, "stable": True})
