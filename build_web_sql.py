"""Собирает web/data.js: задачи, эталонные ответы и SQL для браузера."""

import json
import sqlite3
from pathlib import Path

from content_sql import TASKS

HERE = Path(__file__).parent
SCHEMA = (HERE / "schema.sql").read_text(encoding="utf-8")
DATA = (HERE / "data.sql").read_text(encoding="utf-8")


def expected_rows():
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    con.executescript(DATA)
    out = {}
    for t in TASKS:
        cur = con.execute(t["ref"])
        out[t["num"]] = [list(row) for row in cur.fetchall()]
    con.close()
    return out


def main():
    rows = expected_rows()
    payload = {
        "tasks": [
            {k: t[k] for k in ("num", "title", "ask", "cols", "ordered", "hint",
                               "why", "why_not", "ref", "mistakes", "check")}
            for t in TASKS
        ],
        "expected": rows,
        "schema": SCHEMA,
        "data": DATA,
    }
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    out = HERE / "web" / "data.js"
    out.write_text(
        "// Сгенерировано build_web_sql.py. Не править руками.\n"
        f"const SQL_DATA = {body};\n",
        encoding="utf-8",
    )
    print("saved", out, len(body), "chars")
    for t in TASKS:
        print(f"  задача {t['num']:>2}: {len(rows[t['num']])} строк")


if __name__ == "__main__":
    main()
