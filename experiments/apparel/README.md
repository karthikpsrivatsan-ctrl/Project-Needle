# Needle Voice | Apparel decision study
Download the original archive from https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews (nicapotato, CC0). Save as dataset.zip here. Run in Python 3.10+ with the standard library.

    python build.py dataset.zip

Open Needle-Voice.html locally. To inspect why a phrase was tagged, look in build.py for rules and extract(). To change a dashboard calculation, see template.html. Rebuild after edits. data.tmp is the generated payload. The optional browser smoke test uses Playwright (pip install playwright, then playwright install chromium, then python test.py). The two assertions in build.py check example cases, not overall accuracy.

## Learning exercise
Use Trace a review. Write down the original evidence for each claim, then decide what would change your mind. Compare Dresses ID 1095 with other dresses. Review both recommendations and non-recommendations for each cue. Sample untagged cases as well. Before using these indicators operationally, get independent human tags on an unseen, randomly selected sample. Score precision and recall by cue. Avoid interpreting intent as verified behaviour.

## Data and assumptions
See Method & data inside the app. The analysis uses the historical retail review collection as a company proxy. IDs can include multiple variants. It uses simple English phrase patterns and a short negation window. This is a separate apparel decision study. No mobility classifier is applied. Phrase rules are intentionally inspectable. Positive and negative signals can appear in the same record. All proposed experiments require additional data to measure their outcomes.
