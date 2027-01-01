import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowRight,
  ArrowUpRight,
  ChevronRight,
  Database,
  RefreshCw,
  BookOpen,
  Check,
  Plus,
  X,
  LockKeyhole,
  ArrowLeft,
  MessageSquareText,
  PenLine,
  Upload,
} from "lucide-react";
import "./style.css";
const fmt = (n) => n.toLocaleString("en-US"),
  pct = (a, b) => (b ? ((100 * a) / b).toFixed(1) + "%" : "—"),
  params = (o) => new URLSearchParams(o).toString();
const tabs = {
  Check: "Issues",
  Keep: "Praise",
  Request: "Requests",
  Emotion: "Emotions",
  Intent: "Intent",
};
function Brand() {
  return (
    <div className="brand">
      <svg
        width="38"
        height="38"
        viewBox="0 0 40 40"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.1"
        strokeLinecap="round"
      >
        <path d="M3 32C17 32 21 4 12 6S6 39 21 29C29 23 37 1 29 6S19 36 37 29" />
      </svg>
      needle
    </div>
  );
}
function Dialog({ title, close, children }) {
  const ref = useRef();
  useEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      aria-label={title}
      onClick={(e) => {
        if (
          e.target === ref.current &&
          e.clientX < ref.current.getBoundingClientRect().left
        )
          close();
      }}
    >
      <div className="bar">
        <h2>{title}</h2>
        <button aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      <div className="contents">{children}</div>
    </dialog>
  );
}
function useData(fn, deps) {
  const [v, set] = useState({});
  useEffect(() => {
    let active = true;
    set({});
    fn()
      .then((data) => active && set({ data, deps }))
      .catch((e) => active && set({ error: e.message, deps }));
    return () => {
      active = false;
    };
  }, deps);
  return v.deps?.every((x, i) => x === deps[i]) ? v : {};
}
function Wait({ error }) {
  return (
    <p role="status" className={error ? "error" : "quiet"}>
      {error || "Loading…"}
    </p>
  );
}
async function request(path, key, space, body) {
  const res = await fetch("/api/" + path, {
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": key,
      "X-Workspace": space,
    },
    method: body ? "POST" : "GET",
    body: body && JSON.stringify(body),
  });
  const json = await res.json();
  if (!res.ok)
    throw Error(
      typeof json.detail === "string"
        ? json.detail
        : "Check the input and try again.",
    );
  return json;
}
function App() {
  const [key, login] = useState(""),
    [space, switchTo] = useState("public"),
    [stamp, reload] = useState(0),
    [cat, select] = useState(""),
    [prod, pick] = useState(""),
    [panel, open] = useState(""),
    [msg, say] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(!!location.hash);
  const api = (path, body) => request(path, key, space, body);
  const catalog = useData(
    () => (key ? api("catalog") : Promise.resolve(null)),
    [key, space, stamp],
  );
  const db = catalog.data;
  useEffect(() => {
    const token = new URLSearchParams(location.hash.slice(1)).get("launch");
    history.replaceState({}, "", location.pathname);
    if (token)
      request("launch", "", "public", { token })
        .then((r) => login(r.key))
        .catch((e) => fail(e.message))
        .finally(() => wait(false));
    else wait(false);
  }, []);
  function refresh(message = "Reloaded saved reviews.") {
    reload((x) => x + 1);
    say(message);
    open("");
  }
  const [focus, focusOn] = useState([null, "Check"]);
  function change(c = "", p = "", id = null, k = "Check") {
    focusOn([id, k]);
    select(c);
    pick(p);
    open("");
    say("");
    window.scrollTo(0, 0);
  }
  function load(id, message) {
    switchTo(id);
    change();
    refresh(message);
  }
  if (!key || catalog.error)
    return (
      <div className="login">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            login(e.target.key.value.trim());
            reload((x) => x + 1);
          }}
        >
          <Brand />
          <h1>Review desk</h1>
          {busy ? (
            <Wait />
          ) : (
            <>
              <p>
                Paste the private key from your Needle window to open this local
                workspace.
              </p>
              <input
                name="key"
                aria-label="API key"
                type="password"
                placeholder="Private API key"
                required
              />
              {(error || catalog.error) && (
                <Wait error={error || catalog.error} />
              )}
              <button className="primary">
                Open workspace <ArrowRight />
              </button>
            </>
          )}
        </form>
      </div>
    );
  if (!db)
    return (
      <main>
        <Wait />
      </main>
    );
  const name = db.spaces.find((s) => s.id === space).name;
  return (
    <>
      <header>
        <nav>
          <Brand />
          <span className="spacer" />
          <button onClick={() => open("data")}>
            <Database />
            <span>{name}</span>
            <span className="mini">Data</span>
          </button>
          <button onClick={() => open("guide")}>
            <BookOpen />
            Guide
          </button>
          <button
            aria-label="Lock workspace"
            onClick={() => {
              login("");
              fail("");
              open("");
            }}
          >
            <LockKeyhole />
          </button>
        </nav>
      </header>
      <main>
        {msg && (
          <div className="notice" role="status">
            {msg}
            <button aria-label="Dismiss message" onClick={() => say("")}>
              <X />
            </button>
          </div>
        )}
        <div className="heading">
          <h1>Review brief</h1>
          <div className="controls">
            <select
              aria-label="Category"
              value={cat}
              onChange={(e) => change(e.target.value)}
            >
              <option value="">All categories</option>
              {[...new Set(db.products.map((p) => p.category))].map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
            {cat && (
              <select
                aria-label="Product"
                value={prod}
                onChange={(e) => change(cat, e.target.value)}
              >
                <option value="">All products</option>
                {db.products
                  .filter((p) => p.category === cat)
                  .map((p) => (
                    <option key={p.clothing_id} value={p.clothing_id}>
                      #{p.clothing_id} ({p.n})
                    </option>
                  ))}
              </select>
            )}
            <button
              title="Reload saved reviews"
              aria-label="Refresh"
              onClick={() => refresh()}
            >
              <RefreshCw />
            </button>
            <button className="primary" onClick={() => open("import")}>
              <Plus />
              Import CSV
            </button>
          </div>
        </div>
        <Brief
          key={[space, stamp, cat, prod].join("|")}
          {...{ api, db, cat, prod, change, focus, focusOn }}
        />
      </main>
      {panel && (
        <Dialog
          title={
            {
              data: "Datasets",
              guide: "How to read Needle",
              import: "Import reviews",
            }[panel]
          }
          close={() => open("")}
        >
          {panel === "guide" ? (
            <>
              <h3>1. Choose a scope</h3>
              <p>
                Start with all categories for a quality review. Pick a category
                and then a product to compare an item with its peers.
              </p>
              {space === "public" && (
                <button
                  className="primary"
                  onClick={() => change("Dresses", "1095")}
                >
                  Try Dresses #1095 <ArrowRight />
                </button>
              )}
              <h3>2. Inspect a finding</h3>
              <p>
                Issues, praise, requests, emotions and intent are different ways
                to group the same reviews. The most frequently mentioned topic
                appears first. A frequent issue may still be minor.
              </p>
              <h3>3. Verify before acting</h3>
              <p>
                Select Read reviews to see the source text. Open How it matched
                for phrase counts and the actual rule. Compare both
                recommendations and non-recommendations, then save a decision.
              </p>
              <h3>4. Update the data</h3>
              <p>
                Import CSV adds new records or starts a separate dataset.
                Refresh rereads PostgreSQL. It does not poll Kaggle or watch a
                folder.
              </p>
            </>
          ) : panel === "data" ? (
            <>
              <p>
                Switch datasets to keep reviews, comparisons and decisions
                separate.
              </p>
              {db.spaces.map((s) => (
                <button
                  className="line"
                  key={s.id}
                  onClick={() => load(s.id, "Opened " + s.name)}
                >
                  {s.name}
                  {space === s.id ? <Check /> : <ChevronRight />}
                </button>
              ))}
              <h3>Import audit · {name}</h3>
              {db.audit.map((a) => (
                <div className="line" key={a.outcome}>
                  {a.outcome.replaceAll("_", " ")}
                  <b>{fmt(a.records)}</b>
                </div>
              ))}
              <p>
                {fmt(db.coverage)} retained reviews matched at least one rule.
                Unmatched reviews still count toward the overall totals.
              </p>
              <small>SQL schema</small>
              <pre>{space}</pre>
              <h3>Import history</h3>
              {db.batches.map((b) => (
                <p key={b.id}>
                  {b.id === "apparel"
                    ? "Kaggle clothing reviews"
                    : b.source_url}{" "}
                  · {new Date(b.imported_at).toLocaleString()}
                </p>
              ))}
              <button className="primary" onClick={() => open("import")}>
                <Upload />
                Import CSV
              </button>
            </>
          ) : (
            <Importer {...{ name, api, load }} />
          )}
        </Dialog>
      )}
    </>
  );
}
function Brief({ api, cat, prod, db, change, focus, focusOn }) {
  const scope = params({ category: cat, product: prod || 0 });
  const [id, kind] = focus,
    [panel, open] = useState(""),
    [tick, update] = useState(0);
  const { data: d, error } = useData(() => api("summary?" + scope), [tick]);
  function filter(value) {
    focusOn((x) => [x[0], value]);
  }
  function choose(value) {
    focusOn((x) => [value, x[1]]);
  }
  const detailRef = useRef();
  if (!d) return <Wait error={error} />;
  const total = d.active.find((r) => r.tag === -1),
    tags = db.taxonomy;
  const list = tags
    .filter((t) => t.parent != null)
    .map((t) => ({ ...t, n: d.active.find((r) => r.tag === t.id)?.n || 0 }))
    .sort((a, b) => b.n - a.n);
  const group = list.filter((t) => t.kind === kind),
    selected = group.find((t) => t.id === id) || group[0];
  function select(t) {
    choose(t.id);
    if (window.innerWidth <= 800)
      requestAnimationFrame(() =>
        detailRef.current?.scrollIntoView({ block: "start" }),
      );
  }
  const rows = group.filter((t) => t.n > 0);
  return (
    <>
      <div className="meta">
        <b>{fmt(total.n)} reviews</b>
        <i />
        {pct(total.yes, total.n)} recommend
        <i />
        {prod ? "Product #" + prod : cat || "Entire collection"}
      </div>
      <div className="tabs">
        {Object.entries(tabs).map(([k, v]) => (
          <button
            key={k}
            aria-pressed={kind === k}
            onClick={() => {
              filter(k);
              choose(null);
            }}
          >
            {v}
          </button>
        ))}
      </div>
      <div className="mobile">
        {!!rows.length && (
          <select
            aria-label="Topic"
            value={selected.id}
            onChange={(e) => choose(+e.target.value)}
          >
            {rows.map((t) => (
              <option value={t.id} key={t.id}>
                {t.label} ({t.n})
              </option>
            ))}
          </select>
        )}
      </div>
      <div className="grid">
        <section className="ranking">
          <div className="over">
            <span>By mentions</span>
            <span>Reviews</span>
          </div>
          {rows.map((t) => (
            <button
              className="rank"
              aria-pressed={t.id === selected.id}
              key={t.id}
              onClick={() => select(t)}
            >
              <span>{t.label}</span>
              <b>{fmt(t.n)}</b>
              <ChevronRight />
              <div className="track">
                <div style={{ width: (100 * t.n) / rows[0].n + "%" }} />
              </div>
            </button>
          ))}
          {!rows.length && (
            <p>
              No {tabs[kind].toLowerCase()} matched. Try another tab or scope.
            </p>
          )}
          <p className="quiet">
            Each review counts once per topic. Topics can overlap.
          </p>
        </section>
        <section className="detail" ref={detailRef}>
          {rows.length ? (
            <Finding
              key={selected.id}
              {...{
                api,
                cat,
                prod,
                scope,
                db,
                d,
                total,
                change,
                open,
                panel,
                update,
              }}
              t={selected}
            />
          ) : (
            <>
              <h2>
                {list[0].n ? "Explore another topic" : "No phrases matched"}
              </h2>
              <p>
                {list[0].n
                  ? "The most common match is " + list[0].label + "."
                  : "These reviews are included in the totals. The current English apparel rules may miss their wording."}
              </p>
              {!!list[0].n && (
                <button
                  onClick={() => {
                    filter(list[0].kind);
                    choose(null);
                  }}
                >
                  See {tabs[list[0].kind]} <ArrowRight />
                </button>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
function Finding({
  api,
  cat,
  prod,
  scope,
  db,
  d,
  total,
  t,
  change,
  open,
  panel,
  update,
}) {
  const brief = d.briefs[t.id],
    delta = brief.recommendation_gap_pp,
    peer = brief.peer_gap_pp,
    yes = d.active.find((r) => r.tag === t.id).yes;
  const { data: signal, error } = useData(
    () => api("signals/" + t.id + "?" + scope),
    [],
  );
  const family = db.taxonomy.find((r) => r.id === t.parent).label;
  const history = d.history.filter((h) => h.tag === t.id);
  return (
    <>
      <div className="over">
        <span>
          {family} / {tabs[t.kind]}
        </span>
        <button className="text" onClick={() => open("rule")}>
          How it matched <ArrowUpRight />
        </button>
      </div>
      <h2>{t.label}</h2>
      <p className="summary">
        <strong>{pct(t.n, total.n)}</strong> of reviews mention this ({fmt(t.n)}{" "}
        of {fmt(total.n)}).{" "}
        {peer != null && (
          <>
            That’s {Math.abs(peer).toFixed(1)} percentage points{" "}
            {peer >= 0 ? "above" : "below"}{" "}
            {prod ? "other products in " + cat : "other categories"}.
          </>
        )}
      </p>
      <div className="controls">
        <button className="primary" onClick={() => open("reviews")}>
          <MessageSquareText />
          Read reviews <ArrowRight />
        </button>
        <button onClick={() => open("note")}>
          <PenLine />
          {history.length
            ? "Decisions (" + history.length + ")"
            : "Save decision"}
        </button>
      </div>
      <div className="chart">
        <div className="between">
          <b>Recommendation rate</b>
          {delta != null && (
            <span
              title="Difference in percentage points"
              className={delta < 0 ? "rust" : "green"}
            >
              {delta > 0 ? "+" : ""}
              {delta.toFixed(1)} pp
            </span>
          )}
        </div>
        {[
          [t.n, yes, "With mention"],
          [total.n - t.n, total.yes - yes, "Without"],
        ].map(([n, y, label]) => (
          <div className="measure" key={label}>
            <span>{label}</span>
            <div className="track">
              <div style={{ width: n ? pct(y, n) : 0 }} />
            </div>
            <b>{pct(y, n)}</b>
          </div>
        ))}
      </div>
      <div className="action">
        <strong>{brief.headline}</strong>
        <p>{brief.action}</p>
        {brief.opposite_mentions > 0 && <small>{brief.caution}</small>}
      </div>

      {signal && !prod && (
        <div className="breakdown">
          <h3>Most mentions by {cat ? "product" : "category"}</h3>
          {signal.breakdown.slice(0, 4).map((row) => (
            <button
              key={row.name}
              className="line"
              onClick={() =>
                change(
                  cat || row.name,
                  cat ? String(row.name) : "",
                  t.id,
                  t.kind,
                )
              }
            >
              {cat ? "#" : ""}
              {row.name}
              <span>
                {fmt(row.hits)} of {fmt(row.total)} <ChevronRight />
              </span>
            </button>
          ))}
        </div>
      )}
      {panel && (
        <Dialog
          title={
            {
              reviews: "Customer reviews",
              rule: "How it matched",
              note: "Decision log",
            }[panel]
          }
          close={() => open("")}
        >
          <div className="eyebrow">
            {cat || "All categories"} {prod && "#" + prod} / {t.label}
          </div>
          {panel === "note" ? (
            <Note
              {...{ api, history, t, cat, prod, brief }}
              done={() => {
                open("");
                update((x) => x + 1);
              }}
            />
          ) : !signal ? (
            <Wait error={error} />
          ) : panel === "rule" ? (
            <>
              <h3>
                {family} → {t.label}
              </h3>
              <p>
                The {db.source.taxonomy_version} dictionary uses human-written
                patterns. Each phrase below is the first accepted match in a
                review in this selection.
              </p>
              {signal.phrases.map((r) => (
                <div className="line" key={r.phrase}>
                  {r.phrase}
                  <b>{fmt(r.n)}</b>
                </div>
              ))}
              <details>
                <summary>View matching expression</summary>
                <pre>{t.pattern}</pre>
              </details>
              <p>
                Matching ignores case, checks word boundaries and skips nearby
                negation such as “not too small”. Sarcasm, comparisons and mixed
                experiences can still fool a rule.
              </p>
              <h3>Why this finding?</h3>
              <p>
                Rank is based on review count. This comparison uses {yes} of{" "}
                {t.n} recommendations with a match and {total.yes - yes} of{" "}
                {total.n - t.n} without. “pp” means percentage points. With
                fewer than 30 reviews in either group, inspect cases first.
              </p>
              <p>{brief.caution}</p>
              <button className="primary" onClick={() => open("reviews")}>
                Read reviews <ArrowRight />
              </button>
            </>
          ) : (
            <Evidence {...{ api, t, scope, db, signal }} />
          )}
        </Dialog>
      )}
    </>
  );
}
function Evidence({ api, t, scope, db, signal }) {
  const [q, search] = useState(""),
    [rec, vote] = useState("-1"),
    [related, pair] = useState(""),
    [offset, page] = useState(0);
  const { data, error } = useData(
    () =>
      api(
        "signals/" +
          t.id +
          "?" +
          scope +
          "&" +
          params({ rec, q, offset, ...(related ? { related } : {}) }),
      ),
    [q, rec, related, offset],
  );
  const n = data?.records[0]?.total || 0;
  return (
    <>
      <div className="controls">
        <input
          type="search"
          aria-label="Search reviews"
          placeholder="Search text or review ID"
          value={q}
          onChange={(e) => {
            search(e.target.value);
            page(0);
          }}
        />
        <select
          aria-label="Recommendation"
          value={rec}
          onChange={(e) => {
            vote(e.target.value);
            page(0);
          }}
        >
          <option value="-1">All recommendations</option>
          <option value="1">Recommended</option>
          <option value="0">Not recommended</option>
        </select>
        {signal.edges.length > 0 && (
          <select
            aria-label="Also mentions"
            value={related}
            onChange={(e) => {
              pair(e.target.value);
              page(0);
            }}
          >
            <option value="">Also mentions…</option>
            {signal.edges.map((r) => (
              <option key={r.tag} value={r.tag}>
                {db.taxonomy.find((t) => t.id === r.tag).label} ({r.n})
              </option>
            ))}
          </select>
        )}
      </div>
      {!data ? (
        <Wait error={error} />
      ) : (
        <>
          <div className="between pager">
            <span>
              {n
                ? offset + 1 + "–" + Math.min(offset + 8, n) + " of " + fmt(n)
                : "No matches"}
            </span>
            <button
              aria-label="Previous reviews"
              disabled={!offset}
              onClick={() => page(offset - 8)}
            >
              <ArrowLeft />
            </button>
            <button
              aria-label="Next reviews"
              disabled={offset + 8 >= n}
              onClick={() => page(offset + 8)}
            >
              <ArrowRight />
            </button>
          </div>
          {data.records.map((r) => (
            <Review key={r.review_id} {...{ r, api }} />
          ))}
        </>
      )}
    </>
  );
}
function Review({ r, api }) {
  const [more, set] = useState(false);
  const { data, error } = useData(
    () =>
      more
        ? Promise.all([
            api("raw/" + r.review_id),
            api("graph/review/" + r.review_id),
          ])
        : Promise.resolve(null),
    [more],
  );
  const i = r.body.indexOf(r.quote);
  return (
    <article>
      <small>
        #{r.review_id} · {r.category} #{r.clothing_id} · {r.stars}/5 ·{" "}
        {r.recommended ? "Recommended" : "Not recommended"}
      </small>
      <p>
        {r.body.slice(0, i)}
        <mark>{r.quote}</mark>
        {r.body.slice(i + r.quote.length)}
      </p>
      <button className="text" onClick={() => set(!more)}>
        {more ? "Hide" : "View"} raw row & links
      </button>
      {more &&
        (data ? (
          <pre>{JSON.stringify({ raw: data[0], links: data[1] }, null, 2)}</pre>
        ) : (
          <Wait error={error} />
        ))}
    </article>
  );
}
function Note({ history, t, cat, prod, brief, api, done }) {
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  return (
    <>
      <h3>{brief.owner}</h3>
      <p>Check against {brief.measure}</p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          wait(true);
          try {
            await api("decisions", {
              category: cat,
              product: +prod,
              tag: t.id,
              ...Object.fromEntries(new FormData(e.target)),
            });
            done();
          } catch (e) {
            fail(e.message);
            wait(false);
          }
        }}
      >
        <select name="state" aria-label="Decision">
          {["Investigate", "Monitor", "Resolved", "Dismiss"].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <textarea
          name="note"
          required
          maxLength="1200"
          aria-label="Note"
          placeholder="What should happen next, and who will check it?"
        />
        {error && <Wait error={error} />}
        <button className="primary" disabled={busy}>
          Save decision
        </button>
      </form>
      {history.map((h) => (
        <article key={h.id}>
          <small>
            {h.state} · {new Date(h.saved_at).toLocaleString()}
          </small>
          <p>{h.note}</p>
        </article>
      ))}
    </>
  );
}
const fields = {
  category: ["Category", "class name", "category"],
  product: ["Product ID", "clothing id", "product_id", "product id", "product"],
  text: ["Review text", "review text", "review", "text", "body"],
  rating: ["Rating", "rating", "stars"],
  recommended: ["Recommended", "recommended ind", "recommended", "recommend"],
};
function Importer({ api, name, load }) {
  const [file, set] = useState(null),
    [columns, map] = useState({}),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [fresh, create] = useState(true);
  async function preview(f) {
    set(null);
    fail("");
    if (!f) return;
    wait(true);
    try {
      if (f.size > 12000000) throw Error("Choose a CSV under 12 MB.");
      const text = new TextDecoder("utf-8", { fatal: true }).decode(
        await f.arrayBuffer(),
      );
      const result = await api("preview", { text });
      set({ ...result, text, filename: f.name });
      map(
        Object.fromEntries(
          Object.entries(fields).map(([k, [_, ...aliases]]) => [
            k,
            result.fields.find((v) =>
              aliases.includes(v.toLowerCase().trim()),
            ) || "",
          ]),
        ),
      );
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  async function submit(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      const r = await api("import", {
        text: file.text,
        filename: file.filename,
        columns,
        new_name: fresh ? e.target.datasetName.value : null,
      });
      load(
        r.space,
        fmt(r.added) +
          (r.added === 1 ? " review" : " reviews") +
          " added · " +
          r.excluded +
          " excluded · " +
          fmt(r.matches) +
          " topic matches.",
      );
    } catch (e) {
      fail(e.message);
      wait(false);
    }
  }
  return (
    <form onSubmit={submit}>
      <p>
        Use English apparel reviews in a UTF-8 CSV. Up to 25,000 rows and 12 MB.
        Remove personal information first.
      </p>
      <label>
        Destination
        <select onChange={(e) => create(e.target.value === "new")}>
          <option value="new">Create a separate dataset</option>
          <option value="append">Append to {name}</option>
        </select>
      </label>
      {fresh ? (
        <input
          placeholder="New dataset name"
          aria-label="New dataset name"
          name="datasetName"
          required
          maxLength={70}
        />
      ) : (
        <p>
          Existing reviews stay in place. Matching category, product and text
          are skipped as duplicates.
        </p>
      )}
      <input
        type="file"
        aria-label="Choose CSV"
        accept=".csv"
        disabled={busy}
        onChange={(e) => preview(e.target.files[0])}
      />
      {file && (
        <>
          <h3>Map columns · {fmt(file.count)} rows</h3>
          <p>
            Product IDs must be positive whole numbers. Ratings are 1–5,
            recommendation is yes/no or 1/0.
          </p>
          {Object.entries(fields).map(([k, [title]]) => (
            <label key={k}>
              {title}
              <select
                value={columns[k]}
                required
                onChange={(e) => map({ ...columns, [k]: e.target.value })}
              >
                <option value="">Choose column</option>
                {file.fields.map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
              <small>{file.sample[columns[k]]?.slice(0, 100)}</small>
            </label>
          ))}
        </>
      )}
      {error && <Wait error={error} />}
      {busy ? (
        <Wait />
      ) : (
        file && (
          <button className="primary">
            <Upload />
            Import {fmt(file.count)} rows
          </button>
        )
      )}
    </form>
  );
}
createRoot(document.getElementById("root")).render(<App />);
