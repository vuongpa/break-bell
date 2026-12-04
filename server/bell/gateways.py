from __future__ import annotations

import os
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from .domain import ValidationError


@dataclass
class VideoInfo:
    title: str
    channel: str


class YouTubeOEmbedGateway:
    async def lookup(self, video_id: str) -> VideoInfo:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(
                "https://www.youtube.com/oembed",
                params={"format": "json", "url": f"https://www.youtube.com/watch?v={video_id}"},
            )
        if response.status_code in (401, 403):
            raise ValidationError("Video này không cho phát nhúng, chọn bản khác nhé")
        if response.status_code != 200:
            raise ValidationError("Không tìm thấy video này trên YouTube")
        body = response.json()
        return VideoInfo(title=body.get("title") or "Không rõ tên", channel=body.get("author_name") or "")


class SpeechUnavailable(RuntimeError):
    pass


class TextToSpeechGateway:
    def __init__(self) -> None:
        self.base_url = (os.environ.get("TTS_BASE_URL") or "").rstrip("/")
        self.api_key = os.environ.get("TTS_API_KEY") or ""
        self.voice = os.environ.get("TTS_VOICE") or None

    async def synthesize(self, text: str) -> bytes:
        if not self.base_url or not self.api_key:
            raise SpeechUnavailable("Máy chủ giọng nói chưa được cấu hình")
        try:
            async with httpx.AsyncClient(timeout=180) as client:
                response = await client.post(
                    f"{self.base_url}/v1/audio/speech",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"input": text, "voice": self.voice, "response_format": "mp3"},
                )
        except httpx.HTTPError as error:
            raise SpeechUnavailable(f"Không kết nối được máy chủ giọng nói: {error}") from error
        if response.status_code != 200:
            raise SpeechUnavailable(f"Máy chủ giọng nói báo lỗi {response.status_code}")
        return response.content


async def stream_bytes(data: bytes) -> AsyncIterator[bytes]:
    yield data
