from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Protocol

from .data_service import BellDataService
from .domain import (
    MAX_DEDICATION,
    MAX_QUEUE,
    MAX_REQUESTER,
    Device,
    SongRequest,
    ValidationError,
    clean,
    current_break,
    estimate_slots,
    new_id,
    next_break,
    parse_video_id,
    upcoming_breaks,
)
from .gateways import VideoInfo

ORDER_LIMIT = 5
ORDER_WINDOW_SECONDS = 600
PAIRING_TTL = timedelta(minutes=30)
OFFLINE_AFTER = timedelta(minutes=2)
PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class VideoLookup(Protocol):
    async def lookup(self, video_id: str) -> VideoInfo: ...


class SongOrderService:
    def __init__(self, data: BellDataService, videos: VideoLookup) -> None:
        self.data = data
        self.videos = videos

    async def order(self, link: str, requester: str, dedication: str, client_key: str) -> SongRequest:
        video_id = parse_video_id(link)
        name = clean(requester, MAX_REQUESTER)
        if not name:
            raise ValidationError("Add your name")
        queue = self.data.queue()
        if any(r.video_id == video_id for r in queue):
            raise ValidationError("That song is already in the queue")
        if len(queue) >= MAX_QUEUE:
            raise ValidationError("The queue is full. Try again after the next break")
        if self.data.count_hit(f"order:{client_key}", ORDER_WINDOW_SECONDS) > ORDER_LIMIT:
            raise ValidationError("You're sending songs too fast. Wait a few minutes")
        info = await self.videos.lookup(video_id)
        now = utcnow()
        request = SongRequest(
            id=new_id(),
            video_id=video_id,
            title=info.title,
            channel=info.channel,
            requester=name,
            dedication=clean(dedication, MAX_DEDICATION),
            created_at=now.isoformat(),
            status="pending" if self.data.settings().require_approval else "queued",
        )
        self.data.enqueue(request, now.timestamp())
        return request

    def approve(self, request_id: str) -> None:
        for request in self.data.queue():
            if request.id == request_id:
                request.status = "queued"
                self.data.update_request(request)


class BoardService:
    def __init__(self, data: BellDataService) -> None:
        self.data = data

    def public_board(self, now: datetime) -> dict:
        settings = self.data.settings()
        schedules = self.data.schedules()
        holidays = self.data.holidays()
        queue = self.data.queue()
        breaks = upcoming_breaks(schedules, holidays, now, settings.timezone, 30)
        slots = estimate_slots(queue, breaks)
        upcoming = breaks[0] if breaks else None
        on_now = current_break(schedules, holidays, now, settings.timezone)
        playing = next((d.now_playing for d in self.data.devices() if d.now_playing and d.public_dict(now, OFFLINE_AFTER)["online"]), "")
        return {
            "on_now": {**on_now.to_dict(), "now_playing": playing} if on_now else None,
            "now": now.isoformat(),
            "timezone": settings.timezone,
            "next_break": upcoming.to_dict() if upcoming else None,
            "queue": [
                {
                    **r.to_dict(),
                    "position": index + 1,
                    "expected_break": slots[r.id].to_dict() if r.id in slots else None,
                }
                for index, r in enumerate(q for q in queue if q.status == "queued")
            ],
            "pending_count": sum(1 for r in queue if r.status == "pending"),
            "recent": self.data.history(10),
        }

    def admin_board(self, now: datetime) -> dict:
        board = self.public_board(now)
        board["pending"] = [r.to_dict() for r in self.data.queue() if r.status == "pending"]
        board["schedules"] = [s.to_dict() for s in self.data.schedules()]
        board["holidays"] = [h.to_dict() for h in self.data.holidays()]
        board["devices"] = [d.public_dict(now, OFFLINE_AFTER) for d in self.data.devices()]
        board["settings"] = self.data.settings().to_dict()
        board["history"] = self.data.history()
        return board


class DeviceService:
    def __init__(self, data: BellDataService) -> None:
        self.data = data

    def create(self, name: str) -> Device:
        device = Device(id=new_id(), name=clean(name, 60) or "Player")
        self.issue_pairing_code(device)
        return device

    def issue_pairing_code(self, device: Device) -> str:
        code = "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(6))
        self.data.set_pairing_code(device, code)
        device.pairing_code = code
        device.pairing_expires = (utcnow() + PAIRING_TTL).isoformat()
        self.data.save_device(device)
        return code

    def pair(self, code: str) -> tuple[Device, str]:
        device = self.data.device_for_pairing_code(code.strip().upper())
        if not device or not device.pairing_expires or datetime.fromisoformat(device.pairing_expires) < utcnow():
            raise ValidationError("That pairing code is wrong or expired")
        token = secrets.token_urlsafe(32)
        old_code = code.strip().upper()
        device.token_hash = hash_token(token)
        device.paired_at = utcnow().isoformat()
        device.pairing_code = ""
        device.pairing_expires = None
        self.data.bind_token(device, old_code)
        return device, token

    def authenticate(self, token: str) -> Device | None:
        return self.data.device_for_token(hash_token(token)) if token else None

    def heartbeat(self, device: Device, client_time: str | None, app_version: str, now_playing: str) -> dict:
        now = utcnow()
        device.last_seen = now.isoformat()
        device.app_version = clean(app_version, 20)
        device.now_playing = clean(now_playing, 200)
        if client_time:
            try:
                device.clock_offset_ms = round((datetime.fromisoformat(client_time) - now).total_seconds() * 1000)
            except ValueError:
                device.clock_offset_ms = None
        self.data.save_device(device)
        return {"server_time": now.isoformat()}

    def program(self, device: Device, now: datetime) -> dict:
        settings = self.data.settings()
        upcoming = next_break(self.data.schedules(), self.data.holidays(), now, settings.timezone)
        return {
            "device": {"id": device.id, "name": device.name},
            "server_time": now.isoformat(),
            "settings": settings.to_dict(),
            "schedules": [s.to_dict() for s in self.data.schedules()],
            "holidays": [h.day for h in self.data.holidays()],
            "queue": [r.to_dict() for r in self.data.queue() if r.status == "queued"],
            "next_break": upcoming.to_dict() if upcoming else None,
        }

    def played(self, device: Device, request_id: str, schedule_id: str, starts_on: str) -> bool:
        return self.data.claim_played(request_id, f"{starts_on}:{schedule_id}", device.id, utcnow())

