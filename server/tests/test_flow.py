from datetime import datetime, timedelta, timezone

import fakeredis
import pytest
from fastapi.testclient import TestClient

from bell import api, data_service, services
from bell.data_service import BellDataService
from bell.domain import Holiday, Schedule, SongRequest, estimate_slots, next_break, parse_video_id
from bell.gateways import VideoInfo


@pytest.fixture
def client(monkeypatch):
    store = BellDataService(fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer()))
    monkeypatch.setattr(data_service, "_instance", store)
    monkeypatch.setenv("ADMIN_PASSWORD", "secret")

    async def lookup(self, video_id):
        return VideoInfo(title=f"Bài {video_id}", channel="Kênh")

    monkeypatch.setattr(api.YouTubeOEmbedGateway, "lookup", lookup)
    return TestClient(api.create_app())


def login(client):
    assert client.post("/api/session", json={"password": "secret"}).status_code == 200


def order(client, video, name="Lan 7A", ip="1.1.1.1"):
    return client.post(
        "/api/orders",
        json={"link": f"https://youtu.be/{video}", "requester": name},
        headers={"x-forwarded-for": ip},
    )


def pair_device(client, name):
    code = client.post("/api/admin/devices", json={"name": name}).json()["pairing_code"]
    response = client.post("/api/device/pair", json={"code": code.lower()})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_three_devices_share_one_queue_and_each_song_is_played_once(client):
    login(client)
    client.put("/api/admin/schedules/new", json={"time": "09:30", "weekdays": [1, 2, 3, 4, 5], "message": "Break"})
    assert order(client, "aaaaaaaaaaa").status_code == 201
    assert order(client, "bbbbbbbbbbb", "Minh 8B").status_code == 201

    devices = [pair_device(client, f"Máy {i}") for i in range(1, 4)]
    programs = [client.get("/api/device/program", headers=h).json() for h in devices]
    assert all([s["video_id"] for s in p["queue"]] == ["aaaaaaaaaaa", "bbbbbbbbbbb"] for p in programs)

    first = programs[0]["queue"][0]["id"]
    schedule_id = programs[0]["schedules"][0]["id"]
    claims = [
        client.post(
            "/api/device/played",
            json={"request_id": first, "schedule_id": schedule_id, "starts_on": "2026-12-07"},
            headers=h,
        ).json()["claimed"]
        for h in devices
    ]
    assert claims == [True, False, False]

    board = client.get("/api/board").json()
    assert [s["video_id"] for s in board["queue"]] == ["bbbbbbbbbbb"]
    assert board["recent"][0]["video_id"] == "aaaaaaaaaaa"


def test_devices_report_health_and_clock_offset(client):
    login(client)
    headers = pair_device(client, "Máy sân trường")
    ahead = (datetime.now(timezone.utc) + timedelta(seconds=7)).isoformat()
    client.post("/api/device/heartbeat", json={"client_time": ahead, "app_version": "1.0.0"}, headers=headers)
    [device] = client.get("/api/admin/board").json()["devices"]
    assert device["online"] and device["paired"]
    assert 6000 <= device["clock_offset_ms"] <= 8000


def test_pairing_code_works_once(client):
    login(client)
    code = client.post("/api/admin/devices", json={"name": "Máy 1"}).json()["pairing_code"]
    assert client.post("/api/device/pair", json={"code": code}).status_code == 200
    assert client.post("/api/device/pair", json={"code": code}).status_code == 400


def test_admin_routes_need_login_and_devices_need_token(client):
    assert client.get("/api/admin/board").status_code == 401
    assert client.get("/api/device/program", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_orders_reject_duplicates_and_floods(client):
    assert order(client, "aaaaaaaaaaa").status_code == 201
    duplicate = order(client, "aaaaaaaaaaa", ip="2.2.2.2")
    assert duplicate.status_code == 400 and "already in the queue" in duplicate.json()["detail"]
    for i in range(4):
        assert order(client, f"cccccccccc{i}").status_code == 201
    assert order(client, "ddddddddddd").status_code == 400
    assert order(client, "ddddddddddd", ip="9.9.9.9").status_code == 201


@pytest.mark.parametrize(
    "link",
    ["https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1", "https://youtu.be/dQw4w9WgXcQ?si=x", "youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"],
)
def test_parse_video_id(link):
    assert parse_video_id(link) == "dQw4w9WgXcQ"


def test_next_break_skips_holidays_and_weekends():
    schedule = Schedule.parse({"time": "09:30", "weekdays": [1, 2, 3, 4, 5]})
    friday_noon = datetime(2026, 12, 4, 5, 0, tzinfo=timezone.utc)
    monday = "2026-12-07"
    upcoming = next_break([schedule], [Holiday(monday, "Nghỉ bù")], friday_noon, "Asia/Ho_Chi_Minh")
    assert upcoming.starts_at.date().isoformat() == "2026-12-08"


def test_estimate_slots_spreads_queue_over_breaks():
    schedule = Schedule.parse({"time": "09:30", "weekdays": [1, 2, 3, 4, 5], "duration_minutes": 10})
    now = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)
    breaks = [next_break([schedule], [], now, "Asia/Ho_Chi_Minh"), next_break([schedule], [], now + timedelta(days=1), "Asia/Ho_Chi_Minh")]
    queue = [SongRequest(str(i), "aaaaaaaaaaa", "t", "", "x", "", "") for i in range(3)]
    slots = estimate_slots(queue, breaks)
    assert [slots[str(i)].starts_at.day for i in range(3)] == [7, 7, 8]


def test_new_install_starts_with_the_company_breaks():
    store = BellDataService(fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer()))
    store.seed_defaults()
    store.delete_schedule("afternoon")
    store.seed_defaults()
    assert [(s.time, s.duration_minutes) for s in store.schedules()] == [("10:00", 10)]
    friday_morning = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    upcoming = next_break(store.schedules(), [], friday_morning, "Asia/Ho_Chi_Minh")
    assert upcoming.starts_at.strftime("%H:%M") == "10:00"


def test_board_shows_the_break_in_progress(client, monkeypatch):
    during = datetime(2026, 12, 4, 8, 4, tzinfo=timezone.utc)
    monkeypatch.setattr(api, "utcnow", lambda: during)
    monkeypatch.setattr(services, "utcnow", lambda: during)
    login(client)
    headers = pair_device(client, "Player 1")
    client.post("/api/device/heartbeat", json={"now_playing": "Alan Walker - Faded"}, headers=headers)
    client.put("/api/admin/schedules/afternoon", json={"time": "15:00", "weekdays": [5], "duration_minutes": 10})
    board = client.get("/api/board").json()
    assert board["on_now"]["schedule"]["time"] == "15:00"
    assert board["on_now"]["now_playing"] == "Alan Walker - Faded"
    assert board["next_break"]["starts_at"].startswith("2026-12-11T15:00")


def test_voice_choice_is_used_for_speech(client, monkeypatch):
    spoken = []

    async def synthesize(self, text, voice=""):
        spoken.append(voice)
        return b"mp3"

    monkeypatch.setattr(api.TextToSpeechGateway, "synthesize", synthesize)
    login(client)
    assert client.put("/api/admin/settings", json={"voice": "chi-lan"}).json()["voice"] == "chi-lan"
    assert client.get("/api/admin/speech", params={"text": "Xin chào"}).status_code == 200
    assert client.get("/api/admin/speech", params={"text": "Xin chào", "voice": "other"}).status_code == 200
    assert spoken == ["chi-lan", "other"]



def test_admin_bell_reaches_every_player_and_can_be_reset(client):
    login(client)
    headers = pair_device(client, "Pantry speaker")
    assert client.get("/api/device/bell", headers=headers).status_code == 404

    saved = client.put("/api/admin/bell", files={"file": ("School chime.mp3", b"ID3-chime", "audio/mpeg")}).json()
    assert saved["name"] == "School chime"
    assert saved["id"].endswith(".mp3")
    settings = client.get("/api/device/program", headers=headers).json()["settings"]
    assert (settings["bell_id"], settings["bell_name"]) == (saved["id"], "School chime")
    bell = client.get("/api/device/bell", headers=headers)
    assert bell.content == b"ID3-chime"
    assert bell.headers["content-type"] == "audio/mpeg"

    client.put("/api/admin/settings", json={"volume": 0.5, "bell_id": "evil"})
    assert client.get("/api/device/program", headers=headers).json()["settings"]["bell_id"] == saved["id"]

    assert client.put("/api/admin/bell", files={"file": ("notes.txt", b"hello", "text/plain")}).status_code == 400
    client.delete("/api/admin/bell")
    assert client.get("/api/device/program", headers=headers).json()["settings"]["bell_id"] == ""
    assert client.get("/api/device/bell", headers=headers).status_code == 404


def test_bell_only_breaks_ring_without_taking_songs(client):
    login(client)
    saved = client.put(
        "/api/admin/schedules/new",
        json={"time": "08:30", "label": "Start of work", "weekdays": [1, 2, 3, 4, 5], "duration_minutes": 10, "music": False},
    ).json()
    assert (saved["music"], saved["duration_minutes"]) == (False, 0)
    breaks = [Schedule.parse({"time": "08:30", "weekdays": list(range(7)), "music": False}), Schedule.parse({"time": "10:00", "weekdays": list(range(7))})]
    now = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)
    from bell.domain import upcoming_breaks
    upcoming = upcoming_breaks(breaks, [], now, "Asia/Ho_Chi_Minh", 4)
    queue = [SongRequest(id="r1", video_id="dQw4w9WgXcQ", title="Song", channel="", requester="An", dedication="", created_at=now.isoformat())]
    slot = estimate_slots(queue, upcoming)["r1"]
    assert slot.schedule.time == "10:00"
