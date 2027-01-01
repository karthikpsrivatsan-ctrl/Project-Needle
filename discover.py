"""Suggest phrases for human review using within-category recommendation contrasts."""

import argparse
from collections import Counter
from pathlib import Path
import re
import psycopg
from psycopg import sql


def candidates(rows, minimum):
    counts = [Counter(), Counter()]
    sizes = [0, 0]
    for body, rec in rows:
        tokens = re.findall(r"[a-z]+(?:'[a-z]+)?", body.lower())
        phrases = {a + " " + b for a, b in zip(tokens, tokens[1:])}
        counts[rec].update(phrases)
        sizes[rec] += 1
    if min(sizes) < minimum:
        raise SystemExit("Too few reviews in one group. Choose a broader selection.")
    for index in [False, True]:
        print(
            "\nMore frequent among", ("recommenders" if index else "non-recommenders")
        )
        ranked = []
        for phrase, n in counts[index].items():
            other = counts[not index][phrase]
            gap = 100 * (n / sizes[index] - other / sizes[not index])
            if n >= minimum and gap > 0:
                ranked.append((gap, phrase, n, other))
        for gap, phrase, n, other in sorted(ranked, reverse=True)[:12]:
            print(
                f"{phrase:24} {n}/{sizes[index]} vs {other}/{sizes[not index]}  +{gap:.2f} pp"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", default="Dresses")
    parser.add_argument("--schema", default="public")
    args = parser.parse_args()
    pw = (Path(__file__).parent / ".needle/database.key").read_text().strip()
    with psycopg.connect(
        host="127.0.0.1", port=55439, user="needle", dbname="postgres", password=pw
    ) as c:
        stmt = sql.SQL(
            "select body,recommended from {}.reviews where category=%s"
        ).format(sql.Identifier(args.schema))
        candidates(c.execute(stmt, (args.category,)), 30)
