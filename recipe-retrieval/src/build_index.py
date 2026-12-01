#!/usr/bin/env python3
"""
build_index.py - BM25 full-text index over all recipes (contract item B5), in DuckDB.

Creates one DuckDB database file holding:
  recipes            id, title, text  (text = title + full ingredient lines + directions,
                     the same text the pilot's BM25 baseline scored)
  fields             the offline fields from build_fields.py, for filtering (B+), if present
  fts_main_recipes   DuckDB's full-text index over `text`
  index_info         how and when the index was built

Tokenisation matches the pilot's BM25 where DuckDB allows: lower-cased, accents removed,
letters AND digits kept ("20 minutes" keeps "20"), the same ten stop words. DuckDB stems
with Porter, so plural and singular forms match ("potatoes" = "potato").

Usage
  python src/build_index.py                                      # all recipes -> data/index/recipes.duckdb
  python src/build_index.py --limit 100000 --db data/index/trial.duckdb   # quick trial first
  python src/build_index.py --memory-limit 8GB                   # cap DuckDB's memory

Building the full index takes a few minutes and a few GB of disk; finished databases are
replaced only when the new one is complete.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys
import time
from datetime import datetime

# the pilot BM25's stop words (pool_annote._STOP), so "no oven" still scores "oven"
STOP_WORDS = ("no", "and", "with", "a", "an", "the", "of", "in", "for", "or")
IGNORE = "[^a-z0-9]+"            # everything that is not a letter or digit separates words
STEMMER = "porter"


def _sql_path(p: str) -> str:
    return p.replace("'", "''")


def build(chunks: str, fields: str | None, db: str, limit: int | None = None,
          memory_limit: str | None = None, threads: int | None = None, log=print) -> None:
    import duckdb

    pattern = os.path.join(chunks, "*.parquet") if os.path.isdir(chunks) else chunks
    if not glob.glob(pattern):
        sys.exit(f"no Parquet chunks match {pattern}")
    os.makedirs(os.path.dirname(db) or ".", exist_ok=True)
    tmp = db + ".building"
    for f in (tmp, tmp + ".wal"):
        if os.path.exists(f):
            os.remove(f)

    t0 = time.perf_counter()
    con = duckdb.connect(tmp)
    if memory_limit:
        con.execute(f"SET memory_limit = '{memory_limit}'")
    if threads:
        con.execute(f"SET threads = {int(threads)}")
    con.execute(f"SET temp_directory = '{_sql_path(os.path.join(os.path.dirname(db) or '.', 'duckdb_tmp'))}'")
    con.execute("INSTALL fts")
    con.execute("LOAD fts")

    lim = f"ORDER BY id LIMIT {int(limit)}" if limit else ""
    log("1/4 loading recipes ...")
    con.execute(f"""
        CREATE TABLE recipes AS
        SELECT id, title, concat_ws(' ', title, ingredients_measurements, directions) AS text
        FROM read_parquet('{_sql_path(pattern)}') {lim}""")
    n = con.execute("SELECT count(*) FROM recipes").fetchone()[0]
    log(f"    {n:,} recipes ({time.perf_counter() - t0:.0f}s)")

    has_fields = bool(fields) and bool(glob.glob(os.path.join(fields, "*.parquet")))
    if has_fields:
        log("2/4 loading fields ...")
        con.execute(f"""
            CREATE TABLE fields AS
            SELECT * FROM read_parquet('{_sql_path(os.path.join(fields, "*.parquet"))}')
            WHERE id IN (SELECT id FROM recipes)""")
        nf = con.execute("SELECT count(*) FROM fields").fetchone()[0]
        log(f"    {nf:,} rows ({time.perf_counter() - t0:.0f}s)")
        if nf != n:
            log(f"    WARNING: fields cover {nf:,} of {n:,} recipes - rebuild data/fields/ with build_fields.py")
    else:
        log("2/4 no fields found (run build_fields.py first to enable filtering); skipped")

    log("3/4 building the full-text index (the slow step) ...")
    con.execute("CREATE TABLE bm25_stopwords (sw VARCHAR)")
    con.executemany("INSERT INTO bm25_stopwords VALUES (?)", [(w,) for w in STOP_WORDS])
    con.execute(f"""
        PRAGMA create_fts_index('recipes', 'id', 'text', stemmer = '{STEMMER}', stopwords = 'bm25_stopwords',
                                ignore = '{IGNORE}', strip_accents = 1, lower = 1, overwrite = 1)""")
    terms = con.execute("SELECT count(*) FROM fts_main_recipes.dict").fetchone()[0]
    log(f"    {terms:,} distinct terms ({time.perf_counter() - t0:.0f}s)")

    log("4/4 recording build details ...")
    con.execute("CREATE TABLE index_info (key VARCHAR, value VARCHAR)")
    info = {"built_at": datetime.now().isoformat(timespec="seconds"), "recipes": n, "distinct_terms": terms,
            "fields_table": has_fields, "text": "title + ingredients_measurements + directions",
            "stemmer": STEMMER, "stop_words": " ".join(STOP_WORDS), "ignore": IGNORE,
            "source": pattern, "limit": limit or "", "duckdb": duckdb.__version__,
            "build_seconds": round(time.perf_counter() - t0, 1)}
    con.executemany("INSERT INTO index_info VALUES (?, ?)", [(k, str(v)) for k, v in info.items()])
    con.close()
    os.replace(tmp, db)                      # the old index stays usable until the new one is complete
    log(f"done: {db} ({os.path.getsize(db) / 1e9:.2f} GB, {time.perf_counter() - t0:.0f}s)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunks", default="data/chunks/", help="Parquet chunks (default data/chunks/)")
    ap.add_argument("--fields", default="data/fields/", help="fields from build_fields.py (default data/fields/)")
    ap.add_argument("--db", default="data/index/recipes.duckdb", help="index file (default data/index/recipes.duckdb)")
    ap.add_argument("--limit", type=int, default=None, help="index only the first N recipes by id (quick trial)")
    ap.add_argument("--memory-limit", default=None, help="DuckDB memory cap, e.g. 8GB")
    ap.add_argument("--threads", type=int, default=None, help="DuckDB threads (default: all cores)")
    a = ap.parse_args(argv)
    build(a.chunks, a.fields, a.db, a.limit, a.memory_limit, a.threads)


if __name__ == "__main__":
    main()
