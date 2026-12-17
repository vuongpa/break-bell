from __future__ import annotations

import os
import re
from dataclasses import dataclass

import httpx

from .domain import ValidationError


@dataclass
class VideoInfo:
    title: str
    channel: str
    length_seconds: int | None = None


LENGTH_PATTERN = re.compile(r'"lengthSeconds":"(\d+)"')


class YouTubeOEmbedGateway:
    async def lookup(self, video_id: str) -> VideoInfo:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(
                "https://www.youtube.com/oembed",
                params={"format": "json", "url": f"https://www.youtube.com/watch?v={video_id}"},
            )
            length = await self._length(client, video_id)
        if response.status_code in (401, 403):
            raise ValidationError("This video can't be played outside YouTube. Try another upload")
        if response.status_code != 200:
            raise ValidationError("Couldn't find that video on YouTube")
        body = response.json()
        return VideoInfo(title=body.get("title") or "Untitled", channel=body.get("author_name") or "", length_seconds=length)

    async def _length(self, client: httpx.AsyncClient, video_id: str) -> int | None:
        try:
            page = await client.get(f"https://www.youtube.com/watch?v={video_id}", headers={"Accept-Language": "en"})
        except httpx.HTTPError:
            return None
        match = LENGTH_PATTERN.search(page.text) if page.status_code == 200 else None
        return int(match.group(1)) if match and int(match.group(1)) > 0 else None


class SpeechUnavailable(RuntimeError):
    pass


@dataclass
class Voice:
    id: str
    name: str
    custom: bool


class TextToSpeechGateway:
    def __init__(self) -> None:
        self.base_url = (os.environ.get("TTS_BASE_URL") or "").rstrip("/")
        self.api_key = os.environ.get("TTS_API_KEY") or ""

    async def synthesize(self, text: str, voice: str = "") -> bytes:
        response = await self._call(
            "POST", "/v1/audio/speech", timeout=180, json={"input": text, "voice": voice or None, "response_format": "mp3"}
        )
        return response.content

    async def voices(self) -> list[Voice]:
        response = await self._call("GET", "/v1/voices", timeout=20)
        return [Voice(id=v["id"], name=v.get("name") or v["id"], custom=bool(v.get("custom"))) for v in response.json().get("data", [])]

    async def add_voice(self, name: str, filename: str, audio: bytes) -> Voice:
        response = await self._call(
            "POST", "/v1/voices", timeout=180, data={"name": name, "denoise": "true"}, files={"file": (filename, audio)}
        )
        body = response.json()
        return Voice(id=body["id"], name=body.get("name") or body["id"], custom=True)

    async def delete_voice(self, voice_id: str) -> None:
        await self._call("DELETE", f"/v1/voices/{voice_id}", timeout=30)

    async def _call(self, method: str, path: str, timeout: float, **kwargs) -> httpx.Response:
        if not self.base_url or not self.api_key:
            raise SpeechUnavailable("The voice server isn't configured")
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(
                    method, f"{self.base_url}{path}", headers={"Authorization": f"Bearer {self.api_key}"}, **kwargs
                )
        except httpx.HTTPError as error:
            raise SpeechUnavailable(f"Couldn't reach the voice server: {error}") from error
        if response.status_code >= 400:
            raise SpeechUnavailable(self._reason(response))
        return response

    @staticmethod
    def _reason(response: httpx.Response) -> str:
        try:
            body = response.json()
            message = body.get("error", {}).get("message") if isinstance(body.get("error"), dict) else body.get("detail")
        except ValueError:
            message = None
        return message or f"The voice server returned {response.status_code}"
