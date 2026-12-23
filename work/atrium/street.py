"""Keep the street interactions available on projected wall blocks as well."""
ACTIONS=("mzc:home","mzc:canvas","mzc:drawer","mzc:shop")
LARGE_PRINTS=("painting_3","painting_3a","painting_3b","painting_3c")
PRINT_SCALE=32/30


def project_interaction(block):
    # A permutation declaring custom components (mzc:wall_view) replaces
    # the base custom component list on Bedrock. Keep native taps on both.
    for variant in block.get("permutations",[]):
        parts=variant["components"]
        if "mzc:wall_view" in parts:
            for name in ACTIONS:
                if name in block["components"]:
                    parts[name]=block["components"][name]


def remove_interaction(doc,action):
    block=doc["minecraft:block"]
    block["components"].pop(action)
    for variant in block.get("permutations",[]):
        if "mzc:wall_view" in variant["components"]:
            variant["components"].pop(action)
    return doc
