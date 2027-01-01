import csv, io, json, hashlib, os, zipfile
from pathlib import Path
import psycopg
from taxonomy import rules, extract
from fetch_data import URL, get_archive

families = [
    "Construction",
    "Durability",
    "Fabric",
    "Fabric",
    "Sizing",
    "Sizing",
    "Length",
    "Length",
    "Listing",
    "Fit",
    "Fabric",
    "Design",
    "Styling",
    "Design",
    "Design",
    "Length",
    "Emotion",
    "Emotion",
    "Emotion",
    "Behaviour",
    "Behaviour",
]


def seed():
    archive = get_archive()
    digest = hashlib.sha256(archive).hexdigest()
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("select pg_advisory_xact_lock(489030)")
        db.execute(Path("registry.sql").read_text())
        db.execute(Path("schema.sql").read_text())
        if db.execute(
            "select 1 from datasets where archive_sha256=%s", (digest,)
        ).fetchone():
            print("Already imported")
            return
        db.execute(
            "insert into datasets(id,source_url,archive_sha256,taxonomy_version) values (%s,%s,%s,%s)",
            ("apparel", URL, digest, "apparel-v1"),
        )
        names = sorted(set(families))
        for j, name in enumerate(names):
            db.execute(
                "insert into taxonomy(id,label,kind) values(%s,%s,'Family')",
                (100 + j, name),
            )
        for i, rule in enumerate(rules):
            db.execute(
                "insert into taxonomy values(%s,%s,%s,%s,%s,%s,%s)",
                (i, 100 + names.index(families[i]), *rule),
            )
        raw = []
        products = set()
        reviews = []
        spans = []
        seen = set()
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            for r in csv.DictReader(
                io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig")
            ):
                rid = int(r[""])
                c = r["Class Name"]
                p = int(r["Clothing ID"])
                t = r["Review Text"]
                reason = (
                    "missing_text"
                    if not t
                    else "missing_class"
                    if not c
                    else "duplicate"
                    if (p, t) in seen
                    else None
                )
                raw.append((rid, "apparel", json.dumps(r), reason))
                if reason:
                    continue
                seen.add((p, t))
                products.add((c, p))
                reviews.append(
                    (rid, c, p, t, int(r["Rating"]), r["Recommended IND"] == "1")
                )
                spans.extend((rid, i, w) for i, w in extract(t))
        for table, rows in [
            ("raw_reviews", raw),
            ("products", sorted(products)),
            ("reviews", reviews),
            ("evidence", spans),
        ]:
            with db.cursor().copy("COPY " + table + " FROM STDIN") as cp:
                for row in rows:
                    cp.write_row(row)
            print(table, len(rows), flush=True)
        assert len(raw) == 23486 and len(reviews) == 22626
        assert not db.execute(
            "select 1 from evidence join reviews using(review_id) where strpos(body,quote)=0"
        ).fetchone()


if __name__ == "__main__":
    seed()
