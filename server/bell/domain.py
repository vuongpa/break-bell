from __future__ import annotations

import hashlib
import random
import re
import uuid
from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")

MAX_REQUESTER = 40
MAX_DEDICATION = 120
MAX_MESSAGE = 1000
MAX_QUEUE = 200
MAX_FAVOURITES = 200



class ValidationError(ValueError):
    pass


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def clean(value: object, limit: int) -> str:
    return " ".join(str(value).split())[:limit] if isinstance(value, str) else ""


@dataclass
class Schedule:
    id: str
    label: str
    time: str
    weekdays: list[int]
    enabled: bool
    message: str
    duration_minutes: int
    music: bool = True
    bell_id: str = ""

    @classmethod
    def parse(cls, raw: dict, schedule_id: str | None = None) -> Schedule:
        time = raw.get("time")
        if not isinstance(time, str) or not TIME_PATTERN.match(time):
            raise ValidationError("Time must look like HH:MM")
        weekdays = sorted({int(d) for d in raw.get("weekdays") or [] if str(d).isdigit() and 0 <= int(d) <= 6})
        try:
            minutes = min(240, max(0, round(float(raw.get("duration_minutes", 10)))))
        except (TypeError, ValueError):
            minutes = 10
        message = raw.get("message") if isinstance(raw.get("message"), str) else ""
        music = raw.get("music", True) is not False
        bell_id = raw.get("bell_id")
        return cls(
            id=schedule_id or new_id(),
            label=clean(raw.get("label"), 60) or "Break",
            time=time,
            weekdays=weekdays,
            enabled=raw.get("enabled", True) is not False,
            message=message.strip()[:MAX_MESSAGE],
            duration_minutes=minutes if music else 0,
            music=music,
            bell_id=bell_id if isinstance(bell_id, str) and BELL_ID_PATTERN.match(bell_id) else "",
        )

    @property
    def minute_of_day(self) -> int:
        hours, minutes = self.time.split(":")
        return int(hours) * 60 + int(minutes)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Holiday:
    day: str
    label: str

    @classmethod
    def parse(cls, raw: dict) -> Holiday:
        try:
            day = date.fromisoformat(str(raw.get("day")))
        except ValueError as error:
            raise ValidationError("Holiday date must look like YYYY-MM-DD") from error
        return cls(day=day.isoformat(), label=clean(raw.get("label"), 60) or "Day off")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SongRequest:
    id: str
    video_id: str
    title: str
    channel: str
    requester: str
    dedication: str
    created_at: str
    target: str = ""
    length_seconds: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class FavouriteSong:
    video_id: str
    title: str
    channel: str
    added_by: str
    added_at: str
    length_seconds: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PlayedSong:
    request: SongRequest
    break_id: str
    device_id: str
    played_at: str

    def to_dict(self) -> dict:
        return {**self.request.to_dict(), "break_id": self.break_id, "device_id": self.device_id, "played_at": self.played_at}


@dataclass
class Device:
    id: str
    name: str
    token_hash: str = ""
    paired_at: str | None = None
    last_seen: str | None = None
    clock_offset_ms: int | None = None
    app_version: str = ""
    now_playing: str = ""
    pairing_code: str = ""
    pairing_expires: str | None = None
    time_overrides: dict[str, str] = field(default_factory=dict)

    def public_dict(self, now: datetime, offline_after: timedelta) -> dict:
        seen = datetime.fromisoformat(self.last_seen) if self.last_seen else None
        online = bool(seen and now - seen <= offline_after)
        return {
            "id": self.id,
            "name": self.name,
            "paired": bool(self.token_hash),
            "online": online,
            "last_seen": self.last_seen,
            "clock_offset_ms": self.clock_offset_ms,
            "app_version": self.app_version,
            "now_playing": self.now_playing if online else "",
            "pairing_code": self.pairing_code if not self.token_hash else "",
            "pairing_expires": self.pairing_expires if not self.token_hash else None,
            "time_overrides": self.time_overrides,
        }


@dataclass
class Settings:
    volume: float = 0.9
    voice: str = ""
    timezone: str = "Asia/Ho_Chi_Minh"

    @classmethod
    def parse(cls, raw: dict, current: Settings) -> Settings:
        volume = raw.get("volume", current.volume)
        timezone = raw.get("timezone", current.timezone)
        try:
            ZoneInfo(str(timezone))
        except Exception as error:
            raise ValidationError("Unknown time zone") from error
        return cls(
            volume=min(1.0, max(0.0, float(volume))),
            voice=clean(str(raw.get("voice", current.voice) or ""), 100),
            timezone=str(timezone),
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class NextBreak:
    schedule: Schedule
    starts_at: datetime

    @property
    def key(self) -> str:
        return break_id(self.schedule.id, self.starts_at.date())

    def to_dict(self) -> dict:
        return {"schedule": self.schedule.to_dict(), "starts_at": self.starts_at.isoformat(), "break_id": self.key}


def parse_video_id(link: str) -> str:
    raw = link.strip()
    if VIDEO_ID_PATTERN.match(raw):
        return raw
    url = urlparse(raw if raw.startswith("http") else f"https://{raw}")
    host = re.sub(r"^(www\.|m\.|music\.)", "", url.hostname or "")
    candidate: str | None = None
    if host == "youtu.be":
        candidate = url.path.lstrip("/").split("/")[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        candidate = parse_qs(url.query).get("v", [None])[0]
        if not candidate:
            match = re.match(r"^/(?:shorts|embed|live|v)/([^/?]+)", url.path)
            candidate = match.group(1) if match else None
    if not candidate or not VIDEO_ID_PATTERN.match(candidate):
        raise ValidationError("That doesn't look like a YouTube link")
    return candidate


def parse_time(value: object) -> str:
    if not isinstance(value, str) or not TIME_PATTERN.match(value):
        raise ValidationError("Time must look like HH:MM")
    return value


def schedules_for_device(schedules: list[Schedule], device: Device) -> list[Schedule]:
    return sorted(
        (
            replace(s, time=device.time_overrides[s.id])
            if not s.music and s.id in device.time_overrides
            else s
            for s in schedules
        ),
        key=lambda s: s.minute_of_day,
    )


def rings_on(schedule: Schedule, day: date, holidays: set[str]) -> bool:
    return schedule.enabled and day.weekday() in [(d - 1) % 7 for d in schedule.weekdays] and day.isoformat() not in holidays


def next_break(schedules: list[Schedule], holidays: list[Holiday], now: datetime, timezone: str) -> NextBreak | None:
    local = now.astimezone(ZoneInfo(timezone))
    closed = {h.day for h in holidays}
    for offset in range(0, 15):
        day = (local + timedelta(days=offset)).date()
        candidates = sorted(
            (s for s in schedules if rings_on(s, day, closed)),
            key=lambda s: s.minute_of_day,
        )
        for schedule in candidates:
            hours, minutes = schedule.time.split(":")
            starts = datetime(day.year, day.month, day.day, int(hours), int(minutes), tzinfo=ZoneInfo(timezone))
            if starts > local:
                return NextBreak(schedule, starts)
    return None


def current_break(schedules: list[Schedule], holidays: list[Holiday], now: datetime, timezone: str) -> NextBreak | None:
    zone = ZoneInfo(timezone)
    local = now.astimezone(zone)
    closed = {h.day for h in holidays}
    for schedule in schedules:
        if not rings_on(schedule, local.date(), closed) or not schedule.duration_minutes:
            continue
        hours, minutes = schedule.time.split(":")
        starts = datetime(local.year, local.month, local.day, int(hours), int(minutes), tzinfo=zone)
        if starts <= local < starts + timedelta(minutes=schedule.duration_minutes):
            return NextBreak(schedule, starts)
    return None


def upcoming_breaks(schedules: list[Schedule], holidays: list[Holiday], now: datetime, timezone: str, limit: int) -> list[NextBreak]:
    found: list[NextBreak] = []
    cursor = now
    while len(found) < limit:
        upcoming = next_break(schedules, holidays, cursor, timezone)
        if not upcoming:
            break
        found.append(upcoming)
        cursor = upcoming.starts_at
    return found


SONG_ESTIMATE_SECONDS = 240
NOTE_ESTIMATE_SECONDS = 10
INTRO_SECONDS = 30
BREAKS_AHEAD = 40
ORDER_WINDOW_DAYS = 14


def song_window_seconds(schedule: Schedule) -> int:
    return max(0, schedule.duration_minutes * 60 - INTRO_SECONDS)


def request_seconds(request: SongRequest) -> int:
    note = NOTE_ESTIMATE_SECONDS if request.dedication.strip() else 0
    return (request.length_seconds or SONG_ESTIMATE_SECONDS) + note


def check_song_fits(length: int | None, schedules: list[Schedule]) -> None:
    if not length or not schedules:
        return
    longest = max(schedules, key=song_window_seconds)
    if length > song_window_seconds(longest):
        minutes, seconds = divmod(length, 60)
        raise ValidationError(
            f"This song is {minutes}:{seconds:02d} long and won't finish in a {longest.duration_minutes}-minute break. Pick a shorter one"
        )


def favourite_picks(favourites: list[FavouriteSong], schedule: Schedule, key: str, now: datetime) -> list[SongRequest]:
    window = song_window_seconds(schedule)
    pool = sorted(favourites, key=lambda favourite: favourite.video_id)
    random.Random(key).shuffle(pool)
    candidates = [
        SongRequest(
            id=f"auto:{key}:{favourite.video_id}",
            video_id=favourite.video_id,
            title=favourite.title,
            channel=favourite.channel,
            requester=favourite.added_by or "Favourites",
            dedication="",
            created_at=now.isoformat(),
            target=key,
            length_seconds=favourite.length_seconds,
        )
        for favourite in pool
        if (favourite.length_seconds or SONG_ESTIMATE_SECONDS) <= window
    ]
    return fill_break(candidates, schedule)


def fill_break(candidates: list[SongRequest], schedule: Schedule) -> list[SongRequest]:
    window = song_window_seconds(schedule)
    left = window
    taken: list[SongRequest] = []
    for request in candidates:
        needed = request_seconds(request)
        if needed > window and not taken:
            return [request]
        if needed <= left:
            taken.append(request)
            left -= needed
    return taken


def songs_for_break(queue: list[SongRequest], this: NextBreak, ahead: list[NextBreak]) -> list[SongRequest]:
    live = {b.key for b in ahead}
    chosen = [r for r in queue if r.target == this.key]
    general = [r for r in queue if not r.target or r.target not in live]
    return chosen + general


def order_slots(breaks: list[NextBreak], now: datetime) -> list[NextBreak]:
    limit = now + timedelta(days=ORDER_WINDOW_DAYS)
    return [b for b in breaks if b.schedule.music and b.starts_at <= limit]


def estimate_slots(queue: list[SongRequest], breaks: list[NextBreak]) -> dict[str, NextBreak]:
    slots: dict[str, NextBreak] = {}
    waiting = list(queue)
    music = [b for b in breaks if b.schedule.music]
    for index, upcoming in enumerate(music):
        taken = fill_break(songs_for_break(waiting, upcoming, music[index:]), upcoming.schedule)
        for request in taken:
            slots[request.id] = upcoming
        gone = {request.id for request in taken}
        waiting = [request for request in waiting if request.id not in gone]
        if not waiting:
            break
    return slots


def order_by_slot(queue: list[SongRequest], slots: dict[str, NextBreak]) -> list[SongRequest]:
    latest = datetime.max.replace(tzinfo=timezone.utc)
    return sorted(queue, key=lambda r: slots[r.id].starts_at if r.id in slots else latest)


def starter_breaks() -> list[Schedule]:
    return [
        Schedule.parse(
            {
                "time": "10:00",
                "label": "Morning break",
                "weekdays": [1, 2, 3, 4, 5],
                "duration_minutes": 10,
            },
            "morning",
        ),
        Schedule.parse(
            {
                "time": "15:00",
                "label": "Afternoon break",
                "weekdays": [1, 2, 3, 4, 5],
                "duration_minutes": 10,
            },
            "afternoon",
        ),
    ]


def break_id(schedule_id: str, starts_on: date) -> str:
    return f"{starts_on.isoformat()}:{schedule_id}"


BELL_TYPES = {
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/ogg": "ogg",
    "audio/mp4": "m4a",
    "audio/x-m4a": "m4a",
    "audio/aac": "aac",
    "audio/webm": "webm",
    "audio/flac": "flac",
}
BELL_EXTENSIONS = {ext: kind for kind, ext in reversed(list(BELL_TYPES.items()))}
BELL_ID_PATTERN = re.compile(r"^[a-f0-9]{12}\.(" + "|".join(BELL_EXTENSIONS) + r")$")
MAX_BELL_BYTES = 2 * 1024 * 1024


@dataclass
class BellSound:
    id: str
    name: str
    content_type: str
    audio: bytes

    @classmethod
    def parse(cls, filename: str, content_type: str, audio: bytes) -> BellSound:
        if not audio:
            raise ValidationError("The bell file is empty")
        if len(audio) > MAX_BELL_BYTES:
            raise ValidationError("The bell file is larger than 2 MB")
        stem, _, suffix = (filename or "").rpartition(".")
        extension = BELL_TYPES.get((content_type or "").split(";")[0].strip().lower()) or suffix.lower()
        if extension not in BELL_EXTENSIONS:
            raise ValidationError("Use an MP3, WAV, M4A, OGG, AAC, WEBM or FLAC file")
        digest = hashlib.sha256(audio).hexdigest()[:12]
        name = clean(stem or filename or "Custom bell", 60) or "Custom bell"
        return cls(id=f"{digest}.{extension}", name=name, content_type=BELL_EXTENSIONS[extension], audio=audio)

    def info(self) -> dict:
        return {"id": self.id, "name": self.name, "content_type": self.content_type}
