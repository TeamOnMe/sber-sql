"""Проверка SQL-ответов из answers.sql.

    python3 check_sql.py            # все задачи
    python3 check_sql.py --task 5   # только пятая
    python3 check_sql.py --list     # список задач

Правит только answers.sql; эталонные запросы лежат в content_sql.py и в разборе.
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from pathlib import Path

from content_sql import TASKS

HERE = Path(__file__).parent
MARKER = re.compile(r"^\s*--\s*ЗАДАЧА\s+(\d+)\s*$", re.IGNORECASE)


def load_answers(path: Path) -> dict[int, str]:
    answers: dict[int, str] = {}
    current = None
    buf: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = MARKER.match(line)
        if m:
            if current is not None:
                answers[current] = "\n".join(buf).strip()
            current = int(m.group(1))
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        answers[current] = "\n".join(buf).strip()
    return answers


def strip_comments(sql: str) -> str:
    body = "\n".join(line.split("--")[0] for line in sql.splitlines()).strip()
    return body.rstrip(";").rstrip()


def build_db() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    con.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    con.executescript((HERE / "data.sql").read_text(encoding="utf-8"))
    return con


def rows_equal(got, want) -> bool:
    if len(got) != len(want):
        return False
    for a, b in zip(got, want):
        if isinstance(a, float) or isinstance(b, float):
            try:
                if abs(float(a) - float(b)) > 0.011:
                    return False
                continue
            except (TypeError, ValueError):
                return False
        if a != b:
            return False
    return True


def compare(got, want, cols, ordered):
    if not got:
        return False, "запрос вернул 0 строк"
    if len(got[0]) != len(cols):
        return False, f"должно быть {len(cols)} колонки: {', '.join(cols)}; получено {len(got[0])}"
    if len(got) != len(want):
        diff = abs(len(got) - len(want))
        more = "лишние" if len(got) > len(want) else "не хватает"
        return False, f"строк {len(got)} вместо {len(want)} — {more} {diff}"
    if ordered:
        for i, (g, w) in enumerate(zip(got, want), 1):
            if not rows_equal([g], [w]):
                same_set = sorted(map(repr, got)) == sorted(map(repr, want))
                if same_set:
                    return False, "все строки те же, но порядок другой — проверь ORDER BY"
                return False, f"строки не совпадают: первая разница — строка результата {i}"
        return True, f"строк {len(got)}, порядок верный"
    if sorted(map(repr, got)) != sorted(map(repr, want)):
        return False, "набор строк не совпадает: значения отличаются"
    return True, f"строк {len(got)}, набор верный"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", type=int)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        for t in TASKS:
            print(f"{t['num']:>2}. {t['title']}")
        return 0

    answers_path = HERE / "answers.sql"
    if not answers_path.exists():
        print("Нет файла answers.sql")
        return 2
    answers = load_answers(answers_path)

    tasks = [t for t in TASKS if not args.task or t["num"] == args.task]
    if args.task and not tasks:
        print(f"Задачи {args.task} нет")
        return 2

    con = build_db()
    solved = 0
    print()
    for t in tasks:
        sql = answers.get(t["num"], "")
        clean = strip_comments(sql)
        if not clean:
            print(f"[   ] {t['num']:>2}. {t['title']} — не решена")
            print("        ↳ напиши запрос под строкой -- ЗАДАЧА %d" % t["num"])
            continue
        try:
            got = con.execute(clean).fetchall()
        except sqlite3.Error as exc:
            print(f"[   ] {t['num']:>2}. {t['title']} — 0/1")
            print(f"        ↳ ошибка SQL: {exc}")
            continue
        want = con.execute(t["ref"]).fetchall()
        ok, why = compare(got, want, t["cols"], t["ordered"])
        if ok:
            solved += 1
            print(f"[OK ] {t['num']:>2}. {t['title']} — {why}")
        else:
            print(f"[   ] {t['num']:>2}. {t['title']} — не сошлось")
            print(f"        ↳ {why}")

    print()
    print(f"Итого: {solved} из {len(tasks)} задач решено полностью.")
    if solved < len(tasks):
        print("Разбор каждого запроса — в файле «Разбор_SQL.docx» (раздел по номеру задачи).")
    else:
        print("Всё зелёное. Второй шаг — решить те же задачи на своих данных.")
    return 0 if solved == len(tasks) else 1


if __name__ == "__main__":
    sys.exit(main())
