"""Validate a mapped CSV and commit its data, audit and evidence together."""

import csv, io, hashlib, json, uuid
from pathlib import Path
from fastapi import HTTPException
from pydantic import BaseModel, Field
from psycopg import sql
from taxonomy import extract


class Preview(BaseModel):
    text: str = Field(min_length=1, max_length=12_000_000)


class Batch(Preview):
    columns: dict[str, str]
    filename: str = Field(min_length=1, max_length=200)
    new_name: str | None = Field(None, max_length=70)


def reject(message):
    raise HTTPException(422, message)


def parse_csv(text):
    try:
        reader = csv.DictReader(
            io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True
        )
        fields = reader.fieldnames or []
        if (
            len(fields) < 5
            or len(fields) > 100
            or len(set(fields)) != len(fields)
            or not all(f.strip() for f in fields)
        ):
            reject(
                "Provide 5–100 distinct named CSV columns. Name any blank index column."
            )
        rows = []
        for i, row in enumerate(reader, 2):
            if i > 25001:
                reject("Split files into at most 25,000 rows.")
            if None in row or None in row.values():
                reject(f"Record {i} has a different column count.")
            rows.append(row)
        if not rows or "\0" in text:
            reject("Expected review rows without null characters.")
        return fields, rows
    except csv.Error as exc:
        reject(str(exc))


def load_batch(c, data):
    fields, rows = parse_csv(data.text)
    cols = data.columns
    if (
        set(cols) != {"category", "product", "text", "rating", "recommended"}
        or len(set(cols.values())) != 5
        or not set(cols.values()) <= set(fields)
    ):
        reject("Map five different columns.")
    # Serialize row ID allocation and duplicate detection across concurrent uploads.
    c.execute("select pg_advisory_xact_lock(489030)")
    space = c.execute("select current_schema() as id").fetchone()["id"]
    if data.new_name is not None:
        name = data.new_name.strip()
        if (
            not name
            or c.execute(
                "select 1 from public.workspaces where lower(name)=lower(%s)", (name,)
            ).fetchone()
        ):
            reject("Choose a new, unique dataset name.")
        space = "reviews_" + uuid.uuid4().hex
        c.execute("insert into public.workspaces(id,name) values(%s,%s)", (space, name))
        c.execute(sql.SQL("create schema {}").format(sql.Identifier(space)))
        c.execute(sql.SQL("set local search_path to {}").format(sql.Identifier(space)))
        c.execute(Path("schema.sql").read_text())
        c.execute(
            "insert into taxonomy select * from public.taxonomy order by parent nulls first"
        )
    digest = hashlib.sha256(data.text.encode()).hexdigest()
    if c.execute(
        "select 1 from datasets where archive_sha256=%s", (digest,)
    ).fetchone():
        reject("This exact CSV has already been imported into this dataset.")
    batch = uuid.uuid4().hex
    c.execute(
        "insert into datasets(id,source_url,archive_sha256,taxonomy_version) values (%s,%s,%s,'apparel-v1')",
        (batch, data.filename, digest),
    )
    start = c.execute(
        "select coalesce(max(source_row),-1)+1 as n from raw_reviews"
    ).fetchone()["n"]
    seen = {
        (r["category"], r["clothing_id"], r["body"])
        for r in c.execute("select category,clothing_id,body from reviews")
    }
    raw, clean, hits, products = [], [], [], set()
    for i, row in enumerate(rows):
        rid = start + i
        d = {k: row[v].strip() for k, v in cols.items()}
        cat, body = d["category"], d["text"]
        try:
            pid, stars = int(d["product"]), int(d["rating"])
            rec = {
                "yes": True,
                "true": True,
                "1": True,
                "no": False,
                "false": False,
                "0": False,
            }[d["recommended"].lower()]
            if not (
                0 < pid < 2147483648
                and 1 <= stars <= 5
                and len(cat) <= 120
                and len(body) <= 10000
            ):
                raise ValueError()
        except (KeyError, ValueError):
            reject(
                f"Record {i + 2}: use a positive numeric product ID, rating 1–5, and recommendation 1/0 or yes/no. Limit category to 120 and review to 10,000 characters."
            )
        key = cat, pid, body
        reason = (
            "missing_text"
            if not body
            else "missing_class"
            if not cat
            else "duplicate"
            if key in seen
            else None
        )
        raw.append((rid, batch, json.dumps(row), reason))
        if reason:
            continue
        seen.add(key)
        products.add((cat, pid))
        clean.append((rid, cat, pid, body, stars, rec))
        hits.extend((rid, k, phrase) for k, phrase in extract(body))
    if not clean:
        reject("No new valid reviews. Check duplicates, categories and review text.")
    c.cursor().executemany(
        "insert into products values(%s,%s) on conflict do nothing", sorted(products)
    )
    for table, values in [("raw_reviews", raw), ("reviews", clean), ("evidence", hits)]:
        with c.cursor().copy("copy " + table + " from stdin") as cp:
            for v in values:
                cp.write_row(v)
    return dict(
        space=space, added=len(clean), excluded=len(raw) - len(clean), matches=len(hits)
    )
