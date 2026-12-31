CREATE TABLE IF NOT EXISTS datasets (
 id text PRIMARY KEY, source_url text NOT NULL, archive_sha256 text UNIQUE NOT NULL,
 imported_at timestamptz NOT NULL DEFAULT now(), taxonomy_version text NOT NULL);
CREATE TABLE IF NOT EXISTS raw_reviews (
 source_row integer PRIMARY KEY, dataset text NOT NULL REFERENCES datasets,
 payload jsonb NOT NULL, exclusion text CHECK (exclusion IN ('missing_text','missing_class','duplicate')));
CREATE TABLE IF NOT EXISTS products (
 category text NOT NULL, clothing_id integer NOT NULL, PRIMARY KEY(category,clothing_id));
CREATE TABLE IF NOT EXISTS reviews (
 review_id integer PRIMARY KEY REFERENCES raw_reviews(source_row),
 category text NOT NULL, clothing_id integer NOT NULL, body text NOT NULL,
 stars smallint NOT NULL CHECK(stars BETWEEN 1 AND 5), recommended boolean NOT NULL,
 FOREIGN KEY(category,clothing_id) REFERENCES products);
CREATE TABLE IF NOT EXISTS taxonomy (
 id integer PRIMARY KEY, parent integer REFERENCES taxonomy(id),
 label text NOT NULL, kind text NOT NULL, pattern text, next_test text, metric text);
CREATE TABLE IF NOT EXISTS evidence (
 review_id integer REFERENCES reviews, tag integer REFERENCES taxonomy,
 quote text NOT NULL CHECK(length(quote)>0), PRIMARY KEY(review_id,tag));
CREATE TABLE IF NOT EXISTS decisions (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 category text NOT NULL, clothing_id integer NOT NULL, tag integer NOT NULL REFERENCES taxonomy,
 state text NOT NULL CHECK(state IN ('Investigate','Monitor','Dismiss','Resolved')),
 note text NOT NULL, saved_at timestamptz DEFAULT now());
CREATE INDEX IF NOT EXISTS by_scope ON reviews(category,clothing_id);
CREATE INDEX IF NOT EXISTS by_tag ON evidence(tag,review_id);
CREATE INDEX IF NOT EXISTS by_case ON decisions(category,clothing_id,tag,id DESC);
CREATE OR REPLACE VIEW graph_edges AS
 SELECT 'category:'||category AS src, 'contains' AS relation, 'product:'||category||':'||clothing_id AS dst FROM products
 UNION ALL SELECT 'review:'||review_id,'about','product:'||category||':'||clothing_id FROM reviews
 UNION ALL SELECT 'review:'||review_id,'mentions','tag:'||tag FROM evidence
 UNION ALL SELECT 'tag:'||id,'belongs_to','tag:'||parent FROM taxonomy WHERE parent IS NOT NULL
 UNION ALL SELECT 'review:'||review_id,'recommends','answer:'||recommended FROM reviews;
CREATE OR REPLACE VIEW audit AS
 SELECT coalesce(exclusion,'retained') AS outcome,count(*) AS records FROM raw_reviews GROUP BY 1;
