"""Read a directory of saved NSE, AMFI, and index files. Nothing here opens a socket."""

from __future__ import annotations

from pathlib import Path

from app.adapters.etf.amfi import parse_fundamentals_csv, parse_nav, parse_ter
from app.adapters.etf.niftyindices import parse_index_csv, parse_tri_payload
from app.adapters.etf.nse_bhavcopy import parse_bhavcopy
from app.adapters.etf.nse_etf_list import parse_etf_list
from app.application.etf.ingest import IngestBatch, SourceNotConfigured


def load_directory(path: Path) -> IngestBatch:
    if not path.is_dir():
        raise SourceNotConfigured(str(path))
    listings = _text(path, "etf_list.csv", parse_etf_list)
    bars = _bars(path)
    navs = _text(path, "nav.txt", parse_nav)
    expenses = _text(path, "ter.json", parse_ter)
    fundamentals = _text(path, "fundamentals.csv", parse_fundamentals_csv)
    index_points = _index(path)
    if not listings and not bars and not navs and not index_points:
        raise SourceNotConfigured(str(path))
    return IngestBatch(listings, bars, navs, expenses, fundamentals, index_points)


def _text(path: Path, name: str, parser):
    file = path / name
    if not file.is_file():
        return []
    return parser(file.read_text(encoding="utf-8-sig"))


def _bars(path: Path) -> list:
    csv_file = path / "bhavcopy.csv"
    zip_file = path / "bhavcopy.zip"
    if csv_file.is_file():
        return parse_bhavcopy(csv_file.read_text(encoding="utf-8-sig"))
    if zip_file.is_file():
        return parse_bhavcopy(zip_file.read_bytes())
    return []


def _index(path: Path) -> list:
    points = []
    tri = path / "tri.json"
    if tri.is_file():
        points.extend(parse_tri_payload(tri.read_text(encoding="utf-8-sig")))
    csv_file = path / "index.csv"
    if csv_file.is_file():
        points.extend(parse_index_csv(csv_file.read_text(encoding="utf-8-sig"), name="Nifty 50"))
    return points
