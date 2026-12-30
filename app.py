"""Single-user, loopback-only settlement desk."""

import os, memory, evidence
import csv
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import agent
import ledger

ROOT = Path(__file__).resolve().parent
EXAMPLE = (ROOT / "examples/settlements.csv").read_text()
LOCK = threading.Lock()
FILES = {
    "/desk.js": ("desk.js", "text/javascript"),
    "/desk.css": ("desk.css", "text/css"),
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, payload, mime="application/json"):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'",
        )
        self.end_headers()
        self.wfile.write(payload)

    def allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (
            self.headers.get("Host") == host
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {})
        if self.path in FILES:
            name, mime = FILES[self.path]
            return self.reply(200, (ROOT / "static" / name).read_bytes(), mime)
        if self.path == "/example":
            return self.reply(200, {"csv": EXAMPLE})
        if self.path == "/status":
            return self.reply(200, {"model": agent.MODEL, "online": agent.ready()})
        self.reply(404, {})

    def do_POST(self):
        if not self.allowed():
            return self.reply(403, {})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= (1850000 if self.path == "/attach" else 450000):
                return self.reply(413, {"error": "File too large."})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                return self.reply(400, {"error": "Expected a JSON object."})
            raw = data.get("csv")
            if self.path == "/load":
                groups = ledger.parse(raw)
                return self.reply(
                    200,
                    [
                        dict(batch=b, **ledger.reconcile(rows))
                        for b, rows in groups.items()
                    ],
                )
            if self.path not in (
                "/preview",
                "/investigate",
                "/context",
                "/clear",
                "/attach",
            ):
                return self.reply(404, {})
            excluded = data.get("excluded", [])
            result = ledger.inspect(raw, data.get("batch"), excluded)
            if self.path == "/preview":
                return self.reply(200, result)
            case = memory.key(data["batch"], result["rows"])
            flags = evidence.review(result, excluded)
            if self.path != "/investigate":
                action = {"/context": "read", "/clear": "clear", "/attach": "attach"}[
                    self.path
                ]
                attachment = (
                    evidence.extract(data.get("name"), data.get("content"))
                    if action == "attach"
                    else None
                )
                with LOCK:
                    context = memory.access(case, excluded, action, attachment)
                context["documents"] = list(context["documents"])
                return self.reply(200, dict(context, flags=flags))
            question = data.get("question")
            if not isinstance(question, str) or not 1 <= len(question.strip()) <= 240:
                raise ValueError("Enter a short question.")
        except (csv.Error, ValueError, RecursionError) as e:
            return self.reply(400, {"error": str(e)[:160]})
        except Exception:
            return self.reply(
                503, {"error": "Case store unavailable. Check the database."}
            )
        if not LOCK.acquire(False):
            return self.reply(429, {"error": "One investigation at a time."})
        try:
            if not agent.ready():
                raise ValueError()
            context = memory.access(case, excluded)
            history = context["history"]
            previous = history[-1]["question"] if history else ""
            prompt = (
                f"Previous question: {previous}\nCurrent question: {question}"
                if previous
                else question
            )

            def plan(goal, observations, choices, timeout):
                return agent.choose(prompt, observations, choices, timeout)

            answer = agent.investigate(result["rows"], excluded, question, plan)
            hits = evidence.retrieve(context["documents"], question, previous)
            citation = evidence.analyst(hits, prompt)
            answer.update(citation=citation, flags=flags)
            memory.access(
                case,
                excluded,
                "save",
                dict(question=question, summary=answer["summary"], citation=citation),
            )
        except Exception:
            return self.reply(
                503,
                {
                    "error": "No AI verdict. Check the case store and local Ollama model and retry. Ledger results are still available."
                },
            )
        finally:
            LOCK.release()
        self.reply(200, answer)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(
        ("0.0.0.0" if os.getenv("KUSURI_CONTAINER") == "1" else "127.0.0.1", 8765),
        Handler,
    )
    url = "http://127.0.0.1:8765"
    print("Kusuri • " + url, flush=True)
    if "--open" in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
