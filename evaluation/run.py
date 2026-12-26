"""Offline first-source evaluation. Run from the repository root."""

import json
import os
from pathlib import Path

for key in ("CHAT_MODEL", "EMBED_MODEL"):
    os.environ.pop(key, None)
from backend.workflow import assistant


def evaluate():
    for q, expected in json.loads(
        Path(__file__).with_name("questions.json").read_text()
    ):
        result = assistant.invoke(
            {"question": q, "role": "AI Engineer", "employee": "mira"}
        )
        hits = result.get("sources") or []
        yield q, expected, hits[0][0] if hits else None


if __name__ == "__main__":
    rows = list(evaluate())
    for q, e, a in rows:
        print("OK" if e == a else "MISS", q, e, a)
    print(sum(e == a for _, e, a in rows), "/", len(rows))
