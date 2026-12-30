"""One local reviewer. Evidence belongs to a ledger, turns to a scenario."""

import hashlib, json, os, sqlite3
from contextlib import closing
from pathlib import Path


def key(batch, rows):
    return hashlib.sha256(
        json.dumps([batch, rows], sort_keys=True).encode()
    ).hexdigest()


def connect():
    if url := os.getenv("DATABASE_URL"):
        import psycopg

        return psycopg.connect(url, connect_timeout=4)
    path = Path(os.getenv("KUSURI_HOME", Path.home() / ".kusuri"))
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return sqlite3.connect(path / "desk.sqlite3")


def access(case, excluded, action="read", value=None):
    scenario = sorted(set(excluded))
    with closing(connect()) as db:
        pg = not isinstance(db, sqlite3.Connection)

        def query(sql, *args):
            return db.execute(sql.replace("?", "%s") if pg else sql, args)

        query(
            "CREATE TABLE IF NOT EXISTS kusuri_cases (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )
        row = query("SELECT payload FROM kusuri_cases WHERE id=?", case).fetchone()
        data = json.loads(row[0]) if row else {"documents": {}, "turns": []}
        if action == "clear":
            query("DELETE FROM kusuri_cases WHERE id=?", case)
            data = {"documents": {}, "turns": []}
        if action == "attach":
            name, chunks = value
            if len(data["documents"]) >= 5 and name not in data["documents"]:
                raise ValueError("Clear this case before adding more documents.")
            data["documents"][name] = chunks
            data["turns"] = []
        if action == "save":
            data["turns"] = (data["turns"] + [dict(value, excluded=scenario)])[-20:]
        if action in ("save", "attach"):
            query(
                "INSERT INTO kusuri_cases VALUES (?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                case,
                json.dumps(data),
            )
        db.commit()
    return dict(
        documents=data["documents"],
        history=[t for t in data["turns"] if t["excluded"] == scenario],
        store="PostgreSQL" if pg else "SQLite",
    )
