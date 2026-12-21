"""Run native water placement and fertilization checks in a disposable world."""
from railtest import run_test


if __name__ == "__main__":
    run_test("planttest", {"wet": 10, "bonemeal": 20})
