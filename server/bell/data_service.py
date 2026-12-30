from __future__ import annotations

import base64
import json
import os
from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from datetime import datetime

import redis

from .domain import BellSound, Device, FavouriteSong, Holiday, PlayedSong, Schedule, Settings, SongRequest, starter_breaks

HISTORY_SIZE = 200
AUTO_TTL_SECONDS = 2 * 24 * 60 * 60
MAX_CONNECTIONS = 5
CONNECTION_WAIT_SECONDS = 10

KEYS = {
    "settings": "bell:settings",
    "schedules": "bell:schedules",
    "holidays": "bell:holidays",
    "devices": "bell:devices",
    "tokens": "bell:device-tokens",
    "pairing": "bell:pairing-codes",
    "queue": "bell:queue",
    "requests": "bell:requests",
    "history": "bell:history",
    "seeded": "bell:seeded",
    "bells": "bell:bells",
    "legacy_bell": "bell:sound",
    "favourites": "bell:favourites",
}


def bell_audio_key(bell_id: str) -> str:
    return f"bell:audio:{bell_id}"


def auto_break_key(break_key: str) -> str:
    return f"bell:auto:{break_key}"


def auto_claimed_key(request_id: str) -> str:
    return f"bell:auto-played:{request_id}"



def _load(cls, raw: str | bytes | dict | None):
    if raw is None:
        return None
    data = raw if isinstance(raw, dict) else json.loads(raw)
    known = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in data.items() if k in known})


def _bell_list(raw: list) -> list[dict]:
    return sorted(({"id": b["id"], "name": b["name"]} for b in map(json.loads, raw)), key=lambda b: b["name"].lower())


def _dump(item) -> str:
    return json.dumps(item.to_dict() if hasattr(item, "to_dict") else item.__dict__, ensure_ascii=False)


@dataclass
class Snapshot:
    settings: Settings
    schedules: list[Schedule]
    holidays: list[Holiday]
    devices: list[Device]
    queue: list[SongRequest]
    history: list[dict]
    bells: list[dict]
    favourites_count: int


def redis_client(url: str) -> redis.Redis:
    pool = redis.BlockingConnectionPool.from_url(
        url, max_connections=MAX_CONNECTIONS, timeout=CONNECTION_WAIT_SECONDS, decode_responses=True
    )
    return redis.Redis(connection_pool=pool)


class BellDataService:
    def __init__(self, client: redis.Redis) -> None:
        self.redis = client

    def seed_defaults(self) -> None:
        if self.redis.set(KEYS["seeded"], "1", nx=True):
            for schedule in starter_breaks():
                self.redis.hsetnx(KEYS["schedules"], schedule.id, _dump(schedule))

    def settings(self) -> Settings:
        return _load(Settings, self.redis.get(KEYS["settings"])) or Settings()

    def save_settings(self, settings: Settings) -> None:
        self.redis.set(KEYS["settings"], _dump(settings))

    def bells(self) -> list[dict]:
        return _bell_list(self.redis.hvals(KEYS["bells"]))

    def has_bell(self, bell_id: str) -> bool:
        return bool(self.redis.hexists(KEYS["bells"], bell_id))

    def bell_sound(self, bell_id: str) -> BellSound | None:
        pipe = self.redis.pipeline(transaction=False)
        pipe.hget(KEYS["bells"], bell_id)
        pipe.get(bell_audio_key(bell_id))
        meta, audio = pipe.execute()
        if meta is None or audio is None:
            return None
        info = json.loads(meta)
        return BellSound(info["id"], info["name"], info["content_type"], base64.b64decode(audio))

    def add_bell(self, sound: BellSound, schedules: list[Schedule] = ()) -> None:
        pipe = self.redis.pipeline()
        pipe.set(bell_audio_key(sound.id), base64.b64encode(sound.audio).decode())
        pipe.hset(KEYS["bells"], sound.id, json.dumps(sound.info(), ensure_ascii=False))
        for schedule in schedules:
            pipe.hset(KEYS["schedules"], schedule.id, _dump(schedule))
        pipe.execute()

    def delete_bell(self, bell_id: str, schedules: list[Schedule]) -> None:
        pipe = self.redis.pipeline()
        pipe.hdel(KEYS["bells"], bell_id)
        pipe.delete(bell_audio_key(bell_id))
        for schedule in schedules:
            pipe.hset(KEYS["schedules"], schedule.id, _dump(schedule))
        pipe.execute()

    def migrate_legacy_bell(self) -> None:
        raw = self.redis.get(KEYS["legacy_bell"])
        if raw is None:
            return
        data = json.loads(raw)
        sound = BellSound(data["id"], data["name"], data["content_type"], base64.b64decode(data["audio"]))
        schedules = [replace(s, bell_id=sound.id) for s in self.schedules() if not s.bell_id]
        self.add_bell(sound, schedules)
        self.redis.delete(KEYS["legacy_bell"])

    def schedules(self) -> list[Schedule]:
        items = [_load(Schedule, raw) for raw in self.redis.hvals(KEYS["schedules"])]
        return sorted(items, key=lambda s: s.minute_of_day)

    def schedule(self, schedule_id: str) -> Schedule | None:
        return _load(Schedule, self.redis.hget(KEYS["schedules"], schedule_id))

    def save_schedule(self, schedule: Schedule) -> None:
        self.redis.hset(KEYS["schedules"], schedule.id, _dump(schedule))

    def delete_schedule(self, schedule_id: str) -> None:
        self.redis.hdel(KEYS["schedules"], schedule_id)

    def holidays(self) -> list[Holiday]:
        return sorted((_load(Holiday, raw) for raw in self.redis.hvals(KEYS["holidays"])), key=lambda h: h.day)

    def save_holiday(self, holiday: Holiday) -> None:
        self.redis.hset(KEYS["holidays"], holiday.day, _dump(holiday))

    def delete_holiday(self, day: str) -> None:
        self.redis.hdel(KEYS["holidays"], day)

    def devices(self) -> list[Device]:
        return sorted((_load(Device, raw) for raw in self.redis.hvals(KEYS["devices"])), key=lambda d: d.name)

    def device(self, device_id: str) -> Device | None:
        return _load(Device, self.redis.hget(KEYS["devices"], device_id))

    def save_device(self, device: Device) -> None:
        self.redis.hset(KEYS["devices"], device.id, json.dumps(device.__dict__))

    def delete_device(self, device: Device) -> None:
        pipe = self.redis.pipeline()
        pipe.hdel(KEYS["devices"], device.id)
        if device.token_hash:
            pipe.hdel(KEYS["tokens"], device.token_hash)
        if device.pairing_code:
            pipe.hdel(KEYS["pairing"], device.pairing_code)
        pipe.execute()

    def set_pairing_code(self, device: Device, code: str) -> None:
        pipe = self.redis.pipeline()
        if device.pairing_code:
            pipe.hdel(KEYS["pairing"], device.pairing_code)
        pipe.hset(KEYS["pairing"], code, device.id)
        pipe.execute()

    def device_for_pairing_code(self, code: str) -> Device | None:
        device_id = self.redis.hget(KEYS["pairing"], code)
        return self.device(device_id.decode() if isinstance(device_id, bytes) else device_id) if device_id else None

    def bind_token(self, device: Device, old_code: str) -> None:
        pipe = self.redis.pipeline()
        pipe.hdel(KEYS["pairing"], old_code)
        pipe.hset(KEYS["tokens"], device.token_hash, device.id)
        pipe.hset(KEYS["devices"], device.id, json.dumps(device.__dict__))
        pipe.execute()

    def device_for_token(self, token_hash: str) -> Device | None:
        device_id = self.redis.hget(KEYS["tokens"], token_hash)
        return self.device(device_id.decode() if isinstance(device_id, bytes) else device_id) if device_id else None

    def queue(self) -> list[SongRequest]:
        ids = self.redis.zrange(KEYS["queue"], 0, -1)
        if not ids:
            return []
        raws = self.redis.hmget(KEYS["requests"], ids)
        return [r for r in (_load(SongRequest, raw) for raw in raws) if r]

    def enqueue(self, request: SongRequest, position: float) -> None:
        pipe = self.redis.pipeline()
        pipe.hset(KEYS["requests"], request.id, _dump(request))
        pipe.zadd(KEYS["queue"], {request.id: position})
        pipe.execute()

    def remove_request(self, request_id: str) -> None:
        pipe = self.redis.pipeline()
        pipe.zrem(KEYS["queue"], request_id)
        pipe.hdel(KEYS["requests"], request_id)
        pipe.execute()

    def rearrange_queue(self, arrange: Callable[[list[SongRequest]], list[SongRequest]]) -> None:
        def apply(pipe: redis.client.Pipeline) -> None:
            entries = pipe.zrange(KEYS["queue"], 0, -1, withscores=True)
            if not entries:
                return
            raws = pipe.hmget(KEYS["requests"], [request_id for request_id, _ in entries])
            arranged = arrange([r for r in (_load(SongRequest, raw) for raw in raws) if r])
            if not arranged:
                return
            moved = {r.id for r in arranged}
            scores = [score for request_id, score in entries if request_id in moved]
            pipe.multi()
            pipe.hset(KEYS["requests"], mapping={r.id: _dump(r) for r in arranged})
            pipe.zadd(KEYS["queue"], {r.id: score for r, score in zip(arranged, scores)})

        self.redis.transaction(apply, KEYS["queue"], KEYS["requests"])

    def favourites(self) -> list[FavouriteSong]:
        items = [_load(FavouriteSong, raw) for raw in self.redis.hvals(KEYS["favourites"])]
        return sorted(items, key=lambda favourite: favourite.added_at, reverse=True)

    def has_favourite(self, video_id: str) -> bool:
        return bool(self.redis.hexists(KEYS["favourites"], video_id))

    def save_favourite(self, favourite: FavouriteSong) -> None:
        self.redis.hset(KEYS["favourites"], favourite.video_id, _dump(favourite))

    def delete_favourite(self, video_id: str) -> None:
        self.redis.hdel(KEYS["favourites"], video_id)

    def auto_songs(self, break_key: str) -> list[SongRequest] | None:
        raw = self.redis.get(auto_break_key(break_key))
        if raw is None:
            return None
        return [_load(SongRequest, item) for item in json.loads(raw)]

    def store_auto_songs(self, break_key: str, picks: list[SongRequest]) -> list[SongRequest]:
        payload = json.dumps([pick.to_dict() for pick in picks], ensure_ascii=False)
        if self.redis.set(auto_break_key(break_key), payload, nx=True, ex=AUTO_TTL_SECONDS):
            return picks
        return self.auto_songs(break_key) or picks

    def _auto_request(self, break_id: str, request_id: str) -> SongRequest | None:
        return next((song for song in self.auto_songs(break_id) or [] if song.id == request_id), None)

    def claim_played(self, request_id: str, break_id: str, device_id: str, at: datetime) -> bool:
        raw = self.redis.hget(KEYS["requests"], request_id)
        auto = False
        if raw is not None:
            if not self.redis.hdel(KEYS["requests"], request_id):
                return False
            request = _load(SongRequest, raw)
        else:
            request = self._auto_request(break_id, request_id)
            if request is None or not self.redis.set(auto_claimed_key(request_id), "1", nx=True, ex=AUTO_TTL_SECONDS):
                return False
            auto = True
        played = PlayedSong(request, break_id, device_id, at.isoformat())
        pipe = self.redis.pipeline()
        if not auto:
            pipe.zrem(KEYS["queue"], request_id)
        pipe.lpush(KEYS["history"], json.dumps(played.to_dict(), ensure_ascii=False))
        pipe.ltrim(KEYS["history"], 0, HISTORY_SIZE - 1)
        pipe.execute()
        return True

    def snapshot(self, history_limit: int = HISTORY_SIZE) -> Snapshot:
        pipe = self.redis.pipeline(transaction=False)
        pipe.get(KEYS["settings"])
        pipe.hvals(KEYS["schedules"])
        pipe.hvals(KEYS["holidays"])
        pipe.hvals(KEYS["devices"])
        pipe.zrange(KEYS["queue"], 0, -1)
        pipe.hgetall(KEYS["requests"])
        pipe.lrange(KEYS["history"], 0, history_limit - 1)
        pipe.hvals(KEYS["bells"])
        pipe.hlen(KEYS["favourites"])
        settings, schedules, holidays, devices, queue_ids, requests, history, bells, favourites_count = pipe.execute()
        text = lambda value: value.decode() if isinstance(value, bytes) else value
        requests = {text(k): v for k, v in requests.items()}
        return Snapshot(
            settings=_load(Settings, settings) or Settings(),
            schedules=sorted((_load(Schedule, raw) for raw in schedules), key=lambda s: s.minute_of_day),
            holidays=sorted((_load(Holiday, raw) for raw in holidays), key=lambda h: h.day),
            devices=sorted((_load(Device, raw) for raw in devices), key=lambda d: d.name),
            queue=[r for r in (_load(SongRequest, requests.get(text(i))) for i in queue_ids) if r],
            history=[json.loads(raw) for raw in history],
            bells=_bell_list(bells),
            favourites_count=favourites_count,
        )

    def history(self, limit: int = HISTORY_SIZE) -> list[dict]:
        return [json.loads(raw) for raw in self.redis.lrange(KEYS["history"], 0, limit - 1)]

    def count_hit(self, key: str, window_seconds: int) -> int:
        redis_key = f"bell:hits:{key}"
        pipe = self.redis.pipeline()
        pipe.incr(redis_key)
        pipe.expire(redis_key, window_seconds, nx=True)
        count, _ = pipe.execute()
        return int(count)


_instance: BellDataService | None = None


def bell_data() -> BellDataService:
    global _instance
    if _instance is None:
        url = os.environ.get("REDIS_URL") or os.environ.get("KV_URL")
        if url:
            client = redis_client(url)
        elif os.environ.get("VERCEL"):
            raise RuntimeError("REDIS_URL is missing: connect Upstash Redis to the Vercel project")
        else:
            import fakeredis

            client = fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer())
        _instance = BellDataService(client)
        _instance.seed_defaults()
        _instance.migrate_legacy_bell()
    return _instance
