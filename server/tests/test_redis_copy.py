import fakeredis
import pytest

from tools.redis_copy import export_keys, import_keys


def database():
    return fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer())


def test_every_kind_of_key_survives_a_backup_and_restore():
    source = database()
    source.set("bell:settings", "Lời nhắn")
    source.set("bell:auto:today", "picks", ex=600)
    source.hset("bell:devices", mapping={"a": "Máy 1", "b": "Máy 2"})
    source.zadd("bell:queue", {"second": 2.5, "first": 1.5})
    source.rpush("bell:history", "newest", "oldest")
    target = database()

    import_keys(target, export_keys(source))

    assert target.get("bell:settings") == "Lời nhắn"
    assert 0 < target.ttl("bell:auto:today") <= 600
    assert target.ttl("bell:settings") == -1
    assert target.hgetall("bell:devices") == {"a": "Máy 1", "b": "Máy 2"}
    assert target.zrange("bell:queue", 0, -1, withscores=True) == [("first", 1.5), ("second", 2.5)]
    assert target.lrange("bell:history", 0, -1) == ["newest", "oldest"]


def test_a_restore_never_overwrites_a_database_that_has_data():
    source, target = database(), database()
    source.set("bell:settings", "old")
    target.set("bell:settings", "current")

    with pytest.raises(RuntimeError):
        import_keys(target, export_keys(source))

    assert target.get("bell:settings") == "current"


def test_a_forced_restore_replaces_the_defaults_a_fresh_app_wrote():
    source, target = database(), database()
    source.hset("bell:schedules", mapping={"ours": "10:00"})
    target.hset("bell:schedules", mapping={"default": "09:00"})
    target.set("bell:seeded", "1")

    import_keys(target, export_keys(source), replace=True)

    assert export_keys(target) == export_keys(source)
