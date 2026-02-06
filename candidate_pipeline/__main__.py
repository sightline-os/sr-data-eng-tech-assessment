
from __future__ import annotations
import argparse
import re
from pathlib import Path
from candidate_pipeline.utils import strip_to_alnum
from candidate_pipeline.etl import ETL, Reader, Writer

DATA_PREFIX = "data/s3/"
DISTRIBUTOR_CODES = {"SYSCO_NYC", "GFS_NYC"}

def get_csv_paths(input_dir: str, re_match: str = "") -> list[str]:
    """
    From a path like data/s3/, recursively pull all .csv files
    If re_match is a non-empty string, filter filenames only for strings that match
      Used to pull --append mode - filter for files in one date
    """
    files = []
    for p in Path(input_dir).rglob("*.csv"):
        path_str = str(p.relative_to("."))
        if "pending" in path_str:
            files.append(path_str)

    if re_match != "":
        filtered = []
        for f in files:
            filename = f.split("/")[-1]
            if re.search(re_match, filename):
                filtered.append(f)
        return filtered

    return files

def get_distributor(filename: str) -> str:
    """
    from filename, get one of the DISTRIBUTOR CODES
    """
    for code in DISTRIBUTOR_CODES:
        if re.search(code, filename):
            return code
    raise ValueError(f"No known distributor in filename: {filename}")

def parse_s3_path(path: str) -> tuple[str, str, str]:
    """
    Parse an S3 path into its components.
    data/s3/{partner}/{org}/pending/{filename}.csv -> (partner, org, filename)
    """
    parts = path.split("/")
    partner = parts[2]
    org = parts[3]
    filename = parts[-1]
    return partner, org, filename

#############

def _divider(title: str) -> str:
    # Keep logs readable in terminals and CI.
    inner = f" {title} "
    line = "═" * 72
    if len(inner) >= len(line) - 2:
        return line
    pad = len(line) - len(inner)
    left = pad // 2
    right = pad - left
    return ("═" * left) + inner + ("═" * right)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m candidate_pipeline",
        description=(
            "Candidate pipeline entrypoint.\n\n"
            "This is a placeholder scaffold included so you don't have to wire up packaging/CLI plumbing.\n"
            "Replace the placeholder behavior with your real ingestion pipeline."
        ),
    )
    sub = p.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="Run the pipeline.")
    run_parser.add_argument("--raw-input", required=True, help="Raw input folder name (e.g. raw_input_20260123)")
    run_parser.add_argument("--append", default="False", help="Whether to append to existing output")
    return p


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "run":
        print(_divider("🧪 Candidate pipeline (Jason Lu)"))
        raw_input = args.raw_input # "raw_input_20260123"
        append = args.append == "True"

        #Parse Dates
        date_str = strip_to_alnum(raw_input.split("_")[-1])  # "20260123"
        ingest_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}" #2026-01-23

        filter_for_one_date = ingest_date if append else ""
        csv_paths_to_process = get_csv_paths(DATA_PREFIX, filter_for_one_date)

        for input_path in csv_paths_to_process:
            partner, org, filename = parse_s3_path(input_path)
            print("- Ingest new files from: data/s3/{partner}/{org}/pending/")
            output_dir = Path(f"{DATA_PREFIX}{partner}/{org}/processed")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = str(output_dir / filename)

            reader = Reader(read_path=input_path)
            writer = Writer(write_path=output_path, ingest_date=ingest_date)
            etl = ETL(reader, writer)
            etl.run()
            print("- On success, move ingested files to: data/s3/{partner}/{org}/processed/")
            print("- Write/update: output/warehouse.duckdb")
        return
    raise SystemExit(2)


if __name__ == "__main__":
    main()

