"""Reconcile one EUR payout batch at a time. Candidates are unconfirmed deductions."""

import csv
import io
import re
from collections import defaultdict
from itertools import combinations

TOOLS = {
    "fee": "Request the processor fee statement",
    "refund": "Check the refund journal",
    "hold": "Request the reserve notice",
    "delay": "Compare the next settlement",
}
KINDS = {"sale", "deposit", *TOOLS}
MAX_CANDIDATES = 16


def parse(raw):
    if not isinstance(raw, str) or len(raw) > 200000:
        raise ValueError("CSV must be text under 200,000 characters.")
    reader = csv.reader(io.StringIO(raw.removeprefix("\ufeff")), strict=True)
    if next(reader, []) != ["batch", "id", "kind", "eur"]:
        raise ValueError("Expected batch,id,kind,eur")
    groups = defaultdict(list)
    seen = set()
    for num, line in enumerate(reader, 2):
        if num > 1001 or len(line) != 4:
            raise ValueError(f"Row {num}: expected four fields and at most 1000 rows.")
        batch, ref, kind, eur = line
        if (
            not all(
                re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,31}", x) for x in (batch, ref)
            )
            or ref in seen
        ):
            raise ValueError(f"Row {num}: invalid identifier or repeated reference.")
        if (
            kind not in KINDS
            or not re.fullmatch(r"(0|[1-9][0-9]{0,7})\.[0-9]{2}", eur)
            or eur == "0.00"
        ):
            raise ValueError(
                f"Row {num}: check type and positive EUR amount (e.g. 12.30)."
            )
        seen.add(ref)
        groups[batch].append(
            {"id": ref, "kind": kind, "cents": int(eur.replace(".", ""))}
        )
    if not 1 <= len(groups) <= 30:
        raise ValueError("Use 1 to 30 batches.")
    for rows in groups.values():
        kinds = [x["kind"] for x in rows]
        if "sale" not in kinds or "deposit" not in kinds:
            raise ValueError("Each batch needs sales and deposits.")
        if sum(k in TOOLS for k in kinds) > MAX_CANDIDATES:
            raise ValueError("At most 16 candidate deductions per batch.")
    return groups


def reconcile(rows, excluded=()):
    sales = sum(x["cents"] for x in rows if x["kind"] == "sale")
    paid = sum(x["cents"] for x in rows if x["kind"] == "deposit")
    gap = sales - paid
    options = [x for x in rows if x["kind"] in TOOLS and x["id"] not in excluded]
    matches = []
    if gap > 0:
        for size in range(1, len(options) + 1):
            for group in combinations(options, size):
                if sum(x["cents"] for x in group) == gap:
                    matches.append([x["id"] for x in group])
    # Pick the single yes/no question with the smallest worst-case remainder.
    count = len(matches)
    split = None
    if count > 1:
        best = count
        for ref in sorted(x["id"] for x in options):
            yes = sum(ref in path for path in matches)
            worst = max(yes, count - yes)
            if worst < best:
                best = worst
                split = {"id": ref, "yes": yes, "no": count - yes}
    state = (
        "Balanced"
        if gap == 0
        else "Overpaid"
        if gap < 0
        else "Unresolved"
        if not count
        else "Candidate"
        if count == 1
        else "Ambiguous"
    )
    return {
        "sales": sales,
        "paid": paid,
        "gap": gap,
        "state": state,
        "count": count,
        "split": split,
        "paths": matches[:8],
        "rows": rows,
    }


def inspect(raw, batch, excluded):
    groups = parse(raw)
    if not isinstance(batch, str) or batch not in groups:
        raise ValueError("Select an existing batch.")
    valid = {x["id"] for x in groups[batch] if x["kind"] in TOOLS}
    if not isinstance(excluded, list) or not all(
        isinstance(x, str) and x in valid for x in excluded
    ):
        raise ValueError("Only candidates from this batch can be excluded.")
    return reconcile(groups[batch], excluded)
