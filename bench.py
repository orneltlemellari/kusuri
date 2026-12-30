"""End-to-end tool selection on the real local model. No simulated answers."""

import time
import json
from pathlib import Path

from agent import MODEL, investigate, ready
from app import EXAMPLE
from ledger import parse

if __name__ == "__main__":
    if not ready():
        raise SystemExit("Start Ollama and pull " + MODEL)
    rows = parse(EXAMPLE)["KS-1042"]
    cases = [
        ("refund", "Check the refund first."),
        ("hold", "Is a reserve responsible?"),
        ("fee", "Could this be a processing fee?"),
        ("delay", "Did part arrive in the next payout?"),
        ("refund", "Could a refund explain the difference?"),
        ("hold", "Check the hold before other causes."),
        # New paraphrases added after prompt iteration
        ("fee", "How much did the processor charge us?"),
        ("delay", "Was some money posted a day late?"),
        ("hold", "Are any funds frozen by the bank?"),
        ("refund", "A customer sent their purchase back. Could that matter?"),
    ]
    print("model", MODEL)
    score = 0
    records = []
    for target, q in cases:
        start = time.monotonic()
        r = investigate(rows, [], q)
        steps = [s["tool"] for s in r["trace"]]
        print(target, steps, r["state"], round(time.monotonic() - start, 2), flush=True)
        records.append({"expected": target, "observed": r})
        score += target == steps[0]
        assert r["state"] == "Ambiguous" and "combine" in steps
    print("First tool accuracy", score, "/", len(cases))
    Path("docs/benchmark.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
