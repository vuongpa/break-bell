from collections import Counter
from datetime import datetime, timedelta, timezone

import fakeredis
import pytest
import redis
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


def test_three_devices_share_one_queue_and_each_song_is_played_once(client, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 7, 1, 0, tzinfo=timezone.utc))
    login(client)
    client.put("/api/admin/schedules/new", json={"time": "09:30", "weekdays": [1, 2, 3, 4, 5], "message": "Break"})
    assert order(client, "aaaaaaaaaaa").status_code == 201
    freeze(monkeypatch, datetime(2026, 12, 7, 1, 0, 1, tzinfo=timezone.utc))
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
    queue = [SongRequest(str(i), "aaaaaaaaaaa", "t", "", "x", "", now.isoformat()) for i in range(3)]
    slots = estimate_slots(queue, breaks, Counter())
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



def test_each_break_rings_a_bell_from_the_server_library(client):
    login(client)
    headers = pair_device(client, "Pantry speaker")
    chime = client.post("/api/admin/bells", files={"file": ("School chime.mp3", b"ID3-chime", "audio/mpeg")}).json()
    gong = client.post("/api/admin/bells", files={"file": ("Gong.wav", b"RIFF-gong", "audio/wav")}).json()
    assert chime["name"] == "School chime" and chime["id"].endswith(".mp3")
    assert [b["name"] for b in client.get("/api/admin/board").json()["bells"]] == ["Gong", "School chime"]
    assert client.post("/api/admin/bells", files={"file": ("notes.txt", b"hello", "text/plain")}).status_code == 400

    client.put("/api/admin/schedules/morning", json={"time": "10:00", "label": "Morning", "weekdays": [1], "bell_id": chime["id"]})
    client.put("/api/admin/schedules/afternoon", json={"time": "15:00", "label": "Afternoon", "weekdays": [1], "bell_id": gong["id"]})
    rings = {s["id"]: s["bell_id"] for s in client.get("/api/device/program", headers=headers).json()["schedules"]}
    assert rings == {"morning": chime["id"], "afternoon": gong["id"]}
    bell = client.get(f"/api/device/bells/{gong['id']}", headers=headers)
    assert (bell.content, bell.headers["content-type"]) == (b"RIFF-gong", "audio/wav")

    missing = client.put("/api/admin/schedules/morning", json={"time": "10:00", "weekdays": [1], "bell_id": "000000000000.mp3"})
    assert missing.status_code == 400

    client.delete(f"/api/admin/bells/{gong['id']}")
    rings = {s["id"]: s["bell_id"] for s in client.get("/api/device/program", headers=headers).json()["schedules"]}
    assert rings == {"morning": chime["id"], "afternoon": ""}
    assert client.get(f"/api/device/bells/{gong['id']}", headers=headers).status_code == 404


def test_one_button_rings_the_same_bell_on_every_break(client):
    login(client)
    gong = client.post("/api/admin/bells", files={"file": ("Gong.wav", b"RIFF-gong", "audio/wav")}).json()
    client.put("/api/admin/schedules/morning", json={"time": "10:00", "label": "Morning", "weekdays": [1], "bell_id": gong["id"]})
    client.put("/api/admin/schedules/afternoon", json={"time": "15:00", "label": "Afternoon", "weekdays": [1]})

    applied = client.put("/api/admin/schedules/bell", json={"bell_id": gong["id"]}).json()
    assert applied["applied"] == 2
    assert {s["bell_id"] for s in client.get("/api/admin/board").json()["schedules"]} == {gong["id"]}

    assert client.put("/api/admin/schedules/bell", json={"bell_id": ""}).json()["applied"] == 2
    assert {s["bell_id"] for s in client.get("/api/admin/board").json()["schedules"]} == {""}

    assert client.put("/api/admin/schedules/bell", json={"bell_id": "000000000000.mp3"}).status_code == 400
    assert {s["bell_id"] for s in client.get("/api/admin/board").json()["schedules"]} == {""}


def test_the_old_single_bell_moves_into_the_library_for_every_break():
    import base64
    import json

    store = BellDataService(fakeredis.FakeRedis(decode_responses=True, server=fakeredis.FakeServer()))
    store.seed_defaults()
    legacy = {"id": "abcdefabcdef.mp3", "name": "Old chime", "content_type": "audio/mpeg", "audio": base64.b64encode(b"ID3-old").decode()}
    store.redis.set("bell:sound", json.dumps(legacy))
    store.migrate_legacy_bell()
    store.migrate_legacy_bell()
    assert store.bells() == [{"id": "abcdefabcdef.mp3", "name": "Old chime"}]
    assert {s.bell_id for s in store.schedules()} == {"abcdefabcdef.mp3"}
    assert store.bell_sound("abcdefabcdef.mp3").audio == b"ID3-old"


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
    slot = estimate_slots(queue, upcoming, Counter())["r1"]
    assert slot.schedule.time == "10:00"


def freeze(monkeypatch, moment):
    monkeypatch.setattr(api, "utcnow", lambda: moment)
    monkeypatch.setattr(services, "utcnow", lambda: moment)


@pytest.fixture
def company(client):
    data_service._instance.seed_defaults()
    return client


def order_for(client, video, break_id, ip):
    return client.post(
        "/api/orders",
        json={"link": f"https://youtu.be/{video}", "requester": "Lan", "break_id": break_id},
        headers={"x-forwarded-for": ip},
    )


def test_board_offers_the_upcoming_music_breaks_to_pick_from(company, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc))
    slots = company.get("/api/board").json()["slots"]
    assert [s["break_id"] for s in slots[:3]] == ["2026-12-04:morning", "2026-12-04:afternoon", "2026-12-07:morning"]
    assert slots[-1]["starts_at"] <= "2026-12-18T10:00"


def test_order_rejects_a_break_that_is_not_on_offer(company, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 4, 6, 0, tzinfo=timezone.utc))
    assert order_for(company, "aaaaaaaaaaa", "2026-12-04:morning", "1.1.1.1").status_code == 400
    assert order_for(company, "bbbbbbbbbbb", "2026-12-05:morning", "1.1.1.2").status_code == 400
    assert order_for(company, "ccccccccccc", "2027-03-01:morning", "1.1.1.3").status_code == 400
    assert order_for(company, "ddddddddddd", "2026-12-04:afternoon", "1.1.1.4").status_code == 201


def test_a_song_for_a_later_break_stays_out_of_the_player_queue_until_then(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    freeze(monkeypatch, start)
    login(company)
    headers = pair_device(company, "Player 1")
    order(company, "aaaaaaaaaaa")
    freeze(monkeypatch, start + timedelta(seconds=1))
    order_for(company, "bbbbbbbbbbb", "2026-12-04:afternoon", "1.1.1.2")
    freeze(monkeypatch, start + timedelta(seconds=2))
    order_for(company, "ccccccccccc", "2026-12-07:morning", "1.1.1.3")

    def queued():
        return [s["video_id"] for s in company.get("/api/device/program", headers=headers).json()["queue"]]

    assert queued() == ["aaaaaaaaaaa"]
    freeze(monkeypatch, datetime(2026, 12, 4, 5, 0, tzinfo=timezone.utc))
    assert queued() == ["bbbbbbbbbbb", "aaaaaaaaaaa"]
    freeze(monkeypatch, datetime(2026, 12, 4, 8, 3, tzinfo=timezone.utc))
    assert queued() == ["bbbbbbbbbbb", "aaaaaaaaaaa"]
    freeze(monkeypatch, datetime(2026, 12, 6, 5, 0, tzinfo=timezone.utc))
    assert queued() == ["ccccccccccc", "aaaaaaaaaaa"]


def test_a_missed_break_hands_its_songs_to_the_next_one(company, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc))
    login(company)
    headers = pair_device(company, "Player 1")
    order_for(company, "aaaaaaaaaaa", "2026-12-04:morning", "1.1.1.1")
    freeze(monkeypatch, datetime(2026, 12, 4, 4, 0, tzinfo=timezone.utc))
    queue = company.get("/api/device/program", headers=headers).json()["queue"]
    assert [s["video_id"] for s in queue] == ["aaaaaaaaaaa"]


def test_the_board_places_each_song_at_the_break_it_asked_for(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    freeze(monkeypatch, start)
    order(company, "aaaaaaaaaaa")
    freeze(monkeypatch, start + timedelta(seconds=1))
    order_for(company, "bbbbbbbbbbb", "2026-12-07:morning", "1.1.1.2")
    queue = company.get("/api/board").json()["queue"]
    assert [(s["video_id"], s["expected_break"]["break_id"]) for s in queue] == [
        ("aaaaaaaaaaa", "2026-12-04:morning"),
        ("bbbbbbbbbbb", "2026-12-07:morning"),
    ]


def shown_queue(client):
    return [(s["video_id"][0], s["expected_break"]["break_id"][8:]) for s in client.get("/api/admin/board").json()["queue"]]


def move(client, video, direction):
    ids = {s["video_id"][0]: s["id"] for s in client.get("/api/admin/board").json()["queue"]}
    assert client.post(f"/api/admin/queue/{ids[video]}/move", json={"direction": direction}).status_code == 200


def queue_songs(client, monkeypatch, start, letters):
    for offset, letter in enumerate(letters):
        freeze(monkeypatch, start + timedelta(seconds=offset))
        assert order(client, letter * 11, ip=f"2.2.2.{offset}").status_code == 201


def test_moving_a_song_walks_it_through_every_break(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    login(company)
    headers = pair_device(company, "Player 1")
    queue_songs(company, monkeypatch, start, "abc")
    assert shown_queue(company) == [("a", "04:morning"), ("b", "04:morning"), ("c", "04:afternoon")]

    move(company, "b", -1)
    assert shown_queue(company) == [("b", "04:morning"), ("a", "04:morning"), ("c", "04:afternoon")]
    assert queued_videos(company, headers) == ["b" * 11, "a" * 11]

    move(company, "c", -1)
    assert shown_queue(company) == [("b", "04:morning"), ("c", "04:morning"), ("a", "04:afternoon")]

    move(company, "c", 1)
    assert shown_queue(company) == [("b", "04:morning"), ("c", "04:afternoon"), ("a", "04:afternoon")]
    assert queued_videos(company, headers) == ["b" * 11]

    move(company, "c", 1)
    assert shown_queue(company) == [("b", "04:morning"), ("a", "04:afternoon"), ("c", "04:afternoon")]

    move(company, "c", 1)
    assert shown_queue(company) == [("b", "04:morning"), ("a", "04:afternoon"), ("c", "07:morning")]


def test_only_the_first_place_of_the_next_break_cannot_move_up(company, monkeypatch):
    login(company)
    queue_songs(company, monkeypatch, datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc), "abc")
    queue = company.get("/api/admin/board").json()["queue"]
    assert [s["can_move_up"] for s in queue] == [False, True, True]
    assert [s["can_move_down"] for s in queue] == [True, True, True]


def test_moving_a_picked_song_overrides_the_pick(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    freeze(monkeypatch, start)
    login(company)
    order_for(company, "aaaaaaaaaaa", "2026-12-04:afternoon", "1.1.1.1")
    move(company, "a", -1)
    song = company.get("/api/board").json()["queue"][0]
    assert (song["expected_break"]["break_id"], song["target"], song["slot"]) == (
        "2026-12-04:morning",
        "2026-12-04:afternoon",
        "2026-12-04:morning",
    )


def test_moving_during_a_break_keeps_the_songs_of_that_break(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    login(company)
    headers = pair_device(company, "Player 1")
    queue_songs(company, monkeypatch, start, "abcd")
    freeze(monkeypatch, datetime(2026, 12, 4, 3, 1, tzinfo=timezone.utc))
    first = company.get("/api/device/program", headers=headers).json()["queue"][0]
    company.post(
        "/api/device/played",
        headers=headers,
        json={"request_id": first["id"], "schedule_id": "morning", "starts_on": "2026-12-04"},
    )
    assert shown_queue(company) == [("b", "04:morning"), ("c", "04:afternoon"), ("d", "04:afternoon")]

    move(company, "d", -1)
    move(company, "d", -1)
    assert shown_queue(company) == [("d", "04:morning"), ("b", "04:afternoon"), ("c", "04:afternoon")]
    assert queued_videos(company, headers)[0] == "d" * 11


def test_a_full_break_stops_taking_picks(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    freeze(monkeypatch, start)
    assert order_for(company, "aaaaaaaaaaa", "2026-12-07:morning", "1.1.1.1").status_code == 201
    freeze(monkeypatch, start + timedelta(seconds=1))
    assert order_for(company, "bbbbbbbbbbb", "2026-12-07:morning", "1.1.1.2").status_code == 201
    freeze(monkeypatch, start + timedelta(seconds=2))
    full = order_for(company, "ccccccccccc", "2026-12-07:morning", "1.1.1.3")
    assert full.status_code == 400 and "full" in full.json()["detail"]
    assert order_for(company, "ddddddddddd", "2026-12-07:afternoon", "1.1.1.4").status_code == 201


def test_ordering_closes_ten_minutes_before_a_break(company, monkeypatch):
    morning = datetime(2026, 12, 4, 3, 0, tzinfo=timezone.utc)
    login(company)
    headers = pair_device(company, "Player 1")
    freeze(monkeypatch, morning - timedelta(minutes=11))
    assert order(company, "aaaaaaaaaaa").status_code == 201
    freeze(monkeypatch, morning - timedelta(minutes=10))
    assert order(company, "bbbbbbbbbbb", ip="1.1.1.2").status_code == 201
    assert order_for(company, "ccccccccccc", "2026-12-04:morning", "1.1.1.3").status_code == 400

    board = company.get("/api/board").json()
    assert board["slots"][0]["break_id"] == "2026-12-04:afternoon"
    assert [(s["video_id"], s["expected_break"]["break_id"]) for s in board["queue"]] == [
        ("aaaaaaaaaaa", "2026-12-04:morning"),
        ("bbbbbbbbbbb", "2026-12-04:afternoon"),
    ]
    assert queued_videos(company, headers) == ["aaaaaaaaaaa"]
    freeze(monkeypatch, morning + timedelta(minutes=1))
    assert queued_videos(company, headers) == ["aaaaaaaaaaa"]


def test_each_player_can_ring_start_and_end_of_work_at_its_own_time(client):
    login(client)
    start = client.put(
        "/api/admin/schedules/new",
        json={"time": "08:30", "label": "Start of work", "weekdays": [1, 2, 3, 4, 5], "music": False},
    ).json()
    morning = client.put(
        "/api/admin/schedules/new",
        json={"time": "10:00", "label": "Morning break", "weekdays": [1, 2, 3, 4, 5], "duration_minutes": 10},
    ).json()
    first = pair_device(client, "Office A")
    second = pair_device(client, "Office B")
    devices = {d["name"]: d["id"] for d in client.get("/api/admin/board").json()["devices"]}

    changed = client.put(f"/api/admin/devices/{devices['Office B']}/times/{start['id']}", json={"time": "09:00"})
    assert changed.status_code == 200
    assert changed.json()["time_overrides"] == {start["id"]: "09:00"}

    def times(headers):
        return {s["id"]: s["time"] for s in client.get("/api/device/program", headers=headers).json()["schedules"]}

    assert times(first)[start["id"]] == "08:30"
    assert times(second)[start["id"]] == "09:00"
    assert times(second)[morning["id"]] == "10:00"

    assert client.put(f"/api/admin/devices/{devices['Office B']}/times/{morning['id']}", json={"time": "10:30"}).status_code == 400
    assert client.put(f"/api/admin/devices/{devices['Office B']}/times/{start['id']}", json={"time": "9am"}).status_code == 400

    client.put(f"/api/admin/devices/{devices['Office B']}/times/{start['id']}", json={"time": ""})
    assert times(second)[start["id"]] == "08:30"


def add_favourite(client, video, name="Lan", ip="1.1.1.1"):
    return client.post(
        "/api/favourites",
        json={"link": f"https://youtu.be/{video}", "requester": name},
        headers={"x-forwarded-for": ip},
    )


def test_favourites_can_be_added_listed_and_removed(company):
    added = add_favourite(company, "songaaaaaaa")
    assert added.status_code == 201
    assert added.json()["title"] == "Bài songaaaaaaa"
    assert added.json()["added_by"] == "Lan"
    saved = company.get("/api/favourites").json()["favourites"]
    assert [(f["video_id"], f["added_by"]) for f in saved] == [("songaaaaaaa", "Lan")]

    duplicate = add_favourite(company, "songaaaaaaa", ip="2.2.2.2")
    assert duplicate.status_code == 400 and "already in favourites" in duplicate.json()["detail"]
    assert add_favourite(company, "not a link", ip="3.3.3.3").status_code == 400

    assert company.delete("/api/favourites/songaaaaaaa").status_code == 200
    assert company.get("/api/favourites").json()["favourites"] == []
    assert company.get("/favourites").status_code == 200


def test_a_break_with_no_orders_plays_a_random_pick_from_favourites(company, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc))
    login(company)
    for index, video in enumerate(["songaaaaaaa", "songbbbbbbb", "songccccccc", "songddddddd"]):
        assert add_favourite(company, video, ip=f"1.1.1.{index + 1}").status_code == 201
    assert company.get("/api/board").json()["favourites_count"] == 4

    devices = [pair_device(company, f"Player {i}") for i in range(1, 4)]
    queues = [company.get("/api/device/program", headers=h).json()["queue"] for h in devices]
    assert all(queue == queues[0] for queue in queues)
    assert len(queues[0]) == 2
    assert all(song["id"].startswith("auto:2026-12-04:morning:") for song in queues[0])
    assert all(song["requester"] == "Lan" and song["dedication"] == "" for song in queues[0])

    pick = queues[0][0]["id"]
    claims = [
        company.post(
            "/api/device/played",
            json={"request_id": pick, "schedule_id": "morning", "starts_on": "2026-12-04"},
            headers=h,
        ).json()["claimed"]
        for h in devices
    ]
    assert claims == [True, False, False]
    recent = company.get("/api/board").json()["recent"]
    assert recent[0]["video_id"] == queues[0][0]["video_id"]
    assert recent[0]["break_id"] == "2026-12-04:morning"


def add_favourites(client, *videos):
    for index, video in enumerate(videos):
        assert add_favourite(client, video, ip=f"3.3.3.{index + 1}").status_code == 201


def queued_videos(client, headers):
    return [song["video_id"] for song in client.get("/api/device/program", headers=headers).json()["queue"]]


def test_one_order_is_topped_up_with_one_different_favourite(company, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc))
    login(company)
    add_favourites(company, "songaaaaaaa", "songbbbbbbb")
    headers = pair_device(company, "Player 1")
    both_random = queued_videos(company, headers)
    assert order(company, both_random[0], ip="2.2.2.2").status_code == 201
    assert queued_videos(company, headers) == [both_random[0], both_random[1]]


def test_each_break_sends_only_two_orders(company, monkeypatch):
    start = datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc)
    login(company)
    add_favourites(company, "songaaaaaaa")
    headers = pair_device(company, "Player 1")
    for index, video in enumerate(["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"]):
        freeze(monkeypatch, start + timedelta(seconds=index))
        assert order(company, video, ip=f"2.2.2.{index + 1}").status_code == 201
    assert queued_videos(company, headers) == ["aaaaaaaaaaa", "bbbbbbbbbbb"]


def test_a_break_with_only_later_picks_still_plays_two_favourites(company, monkeypatch):
    freeze(monkeypatch, datetime(2026, 12, 4, 1, 0, tzinfo=timezone.utc))
    login(company)
    add_favourites(company, "songaaaaaaa", "songbbbbbbb")
    assert order_for(company, "aaaaaaaaaaa", "2026-12-04:afternoon", "2.2.2.2").status_code == 201
    headers = pair_device(company, "Player 1")
    assert sorted(queued_videos(company, headers)) == ["songaaaaaaa", "songbbbbbbb"]


def test_favourite_picks_are_stable_per_break_and_vary_across_breaks():
    from bell.domain import FavouriteSong, favourite_picks

    now = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)
    favourites = [
        FavouriteSong(f"song{i:07d}", f"Song {i}", "", "Lan", now.isoformat()) for i in range(10)
    ]
    first = [song.video_id for song in favourite_picks(favourites, "2026-12-04:morning", now)]
    assert first == [song.video_id for song in favourite_picks(list(reversed(favourites)), "2026-12-04:morning", now)]
    assert len(first) == 2
    others = {tuple(song.video_id for song in favourite_picks(favourites, f"2026-12-0{day}:afternoon", now)) for day in range(4, 8)}
    assert len(others) > 1


@pytest.fixture
def favourite_reads(monkeypatch):
    reads = []

    def spy(original):
        def run(self, *args, **options):
            if args[0] in ("HVALS", "HGETALL") and args[1] == "bell:favourites":
                reads.append(args[0])
            return original(self, *args, **options)

        return run

    monkeypatch.setattr(redis.Redis, "execute_command", spy(redis.Redis.execute_command))
    monkeypatch.setattr(redis.client.Pipeline, "execute_command", spy(redis.client.Pipeline.execute_command))
    return reads


def test_a_full_queue_never_downloads_the_favourites(company, favourite_reads):
    add_favourites(company, "songaaaaaaa")
    assert order(company, "aaaaaaaaaaa").status_code == 201
    assert order(company, "bbbbbbbbbbb").status_code == 201
    login(company)
    headers = pair_device(company, "Máy 1")
    favourite_reads.clear()

    company.get("/api/device/program", headers=headers)
    company.get("/api/board")

    assert favourite_reads == []


def test_favourites_are_downloaded_once_per_break_to_fill_gaps(company, favourite_reads):
    add_favourites(company, "songaaaaaaa", "songbbbbbbb")
    login(company)
    headers = pair_device(company, "Máy 1")
    favourite_reads.clear()

    queues = [company.get("/api/device/program", headers=headers).json()["queue"] for _ in range(3)]

    assert [len(queue) for queue in queues] == [2, 2, 2]
    assert len(favourite_reads) == 1
