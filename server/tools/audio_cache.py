import argparse
import json
import logging
import os
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
INTERVAL_SECONDS = 60
KEEP_SECONDS = 24 * 60 * 60
DOWNLOAD_TIMEOUT_SECONDS = 300
MAX_SIZE = "60M"

log = logging.getLogger("audio_cache")


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=20) as response:
        return json.load(response)


def wanted_videos(server: str) -> list[str]:
    queue = fetch_json(f"{server}/api/board")["queue"]
    favourites = fetch_json(f"{server}/api/favourites")["favourites"]
    ids = [song["video_id"] for song in [*queue, *favourites]]
    return [video_id for video_id in dict.fromkeys(ids) if VIDEO_ID.fullmatch(video_id)]


def download(video_id: str, directory: Path) -> None:
    partial = directory.with_name(f"{directory.name}.partial")
    partial.mkdir(exist_ok=True)
    subprocess.run(
        [
            "uvx", "yt-dlp[default]@latest",
            "--ignore-config", "--no-playlist", "--no-progress",
            "--js-runtimes", "node",
            "--max-filesize", MAX_SIZE,
            "-f", "bestaudio[ext=webm]",
            "-o", str(partial / "%(id)s.%(ext)s"),
            f"https://www.youtube.com/watch?v={video_id}",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=DOWNLOAD_TIMEOUT_SECONDS,
    )
    os.replace(partial / f"{video_id}.webm", directory / f"{video_id}.webm")


def sync(server: str, directory: Path) -> None:
    for video_id in wanted_videos(server):
        target = directory / f"{video_id}.webm"
        try:
            if not target.exists():
                download(video_id, directory)
                log.info("saved %s", video_id)
            os.utime(target)
        except (OSError, subprocess.SubprocessError) as error:
            log.warning("could not save %s: %s", video_id, getattr(error, "stderr", None) or error)
    for file in directory.glob("*.webm"):
        if time.time() - file.stat().st_mtime > KEEP_SECONDS:
            file.unlink()


def sync_forever(server: str, directory: Path) -> None:
    while True:
        started = time.monotonic()
        try:
            sync(server, directory)
        except Exception:
            log.exception("sync failed, trying again")
        time.sleep(max(0, INTERVAL_SECONDS - (time.monotonic() - started)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Keep a copy of the waiting songs and serve it to players")
    parser.add_argument("--server", default="https://break-bell.vercel.app")
    parser.add_argument("--directory", type=Path, default=Path.home() / ".cache/break-bell-audio")
    parser.add_argument("--port", type=int, default=8799)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args.directory.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=sync_forever, args=(args.server, args.directory), daemon=True).start()
    app = Starlette(routes=[Mount("/", StaticFiles(directory=args.directory))])
    uvicorn.run(app, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
