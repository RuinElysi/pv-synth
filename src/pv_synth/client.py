"""Thin client for a local Draw Things server (Automatic1111-compatible HTTP API).

Why HTTP first: it is one request, returns base64 PNGs, and is trivial to debug
with curl. The gRPC path can be added later without changing the queue logic.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field
from typing import Any

import httpx


class GenerationError(RuntimeError):
    """Raised when the rendering node returns an error or unusable payload."""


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

    # `Self` needs typing_extensions on Python 3.10, which we do not want as a
    # runtime dependency just for an annotation.
    def __enter__(self) -> DrawThingsClient:  # noqa: PYI034
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def ping(self) -> bool:
        """Return True if something is listening and answering on the port.

        Any HTTP status counts as an answer: Draw Things may reply 404 on ``/``
        while the generation endpoint is perfectly healthy.
        """
        try:
            self._client.get("/", timeout=5.0)
        except httpx.HTTPError:
            return False
        return True

    def txt2img(self, payload: dict[str, Any]) -> list[bytes]:
        """Send one generation request and return the decoded PNG bytes."""
        try:
            resp = self._client.post("/sdapi/v1/txt2img", json=payload)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:300].replace("\n", " ")
            raise GenerationError(
                f"HTTP {exc.response.status_code} from {self.base_url}: {detail}"
            ) from exc
        except httpx.HTTPError as exc:
            raise GenerationError(
                f"cannot reach {self.base_url}: {exc}"
            ) from exc

        try:
            body = resp.json()
        except ValueError as exc:
            raise GenerationError(
                f"response is not JSON (endpoint mismatch?): {resp.text[:200]!r}"
            ) from exc

        images = body.get("images") or []
        if not images:
            raise GenerationError(
                "server returned no images — check that a model is loaded "
                "on the device and that its name matches the config"
            )

        decoded: list[bytes] = []
        for item in images:
            if not isinstance(item, str):
                raise GenerationError(f"unexpected image entry type: {type(item)!r}")
            if "," in item:  # tolerate "data:image/png;base64,..." prefixes
                item = item.split(",", 1)[1]
            try:
                decoded.append(base64.b64decode(item))
            except (binascii.Error, ValueError) as exc:
                raise GenerationError("image payload is not valid base64") from exc
        return decoded
