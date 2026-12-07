from __future__ import annotations

import json

import pytest
import typer

from pv_synth.cli import _load_tasks


def write_prompts(tmp_path, body: str):
    path = tmp_path / "prompts.csv"
    path.write_text(body, encoding="utf-8")
    return path


def test_config_with_utf8_bom_is_accepted(tmp_path) -> None:
    """PowerShell's `Out-File -Encoding utf8` writes a BOM; we must tolerate it."""
    cfg = tmp_path / "config.json"
    cfg.write_bytes(b'\xef\xbb\xbf{"steps": 12, "width": 512}')
    prompts = write_prompts(tmp_path, "id,prompt\na,hello\n")

    tasks = _load_tasks(prompts, cfg)

    assert tasks == [{"id": "a", "payload": {"steps": 12, "width": 512, "prompt": "hello", "negative_prompt": ""}}]


def test_negative_column_is_optional(tmp_path) -> None:
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"negative_prompt": "blurry"}), encoding="utf-8")
    prompts = write_prompts(tmp_path, "id,prompt\na,hello\n")

    tasks = _load_tasks(prompts, cfg)

    assert tasks[0]["payload"]["negative_prompt"] == "blurry"


def test_missing_column_exits(tmp_path) -> None:
    cfg = tmp_path / "config.json"
    cfg.write_text("{}", encoding="utf-8")
    prompts = write_prompts(tmp_path, "id\n1\n")

    with pytest.raises(typer.Exit):
        _load_tasks(prompts, cfg)


def test_empty_prompt_exits(tmp_path) -> None:
    cfg = tmp_path / "config.json"
    cfg.write_text("{}", encoding="utf-8")
    prompts = write_prompts(tmp_path, "id,prompt\na,\n")

    with pytest.raises(typer.Exit):
        _load_tasks(prompts, cfg)


def test_invalid_json_exits(tmp_path) -> None:
    cfg = tmp_path / "config.json"
    cfg.write_text("{oops", encoding="utf-8")
    prompts = write_prompts(tmp_path, "id,prompt\na,hello\n")

    with pytest.raises(typer.Exit):
        _load_tasks(prompts, cfg)


def test_missing_config_exits(tmp_path) -> None:
    prompts = write_prompts(tmp_path, "id,prompt\na,hello\n")

    with pytest.raises(typer.Exit):
        _load_tasks(prompts, tmp_path / "nope.json")
