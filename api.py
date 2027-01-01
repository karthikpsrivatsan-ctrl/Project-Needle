from reasoning import interpret
import os, secrets, time
from fastapi.staticfiles import StaticFiles
from psycopg import sql
from imports import Batch, load_batch, parse_csv, Preview
from fastapi import Header, FastAPI, Depends, HTTPException, Query
from fastapi.security import APIKeyHeader
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal
import psycopg
from psycopg.rows import dict_row

key = os.environ["NEEDLE_API_KEY"]
if len(key) < 32 or not key.isascii():
    raise RuntimeError("Set a random API key of at least 32 ASCII characters")
header = APIKeyHeader(name="X-API-Key", auto_error=False)


def db(x_workspace: str = Header("public"), token: str | None = Depends(header)):
    if not token or not secrets.compare_digest(key.encode(), token.encode()):
        raise HTTPException(401, "Invalid or missing API key")
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as conn:
        if not conn.execute(
            "SELECT 1 FROM public.workspaces WHERE id=%s", (x_workspace,)
        ).fetchone():
            raise HTTPException(404, "Unknown dataset")
        conn.execute(
            sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(x_workspace))
        )
        yield conn


app = FastAPI(title="Needle Voice", version="4.0")
app.mount("/assets", StaticFiles(directory="assets"), name="assets")


@app.middleware("http")
async def prevent_cache(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/", include_in_schema=False)
def home():
    return FileResponse("index.html")


@app.get("/health")
def health():
    with psycopg.connect(os.environ["DATABASE_URL"]) as c:
        return {"ready": bool(c.execute("select 1 from datasets").fetchone())}


@app.get("/api/catalog")
def catalog(c=Depends(db)):
    return dict(
        audit=c.execute("select * from audit").fetchall(),
        products=c.execute(
            "select category,clothing_id,count(*) n from reviews group by 1,2 order by 1,3 desc,2"
        ).fetchall(),
        taxonomy=c.execute("select * from taxonomy order by id").fetchall(),
        source=c.execute(
            "select * from datasets order by imported_at desc limit 1"
        ).fetchone(),
        batches=c.execute(
            "select id,source_url,imported_at from datasets order by imported_at desc"
        ).fetchall(),
        spaces=c.execute(
            "select * from public.workspaces order by created_at"
        ).fetchall(),
        coverage=c.execute(
            "select count(distinct review_id) n from evidence"
        ).fetchone()["n"],
    )


@app.get("/api/raw/{rid}")
def raw(rid: int, c=Depends(db)):
    return (
        c.execute("select * from raw_reviews where source_row=%s", (rid,)).fetchone()
        or missing()
    )


def missing():
    raise HTTPException(404, "No matching records")


def scope(category, product):
    if product and not category:
        raise HTTPException(422, "Select category first")
    return (
        ("r.category=%s AND r.clothing_id=%s", [category, product])
        if product
        else ("r.category=%s", [category])
        if category
        else ("TRUE", [])
    )


def counts(c, w, p):
    return c.execute(
        f"""select e.tag,count(*) n,count(*) filter(where r.recommended) yes
        from reviews r join evidence e using(review_id) where {w} group by e.tag
        union all select -1,count(*),count(*) filter(where r.recommended) from reviews r where {w}""",
        p + p,
    ).fetchall()


@app.get("/api/summary")
def summary(category: str = "", product: int = 0, c=Depends(db)):
    w, p = scope(category, product)
    pw, pp = (
        ("r.category=%s AND r.clothing_id<>%s", p)
        if product
        else ("r.category<>%s", p)
        if category
        else ("FALSE", [])
    )
    active = counts(c, w, p)
    if not any(x["tag"] == -1 and x["n"] for x in active):
        missing()
    peers = counts(c, pw, pp)
    joint = {
        (r["a"], r["b"]): r["n"]
        for r in c.execute(
            f"""select e.tag a, f.tag b, count(*) n
        from reviews r join evidence e using(review_id) join evidence f using(review_id)
        where {w} and e.tag in (4,5,6,7) and f.tag in (4,5,6,7)
        group by 1,2""",
            p,
        )
    }
    am = {r["tag"]: r for r in active}
    pm = {r["tag"]: r for r in peers}
    briefs = {
        t["id"]: interpret(t, am, pm, joint, category, product)
        for t in c.execute("select * from taxonomy where parent is not null")
    }
    return dict(
        active=active,
        peers=peers,
        briefs=briefs,
        history=c.execute(
            "select * from decisions where category=%s and clothing_id=%s order by id desc",
            (category, product),
        ).fetchall(),
    )


@app.get("/api/signals/{tag}")
def signal(
    tag: int,
    category: str = "",
    product: int = 0,
    related: int | None = None,
    rec: int = Query(-1, ge=-1, le=1),
    offset: int = Query(0, ge=0),
    q: str = "",
    c=Depends(db),
):
    w, p = scope(category, product)
    edges = c.execute(
        f"""select b.tag,count(*) n from reviews r join evidence a using(review_id)
        join evidence b using(review_id) where {w} and a.tag=%s and b.tag<>a.tag
        group by b.tag order by n desc,b.tag""",
        p + [tag],
    ).fetchall()
    field = "clothing_id" if category else "category"
    sw, sp = scope(category, 0)
    breakdown = c.execute(
        f"""select r.{field} name,count(*) total,count(e.tag) hits,
        count(e.tag) filter(where not recommended) negative from reviews r left join evidence e
        on e.review_id=r.review_id and e.tag=%s where {sw} group by 1 having count(e.tag)>0
        order by hits desc,total desc,1""",
        [tag] + sp,
    ).fetchall()
    if related is not None:
        w += " and exists(select 1 from evidence z where z.review_id=r.review_id and z.tag=%s)"
        p.append(related)
    if rec != -1:
        w += " and r.recommended=%s"
        p.append(bool(rec))
    if q:
        w += " and (strpos(lower(r.body),lower(%s))>0 or r.review_id::text=%s)"
        p += [q, q]
    records = c.execute(
        f"""select r.*,e.quote,count(*) over() total, (select u.quote from evidence u where u.review_id=r.review_id and u.tag=%s) paired,
        (select json_agg(z.tag order by z.tag) from evidence z where z.review_id=r.review_id) tags
        from reviews r join evidence e using(review_id) where {w} and e.tag=%s
        order by r.review_id limit 8 offset %s""",
        [related] + p + [tag, offset],
    ).fetchall()
    phrases = c.execute(
        f"""select lower(e.quote) phrase, count(*) n from evidence e join reviews r using(review_id)
        where {sw if not product else "r.category=%s and r.clothing_id=%s"} and e.tag=%s group by 1 order by 2 desc,1 limit 8""",
        (sp if not product else [category, product]) + [tag],
    ).fetchall()
    return dict(edges=edges, breakdown=breakdown, records=records, phrases=phrases)


@app.get("/api/graph/review/{rid}")
def graph(rid: int, c=Depends(db)):
    return c.execute(
        """with first_hop as (select * from graph_edges where src=%s)
        select * from first_hop union all select g.* from graph_edges g
        join first_hop f on f.dst=g.src or (g.relation='contains' and f.dst=g.dst)""",
        ("review:" + str(rid),),
    ).fetchall()


class Decision(BaseModel):
    category: str = ""
    product: int = 0
    tag: int
    state: Literal["Investigate", "Monitor", "Dismiss", "Resolved"]
    note: str = Field(min_length=1, max_length=1200)


@app.post("/api/decisions", status_code=201)
def decision(d: Decision, c=Depends(db)):
    w, p = scope(d.category, d.product)
    if (
        not d.note.strip()
        or not c.execute(
            f"select 1 from reviews r join evidence e using(review_id) where {w} and e.tag=%s limit 1",
            p + [d.tag],
        ).fetchone()
    ):
        raise HTTPException(422, "A valid signal and note are required")
    return c.execute(
        "insert into decisions(category,clothing_id,tag,state,note) values (%s,%s,%s,%s,%s) returning *",
        (d.category, d.product, d.tag, d.state, d.note.strip()),
    ).fetchone()


@app.post("/api/preview")
def preview(data: Preview, c=Depends(db)):
    fields, rows = parse_csv(data.text)
    return dict(fields=fields, count=len(rows), sample=rows[0])


@app.post("/api/import")
def ingest(data: Batch, c=Depends(db)):
    return load_batch(c, data)


launch_token = os.environ.pop("NEEDLE_LAUNCH", "")
expires = time.monotonic() + 60


class Launch(BaseModel):
    token: str


@app.post("/api/launch")
async def launch(request: Launch):
    global launch_token
    if (
        not launch_token
        or time.monotonic() > expires
        or not secrets.compare_digest(launch_token.encode(), request.token.encode())
    ):
        raise HTTPException(401, "Launch link expired. Paste your key to continue.")
    launch_token = ""
    return {"key": key}
