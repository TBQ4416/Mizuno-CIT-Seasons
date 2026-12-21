"""Project the complete pack's module graph onto the three standalone packs."""
import json
from pathlib import Path
import subprocess


def partition_scripts(bp: dict[str, bytes], targets: dict[str, set[str]]) -> dict[str, dict[str, bytes]]:
    """Use the project's JS parser without executing any behavior-pack code."""
    data = {
        "sources": {k: v.decode("utf-8") for k, v in bp.items()
                    if k.startswith("scripts/") and k.endswith(".js")},
        "targets": {name: sorted(ids) for name, ids in targets.items()},
    }
    graph = Path(__file__).with_suffix(".mjs")
    result = subprocess.run(["node", str(graph)], input=json.dumps(data).encode(),
                            stdout=subprocess.PIPE, check=True)
    return {
        kind: {key: source.encode("utf-8") for key, source in files.items()}
        for kind, files in json.loads(result.stdout).items()
    }
