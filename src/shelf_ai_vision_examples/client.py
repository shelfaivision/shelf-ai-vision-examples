from __future__ import annotations

import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://shelf-ai-vision.p.rapidapi.com"
DEFAULT_RAPIDAPI_HOST = "shelf-ai-vision.p.rapidapi.com"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


class ShelfAIError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        code: str,
        status_code: int | None = None,
        request_id: str | None = None,
        retry_after: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.request_id = request_id
        self.retry_after = retry_after


@dataclass(frozen=True)
class ImagePayload:
    data: bytes
    filename: str
    content_type: str


@dataclass(frozen=True)
class VisualizationResult:
    data: bytes
    content_type: str
    detections_count: int | None
    request_id: str | None


def image_payload_from_path(path: str | Path) -> ImagePayload:
    image_path = Path(path)
    data = image_path.read_bytes()
    guessed_type, _ = mimetypes.guess_type(image_path.name)
    return prepare_image_payload(data, image_path.name, guessed_type)


def prepare_image_payload(
    data: bytes,
    filename: str,
    content_type: str | None,
) -> ImagePayload:
    safe_filename = Path(filename or "shelf-image.jpg").name
    normalized_type = (content_type or "").split(";", 1)[0].strip().lower()
    if not normalized_type or normalized_type == "application/octet-stream":
        normalized_type = (mimetypes.guess_type(safe_filename)[0] or "").lower()

    if not data:
        raise ValueError("The image is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("The image exceeds the 25 MB API upload limit.")
    if normalized_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError("Use a JPEG, PNG, or WEBP image.")

    return ImagePayload(data=data, filename=safe_filename, content_type=normalized_type)


class ShelfAIClient:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        rapidapi_host: str = DEFAULT_RAPIDAPI_HOST,
        timeout_seconds: float = 60,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        clean_key = api_key.strip()
        if not clean_key:
            raise ValueError("A RapidAPI key is required.")

        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={
                "Accept": "*/*",
                "X-RapidAPI-Key": clean_key,
                "X-RapidAPI-Host": rapidapi_host,
            },
            timeout=httpx.Timeout(timeout_seconds),
            transport=transport,
        )

    def __enter__(self) -> ShelfAIClient:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def analyze(self, image: ImagePayload) -> dict[str, Any]:
        response = self._post_image("/v1/analyze", image)
        content_type = response.headers.get("Content-Type", "").lower()
        if "application/json" not in content_type:
            raise ShelfAIError(
                "The API returned an unexpected response instead of JSON.",
                code="unexpected_response",
                status_code=response.status_code,
                request_id=response.headers.get("X-Request-ID"),
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise ShelfAIError(
                "The API returned invalid JSON.",
                code="invalid_json",
                status_code=response.status_code,
                request_id=response.headers.get("X-Request-ID"),
            ) from exc
        if not isinstance(payload, dict):
            raise ShelfAIError(
                "The API returned an unexpected JSON shape.",
                code="unexpected_response",
                status_code=response.status_code,
                request_id=response.headers.get("X-Request-ID"),
            )
        return payload

    def visualize(self, image: ImagePayload) -> VisualizationResult:
        response = self._post_image("/v1/visualize", image)
        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
        if not content_type.startswith("image/"):
            raise ShelfAIError(
                "The API returned an unexpected response instead of an image.",
                code="unexpected_response",
                status_code=response.status_code,
                request_id=response.headers.get("X-Request-ID"),
            )

        raw_count = response.headers.get("X-Detections-Count")
        try:
            detections_count = int(raw_count) if raw_count is not None else None
        except ValueError:
            detections_count = None

        return VisualizationResult(
            data=response.content,
            content_type=content_type,
            detections_count=detections_count,
            request_id=response.headers.get("X-Request-ID"),
        )

    def _post_image(self, path: str, image: ImagePayload) -> httpx.Response:
        try:
            response = self._client.post(
                path,
                files={
                    "image": (
                        image.filename,
                        image.data,
                        image.content_type,
                    )
                },
            )
        except httpx.TimeoutException as exc:
            raise ShelfAIError(
                "The request timed out. Try again with a less crowded image.",
                code="request_timeout",
            ) from exc
        except httpx.RequestError as exc:
            raise ShelfAIError(
                "Could not reach Shelf AI Vision. Check your connection and retry.",
                code="network_error",
            ) from exc

        if response.is_success:
            return response
        raise self._error_from_response(response)

    @staticmethod
    def _error_from_response(response: httpx.Response) -> ShelfAIError:
        request_id = response.headers.get("X-Request-ID")
        code = "http_error"
        message = f"Shelf AI Vision returned HTTP {response.status_code}."

        if "application/json" in response.headers.get("Content-Type", "").lower():
            try:
                payload = response.json()
            except ValueError:
                payload = None
            if isinstance(payload, dict):
                raw_code = payload.get("error")
                raw_message = payload.get("message")
                raw_request_id = payload.get("request_id")
                if isinstance(raw_code, str) and raw_code:
                    code = raw_code
                if isinstance(raw_message, str) and raw_message:
                    message = raw_message
                if isinstance(raw_request_id, str) and raw_request_id:
                    request_id = raw_request_id

        return ShelfAIError(
            message,
            code=code,
            status_code=response.status_code,
            request_id=request_id,
            retry_after=response.headers.get("Retry-After"),
        )
