# Project Needle

Needle helps product quality and category managers investigate apparel reviews. Compare a product with its category, read the exact phrases behind a signal and record what to check next.

**Python 3.13 · PostgreSQL · FastAPI · Vanilla JavaScript**  
Runs locally without Docker or a paid model API.

## Should we change the fit of dress #1095?

In the [Kaggle clothing reviews](https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews), 255 of 323 reviewers recommended this dress. That overall figure hides a useful difference.

| Question | Observed result |
| --- | --- |
| How often do reviewers describe a small fit? | 51 of 323 (15.8%) for this dress versus 306 of 5,821 (5.3%) for other dresses |
| Do those reviewers recommend the dress? | 35 of 51 (68.6%) versus 220 of the other 272 (80.9%) |
| What could complicate the finding? | Five of the 51 reviews also mention a large fit |

**Quality manager** — Read the conflicting passages and measure garments against the published size chart. Check whether the same issue appears across products.

**Category manager** — Look at size-level exchanges if order data is available. If measurements match the chart, test a clearer fit note before changing the cut.

The 12.3 percentage point recommendation gap is an association. These reviews alone cannot establish why a customer gave a rating or whether they returned an item.

## Run on Windows

1. Install 64-bit Python 3.13. Check with `py -3.13 --version` or `python --version`.
2. Clone this repository or extract the source ZIP into a writable, private folder.
3. Double-click **Start-Needle.cmd**. The first run downloads Python dependencies, standalone PostgreSQL tools and the Kaggle archive. Leave the console open during import.
4. Open [the local dashboard](http://127.0.0.1:8787/) and paste the key shown in the console. Select **Example #1095**, open a matching review and save an investigation note.
5. Press Ctrl+C in the console to stop. Restart with the same launcher to reuse your database.

If Kaggle blocks the download, save the original dataset ZIP as `reviews.zip` beside `run.py`. Needle verifies the archive checksum. A different dataset version requires reviewing the importer and expected counts.

### Linux x86-64

Run as a regular user with Python 3.13 and venv available.

```bash
python3.13 -m venv .venv313
source .venv313/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Run one instance at a time. The web server uses port 8787 and PostgreSQL uses 55439 on loopback. Keep the private `.needle/` directory out of shared folders. It contains credentials, review data and saved decisions. Back it up with the app stopped.

## How the evidence works

- [Importer](seed.py) preserves 23,486 raw rows. Excluding 845 without review text, 13 missing a class and two duplicates leaves **22,626 reviews**. Products use both class and clothing ID.
- [Taxonomy](taxonomy.py) groups 21 English phrase rules into 11 families. Each review contributes at most once per rule. A single review can express praise, disappointment and return intent together.
- [Database schema](schema.sql) links reviews, products, matching quotes and taxonomy entries. The `graph_edges` view exposes those relationships in SQL. The `audit` view summarizes import coverage.
- [Decision logic](reasoning.py) compares cue frequency against peers and recommendation rates within the selected group. With fewer than 30 reviews on either side of the recommendation comparison, it directs the reader to individual cases.
- [FastAPI](api.py) serves the [dashboard](index.html). The browser requests summaries, evidence and linked reviews, then saves investigation notes in PostgreSQL.

### Inspect the API

With Needle running, try this in PowerShell from the project directory.

```powershell
$headers = @{ "X-API-Key" = (Get-Content .needle/api.key -Raw).Trim() }
$base = "http://127.0.0.1:8787"
Invoke-RestMethod "$base/api/summary?category=Dresses&product=1095" -Headers $headers
Invoke-RestMethod "$base/api/graph/review/1760" -Headers $headers
```

The readiness probe is at `/health`. Keep your API key private. This single-user prototype is designed for a local machine.

## Validation and limitations

Run `python -m unittest -v` from the root to check mixed reviews, negation, repeated phrases, comparison groups and missing evidence. The optional [browser test](verify.py) requires httpx, Playwright, Chromium and NEEDLE_API_KEY. Use a disposable database because it writes a note.

Rules can miss synonyms, sarcasm and comparisons. Emotion and purchase intent describe wording. Validating these cues requires human labels on a separate sample, including reviews with no matches. Check precision and recall by cue before using them operationally.

## Project history

See the [iteration notes](CHANGELOG.md) for the original mobility classifier, apparel prototype and migration to a local database. The archived experiments are independent of the current application.
