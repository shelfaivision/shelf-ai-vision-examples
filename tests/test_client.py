from __future__ import annotations

import json

import httpx
import pytest

from shelf_ai_vision_examples import ShelfAIClient, ShelfAIError, prepare_image_payload
from shelf_ai_vision_examples.client import MAX_UPLOAD_BYTES


def image_payload():
    return prepare_image_payload(b"fake-jpeg-bytes", "shelf.jpg", "image/jpeg")


def test_analyze_sends_rapidapi_headers_and_multipart() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/analyze"
        assert request.headers["X-RapidAPI-Key"] == "test-key"
        assert request.headers["X-RapidAPI-Host"] == "test-host"
        assert request.headers["Content-Type"].startswith("multipart/form-data; boundary=")
        body = request.read()
        assert b'name="image"; filename="shelf.jpg"' in body
        assert b"Content-Type: image/jpeg" in body
        assert b"fake-jpeg-bytes" in body
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            json={"request_id": "req_1", "detections_count": 2, "detections": []},
        )

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        rapidapi_host="test-host",
        transport=httpx.MockTransport(handler),
    ) as client:
        result = client.analyze(image_payload())

    assert result["request_id"] == "req_1"
    assert result["detections_count"] == 2


def test_visualize_preserves_image_metadata() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/visualize"
        return httpx.Response(
            200,
            content=b"annotated-image",
            headers={
                "Content-Type": "image/jpeg",
                "X-Detections-Count": "17",
                "X-Request-ID": "req_visual",
            },
        )

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client:
        result = client.visualize(image_payload())

    assert result.data == b"annotated-image"
    assert result.content_type == "image/jpeg"
    assert result.detections_count == 17
    assert result.request_id == "req_visual"


def test_json_error_preserves_code_request_id_and_retry_after() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={
                "Content-Type": "application/json",
                "Retry-After": "30",
                "X-Request-ID": "header-id",
            },
            json={
                "error": "rate_limited",
                "message": "Request quota reached",
                "request_id": "body-id",
            },
        )

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client, pytest.raises(ShelfAIError) as captured:
        client.analyze(image_payload())

    error = captured.value
    assert error.status_code == 429
    assert error.code == "rate_limited"
    assert str(error) == "Request quota reached"
    assert error.request_id == "body-id"
    assert error.retry_after == "30"


@pytest.mark.parametrize("status_code", [401, 503, 504])
def test_non_json_http_errors_are_stable(status_code: int) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, text="upstream response")

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client, pytest.raises(ShelfAIError) as captured:
        client.analyze(image_payload())

    assert captured.value.status_code == status_code
    assert captured.value.code == "http_error"
    assert str(status_code) in str(captured.value)


def test_timeout_is_wrapped_without_exposing_transport_details() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("socket details", request=request)

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client, pytest.raises(ShelfAIError) as captured:
        client.visualize(image_payload())

    assert captured.value.code == "request_timeout"
    assert captured.value.status_code is None
    assert "socket details" not in str(captured.value)


def test_unexpected_analyze_content_type_is_rejected() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json", headers={"Content-Type": "text/plain"})

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client, pytest.raises(ShelfAIError, match="instead of JSON") as captured:
        client.analyze(image_payload())

    assert captured.value.code == "unexpected_response"


def test_invalid_json_is_rejected() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b"{broken",
            headers={"Content-Type": "application/json"},
        )

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client, pytest.raises(ShelfAIError, match="invalid JSON") as captured:
        client.analyze(image_payload())

    assert captured.value.code == "invalid_json"


def test_non_object_json_is_rejected() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=json.dumps(["not", "an", "object"]),
            headers={"Content-Type": "application/json"},
        )

    with ShelfAIClient(
        "test-key",
        base_url="https://example.test",
        transport=httpx.MockTransport(handler),
    ) as client, pytest.raises(ShelfAIError, match="JSON shape") as captured:
        client.analyze(image_payload())

    assert captured.value.code == "unexpected_response"


def test_image_validation() -> None:
    with pytest.raises(ValueError, match="empty"):
        prepare_image_payload(b"", "empty.jpg", "image/jpeg")
    with pytest.raises(ValueError, match="25 MB"):
        prepare_image_payload(b"x" * (MAX_UPLOAD_BYTES + 1), "large.jpg", "image/jpeg")
    with pytest.raises(ValueError, match="JPEG"):
        prepare_image_payload(b"content", "image.gif", "image/gif")


def test_octet_stream_uses_filename_type_and_strips_path() -> None:
    payload = prepare_image_payload(
        b"image",
        "../../private/shelf.webp",
        "application/octet-stream",
    )

    assert payload.filename == "shelf.webp"
    assert payload.content_type == "image/webp"
