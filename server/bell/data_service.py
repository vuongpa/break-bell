from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass, fields
from datetime import datetime

import redis

from .domain import BellSound, Device, Holiday, PlayedSong, Schedule, Settings, SongRequest, starter_breaks

HISTORY_SIZE = 200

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
    "bell": "bell:sound",
}


def _load(cls, raw: str | bytes | None):
    if raw is None:
        return None
    data = json.loads(raw)
    known = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in data.items() if k in known})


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

    def bell_sound(self) -> BellSound | None:
        raw = self.redis.get(KEYS["bell"])
        if raw is None:
            return None
        data = json.loads(raw)
        return BellSound(data["id"], data["name"], data["content_type"], base64.b64decode(data["audio"]))

    def replace_bell_sound(self, sound: BellSound | None, settings: Settings) -> None:
        pipe = self.redis.pipeline()
        if sound:
            payload = {"id": sound.id, "name": sound.name, "content_type": sound.content_type, "audio": base64.b64encode(sound.audio).decode()}
            pipe.set(KEYS["bell"], json.dumps(payload))
        else:
            pipe.delete(KEYS["bell"])
        pipe.set(KEYS["settings"], _dump(settings))
        pipe.execute()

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

    def move_request(self, request_id: str, direction: int) -> None:
        entries = self.redis.zrange(KEYS["queue"], 0, -1, withscores=True)
        ids = [(m.decode() if isinstance(m, bytes) else m, s) for m, s in entries]
        index = next((i for i, (m, _) in enumerate(ids) if m == request_id), -1)
        target = index + direction
        if index < 0 or not 0 <= target < len(ids):
            return
        pipe = self.redis.pipeline()
        pipe.zadd(KEYS["queue"], {request_id: ids[target][1], ids[target][0]: ids[index][1]})
        pipe.execute()

    def claim_played(self, request_id: str, break_id: str, device_id: str, at: datetime) -> bool:
        raw = self.redis.hget(KEYS["requests"], request_id)
        if raw is None or not self.redis.hdel(KEYS["requests"], request_id):
            return False
        played = PlayedSong(_load(SongRequest, raw), break_id, device_id, at.isoformat())
        pipe = self.redis.pipeline()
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
        settings, schedules, holidays, devices, queue_ids, requests, history = pipe.execute()
        text = lambda value: value.decode() if isinstance(value, bytes) else value
        requests = {text(k): v for k, v in requests.items()}
        return Snapshot(
            settings=_load(Settings, settings) or Settings(),
            schedules=sorted((_load(Schedule, raw) for raw in schedules), key=lambda s: s.minute_of_day),
            holidays=sorted((_load(Holiday, raw) for raw in holidays), key=lambda h: h.day),
            devices=sorted((_load(Device, raw) for raw in devices), key=lambda d: d.name),
            queue=[r for r in (_load(SongRequest, requests.get(text(i))) for i in queue_ids) if r],
            history=[json.loads(raw) for raw in history],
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
            client = redis.Redis.from_url(url, decode_responses=True)
        elif os.environ.get("VERCEL"):
            raise RuntimeError("REDIS_URL is missing: connect Upstash Redis to the Vercel project")
        else:
            import fakeredis

            client = fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer())
        _instance = BellDataService(client)
        _instance.seed_defaults()
    return _instance
