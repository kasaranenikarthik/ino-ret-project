"""
Split RecipeNLG_dataset.csv into 100,000-row Parquet chunks, or write a
reproducible random sample.

What changed from the previous version:
  * The header is read explicitly and every column gets a fixed name and type.
    auto_detect did not recognise RecipeNLG's header (its first cell is blank),
    so columns came out as column0..column6 and the header became a data row.
  * The CSV is parsed once. Chunks are cut by id range from an intermediate
    Parquet file, instead of LIMIT/OFFSET, which re-read the whole CSV for every
    chunk and, without ORDER BY, did not guarantee which rows land in which chunk.
  * create_sample() was called with the sample size as its first argument
    (source); it is now passed by name.
  * The sample is chosen by a seeded hash of the id, so it is identical on every
    run regardless of how many threads DuckDB uses.
  * The chunks are verified at the end: row count, unique and contiguous ids.
"""
import argparse
import csv
from pathlib import Path

import duckdb

CHUNK_SIZE = 100_000
DATA_DIR = Path(__file__).resolve().parent.parent / "data"       # repo/data (not committed)
SOURCE = DATA_DIR / "RecipeNLG_dataset.csv"
SAMPLE_OUTPUT = DATA_DIR / "recipenlg_100k.parquet"
OUTPUT_DIR = DATA_DIR / "chunks"

# Output column -> type, in the same order as the CSV's columns.
COLUMNS = {
    "id": "BIGINT",                          # CSV: unnamed index column
    "title": "VARCHAR",
    "ingredients_measurements": "VARCHAR",   # CSV "ingredients": full ingredient lines
    "directions": "VARCHAR",
    "link": "VARCHAR",
    "source": "VARCHAR",
    "ingredients": "VARCHAR",                # CSV "NER": ingredient names
}
EXPECTED_HEADER = ["title", "ingredients", "directions", "link", "source", "NER"]   # after the index column


def _sql_str(value) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def check_header(source: Path) -> None:
    """Refuse to rename columns by position unless the CSV has the expected layout."""
    with source.open(newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    header = [h.lstrip("\ufeff").strip() for h in header]
    if len(header) != len(COLUMNS) or header[1:] != EXPECTED_HEADER:
        raise ValueError(f"Unexpected header in {source}: {header}\n"
                         f"expected: [<index column>, {', '.join(EXPECTED_HEADER)}]")


def csv_scan(source: Path) -> str:
    cols = ", ".join(f"{_sql_str(name)}: {_sql_str(kind)}" for name, kind in COLUMNS.items())
    return (f"read_csv({_sql_str(source)}, header = true, delim = ',', quote = '\"', escape = '\"', "
            f"columns = {{{cols}}})")


def id_stats(con, relation: str) -> tuple:
    """(rows, distinct ids, min id, max id, rows without an id)"""
    return con.execute(
        f"SELECT count(*), count(DISTINCT id), min(id), max(id), count(*) - count(id) FROM {relation}"
    ).fetchone()


def create_sample(
    source: Path = SOURCE,
    output: Path = SAMPLE_OUTPUT,
    sample_size: int = CHUNK_SIZE,
    seed: int = 42,
) -> None:
    if sample_size <= 0:
        raise ValueError("sample_size must be greater than zero")
    if not source.is_file():
        raise FileNotFoundError(f"Dataset not found: {source}")
    check_header(source)

    con = duckdb.connect()
    scan = csv_scan(source)
    available_rows = con.execute(f"SELECT count(*) FROM {scan}").fetchone()[0]
    if sample_size > available_rows:
        raise ValueError(
            f"Requested {sample_size:,} rows, but {source} contains only {available_rows:,} rows"
        )
    output.unlink(missing_ok=True)
    # Seeded hash of the id: a uniform pseudo-random subset, identical on every run.
    con.execute(f"""
        COPY (
            SELECT * FROM (
                SELECT * FROM {scan}
                ORDER BY hash(id + {int(seed)}), id
                LIMIT {int(sample_size)}
            ) ORDER BY id
        ) TO {_sql_str(output)} (FORMAT parquet)
    """)
    print(f"Created {output} ({sample_size:,} sampled rows, seed {seed})")


def create_chunks(
    source: Path = SOURCE,
    output_dir: Path = OUTPUT_DIR,
    chunk_size: int = CHUNK_SIZE,
) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Dataset not found: {source}")
    check_header(source)
    output_dir.mkdir(parents=True, exist_ok=True)

    existing_chunks = sorted(output_dir.glob("chunk_[0-9][0-9][0-9][0-9].parquet"))
    if existing_chunks:
        names = ", ".join(chunk.name for chunk in existing_chunks)
        raise FileExistsError(
            f"{output_dir} already contains chunks: {names}. "
            "Remove them before running this script again."
        )

    full = output_dir.parent / "_recipenlg_full.tmp.parquet"
    full.unlink(missing_ok=True)
    con = duckdb.connect()
    try:
        # 1) Parse the CSV once into a single Parquet file (streams; low memory).
        con.execute(f"COPY (SELECT * FROM {csv_scan(source)}) TO {_sql_str(full)} (FORMAT parquet)")
        rows, distinct, lo, hi, missing = id_stats(con, f"read_parquet({_sql_str(full)})")
        if missing:
            raise ValueError(f"{missing:,} rows have no id")
        if distinct != rows:
            raise ValueError(f"ids are not unique: {rows - distinct:,} duplicates")
        print(f"Parsed {rows:,} recipes (ids {lo}..{hi})")

        # 2) Cut chunks by id range: deterministic, and each chunk only reads
        #    the row groups that hold its ids.
        chunk_count = (hi - lo) // chunk_size + 1
        written = 0
        for k in range(chunk_count):
            start = lo + k * chunk_size
            output_path = output_dir / f"chunk_{k + 1:04d}.parquet"
            n = con.execute(f"""
                COPY (
                    SELECT * FROM read_parquet({_sql_str(full)})
                    WHERE id >= {start} AND id < {start + chunk_size}
                    ORDER BY id
                ) TO {_sql_str(output_path)} (FORMAT parquet)
            """).fetchone()[0]
            if n == 0:                         # only possible if the source ids have a gap this wide
                output_path.unlink(missing_ok=True)
                continue
            written += n
            print(f"Created {output_path} ({n:,} rows, ids {start}..{start + chunk_size - 1})")

        # 3) Verify what was written.
        crows, cdistinct, clo, chi, _ = id_stats(
            con, f"read_parquet({_sql_str(output_dir / 'chunk_*.parquet')})")
        if (crows, cdistinct) != (rows, rows) or written != rows:
            raise RuntimeError(f"Verification failed: source {rows:,} rows, chunks {crows:,} rows "
                               f"({cdistinct:,} distinct ids)")
        gaps = "" if chi - clo + 1 == crows else f" (ids have {chi - clo + 1 - crows:,} gaps in the source)"
        print(f"OK: {crows:,} recipes in {chunk_count} chunks, every id exactly once{gaps}.")
    finally:
        full.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Create a random sample or 100,000-row Parquet chunks."
    )
    parser.add_argument(
        "--mode",
        choices=("sample", "chunks"),
        default="sample",
        help="Create a full-dataset sample or chunks of the full dataset.",
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=CHUNK_SIZE,
        help="Number of recipes in sample mode (default: 100000).",
    )
    args = parser.parse_args()

    if args.sample_size <= 0:
        parser.error("--sample-size must be greater than zero")

    if args.mode == "sample":
        create_sample(sample_size=args.sample_size)
    else:
        create_chunks()
