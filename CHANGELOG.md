# How Needle evolved

The commit sequence reconstructs milestones from saved project versions. Commit dates reflect when the history was assembled. Generated pages, private workspaces and datasets are omitted. The current source adds a verified dataset download so a fresh checkout can reproduce the apparel study.

| Milestone | What changed and why |
| --- | --- |
| [Mobility triage](experiments/mobility/) | Combined phrase checks with a TF-IDF classifier to surface safety concerns even in positive reviews. Splitting by product reduced overlap between training and evaluation. |
| Real review pilots | Added workbook import and optional semantic search. An exploratory run used 4,099 Amazon reviews and 10,000 Mendeley records. The embedded review page is excluded. These counts describe coverage only. |
| [Needle Voice](experiments/apparel/) | Shifted to product quality and category decisions. A static dashboard linked fit, praise, emotion and requests to specific passages. |
| PostgreSQL | Preserved original records and exclusion reasons, then linked product IDs, taxonomy terms and evidence in queryable tables and views. |
| FastAPI and dashboard | Moved calculations behind an authenticated API and saved decisions so investigations survive a browser refresh. |
| Local launcher | Replaced the container setup with a local database and a Windows launcher for Python 3.12. |
| Python 3.13 | Resolved the launcher failure on machines without 3.12. The new setup uses standalone PostgreSQL executables and a dedicated Python environment. |
| Regression tests | Added repeatable checks for phrase matching and recommendation comparisons, including small samples and missing groups. |
| Documentation | Added a reproducible dress investigation, setup instructions, API examples and limits on what the evidence supports. |

## React review desk

The following changes were developed after the original nine milestones.

- Mapped CSV preview and transactional imports into isolated datasets, with duplicate checks and an import audit.
- React review brief with a focused list, traceable evidence, responsive controls and locally bundled fonts.
- SQL console, phrase comparison and browser tests for decision history, data isolation and refresh.
