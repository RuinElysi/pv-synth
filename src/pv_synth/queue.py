"""Idempotent batch queue: retries, checkpointing, logging.

The whole point is that a run can be interrupted (battery, sleep, network) and
restarted without regenerating what already exists.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from .client import DrawThingsClient, GenerationError

log = logging.getLogger(__name__)


@dataclass
class QueueConfig:
    output_dir: Path
    state_file: Path
    max_attempts: int = 3
    retry_delay: float = 10.0
    cooldown: float = 3.0


class BatchQueue:
    def __init__(self, client: DrawThingsClient, cfg: QueueConfig) -> None:
        self.client = client
        self.cfg = cfg
        cfg.output_dir.mkdir(parents=True, exist_ok=True)
        self._done: set[str] = self._load_state()

    # ---------- state ----------
    def _load_state(self) -> set[str]:
        if not self.cfg.state_file.exists():
            return set()
        try:
            return set(json.loads(self.cfg.state_file.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            log.warning("state file is corrupt, starting from scratch")
            return set()

    def _save_state(self) -> None:
        self.cfg.state_file.write_text(
            json.dumps(sorted(self._done), indent=2), encoding="utf-8"
        )

    def is_done(self, key: str) -> bool:
        return key in self._done

    def mark_done(self, key: str) -> None:
        self._done.add(key)
        self._save_state()

    # ---------- work ----------
    def run(self, tasks: list[dict]) -> dict[str, str]:
        """tasks: [{"id": str, "payload": dict}] -> {id: "ok"|"failed"|"skipped"}"""
        results: dict[str, str] = {}
        total = len(tasks)

        for index, task in enumerate(tasks, start=1):
            key = task["id"]
            if self.is_done(key):
                log.info("[%d/%d] %s skipped (already done)", index, total, key)
                results[key] = "skipped"
                continue

            status = "failed"
            for attempt in range(1, self.cfg.max_attempts + 1):
                try:
                    images = self.client.txt2img(task["payload"])
                    for i, data in enumerate(images):
                        (self.cfg.output_dir / f"{key}_{i}.png").write_bytes(data)
                    self.mark_done(key)
                    status = "ok"
                    log.info("[%d/%d] %s ok (%d image)", index, total, key, len(images))
                    break
                except GenerationError as exc:
                    log.warning("[%d/%d] %s attempt %d failed: %s", index, total, key, attempt, exc)
                    if attempt < self.cfg.max_attempts:
                        time.sleep(self.cfg.retry_delay)

            results[key] = status
            if status == "failed":
                log.error("[%d/%d] %s gave up after %d attempts", index, total, key, self.cfg.max_attempts)
            time.sleep(self.cfg.cooldown)  # let the device cool down

        ok = sum(1 for v in results.values() if v == "ok")
        skipped = sum(1 for v in results.values() if v == "skipped")
        failed = sum(1 for v in results.values() if v == "failed")
        log.info("done: %d ok, %d skipped, %d failed", ok, skipped, failed)
        return results
