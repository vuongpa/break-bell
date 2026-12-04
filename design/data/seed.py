import sys

import httpx

BASE = sys.argv[1]
SONGS = [
    ("jNQXAC9IVRw", "Lan", "For the morning standup crew"),
    ("kJQP7kiw5Fk", "Minh", ""),
    ("JGwWNGJdvx8", "Hà", "Chúc mừng sinh nhật Ngọc!"),
    ("RgKAFK5djSk", "Tuấn", "Gửi team release, cố lên"),
    ("OPf0YbXqDm0", "Quân", ""),
    ("60ItHLz5WEA", "Linh", ""),
    ("fJ9rUzIMcZQ", "Hạnh", "Nhạc thời đi học của chị"),
]

with httpx.Client(base_url=BASE, timeout=30) as client:
    client.post("/api/session", json={"password": "admin-local"}).raise_for_status()
    client.put(
        "/api/admin/schedules/morning",
        json={"time": "10:00", "label": "Morning break", "weekdays": [1, 2, 3, 4, 5], "duration_minutes": 10,
              "message": "Đã đến giờ giải lao. Mọi người đứng dậy vận động mười phút nhé."},
    ).raise_for_status()
    client.put(
        "/api/admin/schedules/afternoon",
        json={"time": "15:00", "label": "Afternoon break", "weekdays": [1, 2, 3, 4, 5], "duration_minutes": 10,
              "message": "Giải lao buổi chiều. Uống nước, nghỉ mắt một chút nhé."},
    ).raise_for_status()
    client.put("/api/admin/holidays", json={"day": "2026-12-25", "label": "Christmas party"}).raise_for_status()
    for index, (video, name, note) in enumerate(SONGS):
        response = client.post(
            "/api/orders",
            json={"link": f"https://youtu.be/{video}", "requester": name, "dedication": note},
            headers={"x-forwarded-for": f"10.0.0.{index}"},
        )
        print(response.status_code, response.json().get("title") or response.json())
    tokens = []
    for name in ["Floor 3 speaker", "Pantry speaker", "Meeting room speaker"]:
        code = client.post("/api/admin/devices", json={"name": name}).json()["pairing_code"]
        if name != "Meeting room speaker":
            tokens.append(client.post("/api/device/pair", json={"code": code}).json()["token"])
    for token in tokens:
        client.post("/api/device/heartbeat", json={"app_version": "1.0.0"}, headers={"Authorization": f"Bearer {token}"})
    print(len(tokens), "players paired")
