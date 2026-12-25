"""Exercise the actual terrain conversions in the isolated Bedrock test world."""
from railtest import run_test

if __name__ == "__main__":
    run_test("terraintest", {"slabs": 6, "columns": 5, "wallMasks": 16, "paths": True})
