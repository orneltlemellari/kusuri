"""Constrained local planner. The model chooses tools, never amounts or ledger edits."""

import http.client
import json
import os
import re
import time
from collections import Counter

from ledger import TOOLS, reconcile

MODEL = os.getenv("KUSURI_MODEL", "qwen3:0.6b")
if (
    not re.fullmatch(r"[a-zA-Z0-9._-]+(:[a-zA-Z0-9._-]+)?", MODEL)
    or "cloud" in MODEL.lower()
):
    raise ValueError("Choose a local model tag.")


def request(method, path, data=None, timeout=3):
    conn = http.client.HTTPConnection(
        "ollama" if os.getenv("KUSURI_CONTAINER") == "1" else "127.0.0.1",
        11434,
        timeout=timeout,
    )
    try:
        conn.request(
            method,
            path,
            json.dumps(data) if data else None,
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Ollama unavailable")
        return json.loads(response.read(512000))
    finally:
        conn.close()


def ready():
    try:
        return any(
            m["name"] == MODEL and not m.get("remote_host")
            for m in request("GET", "/api/tags")["models"]
        )
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        return False


def choose(goal, observations, choices, timeout):
    labels = {
        "fee": "fee or processing commission",
        "refund": "refund or returned purchase",
        "delay": "delay until the next payout",
        "hold": "hold or reserve",
        "combine": "combine all deductions",
        "finish": "finish",
    }
    menu = {labels[k]: k for k in choices}
    schema = {
        "type": "object",
        "properties": {"tool": {"type": "string", "enum": list(menu)}},
        "required": ["tool"],
        "additionalProperties": False,
    }
    if len(observations) == 1:
        instruction = "Classify the user's question by choosing the most relevant available tool. Match the topic, even if it cannot explain the entire gap."
        prompt = goal
    else:
        instruction = "Choose a tool. If not yet combined, combine all deductions to verify the gap. Otherwise finish or check another relevant category."
        prompt = json.dumps({"question": goal, "observations": observations})
    instruction += " Available tools: " + json.dumps(list(menu))
    data = {
        "model": MODEL,
        "format": schema,
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 2048, "num_predict": 36},
        "messages": [
            {"role": "system", "content": instruction},
            {"role": "user", "content": prompt},
        ],
    }
    message = request("POST", "/api/chat", data, timeout)["message"]
    output = json.loads(message["content"])
    if (
        not isinstance(output, dict)
        or set(output) != {"tool"}
        or output["tool"] not in menu
    ):
        raise ValueError("Invalid tool")
    return menu[output["tool"]]


def investigate(rows, excluded, goal, planner=choose):
    if not isinstance(goal, str) or not 1 <= len(goal.strip()) <= 240:
        raise ValueError("Question must be 1–240 characters.")
    active = [x for x in rows if x["id"] not in excluded]
    lookup = {x["id"]: x for x in active}
    gap = sum(
        x["cents"] * ((x["kind"] == "sale") - (x["kind"] == "deposit")) for x in active
    )
    observations = [
        {"shortfall_cents": gap, "counts": dict(Counter(x["kind"] for x in active))}
    ]
    trace = []
    available = [k for k in TOOLS if any(x["kind"] == k for x in active)]
    result = None
    deadline = time.monotonic() + 90
    for step in range(4):
        choices = available.copy()
        if result is not None:
            choices.append("finish")
        elif step or not choices:
            choices.append("combine")
        if step == 3 and result is None:
            choices = ["combine"]
        if not choices:
            break
        source = "Ollama"
        if len(choices) == 1 and choices[0] == "combine":
            tool = "combine"
            source = "Required check"
        else:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError()
            tool = planner(goal, observations, choices, remaining)
            if tool not in choices:
                raise ValueError("Tool not available")
        if tool == "finish":
            trace.append(
                {
                    "tool": tool,
                    "source": source,
                    "detail": "Evidence review complete.",
                    "refs": [],
                }
            )
            break
        if tool == "combine":
            result = reconcile(active)
            observations.append(
                {"tool": tool, "exact_paths": result["count"], "state": result["state"]}
            )
            detail = (
                f"{result['count']} exact combinations across all included records."
            )
            refs = list(dict.fromkeys(i for path in result["paths"] for i in path))
        else:
            available.remove(tool)
            refs = [x["id"] for x in active if x["kind"] == tool]
            amounts = [lookup[i]["cents"] for i in refs]
            observations.append(
                {"tool": tool, "cents": amounts, "single_match": gap in amounts}
            )
            detail = f"Records checked: {len(refs)}. " + (
                "One record can cover the gap."
                if gap in amounts
                else "No single record covers the gap."
            )
        trace.append({"tool": tool, "source": source, "detail": detail, "refs": refs})
    if not result:
        raise ValueError("Missing verification")
    focus = next((s["tool"] for s in trace if s["tool"] in TOOLS), None)
    # Counterfactual support for the category the model chose first.
    # Count once per path, even if it contains two records of the same kind.
    support = ""
    if focus and result["count"]:
        without = reconcile([x for x in active if x["kind"] != focus])
        covered = result["count"] - without["count"]
        support = f"{covered} of {result['count']} paths involve {focus}. "
        if not covered:
            focus = None
    guidance = {
        "Balanced": "Totals agree. Check individual references before closing.",
        "Overpaid": "Deposits exceed sales. Check for an extra credit or missing sale.",
        "Unresolved": "No exact set. Ask for the full settlement statement.",
        "Ambiguous": "Multiple explanations fit. Obtain independent evidence before selecting one.",
        "Candidate": "One combination fits. Verify it against the processor statement.",
    }
    return {
        "model": MODEL,
        "trace": trace,
        "state": result["state"],
        "summary": support + guidance[result["state"]],
        "next": TOOLS.get(focus, "Confirm batch references") + ".",
        "question": goal,
    }
