from __future__ import annotations

import base64

import httpx
import pytest

from pv_synth.client import DrawThingsClient, GenerationError

PNG_BYTES = b"\x89PNG\r\n\x1a\nfake"
PNG_B64 = base64.b64encode(PNG_BYTES).decode()


def client_with(handler) -> DrawThingsClient:
    """Build a client whose transport is a mock handler."""
    client = DrawThingsClient("http://test.local:7860")
    client._client = httpx.Client(
        base_url="http://test.local:7860",
        transport=httpx.MockTransport(handler),
    )
    return client


def test_txt2img_decodes_images() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/sdapi/v1/txt2img"
        assert request.method == "POST"
        return httpx.Response(200, json={"images": [PNG_B64]})

    with client_with(handler) as client:
        assert client.txt2img({"prompt": "x"}) == [PNG_BYTES]


def test_txt2img_accepts_data_uri_prefix() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"images": ["data:image/png;base64," + PNG_B64]})

    with client_with(handler) as client:
        assert client.txt2img({"prompt": "x"}) == [PNG_BYTES]


def test_txt2img_without_images_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"images": []})

    with client_with(handler) as client, pytest.raises(GenerationError, match="no images"):
        client.txt2img({"prompt": "x"})


def test_txt2img_on_non_json_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>not json</html>")

    with client_with(handler) as client, pytest.raises(GenerationError, match="not JSON"):
        client.txt2img({"prompt": "x"})


def test_txt2img_surfaces_http_status() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="no such endpoint")

    with client_with(handler) as client, pytest.raises(GenerationError, match="HTTP 404"):
        client.txt2img({"prompt": "x"})


def test_txt2img_on_transport_error_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with client_with(handler) as client, pytest.raises(GenerationError, match="cannot reach"):
        client.txt2img({"prompt": "x"})


def test_txt2img_rejects_bad_base64() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"images": ["@@@ not base64 @@@"]})

    with client_with(handler) as client, pytest.raises(GenerationError, match="base64"):
        client.txt2img({"prompt": "x"})


def test_ping_true_on_any_http_answer() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)  # still proves something is listening

    with client_with(handler) as client:
        assert client.ping() is True


def test_ping_false_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with client_with(handler) as client:
        assert client.ping() is False


def test_trailing_slash_is_normalised() -> None:
    client = DrawThingsClient("http://test.local:7860/")
    try:
        assert client.base_url == "http://test.local:7860"
    finally:
        client.close()
