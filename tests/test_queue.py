from __future__ import annotations

import json

from pv_synth.client import GenerationError
from pv_synth.queue import BatchQueue, QueueConfig


class FakeClient:
    """Minimal stand-in for DrawThingsClient."""

    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls = 0

    def txt2img(self, payload: dict) -> list[bytes]:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise GenerationError("boom")
        return [b"fake-png-0", b"fake-png-1"]


class CrashingClient:
    """Raises a non-GenerationError for one specific prompt."""

    def __init__(self) -> None:
        self.seen: list[str] = []

    def txt2img(self, payload: dict) -> list[bytes]:
        prompt = payload["prompt"]
        self.seen.append(prompt)
        if prompt == "crash":
            raise ValueError("unexpected failure")
        return [b"ok"]


def make_queue(tmp_path, client, **overrides) -> BatchQueue:
    cfg = QueueConfig(
        output_dir=tmp_path / "out",
        state_file=tmp_path / "out" / "done.json",
        retry_delay=0.0,
        cooldown=0.0,
        **overrides,
    )
    return BatchQueue(client, cfg)


def task(key: str, prompt: str = "x") -> dict:
    return {"id": key, "payload": {"prompt": prompt}}


def test_writes_images_and_marks_done(tmp_path) -> None:
    queue = make_queue(tmp_path, FakeClient())
    results = queue.run([task("a")])

    assert results == {"a": "ok"}
    assert (tmp_path / "out" / "a_0.png").read_bytes() == b"fake-png-0"
    assert (tmp_path / "out" / "a_1.png").read_bytes() == b"fake-png-1"
    assert json.loads((tmp_path / "out" / "done.json").read_text()) == ["a"]


def test_rerun_skips_completed_tasks(tmp_path) -> None:
    client = FakeClient()
    make_queue(tmp_path, client).run([task("a"), task("b")])
    calls_after_first = client.calls

    second = make_queue(tmp_path, client).run([task("a"), task("b")])
    assert second == {"a": "skipped", "b": "skipped"}
    assert client.calls == calls_after_first  # no extra generation


def test_retries_then_succeeds(tmp_path) -> None:
    client = FakeClient(fail_times=2)
    queue = make_queue(tmp_path, client, max_attempts=3)
    assert queue.run([task("a")]) == {"a": "ok"}
    assert client.calls == 3


def test_gives_up_without_raising(tmp_path) -> None:
    client = FakeClient(fail_times=99)
    queue = make_queue(tmp_path, client, max_attempts=2)
    assert queue.run([task("a")]) == {"a": "failed"}
    assert client.calls == 2
    # a failed task must not be recorded as done
    state = tmp_path / "out" / "done.json"
    assert not state.exists() or json.loads(state.read_text()) == []


def test_unexpected_error_does_not_abort_batch(tmp_path) -> None:
    client = CrashingClient()
    queue = make_queue(tmp_path, client, max_attempts=1)
    results = queue.run([task("bad", "crash"), task("good", "fine")])
    assert results == {"bad": "failed", "good": "ok"}
    assert (tmp_path / "out" / "good_0.png").exists()


def test_corrupt_state_file_is_ignored(tmp_path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "done.json").write_text("{not json", encoding="utf-8")

    queue = make_queue(tmp_path, FakeClient())
    assert queue.run([task("a")]) == {"a": "ok"}


def test_state_file_is_written_atomically(tmp_path) -> None:
    queue = make_queue(tmp_path, FakeClient())
    queue.run([task("a")])
    leftovers = list((tmp_path / "out").glob("*.tmp"))
    assert leftovers == []
