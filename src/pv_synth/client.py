"""Thin client for a local Draw Things server (Automatic1111-compatible HTTP API).

Why HTTP first: it is one request, returns base64 PNGs, and is trivial to debug
with curl. The gRPC path can be added later without changing the queue logic.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field

import httpx


class GenerationError(RuntimeError):
    """Raised when the rendering node returns an error or garbage."""


@dataclass
class DrawThingsClient:
    """Talks to Draw Things running on your iPad / Mac (HTTP mode)."""

    base_url: str
    timeout: float = 300.0
    _client: httpx.Client = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(self.timeout, connect=10.0),
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "DrawThingsClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def ping(self) -> bool:
        """Return True if something is listening and answering."""
        try:
            self._client.get("/", timeout=5.0)
            return True
        except httpx.HTTPError:
            return False

    def txt2img(self, payload: dict) -> list[bytes]:
        """Send one generation request, return decoded PNG bytes."""
        try:
            resp = self._client.post("/sdapi/v1/txt2img", json=payload)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise GenerationError(f"request failed: {exc}") from exc

        body = resp.json()
        images = body.get("images") or []
        if not images:
            raise GenerationError("server returned no images (check the model name)")

        decoded: list[bytes] = []
        for item in images:
            if "," in item:  # tolerate "data:image/png;base64,..." prefixes
                item = item.split(",", 1)[1]
            decoded.append(base64.b64decode(item))
        return decoded
