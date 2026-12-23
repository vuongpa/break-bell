import argparse
import json
import os
from pathlib import Path

import redis

READERS = {
    "string": lambda client, key: client.get(key),
    "hash": lambda client, key: client.hgetall(key),
    "zset": lambda client, key: client.zrange(key, 0, -1, withscores=True),
    "list": lambda client, key: client.lrange(key, 0, -1),
}

WRITERS = {
    "string": lambda pipe, key, value: pipe.set(key, value),
    "hash": lambda pipe, key, value: pipe.hset(key, mapping=value),
    "zset": lambda pipe, key, value: pipe.zadd(key, dict(value)),
    "list": lambda pipe, key, value: pipe.rpush(key, *value),
}


def export_keys(client: redis.Redis) -> dict:
    exported = {}
    for key in sorted(client.scan_iter(count=500)):
        kind = client.type(key)
        exported[key] = {"type": kind, "ttl_ms": client.pttl(key), "value": READERS[kind](client, key)}
    return exported


def import_keys(client: redis.Redis, exported: dict) -> None:
    if client.dbsize():
        raise RuntimeError("The target database isn't empty")
    pipe = client.pipeline()
    for key, item in exported.items():
        WRITERS[item["type"]](pipe, key, item["value"])
        if item["ttl_ms"] > 0:
            pipe.pexpire(key, item["ttl_ms"])
    pipe.execute()


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up or restore the Redis database named by REDIS_URL")
    parser.add_argument("action", choices=["export", "import"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    client = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    if args.action == "export":
        exported = export_keys(client)
        if not exported:
            raise RuntimeError("Nothing to back up: the database is empty")
        args.file.touch(mode=0o600)
        args.file.write_text(json.dumps(exported, ensure_ascii=False))
    else:
        exported = json.loads(args.file.read_text())
        import_keys(client, exported)
    print(f"{args.action}ed {len(exported)} keys")


if __name__ == "__main__":
    main()
