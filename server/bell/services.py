from __future__ import annotations

import hashlib
import secrets
from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Protocol

from .data_service import BellDataService, Snapshot
from .domain import (
    MAX_DEDICATION,
    MAX_FAVOURITES,
    MAX_QUEUE,
    MAX_REQUESTER,
    SONGS_PER_BREAK,
    BellSound,
    Device,
    FavouriteSong,
    NextBreak,
    Schedule,
    SongRequest,
    ValidationError,
    clean,
    current_break,
    estimate_slots,
    move_song,
    music_breaks_ahead,
    BREAKS_AHEAD,
    favourite_picks,
    fill_break,
    order_by_slot,
    order_slots,
    songs_for_break,
    new_id,
    next_break,
    parse_time,
    parse_video_id,
    schedules_for_device,
    upcoming_breaks,
)
from .gateways import VideoInfo

ORDER_LIMIT = 5
ORDER_WINDOW_SECONDS = 600
FAVOURITE_LIMIT = 10
FAVOURITE_WINDOW_SECONDS = 600
PAIRING_TTL = timedelta(minutes=30)
OFFLINE_AFTER = timedelta(minutes=2)
PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def played_per_break(history: list[dict]) -> Counter[str]:
    return Counter(song["break_id"] for song in history)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class VideoLookup(Protocol):
    async def lookup(self, video_id: str) -> VideoInfo: ...


class SongOrderService:
    def __init__(self, data: BellDataService, videos: VideoLookup) -> None:
        self.data = data
        self.videos = videos

    async def order(self, link: str, requester: str, dedication: str, client_key: str, target: str = "") -> SongRequest:
        video_id = parse_video_id(link)
        name = clean(requester, MAX_REQUESTER)
        if not name:
            raise ValidationError("Add your name")
        chosen = self._valid_target(target)
        queue = self.data.queue()
        if any(r.video_id == video_id for r in queue):
            raise ValidationError("That song is already in the queue")
        if len(queue) >= MAX_QUEUE:
            raise ValidationError("The queue is full. Try again after the next break")
        if self.data.count_hit(f"order:{client_key}", ORDER_WINDOW_SECONDS) > ORDER_LIMIT:
            raise ValidationError("You're sending songs too fast. Wait a few minutes")
        if chosen:
            self._check_room(chosen)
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
            target=chosen.key if chosen else "",
        )
        self.data.enqueue(request, now.timestamp())
        return request

    def _valid_target(self, target: str) -> NextBreak | None:
        if not target:
            return None
        settings = self.data.settings()
        breaks = upcoming_breaks(self.data.schedules(), self.data.holidays(), utcnow(), settings.timezone, BREAKS_AHEAD)
        chosen = next((b for b in order_slots(breaks, utcnow()) if b.key == target), None)
        if not chosen:
            raise ValidationError("That break is no longer available. Pick another one")
        return chosen

    def _check_room(self, chosen: NextBreak) -> None:
        if sum(r.booked == chosen.key for r in self.data.queue()) >= SONGS_PER_BREAK:
            raise ValidationError("That break is full. Pick another one")


class FavouriteService:
    def __init__(self, data: BellDataService, videos: VideoLookup) -> None:
        self.data = data
        self.videos = videos

    async def add(self, link: str, requester: str, client_key: str) -> FavouriteSong:
        video_id = parse_video_id(link)
        if self.data.has_favourite(video_id):
            raise ValidationError("That song is already in favourites")
        if len(self.data.favourites()) >= MAX_FAVOURITES:
            raise ValidationError("Favourites is full. Remove a song first")
        if self.data.count_hit(f"favourite:{client_key}", FAVOURITE_WINDOW_SECONDS) > FAVOURITE_LIMIT:
            raise ValidationError("You're adding songs too fast. Wait a few minutes")
        info = await self.videos.lookup(video_id)
        favourite = FavouriteSong(
            video_id=video_id,
            title=info.title,
            channel=info.channel,
            added_by=clean(requester, MAX_REQUESTER),
            added_at=utcnow().isoformat(),
        )
        self.data.save_favourite(favourite)
        return favourite


class BoardService:
    def __init__(self, data: BellDataService) -> None:
        self.data = data

    def public_board(self, now: datetime) -> dict:
        return self._public(self.data.snapshot(10), now)

    def admin_board(self, now: datetime) -> dict:
        snap = self.data.snapshot()
        board = self._public(snap, now)
        playing_order = music_breaks_ahead(snap.schedules, snap.holidays, now, snap.settings.timezone)
        played = played_per_break(snap.history)
        for song in board["queue"]:
            song["can_move_up"] = bool(move_song(snap.queue, playing_order, played, song["id"], -1))
            song["can_move_down"] = bool(move_song(snap.queue, playing_order, played, song["id"], 1))
        board["recent"] = snap.history[:10]
        board["schedules"] = [s.to_dict() for s in snap.schedules]
        board["holidays"] = [h.to_dict() for h in snap.holidays]
        board["devices"] = [d.public_dict(now, OFFLINE_AFTER) for d in snap.devices]
        board["settings"] = snap.settings.to_dict()
        board["bells"] = snap.bells
        board["history"] = snap.history
        return board

    def _public(self, snap: Snapshot, now: datetime) -> dict:
        settings = snap.settings
        breaks = upcoming_breaks(snap.schedules, snap.holidays, now, settings.timezone, BREAKS_AHEAD)
        playing_order = music_breaks_ahead(snap.schedules, snap.holidays, now, settings.timezone)
        slots = estimate_slots(snap.queue, playing_order, played_per_break(snap.history))
        queue = order_by_slot(snap.queue, slots)
        upcoming = next((b for b in breaks if b.schedule.music), None)
        on_now = current_break(snap.schedules, snap.holidays, now, settings.timezone)
        playing = next((d.now_playing for d in snap.devices if d.now_playing and d.public_dict(now, OFFLINE_AFTER)["online"]), "")
        return {
            "on_now": {**on_now.to_dict(), "now_playing": playing} if on_now else None,
            "now": now.isoformat(),
            "timezone": settings.timezone,
            "next_break": upcoming.to_dict() if upcoming else None,
            "slots": [b.to_dict() for b in order_slots(breaks, now)],
            "queue": [
                {
                    **r.to_dict(),
                    "position": index + 1,
                    "expected_break": slots[r.id].to_dict() if r.id in slots else None,
                }
                for index, r in enumerate(queue)
            ],
            "recent": snap.history[:10],
            "favourites_count": snap.favourites_count,
        }


class QueueOrderService:
    def __init__(self, data: BellDataService) -> None:
        self.data = data

    def move(self, request_id: str, direction: int, now: datetime) -> None:
        snap = self.data.snapshot(10)
        breaks = music_breaks_ahead(snap.schedules, snap.holidays, now, snap.settings.timezone)
        played = played_per_break(snap.history)
        self.data.rearrange_queue(lambda queue: move_song(queue, breaks, played, request_id, direction))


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
        snap = self.data.snapshot(1)
        settings = snap.settings
        schedules = schedules_for_device(snap.schedules, device)
        upcoming = next_break(schedules, snap.holidays, now, settings.timezone)
        return {
            "device": {"id": device.id, "name": device.name},
            "server_time": now.isoformat(),
            "settings": settings.to_dict(),
            "schedules": [s.to_dict() for s in schedules],
            "holidays": [h.day for h in snap.holidays],
            "queue": [r.to_dict() for r in self._queue_for_next_break(snap, now)],
            "next_break": upcoming.to_dict() if upcoming else None,
        }

    def set_time(self, device: Device, schedule_id: str, time: str) -> Device:
        schedule = self.data.schedule(schedule_id)
        if not schedule or schedule.music:
            raise ValidationError("Only bell-only times can differ between players")
        overrides = {k: v for k, v in device.time_overrides.items() if k != schedule_id}
        if time.strip():
            overrides[schedule_id] = parse_time(time.strip())
        device.time_overrides = overrides
        self.data.save_device(device)
        return device

    def _queue_for_next_break(self, snap: Snapshot, now: datetime) -> list[SongRequest]:
        ahead = music_breaks_ahead(snap.schedules, snap.holidays, now, snap.settings.timezone)
        if not ahead:
            return snap.queue
        songs = songs_for_break(snap.queue, ahead[0], ahead)
        picks = self._random_picks(ahead[0], now) if len(songs) < SONGS_PER_BREAK else []
        return fill_break(songs, picks)

    def _random_picks(self, upcoming: NextBreak, now: datetime) -> list[SongRequest]:
        cached = self.data.auto_songs(upcoming.key)
        if cached is not None:
            return cached
        picks = favourite_picks(self.data.favourites(), upcoming.key, now)
        if not picks:
            return []
        return self.data.store_auto_songs(upcoming.key, picks)

    def played(self, device: Device, request_id: str, schedule_id: str, starts_on: str) -> bool:
        return self.data.claim_played(request_id, f"{starts_on}:{schedule_id}", device.id, utcnow())



class BellLibraryService:
    def __init__(self, data: BellDataService) -> None:
        self.data = data

    def sound(self, bell_id: str) -> BellSound | None:
        return self.data.bell_sound(bell_id)

    def add(self, filename: str, content_type: str, audio: bytes) -> BellSound:
        sound = BellSound.parse(filename, content_type, audio)
        self.data.add_bell(sound)
        return sound

    def remove(self, bell_id: str) -> None:
        using = [replace(s, bell_id="") for s in self.data.schedules() if s.bell_id == bell_id]
        self.data.delete_bell(bell_id, using)


class ScheduleService:
    def __init__(self, data: BellDataService) -> None:
        self.data = data

    def save(self, raw: dict, schedule_id: str | None) -> Schedule:
        schedule = Schedule.parse(raw, schedule_id)
        if schedule.bell_id and not self.data.has_bell(schedule.bell_id):
            raise ValidationError("That bell was removed. Pick another one")
        self.data.save_schedule(schedule)
        return schedule

    def apply_bell(self, bell_id: str) -> int:
        if bell_id and not self.data.has_bell(bell_id):
            raise ValidationError("That bell was removed. Pick another one")
        schedules = self.data.schedules()
        for schedule in schedules:
            self.data.save_schedule(replace(schedule, bell_id=bell_id))
        return len(schedules)
