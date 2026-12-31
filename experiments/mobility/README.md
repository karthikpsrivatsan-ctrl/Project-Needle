# Needle 1.0 | Mobility review investigation
Build the page first using the model instructions below. This archive contains source files only.

Open Needle.html in Edge or Chrome. No install, server or account is needed. The app contains the model and 24 fictional reviews. Works offline. Reload to clear the session. Export findings before loading another file. CSV exports contain review text and must stay private.

## Try it in two minutes
1. Inspect Loss of braking support. Compare the five-star review with its classifier score. A phrase rule can catch what the model misses.
2. Select Investigate. Try the Single filter. Product-specific decisions are separate from all-product decisions.
3. Explore searches every record including unflagged ones. Try "wheel" and compare positive references with the failure reports.
4. Use Overview for data coverage and Research for the fixed published-data development comparison. Export findings includes all global matches plus individually adjudicated product scopes. A review can contribute to multiple issues. Scopes overlap. Never sum their row counts as if independent.
5. Load reviews accepts UTF-8 CSV, JSON arrays or JSON Lines. Download Example CSV from that dialog for a template. Fields are text (required English string), product, id, date, rating, title, label (optional binary concern). Use consistent product IDs. Empty reviews are skipped. The first occurrence of a whitespace- and case-normalised review per product is retained. Source row refers to input record order excluding the header. Use unique IDs. Large files are processed synchronously, so wait for completion. Limit 50 MB and 50,000 input rows. Pre-filter Amazon JSONL by eligible products before import.

## Reproduce the real-data pilot on Windows
Optional. Use Python 3.12. Open PowerShell inside this extracted folder. Download the original V2 archive from https://data.mendeley.com/datasets/jrs4sfnwyz/2 using Download All. Save as mobility.zip in this folder. This is a third-party dataset, separate from the app. Keep the local files private.

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install openpyxl
    .\.venv\Scripts\python.exe prepare.py mobility.zip 10000

Open Needle.html and load pilot.csv. This reads the first 10,000 title-matched candidates from the unlabelled workbook, drops reviewer IDs, and uses ASIN as product. It is a convenience sample that may include accessories. This is a load test, not a representative Amazon Reviews 2023 audit or performance estimate. The browser smoke test retained 10,000 rows on this archive. Avoid using spreadsheet applications to open untrusted input CSVs.

## Reproduce the model
Run in the extracted source folder. These commands regenerate model.json and Needle.html. build.py alone embeds an existing model into interface.html.

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe train.py mobility.zip

Source: Abrahams, Ractham, Restrepo, Mali, Goldberg, White, Prieto, Sands, Gruss, Zaman and Ehsani (2022), A Dataset of Safety Concerns Narratives for Injury Prevention from Online Reviews of Mobility-Related Products for Older Adults, Mendeley Data V2. https://doi.org/10.17632/jrs4sfnwyz.2 · https://creativecommons.org/licenses/by/4.0/ . Model weights and statistics derived by filtering, splitting and fitting. Archive SHA-256 6ac0dc0f5b2cc8278ecf4587b6c6ab9adc308a8fb7bc391c70fc1575eb692e69.

Combined Dataset, 1,966 reviews (983 per label). Remove unusable bodies, missing ASINs and repeated normalised bodies, keeping the first. 1,931 remain. Two GroupShuffleSplit passes with seed 42 and ASIN grouping yield 1,274 train, 338 development and 319 untouched test records. Features are lowercase ASCII alphanumeric title and body words and bigrams, minimum document frequency 3, L2-normalised TF-IDF. Logistic regression C=4, default 0.5 cutoff. App abstains on zero vocabulary overlap. Fixed Research table uses scikit-learn predictions including intercept for empty vectors. Comparison rules use ratings ≤2 or a whole-word match for fell, fall, unsafe, broke, broken, dangerous, injury, injured or collapsed. These are separate from dashboard heuristics.

No near-duplicate audit or cross-source check has been completed. No independent field validation. The queue groups by rules and orders by severity, support and score. It can flag negations, miss synonyms and merge unrelated events. Scores are not injury probabilities. No inference of verified defects. False positives require human review. The controlled rare-group test, manual annotation, external Amazon corpus and final research evaluation remain open.

## Optional experimental add-ons
Use a small authorised CSV with a lowercase text header. The first command installs additional packages. The second downloads a pretrained encoder on first use and writes enriched.jsonl. Load it and click Similar under Explore for cosine neighbours. Long texts may be truncated by the encoder.

    .\.venv\Scripts\python.exe -m pip install sentence-transformers
    .\.venv\Scripts\python.exe enrich.py pilot.csv --limit 100

For optional local phrase extraction append --ollama MODEL_NAME to the second command, substituting a model already running locally through Ollama. Use a local-only model with no tools. Three requested fields must be exact substrings or are replaced with null. This verifies text presence only. Inspect context manually. Neither add-on was tested with live model weights or services in this release.

## Browser test
Install playwright and Chromium in your Python environment. Run python test_app.py optionally followed by pilot.csv. Set CHROME to a browser executable path to override Playwright's default. The test exercises queue decisions, navigation, search, CSV import/export, JSONL duplicates and mobile width.
