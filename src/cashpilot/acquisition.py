"""Acquire immutable source rows from the U.S. Treasury Fiscal Data API."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

BASE_URL = (
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"
    "v1/accounting/dts/operating_cash_balance"
)
DEFAULT_PAGE_SIZE = 10_000


@dataclass(frozen=True)
class AcquisitionResult:
    """Paths and evidence produced by one acquisition run."""

    data_path: Path
    manifest_path: Path
    row_count: int
    sha256: str


def _request_page(start_date: date, page: int, page_size: int) -> dict[str, Any]:
    params = urllib.parse.urlencode(
        {
            "filter": f"record_date:gte:{start_date.isoformat()}",
            "sort": "record_date,src_line_nbr",
            "page[number]": page,
            "page[size]": page_size,
        }
    )
    request = urllib.request.Request(
        f"{BASE_URL}?{params}",
        headers={"User-Agent": "CashPilot/0.1 (portfolio research; public Fiscal Data API)"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status != 200:
            raise RuntimeError(f"Fiscal Data API returned HTTP {response.status}")
        return json.load(response)


def fetch_rows(
    start_date: date, page_size: int = DEFAULT_PAGE_SIZE
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Fetch all API pages from *start_date* without changing source values."""

    rows: list[dict[str, str]] = []
    page_number = 1
    first_meta: dict[str, Any] = {}
    while True:
        payload = _request_page(start_date, page_number, page_size)
        if page_number == 1:
            first_meta = payload.get("meta", {})
        page_rows = payload.get("data")
        if not isinstance(page_rows, list):
            raise RuntimeError("Fiscal Data API response did not contain a data list")
        rows.extend(page_rows)
        next_link = payload.get("links", {}).get("next")
        if not next_link:
            break
        page_number += 1
    return rows, first_meta


def acquire_dts(output_dir: Path, start_date: date) -> AcquisitionResult:
    """Download DTS rows and write immutable data plus a provenance manifest."""

    rows, api_meta = fetch_rows(start_date)
    if not rows:
        raise RuntimeError("Fiscal Data API returned no rows")

    output_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc)
    stem = f"dts_operating_cash_balance_{retrieved_at.strftime('%Y%m%dT%H%M%SZ')}"
    data_path = output_dir / f"{stem}.csv"
    manifest_path = output_dir / f"{stem}.manifest.json"
    if data_path.exists() or manifest_path.exists():
        raise FileExistsError(f"Refusing to overwrite an existing acquisition: {stem}")

    fieldnames = list(rows[0])
    with data_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)

    digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
    manifest = {
        "dataset": "Daily Treasury Statement — Operating Cash Balance",
        "source_url": BASE_URL,
        "request_filter": f"record_date:gte:{start_date.isoformat()}",
        "retrieved_at_utc": retrieved_at.isoformat(),
        "row_count": len(rows),
        "sha256": digest,
        "currency": "USD",
        "unit": "millions of USD",
        "api_metadata": api_meta,
        "result": {
            key: str(value) if isinstance(value, Path) else value
            for key, value in asdict(
                AcquisitionResult(data_path, manifest_path, len(rows), digest)
            ).items()
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return AcquisitionResult(data_path, manifest_path, len(rows), digest)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        default=date(2015, 1, 1),
        help="Earliest record date in YYYY-MM-DD format (default: 2015-01-01)",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = acquire_dts(args.output_dir, args.start_date)
    print(f"Downloaded {result.row_count:,} immutable source rows to {result.data_path}")
    print(f"SHA-256: {result.sha256}")
    print(f"Manifest: {result.manifest_path}")


if __name__ == "__main__":
    main()
