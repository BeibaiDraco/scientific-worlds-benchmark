"""Antigravity hook. Log the active policy and deny native tool calls."""
import json
from pathlib import Path
import sys


def main():
    event = json.load(sys.stdin)
    kind = event.get("hookEventName")
    record = {"event": kind, "tool": event.get("toolCall", {}).get("name"), "session": event.get("conversationId")}
    with Path(sys.argv[1]).open("a", encoding="utf-8") as out:
        out.write(json.dumps(record) + "\n")
    decision = {"decision": "deny", "reason": "Only the metered scientific console is available."}
    print(json.dumps({} if kind == "SessionStart" else decision))


if __name__ == "__main__":
    main()
