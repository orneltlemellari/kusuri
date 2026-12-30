"""Compare an exported case with an independently supplied CSV. No model needed."""
import argparse
import csv
import json
from pathlib import Path

from ledger import inspect


def verify(data, raw):
    if data.get("version") != 1 or data.get("currency") != "EUR":
        raise ValueError("Unknown case version or currency")
    batch = data["batch"]
    expected = inspect(raw, batch, data["excluded"])
    actual = data["analysis"].copy()
    if actual.pop("batch", batch) != batch:
        raise ValueError("Batch mismatch")
    for key in expected.keys() | actual.keys():
        if key not in actual or key not in expected:
            raise ValueError("Unexpected analysis fields")
        if json.dumps(expected[key], sort_keys=True) != json.dumps(actual[key], sort_keys=True):
            raise ValueError(f"Mismatch in {key}")
    if data.get("investigation") is not None:
        if data["investigation"]["state"] != expected["state"]:
            raise ValueError("Agent status differs from computed status")
    return expected["state"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        result = verify(json.loads(args.case.read_text(encoding="utf8")),
                        args.source.read_text(encoding="utf8"))
    except (OSError, ValueError, AttributeError, KeyError, TypeError, csv.Error, RecursionError) as exc:
        parser.exit(1, f"Check failed — {exc}\n")
    print(f"Consistent with the supplied CSV and exclusions — {result}")
