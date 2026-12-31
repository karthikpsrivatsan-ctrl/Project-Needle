"""Convert a local Mendeley V2 zip into a review sample. No uploads."""

import sys, zipfile, io, csv, openpyxl, re
from pathlib import Path


def prepare(path, limit):
    with zipfile.ZipFile(path) as z:
        book = openpyxl.load_workbook(
            io.BytesIO(z.read(next(k for k in z.namelist() if "HOLDOUT" in k))),
            read_only=True,
            data_only=True,
        )
    n = 0
    with open("pilot.csv", "w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["id", "product", "title", "rating", "date", "text"])
        for row in book.active.iter_rows(min_row=2, values_only=True):
            rid, asin, product, brand, category, _, title, stars, date, review = row
            if not review or not re.search(
                r"\b(?:rollators?|walkers?|wheelchairs?)\b", str(product), re.I
            ):
                continue
            writer.writerow([rid, asin, title, stars, str(date)[:10], review])
            n += 1
            if n >= limit:
                break
    print("Saved", n, "candidate rows to pilot.csv")


if __name__ == "__main__":
    prepare(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1000)
