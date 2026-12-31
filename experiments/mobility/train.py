"""Usage: python train.py path/to/mendeley.zip"""

import sys, zipfile, json, re, hashlib
from pathlib import Path
from io import BytesIO
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    average_precision_score,
)

raw = Path(sys.argv[1]).read_bytes()
z = zipfile.ZipFile(BytesIO(raw))
d = pd.read_excel(
    BytesIO(z.read(next(k for k in z.namelist() if "TRAINING" in k))),
    sheet_name="Combined Dataset",
    header=2,
)
print(d["Safety Concern"].value_counts())
norm = lambda t: " ".join(re.findall("[a-z0-9]+", str(t).lower()))
d["body"] = d.Review.fillna("").map(norm)
d = d[d.body.ne("") & d.ASIN.notna()].drop_duplicates("body").reset_index(drop=True)
x = d.Title.fillna("").map(norm) + " " + d.body
y = d["Safety Concern"].astype(int)
assert set(y) == {0, 1}
split = lambda ids: tuple(
    ids[idx]
    for idx in next(
        GroupShuffleSplit(1, test_size=0.2, random_state=42).split(
            ids, groups=d.ASIN.iloc[ids]
        )
    )
)
work, test = split(np.arange(len(d)))
train, dev = split(work)
assert not set(d.ASIN[train]) & set(d.ASIN[dev]) and not set(d.ASIN[work]) & set(
    d.ASIN[test]
)
v = TfidfVectorizer(token_pattern=r"[a-z0-9]+", ngram_range=(1, 2), min_df=3)
m = LogisticRegression(C=4, max_iter=1000).fit(v.fit_transform(x[train]), y[train])
p = m.predict_proba(v.transform(x[dev]))[:, 1]
a = y[dev]


def metrics(b):
    return [
        round(fn(a, b, zero_division=0) * 100, 1)
        for fn in [precision_score, recall_score, f1_score]
    ] + confusion_matrix(a, b).ravel().tolist()


meta = dict(
    archive=hashlib.sha256(raw).hexdigest(),
    sizes=list(map(len, [d, train, dev, test])),
    dates=[str(f(d.Date))[:10] for f in [min, max]],
    positives=int(a.sum()),
    ap=round(100 * average_precision_score(a, p), 1),
    metrics=[
        metrics(d.Stars[dev] <= 2),
        metrics(
            x[dev].str.contains(
                r"\b(?:fell|fall|unsafe|broke|broken|dangerous|injury|injured|collapsed)\b"
            )
        ),
        metrics(p >= 0.5),
    ],
)
print(meta)
model = dict(
    meta=meta,
    b=m.intercept_[0],
    w={k: [v.idf_[i], m.coef_[0, i]] for k, i in v.vocabulary_.items()},
)
Path("model.json").write_text(json.dumps(model))
Path("Needle.html").write_text(
    Path("interface.html")
    .read_text(encoding="utf8")
    .replace("__MODEL__", json.dumps(model)),
    encoding="utf8",
)
