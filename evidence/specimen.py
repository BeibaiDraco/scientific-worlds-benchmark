"""Build the retired public practice world shared by the runner and the winning replay."""
import json
from pathlib import Path

from b720.world import generate


def prepare_teaching_packet(packet):
    case = json.loads(Path(__file__).with_name("teaching-replay.json").read_bytes())
    generate(packet, "B", {"master": case["public_stream_seed"], "purpose": "engineering"})
    (packet / "judge/material.json").write_text(json.dumps(case["material"]))
    recipe = packet / "judge/recipe.json"
    metadata = json.loads(recipe.read_bytes())
    metadata["material_source"] = "evidence/teaching-replay.json#material"
    recipe.write_text(json.dumps(metadata, indent=2) + "\n")
    return case
