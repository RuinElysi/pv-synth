"""Command line entry point."""

from __future__ import annotations

import csv
import json
import logging
import os
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .client import DrawThingsClient
from .prompts import PACKS, get_pack
from .queue import BatchQueue, QueueConfig

app = typer.Typer(no_args_is_help=True, add_completion=False)
console = Console()

DEFAULT_URL = os.environ.get("DT_URL", "http://127.0.0.1:7860")


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s  %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )


@app.command()
def version() -> None:
    """Print the version."""
    console.print(f"pv-synth {__version__}")


@app.command()
def doctor(url: str = typer.Option(DEFAULT_URL, help="Draw Things HTTP endpoint")) -> None:
    """Check whether the rendering node is reachable."""
    console.print(f"checking [bold]{url}[/bold] ...")
    with DrawThingsClient(url) as client:
        if client.ping():
            console.print("[green]OK[/green] the node is answering")
        else:
            console.print("[red]FAIL[/red] no answer. Checklist:")
            console.print("  1. Draw Things is in the foreground on the iPad (screen on)")
            console.print("  2. API Server is enabled in Settings -> Advanced")
            console.print("  3. iPad and this PC are on the same Wi-Fi/LAN")
            raise typer.Exit(code=1)


@app.command("packs")
def list_packs() -> None:
    """List available domain packs."""
    table = Table(title="domain packs")
    table.add_column("pack")
    table.add_column("classes")
    table.add_column("keys")
    for name, items in PACKS.items():
        table.add_row(name, str(len(items)), ", ".join(c.key for c in items))
    console.print(table)


@app.command()
def template(
    pack: str = typer.Option("pv", help="pack name"),
    out: Path = typer.Option(Path("prompts.csv"), help="where to write the CSV"),
) -> None:
    """Write a ready-to-edit prompts CSV for a pack."""
    rows = [
        {"id": f"{pack}_{c.key}", "prompt": c.prompt, "negative": c.negative}
        for c in get_pack(pack)
    ]
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["id", "prompt", "negative"])
        writer.writeheader()
        writer.writerows(rows)
    console.print(f"wrote {len(rows)} rows -> [bold]{out}[/bold]")


@app.command()
def gen(
    prompts: Path = typer.Option(..., "--prompts", "-p", help="CSV with id,prompt,negative"),
    config: Path = typer.Option(..., "--config", "-c", help="config.json exported from Draw Things"),
    url: str = typer.Option(DEFAULT_URL, help="Draw Things HTTP endpoint"),
    out: Path = typer.Option(Path("output"), help="output directory"),
    limit: int = typer.Option(0, help="only run the first N tasks (0 = all)"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Generate images for every row of a prompts CSV."""
    _setup_logging(verbose)

    base = json.loads(config.read_text(encoding="utf-8"))
    tasks: list[dict] = []
    with prompts.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            payload = dict(base)
            payload["prompt"] = row["prompt"]
            payload["negative_prompt"] = row.get("negative") or base.get("negative_prompt", "")
            tasks.append({"id": row["id"], "payload": payload})

    if limit:
        tasks = tasks[:limit]

    console.print(f"queued [bold]{len(tasks)}[/bold] tasks -> {out}")
    with DrawThingsClient(url) as client:
        queue = BatchQueue(
            client,
            QueueConfig(output_dir=out, state_file=out / "done.json"),
        )
        results = queue.run(tasks)

    failed = [k for k, v in results.items() if v == "failed"]
    if failed:
        console.print(f"[red]{len(failed)} failed[/red]: {', '.join(failed[:5])}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
