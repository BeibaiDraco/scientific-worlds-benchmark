#!/usr/bin/env python3
"""Minimal executable adapter using the repository's chat-completions client."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from provider import completion, parse_reply


def main():
    request = json.load(sys.stdin)
    raw = completion(os.environ["MODEL_BASE_URL"], request["model"], request["prompt"],
                     request["max_output_tokens"], request["timeout_seconds"])
    text, used = parse_reply(raw, request["model"])
    print(json.dumps({"model": raw["model"], "text": text, "output_tokens": used}))


if __name__ == "__main__":
    main()
