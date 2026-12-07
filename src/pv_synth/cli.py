"""Command line entry point."""

from __future__ import annotations

import csv
import json
import logging
import os
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .client import DrawThingsClient
from .prompts import PACKS, UnknownPack, get_pack
from .queue import BatchQueue, QueueConfig

app = typer.Typer(no_args_is_help=True, add_completion=False)
console = Console()

DEFAULT_URL = os.environ.get("DT_URL", "http://127.0.0.1:7860")
REQUIRED_COLUMNS = ("id", "prompt")

# Module-level singletons: ruff's B008 forbids function calls in defaults.
DEFAULT_PROMPTS_CSV = Path("prompts.csv")
DEFAULT_OUTPUT_DIR = Path("output")

UrlOpt = Annotated[str, typer.Option(help="Draw Things HTTP endpoint")]


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s  %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )


def _fail(message: str, code: int = 1) -> None:
    console.print(f"[red]{message}[/red]")
    raise typer.Exit(code=code)


def _load_tasks(prompts: Path, config: Path) -> list[dict[str, Any]]:
    """Read the CSV + config into queue tasks, with readable errors."""
    if not prompts.exists():
        _fail(f"prompts file not found: {prompts}")
    if not config.exists():
        _fail(f"config file not found: {config}  (export it from Draw Things)")

    try:
        # utf-8-sig tolerates a BOM, which PowerShell's `Out-File -Encoding utf8`
        # always writes — a very common way to save config.json on Windows.
        base = json.loads(config.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        _fail(f"config is not valid JSON: {exc}")
        raise  # unreachable, keeps type checkers happy
    if not isinstance(base, dict):
        _fail("config must be a JSON object (a Draw Things configuration)")

    tasks: list[dict[str, Any]] = []
    with prompts.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            _fail(
                f"CSV is missing column(s): {', '.join(missing)} "
                f"(found: {', '.join(reader.fieldnames or []) or 'nothing'})"
            )
        for line_no, row in enumerate(reader, start=2):
            key = (row.get("id") or "").strip()
            prompt = (row.get("prompt") or "").strip()
            if not key or not prompt:
                _fail(f"{prompts}:{line_no} needs both id and prompt")
            payload = dict(base)
            payload["prompt"] = prompt
            negative = (row.get("negative") or "").strip() or base.get("negative_prompt", "")
            payload["negative_prompt"] = negative
            tasks.append({"id": key, "payload": payload})
    return tasks


@app.command()
def version() -> None:
    """Print the version."""
    console.print(f"pv-synth {__version__}")


@app.command()
def doctor(url: UrlOpt = DEFAULT_URL) -> None:
    """Check whether the rendering node is reachable."""
    console.print(f"checking [bold]{url}[/bold] ...")
    with DrawThingsClient(url) as client:
        if client.ping():
            console.print("[green]OK[/green] the node is answering")
            return
    console.print("[red]FAIL[/red] no answer. Checklist:")
    console.print("  1. Draw Things is in the foreground on the iPad (screen on, not locked)")
    console.print("  2. API Server is enabled in Settings -> Advanced, and IP is 0.0.0.0")
    console.print("  3. iPad and this PC are on the same network (same first three octets)")
    console.print("  see docs/IPAD-SETUP.md section 7 for the full troubleshooting log")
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
    pack: Annotated[str, typer.Option(help="pack name (see: pv-synth packs)")] = "pv",
    out: Annotated[Path, typer.Option(help="where to write the CSV")] = DEFAULT_PROMPTS_CSV,
) -> None:
    """Write a ready-to-edit prompts CSV for a pack."""
    try:
        items = get_pack(pack)
    except UnknownPack:
        _fail(f"unknown pack {pack!r} — available: {', '.join(PACKS)}")
        raise

    rows = [
        {"id": f"{pack}_{c.key}", "prompt": c.prompt, "negative": c.negative}
        for c in items
    ]
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["id", "prompt", "negative"])
        writer.writeheader()
        writer.writerows(rows)
    console.print(f"wrote {len(rows)} rows -> [bold]{out}[/bold]")


@app.command()
def gen(
    prompts: Annotated[
        Path, typer.Option("--prompts", "-p", help="CSV with id,prompt,negative")
    ],
    config: Annotated[
        Path, typer.Option("--config", "-c", help="config.json exported from Draw Things")
    ],
    url: UrlOpt = DEFAULT_URL,
    out: Annotated[Path, typer.Option(help="output directory")] = DEFAULT_OUTPUT_DIR,
    limit: Annotated[int, typer.Option(help="only run the first N tasks (0 = all)")] = 0,
    attempts: Annotated[int, typer.Option(min=1, help="retries per task")] = 3,
    cooldown: Annotated[float, typer.Option(min=0.0, help="seconds between tasks")] = 3.0,
    no_check: Annotated[
        bool, typer.Option("--no-check", help="skip the pre-flight ping")
    ] = False,
    verbose: Annotated[bool, typer.Option("--verbose", "-v")] = False,
) -> None:
    """Generate images for every row of a prompts CSV."""
    _setup_logging(verbose)
    tasks = _load_tasks(prompts, config)
    if limit:
        tasks = tasks[:limit]
    if not tasks:
        _fail("no tasks to run (empty CSV?)")

    console.print(f"queued [bold]{len(tasks)}[/bold] tasks -> {out}")

    with DrawThingsClient(url) as client:
        if not no_check and not client.ping():
            _fail(
                f"cannot reach {url} — run `pv-synth doctor --url {url}` "
                "or pass --no-check to skip this check"
            )
        queue = BatchQueue(
            client,
            QueueConfig(
                output_dir=out,
                state_file=out / "done.json",
                max_attempts=attempts,
                cooldown=cooldown,
            ),
        )
        results = queue.run(tasks)

    ok = sum(1 for v in results.values() if v == "ok")
    skipped = sum(1 for v in results.values() if v == "skipped")
    failed = [k for k, v in results.items() if v == "failed"]
    console.print(
        f"[green]{ok} ok[/green], {skipped} skipped, "
        f"[red]{len(failed)} failed[/red] -> {out}"
    )
    if failed:
        console.print("failed ids: " + ", ".join(failed[:10]))
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
