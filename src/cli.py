"""tradeshow-enricher CLI."""

from __future__ import annotations

import csv
from pathlib import Path

import click

from .enrich import enrich_attendee


@click.group()
def cli() -> None:
    """Trade-show attendee-list enrichment."""


@cli.command()
@click.option("--csv-file", type=click.Path(exists=True, path_type=Path), required=True,
               help="CSV columns: full_name,company,company_url,title")
@click.option("--icp-file", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--out", type=click.Path(path_type=Path), required=True)
@click.option("--min-fit", type=float, default=0.5, show_default=True)
def enrich(csv_file: Path, icp_file: Path, out: Path, min_fit: float) -> None:
    """Enrich every row in --csv-file against an ICP."""
    icp = icp_file.read_text(encoding="utf-8")

    with csv_file.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["full_name", "company", "title", "fit_score", "company_size",
                    "industry", "recent_news", "fit_reasoning"])
        for r in rows:
            try:
                e = enrich_attendee(
                    full_name=r["full_name"], company=r["company"],
                    company_url=r["company_url"], title=r.get("title"),
                    icp=icp,
                )
            except Exception as ex:
                click.echo(f"  ERROR {r.get('full_name')}: {ex}", err=True)
                continue
            if e.fit_score < min_fit:
                continue
            w.writerow([r["full_name"], r["company"], r.get("title", ""),
                        e.fit_score, e.company_size, e.industry,
                        e.recent_news, e.fit_reasoning])
    click.echo(f"wrote {out}")


if __name__ == "__main__":
    cli()
